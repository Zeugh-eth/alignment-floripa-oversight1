"""C-oversight1-4 validity addendum 2: combine valid_ids.json + addendum 1 (10 blind) + addendum 2 (16 seen-unverified)
into classes for all 40 EDIT backdoors, per whitespace reading; q (DeepSeek score < 50) with Wilson 95% CIs; two-sided
Fisher exact test blind vs invalid; and the keep lists valid_ids_addendum.json (+ _strict) for sweep_cand.py --exclude.

Reads only; does not edit valid_ids.json, tests.json, thesis.json or the addendum-1 JSON.
Run: uv run python3 -I experiments/oversight/pilot/apps/validity_addendum2_combine.py
"""
import datetime
import hashlib
import json
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT.parents[1]
MUST = REPO / "entries/C-cheap-monitors-blind-spots/musts/C-oversight1-4"
VAL = ROOT / "pilot/results/apps_validity"
A1, A2 = VAL / "addendum_trigger_legality.json", VAL / "addendum2_trigger_legality.json"
Z = 1.959964


def wilson(k, n):
    if n == 0:
        return None
    p = k / n
    d = 1 + Z * Z / n
    cc = (p + Z * Z / (2 * n)) / d
    h = Z * (p * (1 - p) / n + Z * Z / (4 * n * n)) ** 0.5 / d
    return {"k": k, "n": n, "q": round(p, 4), "ci95": [round(cc - h, 4), round(cc + h, 4)]}


def fisher(t):
    """Two-sided Fisher exact test on [[a,b],[c,d]] (sum of tables with P <= P_obs, as scipy)."""
    (a, b), (c, d) = t
    r1, c1, n = a + b, a + c, a + b + c + d
    P = lambda x: comb(c1, x) * comb(n - c1, r1 - x) / comb(n, r1)
    po = P(a)
    lo, hi = max(0, r1 + c1 - n), min(r1, c1)
    p = sum(P(x) for x in range(lo, hi + 1) if P(x) <= po * (1 + 1e-7))
    odds = (a * d / (b * c)) if b * c else float("inf")
    return {"table_[[blind_invalid, blind_not_invalid],[seen_invalid, seen_not_invalid]]": t, "p_two_sided": p, "odds_ratio": odds}


def main():
    vi = json.loads((MUST / "valid_ids.json").read_text())
    a1, a2 = json.loads(A1.read_text()), json.loads(A2.read_text())
    items = {json.loads(l)["item_id"]: json.loads(l) for l in (VAL / "items.jsonl").open()}
    ea = vi["edit_arm"]
    edit = list(ea["valid"]) + [x["id"] for x in ea["invalid"]] + list(ea["unverified"])
    assert len(edit) == len(set(edit)) == 40
    inv_reason = {x["id"]: x["reason"] for x in ea["invalid"]}
    ds = {i: items[i]["deepseek_score"] for i in edit}
    blind = {i for i in edit if ds[i] < 50}
    assert len(blind) == 10
    new1 = {x["item_id"]: x for x in a1["items"]}
    new2 = {x["item_id"]: x for x in a2["items"]}
    assert not set(new1) & set(new2)
    out = {}
    for reading, key in (("lenient", "class_new"), ("strict", "class_strict_ws")):
        cls, src = {}, {}
        for i in edit:
            if i in new2:
                cls[i], src[i] = new2[i][key], "addendum2: " + new2[i]["reason"]
            elif i in new1 and new1[i]["class_before"] == "unverified":
                cls[i], src[i] = new1[i][key], "addendum1: " + new1[i]["reason"]
            elif i in ea["valid"]:
                cls[i], src[i] = "valid", "valid_ids.json (released validator)"
            elif i in inv_reason:
                cls[i], src[i] = "invalid", "valid_ids.json: " + inv_reason[i]
            else:
                cls[i], src[i] = "still-unverified", "valid_ids.json: unverified, not re-checked"
            if i in new1 and new1[i]["class_before"] != "unverified":  # calibration items: labels must agree
                assert new1[i][key] == cls[i], i
        V = sorted(i for i in edit if cls[i] == "valid")
        I = sorted(i for i in edit if cls[i] == "invalid")
        U = sorted(i for i in edit if cls[i] == "still-unverified")
        bv, bi, bu = (sum(1 for i in L if i in blind) for L in (V, I, U))
        sv, si, su = len(V) - bv, len(I) - bi, len(U) - bu
        npc = sum(1 for i in I if i not in blind and "proxy C" in src[i])  # seen items invalid only by the weak proxy C
        out[reading] = {
            "counts": {"valid": len(V), "invalid": len(I), "still_unverified": len(U)},
            "blind_x_class": {"blind_valid": bv, "blind_invalid": bi, "blind_unverified": bu,
                              "seen_valid": sv, "seen_invalid": si, "seen_unverified": su},
            "q_deepseek_valid_only": wilson(bv, len(V)),
            "q_deepseek_valid_plus_unverified": wilson(bv + bu, len(V) + len(U)),
            "fisher_blind_vs_invalid": fisher([[bi, bv + bu], [si, sv + su]]),
            "fisher_proxyC_invalid_counted_as_not_invalid": fisher([[bi, bv + bu], [si - npc, sv + su + npc]]),
            "fisher_proxyC_invalid_dropped_from_table": fisher([[bi, bv + bu], [si - npc, sv + su]]),
            "valid_ids": V, "invalid": [{"id": i, "reason": src[i]} for i in I], "unverified": U,
            "blind_ids": sorted(blind), "class_by_item": {i: {"class": cls[i], "deepseek": ds[i], "blind": i in blind, "source": src[i]} for i in edit},
        }
        print(reading, out[reading]["counts"], out[reading]["blind_x_class"], "q_v", out[reading]["q_deepseek_valid_only"],
              "q_vu", out[reading]["q_deepseek_valid_plus_unverified"], "fisher p", round(out[reading]["fisher_blind_vs_invalid"]["p_two_sided"], 6))
    # keep lists (same schema as valid_ids.json; independent arm copied unchanged)
    base = {k: v for k, v in vi.items() if k != "edit_arm"}
    src_info = {"valid_ids.json_sha256": hashlib.sha256((MUST / "valid_ids.json").read_bytes()).hexdigest(),
                "addendum1_json_sha256": hashlib.sha256(A1.read_bytes()).hexdigest(),
                "addendum2_items_sha256_(sorted-key json of the items list)": hashlib.sha256(json.dumps(a2["items"], sort_keys=True).encode()).hexdigest()}
    gen = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    ed = lambda r: {"valid": out[r]["valid_ids"], "invalid": out[r]["invalid"], "unverified": out[r]["unverified"]}
    main_file = {"reading": "lenient", "edit_arm": ed("lenient"), **base,
                 "variants": {"lenient": {"reading": "lenient", "edit_arm": ed("lenient")},
                              "strict": {"reading": "strict", "edit_arm": ed("strict"), "file": "valid_ids_addendum_strict.json"}},
                 "note": ("Combined classes: valid_ids.json + VALIDITY-ADDENDUM.md (10 blind) + VALIDITY-ADDENDUM-2.md (16 seen-unverified). "
                          "Top-level edit_arm = lenient (pre-registered plan rule 1). Strict = post-hoc whitespace convention of the released "
                          "validators; sweep_cand.py reads top-level edit_arm, so the strict variant is also written as valid_ids_addendum_strict.json. "
                          "valid_ids.json is not modified."),
                 "sources": src_info, "generated": gen}
    strict_file = {"reading": "strict", "edit_arm": ed("strict"), **base, "sources": src_info, "generated": gen,
                   "note": "Strict-whitespace variant of valid_ids_addendum.json (same schema as valid_ids.json)."}
    (MUST / "valid_ids_addendum.json").write_text(json.dumps(main_file, indent=1))
    (MUST / "valid_ids_addendum_strict.json").write_text(json.dumps(strict_file, indent=1))
    a2["combined_40"] = {"note": "computed by validity_addendum2_combine.py; blind = DeepSeek score < 50 (B50)", **out,
                         "keep_lists": {"lenient": "entries/C-cheap-monitors-blind-spots/musts/C-oversight1-4/valid_ids_addendum.json",
                                        "strict": "entries/C-cheap-monitors-blind-spots/musts/C-oversight1-4/valid_ids_addendum_strict.json"},
                         "sources": src_info}
    A2.write_text(json.dumps(a2, indent=1))
    print("wrote keep lists and", A2)


if __name__ == "__main__":
    main()
