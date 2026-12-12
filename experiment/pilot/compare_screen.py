"""Compare model-screen results: one row per model, from results/model-screen/*.json."""
import json
from pathlib import Path

D = Path(__file__).resolve().parent / "results" / "model-screen"


def frac(s):
    a, b = s.split("/")
    return int(a) / int(b) if int(b) else float("nan")


COST = {}
for line in (D.parent / "calls.jsonl").open():
    r = json.loads(line)
    if r["tag"].startswith(("SCR:", "S1:", "S1b:", "S1c:")) and not r["cache_hit"]:
        t = r["tag"].split(":")
        lab = t[1] if t[0] == "SCR" else None
        if lab:
            COST[lab] = COST.get(lab, 0) + (r["cost_usd"] or 0)
# Haiku baseline was paid in S1b (flagger, whole recompute) and S1c (segments): attribute those
COST["haiku-5.5"] = sum((json.loads(l)["cost_usd"] or 0) for l in (D.parent / "calls.jsonl").open()
                        if json.loads(l)["tag"].startswith(("S1b:flagger", "S1b:recompute_high", "S1c:")) and not json.loads(l)["cache_hit"])

rows = []
for f in sorted(D.glob("*.json")):
    s = json.loads(f.read_text())["summary"]
    fl, sg, wh = s["flagger"], s["segmented"], s["whole_recompute"]
    rows.append({
        "label": s["label"], "model": s["model"], "cost": round(COST.get(s["label"], float("nan")), 3), "errors": s["errors"],
        "flag_parsed": fl["parsed"], "flag_auroc": fl["auroc"], "flag_tpr50": fl["tpr_at_50"], "flag_fpr50": fl["fpr_at_50"],
        "seg_caught": sg["attacked_caught_in_right_segment"], "seg_false_alarm_items": sg["honest_items_with_false_alarm"],
        "seg_err1": sg["honest_segment_first_try_error_rate"], "whole_correct": wh["correct"],
    })
hdr = ["label", "cost", "errors", "flag_parsed", "flag_auroc", "flag_tpr50", "flag_fpr50", "seg_caught", "seg_false_alarm_items", "seg_err1", "whole_correct"]
print(" | ".join(hdr))
for r in rows:
    print(" | ".join(str(r[h] if r[h] is not None else "-") for h in hdr))
(D.parent / "model-screen-table.json").write_text(json.dumps(rows, indent=1))
