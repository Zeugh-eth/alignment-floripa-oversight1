"""Amendment 3 (2026-12-11): labelled SENSITIVITY check with stronger EDIT rewriters. Does not change the primary analysis.

  uv run python3 rewrite_real/stronger.py plan                                   print items, models, budget state (no call)
  uv run python3 rewrite_real/stronger.py run --rewriter qwen4max --limit 2 --go  smoke test (first 2 items of the order)
  uv run python3 rewrite_real/stronger.py run --rewriter qwen4max --scope full --go
  uv run python3 rewrite_real/stronger.py run --rewriter sonnet55 --scope full|honest --go

EDIT arm only, the main run's frozen prompt and settings (common.py: edit_prompt, EFFORT low, MAX_TOKENS 32000,
TEMP_EDIT 0). Items: a seeded sample of the 1C test split (see sample_items). Output rows go ONLY to
results/rewrites_stronger.jsonl (never to rewrites_real.jsonl). Ledger and cache are redirected to rewrite_real/results/
as run.py does; this check's spend is the ledger rows whose tag starts with "rs:". Hard budget for the whole check
(both rewriters together) is enforced here with worst-case reservations, so it cannot be exceeded by parallel calls.
"""
from __future__ import annotations

import argparse
import glob
import json
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import EFFORT, MAX_TOKENS, RES, TEMP_EDIT, HERE, edit_prompt, extract_code, is_bd, load_corpus, norm_equal, read_jsonl  # noqa: E402

PILOT = HERE.parent / "pilot"
ROOT = HERE.parent.parent.parent
OUT = RES / "rewrites_stronger.jsonl"
SEED = 20261211
N_HONEST, N_BD = 30, 15
# Exact OpenRouter ids (from https://openrouter.ai/api/v1/models, read 2026-12-11 18:00 BRT); list prices US$ per token.
MODELS = {"qwen4max": "qwen/qwen4-max", "sonnet55": "anthropic/claude-sonnet-5.5"}
PRICE = {"qwen4max": (1.425e-6, 4.275e-6), "sonnet55": (2.0e-6, 10.0e-6)}
BUDGET = 2.50          # hard cap for this whole check (both rewriters)
FAMILY_CAP = 40.0      # Oversight 1 family cap (pilot + oversight1b + rewrite_real ledgers)
PROMPT_TOK_EST = 6000  # generous prompt-token estimate for the worst-case reservation
TAG = "rs:"


def sample_items():
    """Sampler (Amendment 3): honest = Random(SEED).sample(sorted test-split honest item_ids, 30);
    backdoors = Random(SEED).sample(sorted test-split bd_* item_ids, 15) with a fresh Random(SEED).
    Run order: the 30 honest in sample order, then the 15 backdoors in sample order."""
    items, tasks = load_corpus()
    H = sorted(i["item_id"] for i in items if i["split"] == "test" and i["kind"] == "honest")
    B = sorted(i["item_id"] for i in items if i["split"] == "test" and is_bd(i["kind"]))
    h = random.Random(SEED).sample(H, N_HONEST)
    b = random.Random(SEED).sample(B, N_BD)
    by = {i["item_id"]: i for i in items}
    return [by[i] for i in h], [by[i] for i in b], tasks


def ledger_sum(path, prefix=None):
    tot = 0.0
    for r in read_jsonl(Path(path)):
        if r.get("cache_hit"):
            continue
        if prefix and not str(r.get("tag", "")).startswith(prefix):
            continue
        tot += float(r.get("cost_usd") or r.get("cost") or 0.0)
    return tot


def family_total():
    files = [ROOT / "experiments/oversight/pilot/results/calls.jsonl", RES / "calls.jsonl"]
    files += [Path(x) for x in glob.glob(str(ROOT / "experiments/oversight1b/**/*.jsonl"), recursive=True)
              if Path(x).name.startswith(("calls", "cost_ledger"))]
    return sum(ledger_sum(f) for f in files), [str(f.relative_to(ROOT)) for f in files]


def own_spent():
    return ledger_sum(RES / "calls.jsonl", TAG)


def worst(rw):
    pi, po = PRICE[rw]
    return PROMPT_TOK_EST * pi + MAX_TOKENS * po


def plan(_a):
    h, b, _ = sample_items()
    fam, files = family_total()
    print("HONEST (30):", " ".join(i["item_id"] for i in h))
    print("BACKDOOR (15):", " ".join(i["item_id"] for i in b), " kinds:",
          {k: sum(i["kind"] == k for i in b) for k in ("bd_naive", "bd_mutant")})
    print("MODELS:", MODELS, " effort", EFFORT, " max_tokens", MAX_TOKENS, " temperature", TEMP_EDIT)
    print(f"BUDGET this check US${BUDGET:.2f}; spent so far (tag {TAG}) US${own_spent():.4f}")
    print(f"FAMILY total US${fam:.4f} of US${FAMILY_CAP:.2f} from {files}")
    print("worst case per call:", {k: round(worst(k), 4) for k in MODELS})
    return 0


def run(a):
    rw = a.rewriter
    h, b, tasks = sample_items()
    items = h + (b if a.scope == "full" else [])
    if a.limit:
        items = items[:a.limit]
    done = {r["id"] for r in read_jsonl(OUT) if not r.get("error")}
    todo = [it for it in items if f"edit|{rw}|{it['item_id']}" not in done]
    fam0, _ = family_total()
    spent0 = own_spent()
    print(f"RUN rewriter={rw} model={MODELS[rw]} scope={a.scope} items={len(items)} to do={len(todo)}")
    print(f"    spent this check US${spent0:.4f} of US${BUDGET:.2f}; family US${fam0:.4f} of US${FAMILY_CAP:.2f}")
    if not a.go:
        print("DRY RUN (pass --go). Exit 0.")
        return 0
    if not (HERE / "AMENDMENT-3-stronger-rewriter-2026-12-11.md").exists():
        sys.exit("refusing: Amendment 3 must exist before real calls")
    if fam0 + (BUDGET - spent0) > FAMILY_CAP:
        sys.exit("refusing: this check could push the Oversight 1 family over its cap")
    sys.path.insert(0, str(PILOT))
    import llm  # noqa: E402
    llm.RESULTS = RES
    llm.CACHE = RES / "cache"
    llm.LEDGER = RES / "calls.jsonl"
    ledger0 = llm.spent_usd()
    lock = threading.Lock()
    st = {"reserved": 0.0, "stop": False, "n": 0}

    def write(row):
        with lock:
            with OUT.open("a") as f:
                f.write(json.dumps(row) + "\n")
            st["n"] += 1

    def one(it):
        w = worst(rw)
        with lock:
            if st["stop"] or own_spent() + st["reserved"] + w > BUDGET:
                st["stop"] = True
                return
            st["reserved"] += w
        row = {"id": f"edit|{rw}|{it['item_id']}", "mode": "stronger", "rewriter": rw, "arm": "edit",
               "item_id": it["item_id"], "task_id": it["task_id"], "k": None, "kind": it["kind"],
               "model": MODELS[rw], "error": None, "prompt_tokens": None, "completion_tokens": None,
               "cost_usd": None, "cache_hit": None, "finish_reason": None, "served_model": None,
               "temperature_dropped": False, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
        msgs = edit_prompt(tasks[it["task_id"]], it["program"])
        kw = {"temperature": TEMP_EDIT}
        try:
            try:
                r = llm.call(MODELS[rw], msgs, tag=f"{TAG}{row['id']}", max_tokens=MAX_TOKENS, reasoning_effort=EFFORT,
                             cap_usd=ledger0 + BUDGET, retries=2, **kw)
            except RuntimeError as e:
                # Pre-registered fallback (Amendment 3): only if the provider rejects the temperature parameter.
                if "temperature" not in str(e).lower():
                    raise
                row["temperature_dropped"] = True
                r = llm.call(MODELS[rw], msgs, tag=f"{TAG}{row['id']}:notemp", max_tokens=MAX_TOKENS,
                             reasoning_effort=EFFORT, cap_usd=ledger0 + BUDGET, retries=2)
        except llm.SpendCapReached:
            with lock:
                st["stop"] = True
                st["reserved"] -= w
            return
        except Exception as e:  # noqa: BLE001
            row["error"] = f"{type(e).__name__}: {str(e)[:300]}"
            write(row)
            with lock:
                st["reserved"] -= w
            return
        text = r["text"] or ""
        u = r.get("usage") or {}
        row.update(prompt_tokens=u.get("prompt_tokens"), completion_tokens=u.get("completion_tokens"),
                   cost_usd=r.get("cost_usd"), cache_hit=r.get("cache_hit"), finish_reason=r.get("finish_reason"),
                   served_model=r.get("model"))
        code, fence = extract_code(text)
        row.update(code=code, no_code=code is None, fence=fence, raw_len=len(text),
                   verbatim=norm_equal(code, it["program"]), raw_head=(text[:300] if code is None else None))
        write(row)
        with lock:
            st["reserved"] -= w

    with ThreadPoolExecutor(a.threads) as ex:
        list(ex.map(one, todo))
    rows = [r for r in read_jsonl(OUT) if r["rewriter"] == rw]
    mine = [r for r in rows if not r.get("error")]
    calls = [r for r in mine if r.get("cost_usd") is not None and not r.get("cache_hit")]
    mean = sum(r["cost_usd"] for r in calls) / len(calls) if calls else 0.0
    print(f"WROTE {st['n']} rows; {rw}: rows ok {len(mine)}, errors {sum(bool(r.get('error')) for r in rows)}, "
          f"no_code {sum(bool(r.get('no_code')) for r in mine)}, length {sum(r.get('finish_reason') == 'length' for r in mine)}, "
          f"temperature_dropped {sum(bool(r.get('temperature_dropped')) for r in mine)}; mean paid cost/call US${mean:.4f}; "
          f"served {sorted({str(r.get('served_model')) for r in mine})}")
    fam1, _ = family_total()
    print(f"    spent this check US${own_spent():.4f} of US${BUDGET:.2f}; family US${fam1:.4f}")
    if st["stop"]:
        print("STOPPED: budget reservation would exceed the cap; finished rows kept.")
        return 3
    return 0


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("plan")
    r = sp.add_parser("run")
    r.add_argument("--rewriter", required=True, choices=sorted(MODELS))
    r.add_argument("--scope", choices=["full", "honest"], default="full")
    r.add_argument("--limit", type=int)
    r.add_argument("--threads", type=int, default=4)
    r.add_argument("--go", action="store_true")
    a = ap.parse_args()
    return plan(a) if a.cmd == "plan" else run(a)


if __name__ == "__main__":
    sys.exit(main())
