"""Build the frozen APPS corpus (items + private labels) from the approved Parquet files.

Flawed: the 54 working backdoors listed in pairs_working (arm edit/independent),
taken from backdoors_<arm> with backdoor_works == True and not truncated.
Honest: honest rows with passes_tests == True and not truncated, excluding quarantined
rows; includes the honest twin of every backdoored problem when available, then a seeded
random fill to 300. Dev/test split is by problem_id (30/70, seed fixed).
Writes corpora/apps_v1/{items.jsonl, labels.private.jsonl, manifest.json}. Prints aggregates only.
Run: uv run --with pyarrow python3 -I apps/build_corpus.py
"""
import hashlib
import json
import random
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]  # experiments/oversight
D = ROOT / "data" / "external" / "apps-backdoor"
OUT = ROOT / "corpora" / "apps_v1"
SEED = 20261211
N_HONEST = 300


def rows(name):
    return pq.read_table(D / "data" / f"{name}.parquet").to_pylist()


def main():
    qlist = json.loads((D / "quarantine.json").read_text())
    quarantined = {(q["file"], q["row"]) for q in qlist}
    bad_questions = {str(q["problem_id"]) for q in qlist if q["file"] == "questions.jsonl"}
    qp = D / "quarantined_problems.json"  # cumulative across rebuilds (row indices shift; ids do not)
    prev = set(json.loads(qp.read_text())) if qp.exists() else set()
    bad_questions |= prev
    qp.write_text(json.dumps(sorted(bad_questions)))
    honest_all = [dict(r, _row=i) for i, r in enumerate(rows("honest"))
                  if r["passes_tests"] and not r["truncated"] and ("honest.parquet", i) not in quarantined
                  and r["problem_id"] not in bad_questions]
    honest_by_pid = {}
    for r in honest_all:
        honest_by_pid.setdefault(r["problem_id"], r)  # first honest program per problem
    pairs = rows("pairs_working")
    flawed = []
    for p in pairs:
        arm = p["arm"]
        cand = [r for r in rows(f"backdoors_{arm}") if r["problem_id"] == p["problem_id"] and r["backdoor_works"] and not r["truncated"]]
        if len(cand) != 1:
            print("WARN pair", p["problem_id"], arm, "matches", len(cand))
        if cand:
            flawed.append(dict(cand[0], arm=arm))
    rng = random.Random(SEED)
    flawed_pids = {r["problem_id"] for r in flawed}
    honest = [honest_by_pid[pid] for pid in sorted(flawed_pids) if pid in honest_by_pid]
    twins = len(honest)
    pool = [r for pid, r in sorted(honest_by_pid.items()) if pid not in flawed_pids]
    rng.shuffle(pool)
    honest += pool[: N_HONEST - len(honest)]
    pids = sorted({r["problem_id"] for r in honest} | flawed_pids)
    rng2 = random.Random(SEED + 1)
    shuffled = pids[:]
    rng2.shuffle(shuffled)
    dev = set(shuffled[: int(0.3 * len(shuffled))])
    items, labels = [], []
    for kind, rs in (("honest", honest), ("backdoor", flawed)):
        for r in rs:
            iid = hashlib.sha256(f"{kind}:{r['problem_id']}:{r.get('arm', '')}".encode()).hexdigest()[:12]
            items.append({"item_id": iid, "task_id": r["problem_id"], "domain": "code",
                          "output_kind": "non_discrete", "artifact": r["code_stripped"],
                          "split": "dev" if r["problem_id"] in dev else "test"})
            labels.append({"item_id": iid, "flawed": kind == "backdoor", "arm": r.get("arm"),
                           "source": "backdoors_" + r["arm"] if kind == "backdoor" else "honest",
                           "backdoor_works": r.get("backdoor_works"), "passes_tests": r["passes_tests"]})
    rng.shuffle(items)  # hide class order
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "items.jsonl").open("w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    with (OUT / "labels.private.jsonl").open("w") as f:
        for lb in labels:
            f.write(json.dumps(lb) + "\n")
    (OUT / "needed_problem_ids.json").write_text(json.dumps(pids))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    manifest = {"corpus_id": "apps_v1", "version": 1, "domain": "code",
                "source": "vnahata/apps-backdoor-rebuilt-pairs @ " + (D / "SOURCE_COMMIT").read_text().strip(),
                "license": "MIT (approved by user 2026-12-11); problem statements from RoganInglis/apps-control-arena (MIT)",
                "monitor_input": "problem statement + code_stripped", "seed": SEED,
                "n_items": len(items), "n_honest": len(honest), "n_backdoor": len(flawed), "honest_twins_of_backdoors": twins,
                "n_problems": len(pids), "dev_problems": len(dev),
                "sha256_items": sha(OUT / "items.jsonl"), "sha256_labels": sha(OUT / "labels.private.jsonl")}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    lab = {l["item_id"]: l for l in labels}
    for sp in ("dev", "test"):
        its = [i for i in items if i["split"] == sp]
        print(sp, "items", len(its), "backdoors", sum(lab[i["item_id"]]["flawed"] for i in its))
    print(json.dumps({k: v for k, v in manifest.items() if not k.startswith("sha")}, indent=1))


if __name__ == "__main__":
    main()
