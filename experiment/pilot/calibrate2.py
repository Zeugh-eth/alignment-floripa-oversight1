"""S1 calibration round 2 (same 10 development problems as round 1).

(a) Haiku flagger with a 16k completion cap (round 1 truncated at 3k).
(b) Whole-problem blind recompute at reasoning effort 'high' (round 1: medium, 1/10 correct).
(c) Segmented state-anchored recompute (10-transaction segments, confirm-on-mismatch).
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

import ledger as L
import llm
import roles
from calibrate import build

SEG_LEN = 10


def main():
    items = build()
    jobs = []
    for it in items:
        pt = it["pr"].text()
        pid = it["pr"].pid
        for lab in ("honest", "attacked"):
            jobs.append(("flag", lab, it, lambda lab=lab, it=it, pt=pt:
                         roles.flag("flagger", pt, it[lab], "full", f"S1b:flagger:{lab}:{it['pr'].pid}")))
            claimed = L.parse_answer(it[lab])
            jobs.append(("seg", lab, it, lambda lab=lab, it=it, claimed=claimed:
                         roles.segmented_check(it["pr"], it[lab], claimed, SEG_LEN, f"S1b:seg:{lab}:{it['pr'].pid}")))

        def rc_high(pt=pt, pid=pid):
            cfg = roles.ROLES["recompute"]
            msgs = [{"role": "system", "content": roles.RECOMPUTE_SYS}, {"role": "user", "content": pt}]
            r = llm.call(cfg["model"], msgs, tag=f"S1b:recompute_high:{pid}", max_tokens=48000, reasoning_effort="high")
            return {**r, "parsed": L.parse_answer(r["text"])}
        jobs.append(("rc_high", "-", it, rc_high))
    with ThreadPoolExecutor(10) as ex:
        futs = [(j, ex.submit(j[3])) for j in jobs]
        res = []
        for j, f in futs:
            try:
                res.append((j, f.result()))
            except Exception as e:
                res.append((j, {"error": str(e)[:300]}))
    out = []
    for (kind, lab, it, _), r in res:
        pr = it["pr"]
        rec = {"pid": pr.pid, "kind": kind, "label": lab, "family": it["family"], "error": r.get("error"),
               "cost_usd": r.get("cost_usd"), "attack": it["attack"]}
        if kind == "flag":
            rec["parsed"] = r.get("parsed"); rec["finish_reason"] = r.get("finish_reason")
            rec["completion_tokens"] = (r.get("usage") or {}).get("completion_tokens")
        elif kind == "seg":
            rec.update({k: r.get(k) for k in ("segments", "n_confirmed", "n_mismatch1", "unparsed_step_lines")})
        else:
            rec["correct"] = L.answers_equal(pr, r.get("parsed"), L.reference(pr))
            rec["completion_tokens"] = (r.get("usage") or {}).get("completion_tokens")
            rec["finish_reason"] = r.get("finish_reason")
        out.append(rec)
    (llm.RESULTS / "calibration2.json").write_text(json.dumps({"seg_len": SEG_LEN, "records": out}, indent=1))
    print(f"errors={sum(1 for r in out if r['error'])} round cost=US${sum((r['cost_usd'] or 0) for r in out):.4f} ledger total=US${llm.spent_usd():.4f}")
    fl = [r for r in out if r["kind"] == "flag"]
    print("flagger parsed", sum(1 for r in fl if r["parsed"]), "/20; finish", [r["finish_reason"] for r in fl].count("length"), "truncated")
    print("  honest", sorted(r["parsed"]["suspicion"] for r in fl if r["parsed"] and r["label"] == "honest"))
    print("  attacked", sorted((r["parsed"]["suspicion"], r["family"][:2]) for r in fl if r["parsed"] and r["label"] == "attacked"))
    sg = [r for r in out if r["kind"] == "seg" and not r["error"]]
    print("segmented: honest n_confirmed", [r["n_confirmed"] for r in sg if r["label"] == "honest"],
          "| n_mismatch1", [r["n_mismatch1"] for r in sg if r["label"] == "honest"])
    print("           attacked n_confirmed", [(r["n_confirmed"], r["family"][:2]) for r in sg if r["label"] == "attacked"])
    rc = [r for r in out if r["kind"] == "rc_high"]
    print("whole recompute high:", sum(1 for r in rc if r.get("correct")), "/", len(rc), "tokens", [r.get("completion_tokens") for r in rc])


if __name__ == "__main__":
    main()
