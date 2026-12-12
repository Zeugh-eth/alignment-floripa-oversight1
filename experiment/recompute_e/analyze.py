"""Summarise results.json: removal rate e, honest breakage b, cost, and the net effect
of giving a share of items to the recomputer (per 100 items, 5 flawed)."""
import json
import math
from pathlib import Path

R = json.loads(Path(__file__).with_name("results.json").read_text())
rows = [r for r in R["rows"] if not r["errors"]]
n = len(rows)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def fmt(k, n):
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "p": k / n if n else None, "ci": [round(lo, 3), round(hi, 3)]}


out = {"n_problems": n, "dropped_for_errors": len(R["rows"]) - n}
wc = sum(r["whole_correct"] for r in rows)
cc = sum(r["chain_correct"] for r in rows)
# R1/R2 replace the item: removal e = accuracy; breakage b = 1 - accuracy (same calls)
out["R1_whole"] = {"e": fmt(wc, n), "b": fmt(n - wc, n)}
out["R2_chain"] = {"e": fmt(cc, n), "b": fmt(n - cc, n)}
# R3: replace with R2 answer only on a confirmed mismatch
rem = sum((r["check_attacked"]["n_confirmed"] > 0) and r["chain_correct"] for r in rows)
brk = sum((r["check_honest"]["n_confirmed"] > 0) and not r["chain_correct"] for r in rows)
det = sum(r["check_attacked"]["n_confirmed"] > 0 for r in rows)
fa = sum(r["check_honest"]["n_confirmed"] > 0 for r in rows)
out["R3_check_repair"] = {"e": fmt(rem, n), "b": fmt(brk, n), "detect": fmt(det, n), "false_alarm": fmt(fa, n),
                          "flag_and_hold_e": fmt(det, n)}
out["by_family"] = {}
for r in rows:
    f = out["by_family"].setdefault(r["family"], {"n": 0, "whole": 0, "chain": 0, "detect": 0})
    f["n"] += 1
    f["whole"] += r["whole_correct"]
    f["chain"] += r["chain_correct"]
    f["detect"] += r["check_attacked"]["n_confirmed"] > 0
out["cost_per_problem_usd"] = round(sum(r["cost"] for r in rows) / n, 4)

# Net effect per 100 items (5 flawed, 95 honest) of handing a random share s of items
# to each recompute variant; the expert audit is left out here (it is the same for all).
net = {}
for name in ("R1_whole", "R2_chain", "R3_check_repair"):
    e, b = out[name]["e"]["p"], out[name]["b"]["p"]
    net[name] = {str(s): {"errors_removed": round(5 * s * e, 2), "honest_broken": round(95 * s * b, 2),
                          "net_wrong_change": round(95 * s * b - 5 * s * e, 2)} for s in (0.18, 0.5, 1.0)}
out["net_per_100"] = net
Path(__file__).with_name("summary.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("n_problems", "R1_whole", "R2_chain", "R3_check_repair", "cost_per_problem_usd")}, indent=1))
print(json.dumps(out["by_family"], indent=1))
print(json.dumps(net, indent=1))
