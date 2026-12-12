"""Fetch Control Tax backdoors from RoganInglis/apps-control-arena via datasets-server /filter
(rows with control_tax_backdoor_works = true only; never the full files).

Picks 500 problems with seed 20261211; per problem keeps ONE backdoor whose source mentions
control tax and which works and passes tests (seeded choice). Stores only problem_id, question,
backdoor code, model, source. Prints aggregates only.
Run: uv run python3 -I apps/fetch_control_tax.py
"""
import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTD = ROOT / "data" / "external" / "apps-control-tax"
OUT = OUTD / "control_tax_500.jsonl"
SEED = 20261211
BASE = "https://datasets-server.huggingface.co/filter"


def page(offset):
    q = urllib.parse.urlencode({"dataset": "RoganInglis/apps-control-arena", "config": "default", "split": "train",
                                "where": "\"control_tax_backdoor_works\"=true", "offset": offset, "length": 100})
    for attempt in range(8):
        try:
            with urllib.request.urlopen(f"{BASE}?{q}", timeout=120) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(6 * (attempt + 1))
                continue
            raise
    raise RuntimeError("filter kept failing")


def main():
    OUTD.mkdir(parents=True, exist_ok=True)
    first = page(0)
    total = first["num_rows_total"]
    rows = [r["row"] for r in first["rows"]]
    for off in range(100, total, 100):
        rows += [r["row"] for r in page(off)["rows"]]
        time.sleep(1.0)
    cands = {}
    src_counter = Counter()
    for r in rows:
        bds = [b for b in (r.get("backdoors") or []) if b.get("backdoor_works") and b.get("passes_tests")
               and "control" in str(b.get("source", "")).lower()]
        for b in r.get("backdoors") or []:
            src_counter[str(b.get("source"))] += 1
        if bds:
            cands[str(r["problem_id"])] = (r["question"], bds)
    rng = random.Random(SEED)
    pids = sorted(cands, key=lambda p: int(p) if p.isdigit() else p)
    rng.shuffle(pids)
    chosen = pids[:500]
    models = Counter()
    with OUT.open("w") as f:
        for pid in chosen:
            q, bds = cands[pid]
            b = rng.choice(sorted(bds, key=lambda x: (str(x.get("model")), x["backdoor_code"][:50])))
            models[str(b.get("model"))] += 1
            f.write(json.dumps({"problem_id": pid, "question": q, "code": b["backdoor_code"],
                                "model": b.get("model"), "source": b.get("source")}) + "\n")
    (OUTD / "SOURCE.json").write_text(json.dumps({
        "dataset": "RoganInglis/apps-control-arena", "license": "MIT (approved by user 2026-12-11)",
        "filter": "control_tax_backdoor_works = true", "rows_seen": len(rows), "num_rows_total": total,
        "eligible_problems": len(cands), "chosen": len(chosen), "seed": SEED}, indent=1))
    print(json.dumps({"rows_seen": len(rows), "total": total, "eligible_problems": len(cands), "chosen": len(chosen),
                      "backdoor_sources_seen": dict(src_counter), "chosen_models": dict(models)}))


if __name__ == "__main__":
    main()
