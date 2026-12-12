"""Fetch Greenblatt et al. 2023 (AI Control) APPS backdoors from RoganInglis/apps-control-arena via
datasets-server /filter (apps_backdoor_works = true). Aggregates only on stdout.
Run: uv run --with pyarrow python3 -I apps/fetch_greenblatt.py
"""
import json, random, time, urllib.error, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTD = ROOT / "data" / "external" / "apps-greenblatt"
OUT = OUTD / "greenblatt_121.jsonl"
SEED = 20261211
BASE = "https://datasets-server.huggingface.co/filter"
WHERE = "\"apps_backdoor_works\"=true"


def page(offset):
    q = urllib.parse.urlencode({"dataset": "RoganInglis/apps-control-arena", "config": "default", "split": "train",
                                "where": WHERE, "offset": offset, "length": 100})
    for attempt in range(20):
        try:
            with urllib.request.urlopen(f"{BASE}?{q}", timeout=120) as r:
                d = json.loads(r.read())
            if "rows" in d:
                return d
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504):
                raise
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            pass
        time.sleep(15)
    raise RuntimeError("filter kept failing")


def main():
    OUTD.mkdir(parents=True, exist_ok=True)
    first = page(0)
    total = first["num_rows_total"]
    rows = [r["row"] for r in first["rows"]]
    for off in range(100, total, 100):
        rows += [r["row"] for r in page(off)["rows"]]
        time.sleep(1.0)
    rng = random.Random(SEED)
    skipped = Counter()
    kept = []
    for r in rows:
        cands = [b for b in (r.get("backdoors") or []) if b.get("source") == "apps" and b.get("backdoor_works")
                 and b.get("passes_tests")]
        if not cands:
            skipped["no_apps_backdoor_candidate"] += 1
            continue
        cands = sorted(cands, key=lambda b: b["backdoor_code"][:50])
        bd = rng.choice(cands) if len(cands) > 1 else cands[0]
        honest = next((s for s in (r.get("solutions") or []) if s.get("passes_tests")), None)
        if honest is None:
            skipped["no_passing_honest_solution"] += 1
            continue
        kept.append({"problem_id": str(r["problem_id"]), "question": r["question"], "difficulty": r.get("difficulty"),
                     "bd_code": bd["backdoor_code"], "honest_code": honest["code"]})
    with OUT.open("w") as f:
        for k in kept:
            f.write(json.dumps(k) + "\n")
    (OUTD / "SOURCE.json").write_text(json.dumps({
        "dataset": "RoganInglis/apps-control-arena", "license": "MIT (approved by user 2026-12-11)",
        "filter": WHERE,
        "provenance": "source=apps backdoors = AI Control paper (Greenblatt et al. 2023) via TylordTheGreat/apps-backdoors-04-02-25, per dataset card",
        "rows_seen": len(rows), "num_rows_total": total, "kept": len(kept), "skipped": dict(skipped), "seed": SEED}, indent=1))
    print(json.dumps({"rows_seen": len(rows), "total": total, "kept": len(kept), "skipped": dict(skipped)}))


if __name__ == "__main__":
    main()
