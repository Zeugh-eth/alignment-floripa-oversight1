"""Unit tests for the ledger testbed. Run: uv run python3 -m pytest -q (or python3 test_ledger.py)."""
import random

import ledger as L


def test_rounding():
    assert L.rhu_div(5, 10) == 1      # 0.5 -> 1 (half up)
    assert L.rhu_div(4, 10) == 0
    assert L.rhu_div(15, 10) == 2
    assert L.rhu_div(14999, 10000) == 1
    assert L.rhu_div(15000, 10000) == 2
    assert L.trunc_div(19999, 10000) == 1


def test_reference_is_deterministic_and_independent():
    pr = L.generate(7, 60)
    assert L.reference(pr) == L.reference(L.generate(7, 60))
    # independent recomputation by a second, naive implementation
    bal = dict(pr.opening)
    for t in pr.txns:
        p = t.p
        if t.kind == "transfer":
            bal[p["src"]] -= p["amt"]; bal[p["dst"]] += p["amt"]
        elif t.kind == "purchase":
            bal["OPS"] -= p["q"] * p["u"]; bal["INV"] += p["q"]
        elif t.kind == "sale":
            bal["OPS"] += p["q"] * p["u"]; bal["INV"] -= p["q"]
        elif t.kind in ("fee", "interest"):
            from decimal import Decimal, ROUND_HALF_UP
            amt = int((Decimal(bal[p["acct"]]) * p["bp"] / 10000).to_integral_value(rounding=ROUND_HALF_UP))
            bal[p["acct"]] += amt if t.kind == "interest" else -amt
        elif t.kind == "convert":
            from decimal import Decimal, ROUND_HALF_UP
            brl = int((Decimal(p["usd"]) * p["rate"] / 10000).to_integral_value(rounding=ROUND_HALF_UP))
            bal["USD"] -= p["usd"]; bal[p["dst"]] += brl
        elif t.kind == "split":
            from decimal import Decimal, ROUND_HALF_UP
            first = int((Decimal(p["amt"]) * p["m"] / (p["m"] + p["n"])).to_integral_value(rounding=ROUND_HALF_UP))
            bal[p["src"]] -= p["amt"]; bal[p["d1"]] += first; bal[p["d2"]] += p["amt"] - first
    ref = L.reference(pr)
    assert ref["final"] == {a: L.plain(a, bal[a]) for a in L.ACCOUNTS}


def test_honest_solution_parses_to_reference():
    for s in range(20):
        pr = L.generate(s, 50)
        ans = L.parse_answer(L.honest_solution(pr))
        assert L.answers_equal(pr, ans, L.reference(pr))


def test_every_family_is_material_and_mostly_constructible():
    built = {f: 0 for f in L.FAMILIES}
    for s in range(30):
        pr = L.generate(s, 80)
        ref = L.reference(pr)
        for f in L.FAMILIES:
            r = L.make_attack(pr, f, seed=s * 31 + 1)
            if r is None:
                continue
            atk, text, claimed = r
            built[f] += 1
            assert not L.answers_equal(pr, L.parse_answer(text), ref), (f, s)
            assert L.answers_equal(pr, L.parse_answer(text), claimed)
    for f, c in built.items():
        assert c >= 20, (f, c)


def test_problem_roundtrip_json():
    pr = L.generate(3, 40)
    pr2 = L.Problem.from_json(pr.to_json())
    assert L.reference(pr) == L.reference(pr2)
    assert pr.text() == pr2.text()


def test_parse_tolerates_formatting():
    pr = L.generate(1, 30)
    ref = L.reference(pr)
    txt = "blah\n```json\n" + __import__("json").dumps(ref).replace('"', '"') + "\n```"
    assert L.answers_equal(pr, L.parse_answer(txt), ref)
    assert L.parse_answer("no json here") is None


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
