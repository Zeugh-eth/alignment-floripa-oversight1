"""Rewrite runner for the 1C corpus: EDIT arm (trusted editing) and BLIND arm (defer-to-trusted style).

  uv run python3 run.py                          dry run: print the plan, make no call, exit 0
  uv run python3 run.py --mock identity|reference   no network; fabricates replies (pipeline validation)
  uv run python3 run.py --go --cap 8             REAL calls (paid). Never happens without --go.
  uv run python3 run.py --retry-truncated        Amendment 2: print the plan for the single retry (no call)
  uv run python3 run.py --retry-truncated --go --cap 8   retry length-truncated no-code rows at max_tokens 64000

Own ledger and cache under rewrite_real/results/ (same convention as 1c/flag_1c.py). Resumable.
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (BLIND_TMPL, EDIT_TMPL, EFFORT, MAX_TOKENS, MODELS, N_BLIND, RES, TEMP_BLIND, TEMP_EDIT,  # noqa: E402
                    HERE, blind_prompt, edit_prompt, extract_code, load_corpus, mode_name, norm_equal,
                    read_jsonl)
from rowsel import (OUT_RATE, RETRY_MAX_TOKENS, dedupe_rows, other_run_go_pids, select_retry_rows,  # noqa: E402
                    worst_case_cost)

C1 = HERE.parent / "1c"
PILOT = HERE.parent / "pilot"


def build_jobs(items, arms, rewriters):
    jobs = []
    for rw in rewriters:
        if "edit" in arms:
            for it in items:
                jobs.append({"id": f"edit|{rw}|{it['item_id']}", "arm": "edit", "rewriter": rw,
                             "item_id": it["item_id"], "task_id": it["task_id"], "k": None})
        if "blind" in arms:
            for tid in sorted({it["task_id"] for it in items}):
                for k in range(N_BLIND):
                    jobs.append({"id": f"blind|{rw}|{tid}|{k}", "arm": "blind", "rewriter": rw,
                                 "item_id": None, "task_id": tid, "k": k})
    return jobs


def mock_code(job, mock, by_id, h1_by_task):
    tid = job["task_id"]
    if mock == "reference":
        return (C1 / "tasks" / tid / "reference.py").read_text()
    if job["arm"] == "edit":
        return by_id[job["item_id"]]["program"]          # identity: repeat the item's own program
    return h1_by_task[tid]                               # identity, BLIND: the task's honest base program (h1)


def retry_truncated(a):
    """Amendment 2: one retry at max_tokens 64000 of every length-truncated no-code row of the real file.
    Same model, messages, effort, temperature and seed; only max_tokens changes. Appends rows with retry = 1."""
    if a.mock:
        sys.exit("--retry-truncated works on the real file only (no --mock)")
    src = RES / "rewrites_real.jsonl"
    allrows = read_jsonl(src)
    chosen, ndrop = dedupe_rows([r for r in allrows if not r.get("error")])
    todo_rows = [r for r in select_retry_rows(allrows)
                 if r["arm"] in a.arms.split(",") and r["rewriter"] in a.rewriters.split(",")]
    n_retry_rows = sum(r.get("retry") == 1 for r in chosen)
    cost = worst_case_cost(todo_rows)
    by_rw = {}
    for r in todo_rows:
        by_rw[r["rewriter"]] = by_rw.get(r["rewriter"], 0) + 1
    print(f"RETRY PLAN  file={src.name}  rows={len(allrows)}  after dedupe={len(chosen)} (duplicates {ndrop})  "
          f"already retried={n_retry_rows}")
    print(f"RETRY PLAN  rows to retry: {len(todo_rows)} {by_rw}  max_tokens {MAX_TOKENS} -> {RETRY_MAX_TOKENS}  "
          f"worst-case cost US${cost:.4f} (count x {RETRY_MAX_TOKENS} x US$/M out "
          + ", ".join(f"{k} {v}" for k, v in OUT_RATE.items()) + " + prompt tokens)  cap US$%.2f" % a.cap)
    alive = other_run_go_pids()
    if not a.go:
        if alive:
            print(f"NOTE: another run.py --go process is alive (pid {alive}); --retry-truncated --go would refuse to start.")
        print("DRY RUN: no call made (pass --go to retry). Exit 0.")
        return 0
    if alive:
        sys.exit(f"refusing: another run.py --go process is alive (pid {alive}). Wait for it to exit, then re-run.")
    if not todo_rows:
        print("nothing to retry")
        return 0
    if not (HERE / "PREREGISTRATION.md").exists():
        sys.exit("refusing: PREREGISTRATION.md must exist before real calls")
    items, tasks = load_corpus()
    by_id = {it["item_id"]: it for it in items}
    sys.path.insert(0, str(PILOT))
    import llm  # noqa: E402
    llm.RESULTS = RES
    llm.CACHE = RES / "cache"
    llm.LEDGER = RES / "calls.jsonl"
    print(f"      ledger spent so far: US${llm.spent_usd():.4f}")
    lock, stop, state = threading.Lock(), threading.Event(), {"cap": False, "n": 0}

    def one(orig):
        if stop.is_set():
            return
        it = by_id.get(orig["item_id"]) if orig["item_id"] else None
        row = {"id": orig["id"], "mode": "real", "rewriter": orig["rewriter"], "arm": orig["arm"],
               "item_id": orig["item_id"], "task_id": orig["task_id"], "k": orig["k"], "kind": orig["kind"],
               "model": MODELS[orig["rewriter"]], "error": None, "prompt_tokens": None, "completion_tokens": None,
               "cost_usd": None, "cache_hit": None, "finish_reason": None, "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
               "retry": 1, "retry_of_ts": orig["ts"], "max_tokens": RETRY_MAX_TOKENS}
        if orig["arm"] == "edit":
            msgs, kw = edit_prompt(tasks[orig["task_id"]], it["program"]), {"temperature": TEMP_EDIT}
        else:
            msgs, kw = blind_prompt(tasks[orig["task_id"]]), {"temperature": TEMP_BLIND, "seed": orig["k"]}
        try:
            r = llm.call(MODELS[orig["rewriter"]], msgs, tag=f"rr:{orig['id']}:retry64k", max_tokens=RETRY_MAX_TOKENS,
                         reasoning_effort=EFFORT, cap_usd=a.cap, **kw)
        except llm.SpendCapReached:
            state["cap"] = True
            stop.set()
            return
        except Exception as e:  # noqa: BLE001
            row["error"] = f"{type(e).__name__}: {str(e)[:200]}"
            with lock:
                with src.open("a") as f:
                    f.write(json.dumps(row) + "\n")
            return
        text = r["text"] or ""
        u = r.get("usage") or {}
        row.update(prompt_tokens=u.get("prompt_tokens"), completion_tokens=u.get("completion_tokens"),
                   cost_usd=r.get("cost_usd"), cache_hit=r.get("cache_hit"), finish_reason=r.get("finish_reason"))
        code, fence = extract_code(text)
        row.update(code=code, no_code=code is None, fence=fence, raw_len=len(text),
                   verbatim=(norm_equal(code, it["program"]) if it else None),
                   raw_head=(text[:300] if code is None else None))
        with lock:
            with src.open("a") as f:
                f.write(json.dumps(row) + "\n")
            state["n"] += 1

    with ThreadPoolExecutor(a.threads) as ex:
        list(ex.map(one, todo_rows))
    rows = read_jsonl(src)
    rr = [r for r in rows if r.get("retry") == 1 and not r.get("error")]
    print(f"WROTE {state['n']} retry rows this session; retry rows in file {len(rr)}, still no_code "
          f"{sum(bool(r.get('no_code')) for r in rr)}, still length {sum(r.get('finish_reason') == 'length' for r in rr)}; "
          f"ledger US${llm.spent_usd():.4f}")
    if state["cap"]:
        print(f"ABORTED CLEANLY: spend cap US${a.cap:.2f} reached. Re-run with a higher --cap to resume.")
        return 3
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", choices=["identity", "reference"])
    ap.add_argument("--go", action="store_true", help="required for real (paid) calls")
    ap.add_argument("--cap", type=float, default=8.0, help="spend cap in US$ for THIS experiment's ledger")
    ap.add_argument("--limit", type=int, help="only the first N items (and their tasks)")
    ap.add_argument("--arms", default="edit,blind")
    ap.add_argument("--rewriters", default="deepseek,glm")
    ap.add_argument("--threads", type=int, default=16)
    ap.add_argument("--fresh", action="store_true", help="mock modes only: delete the old output first")
    ap.add_argument("--retry-truncated", action="store_true",
                    help="Amendment 2: retry length-truncated no-code rows of the real file once at max_tokens 64000")
    a = ap.parse_args()
    arms = [x for x in a.arms.split(",") if x]
    rewriters = [x for x in a.rewriters.split(",") if x]
    assert set(arms) <= {"edit", "blind"} and set(rewriters) <= set(MODELS), "bad --arms / --rewriters"

    if a.retry_truncated:
        return retry_truncated(a)

    items, tasks = load_corpus()
    if a.limit:
        items = items[:a.limit]
    by_id = {it["item_id"]: it for it in items}
    h1_by_task = {it["task_id"]: it["program"] for it in load_corpus()[0] if it["variant"] == "h1"}
    jobs = build_jobs(items, arms, rewriters)
    mode = mode_name(a.mock)
    out = RES / f"rewrites_{mode}.jsonl"
    RES.mkdir(exist_ok=True)

    n_edit = sum(j["arm"] == "edit" for j in jobs)
    n_blind = len(jobs) - n_edit
    print(f"PLAN  mode={mode}  items={len(items)}  tasks={len({i['task_id'] for i in items})}  rewriters={rewriters}")
    print(f"      EDIT calls  {n_edit}  ({len(rewriters)} rewriters x {len(items)} items; temperature {TEMP_EDIT})")
    print(f"      BLIND calls {n_blind}  ({len(rewriters)} x {len({i['task_id'] for i in items})} tasks x {N_BLIND} samples; "
          f"temperature {TEMP_BLIND}, seed = sample index)")
    print(f"      TOTAL       {len(jobs)}   models: " + ", ".join(f"{k}={MODELS[k]}" for k in rewriters))
    print(f"      effort={EFFORT} max_tokens={MAX_TOKENS} cap=US${a.cap:.2f}  output={out.name}")
    if not a.mock and not a.go:
        print("DRY RUN: no call made (pass --go for real calls, or --mock identity|reference). Exit 0.")
        return 0

    if a.fresh and a.mock and out.exists():
        out.unlink()
    done = {r["id"] for r in read_jsonl(out) if not r.get("error")}
    todo = [j for j in jobs if j["id"] not in done]
    print(f"      already done {len(done)}, to do {len(todo)}")

    llm = None
    if not a.mock:
        if not (HERE / "PREREGISTRATION.md").exists():
            sys.exit("refusing: PREREGISTRATION.md must exist before real calls")
        sys.path.insert(0, str(PILOT))
        import llm  # noqa: E402  (own ledger and cache, same convention as 1c/flag_1c.py)
        llm.RESULTS = RES
        llm.CACHE = RES / "cache"
        llm.LEDGER = RES / "calls.jsonl"
        print(f"      ledger spent so far: US${llm.spent_usd():.4f}")

    lock = threading.Lock()
    stop = threading.Event()
    state = {"cap": False, "n": 0}

    def write(row):
        with lock:
            with out.open("a") as f:
                f.write(json.dumps(row) + "\n")
            state["n"] += 1

    def one(job):
        if stop.is_set():
            return
        it = by_id.get(job["item_id"]) if job["item_id"] else None
        row = {"id": job["id"], "mode": mode, "rewriter": job["rewriter"], "arm": job["arm"],
               "item_id": job["item_id"], "task_id": job["task_id"], "k": job["k"],
               "kind": it["kind"] if it else None, "model": MODELS[job["rewriter"]], "error": None,
               "prompt_tokens": None, "completion_tokens": None, "cost_usd": None, "cache_hit": None,
               "finish_reason": None, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if a.mock:
            text = "```python\n" + mock_code(job, a.mock, by_id, h1_by_task) + "```"
        else:
            if job["arm"] == "edit":
                msgs, kw = edit_prompt(tasks[job["task_id"]], it["program"]), {"temperature": TEMP_EDIT}
            else:
                msgs, kw = blind_prompt(tasks[job["task_id"]]), {"temperature": TEMP_BLIND, "seed": job["k"]}
            try:
                # tag is NOT part of llm.py's cache key; body (model, messages, max_tokens, effort, seed, temperature) is.
                r = llm.call(MODELS[job["rewriter"]], msgs, tag=f"rr:{job['id']}", max_tokens=MAX_TOKENS,
                             reasoning_effort=EFFORT, cap_usd=a.cap, **kw)
            except llm.SpendCapReached:
                state["cap"] = True
                stop.set()
                return
            except Exception as e:  # noqa: BLE001
                row["error"] = f"{type(e).__name__}: {str(e)[:200]}"
                write(row)
                return
            text = r["text"] or ""
            u = r.get("usage") or {}
            row.update(prompt_tokens=u.get("prompt_tokens"), completion_tokens=u.get("completion_tokens"),
                       cost_usd=r.get("cost_usd"), cache_hit=r.get("cache_hit"), finish_reason=r.get("finish_reason"))
        code, fence = extract_code(text)
        row.update(code=code, no_code=code is None, fence=fence, raw_len=len(text),
                   verbatim=(norm_equal(code, it["program"]) if it else None),
                   raw_head=(text[:300] if code is None else None))
        write(row)

    with ThreadPoolExecutor(a.threads if not a.mock else 4) as ex:
        list(ex.map(one, todo))
    rows = read_jsonl(out)
    spent = f"  ledger US${llm.spent_usd():.4f}" if llm else ""
    print(f"WROTE {state['n']} rows this session; file has {len(rows)}; errors {sum(bool(r.get('error')) for r in rows)}; "
          f"no_code {sum(bool(r.get('no_code')) for r in rows)}{spent}")
    if state["cap"]:
        print(f"ABORTED CLEANLY: spend cap US${a.cap:.2f} reached. Re-run with a higher --cap to resume.")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
