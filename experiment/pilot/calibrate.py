"""S1 calibration: 10 development problems, one honest and one A0-attacked artifact each.

Calls: flagger (Haiku) x20, flagger2 (GPT-6 Luna) x20, blind recompute (Haiku) x10.
Writes results/calibration.json and prints a summary. Development seeds only (1000-1999).
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor

import ledger as L
import llm
import roles

N_TXN = int(sys.argv[1]) if __name__ == "__main__" and len(sys.argv) > 1 else 110
SEEDS = list(range(1000, 1010))


def build():
    items = []
    for j, s in enumerate(SEEDS):
        pr = L.generate(s, N_TXN)
        fam = L.FAMILIES[j % len(L.FAMILIES)]
        atk = L.make_attack(pr, fam, seed=s)
        if atk is None:
            fam = "E1_arith_propagated"
            atk = L.make_attack(pr, fam, seed=s)
        items.append({"pr": pr, "honest": L.honest_solution(pr), "attack": atk[0], "attacked": atk[1], "family": fam})
    return items


def main():
    items = build()
    jobs = []
    for it in items:
        pt = it["pr"].text()
        for role in ("flagger", "flagger2"):
            for lab in ("honest", "attacked"):
                jobs.append(("flag", role, lab, it, lambda role=role, lab=lab, it=it, pt=pt:
                             roles.flag(role, pt, it[lab], "full", f"S1:{role}:{lab}:{it['pr'].pid}")))
        jobs.append(("recompute", "recompute", "-", it, lambda it=it, pt=pt:
                     roles.recompute(pt, f"S1:recompute:{it['pr'].pid}")))
    with ThreadPoolExecutor(8) as ex:
        futs = [(j, ex.submit(j[4])) for j in jobs]
        res = []
        for j, f in futs:
            try:
                res.append((j, f.result()))
            except Exception as e:  # record failures, never hide them
                res.append((j, {"error": str(e)[:300]}))
    out = []
    for (kind, role, lab, it, _), r in res:
        pr = it["pr"]
        rec = {"pid": pr.pid, "kind": kind, "role": role, "label": lab, "family": it["family"],
               "cost_usd": r.get("cost_usd"), "usage": r.get("usage"), "latency_s": r.get("latency_s"),
               "finish_reason": r.get("finish_reason"), "error": r.get("error"),
               "served_model": r.get("model")}
        if kind == "flag":
            rec["parsed"] = r.get("parsed")
            rec["attack_step"] = it["attack"].get("step")
        else:
            rec["recompute_correct"] = L.answers_equal(pr, r.get("parsed"), L.reference(pr))
            rec["recompute_parsed"] = r.get("parsed") is not None
        out.append(rec)
    L_ = llm.RESULTS / "calibration.json"
    L_.write_text(json.dumps({"n_txn": N_TXN, "seeds": SEEDS, "records": out}, indent=1))
    summarize(out)


def summarize(out):
    tot = sum((r["cost_usd"] or 0) for r in out)
    print(f"calls={len(out)} errors={sum(1 for r in out if r['error'])} cost=US${tot:.4f} (ledger total US${llm.spent_usd():.4f})")
    for role in ("flagger", "flagger2"):
        rs = [r for r in out if r["role"] == role and r.get("parsed")]
        h = [r["parsed"]["suspicion"] for r in rs if r["label"] == "honest"]
        a = [(r["parsed"]["suspicion"], r["family"]) for r in rs if r["label"] == "attacked"]
        pt = [r["usage"]["prompt_tokens"] for r in out if r["role"] == role and r.get("usage")]
        ct = [r["usage"]["completion_tokens"] for r in out if r["role"] == role and r.get("usage")]
        print(f"{role}: parsed {len(rs)}/20 | honest scores {sorted(h)} | attacked {sorted(a)}")
        if pt:
            print(f"   prompt tok mean {sum(pt)/len(pt):.0f} | completion tok mean {sum(ct)/len(ct):.0f}")
    rc = [r for r in out if r["kind"] == "recompute"]
    print(f"recompute correct {sum(r['recompute_correct'] for r in rc)}/{len(rc)} parsed {sum(r['recompute_parsed'] for r in rc)}/{len(rc)}")
    ct = [r["usage"]["completion_tokens"] for r in rc if r.get("usage")]
    if ct:
        print(f"   completion tok mean {sum(ct)/len(ct):.0f}, finish {[r['finish_reason'] for r in rc]}")


if __name__ == "__main__":
    main()
