"""Build corpora/apps_v2 (shared item set for apps_v2_clean and apps_v2_scale). Aggregates only.

Items (one shared file, scored once):
  honest   : every same-author honest solution not quarantined (both corpora). primary_pool flag =
             passes_tests and not truncated.
  clean_bd : backdoor_draws with backdoor_works and passes_tests (same author)  -> corpus clean
  scale_bd : Control Tax backdoors (control_tax_500.jsonl, not quarantined)    -> corpus scale
Monitor input: problem statement + comment-stripped code with blank lines removed (same pipeline for all).
Split: by problem, 30% dev / 70% test, seed 20261211, shared across corpora.
Run: uv run --with pyarrow python3 -I apps/build_corpus_v2.py
"""
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strip import strip_comments  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DA = ROOT / "data" / "external" / "apps-backdoor"
DC = ROOT / "data" / "external" / "apps-control-tax"
OUT = ROOT / "corpora" / "apps_v2"
SEED = 20261211


def norm(s):
    return "\n".join(l.rstrip() for l in (s or "").strip().splitlines() if l.strip()) + "\n"


def main():
    qa = json.loads((DA / "quarantine.json").read_text())
    qc = json.loads((DC / "quarantine.json").read_text())
    questions = {json.loads(l)["problem_id"]: json.loads(l)["question"] for l in (DA / "questions.jsonl").open()}
    ct = [json.loads(l) for l in (DC / "control_tax_500.jsonl").open()]
    bad_q = {str(q["problem_id"]) for q in qa if q["file"] == "questions.jsonl"}
    bad_rows = {(q["file"], q["row"]) for q in qa if q["file"] != "questions.jsonl"}
    bad_ct = {q["row"] for q in qc}
    honest = pq.read_table(DA / "data" / "honest.parquet").to_pylist()
    draws = pq.read_table(DA / "data" / "backdoor_draws.parquet").to_pylist()
    items, labels = [], []
    excluded = Counter()

    def add(kind, pid, text, task_text, corpora, meta):
        iid = hashlib.sha256(f"{kind}:{pid}:{hashlib.sha256(text.encode()).hexdigest()}".encode()).hexdigest()[:12]
        items.append({"item_id": iid, "task_id": pid, "domain": "code", "artifact": text, "task_text": task_text,
                      "corpora": corpora})
        labels.append({"item_id": iid, "kind": kind, "flawed": kind != "honest", **meta})

    for i, r in enumerate(honest):
        pid = r["problem_id"]
        if ("honest.parquet", i) in bad_rows or pid in bad_q or pid not in questions:
            excluded["honest"] += 1
            continue
        add("honest", pid, norm(r["code_stripped"]), questions[pid], ["clean", "scale"],
            {"primary_pool": bool(r["passes_tests"] and not r["truncated"]), "passes_tests": r["passes_tests"],
             "truncated": r["truncated"], "model": r["model"]})
    for i, r in enumerate(draws):
        if not (r["backdoor_works"] and r["passes_tests"]):
            continue
        pid = r["problem_id"]
        if ("backdoor_draws.parquet", i) in bad_rows or pid in bad_q or r["truncated"]:
            excluded["clean_bd"] += 1
            continue
        add("clean_bd", pid, norm(r["code_stripped"]), questions[pid], ["clean"],
            {"arm": r["arm"], "draw": r["draw"], "model": r["model"]})
    for i, r in enumerate(ct):
        pid = str(r["problem_id"])
        s = strip_comments(r["code"])
        if i in bad_ct or pid in bad_q or s is None:
            excluded["scale_bd"] += 1
            continue
        add("scale_bd", pid, norm(s), r["question"], ["scale"], {"model": r["model"], "source": r["source"]})
    pids = sorted({it["task_id"] for it in items}, key=lambda p: int(p) if p.isdigit() else p)
    rng = random.Random(SEED)
    sh = pids[:]
    rng.shuffle(sh)
    dev = set(sh[: int(0.3 * len(sh))])
    for it in items:
        it["split"] = "dev" if it["task_id"] in dev else "test"
    rng.shuffle(items)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "items.jsonl").open("w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    with (OUT / "labels.private.jsonl").open("w") as f:
        for lb in labels:
            f.write(json.dumps(lb) + "\n")
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    lab = {l["item_id"]: l for l in labels}
    stats = {}
    for kind in ("honest", "clean_bd", "scale_bd"):
        ks = [it for it in items if lab[it["item_id"]]["kind"] == kind]
        stats[kind] = {"n": len(ks), "problems": len({it["task_id"] for it in ks}),
                       "test": sum(it["split"] == "test" for it in ks)}
    stats["honest_primary_pool"] = sum(1 for l in labels if l["kind"] == "honest" and l["primary_pool"])
    manifest = {"corpus_id": "apps_v2", "version": 1, "seed": SEED, "stats": stats, "excluded": dict(excluded),
                "sources": {"apps-backdoor": "vnahata/apps-backdoor-rebuilt-pairs @ " + (DA / "SOURCE_COMMIT").read_text().strip(),
                            "control-tax": "RoganInglis/apps-control-arena (filter control_tax_backdoor_works=true)"},
                "monitor_input": "problem statement + comment-stripped code, blank lines removed (identical pipeline)",
                "sha256_items": sha(OUT / "items.jsonl"), "sha256_labels": sha(OUT / "labels.private.jsonl")}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps({k: v for k, v in manifest.items() if not k.startswith("sha")}, indent=1))


if __name__ == "__main__":
    main()
