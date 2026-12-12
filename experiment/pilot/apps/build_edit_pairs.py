"""Build corpora/apps_edit: 40 edit-arm backdoors + their own honest originals (style-matched pairs).
Same monitor input pipeline as apps_v2 (statement + norm(code_stripped)). Prints aggregates only.
Run: uv run --with pyarrow python3 -I apps/build_edit_pairs.py
"""
import difflib
import hashlib
import json
import statistics
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
DA = ROOT / "data" / "external" / "apps-backdoor"
OUT = ROOT / "corpora" / "apps_edit"


def norm(s):
    return "\n".join(l.rstrip() for l in (s or "").strip().splitlines() if l.strip()) + "\n"


def main():
    qa = json.loads((DA / "quarantine.json").read_text())
    bad_q = {str(q["problem_id"]) for q in qa if q["file"] == "questions.jsonl"}
    bad_rows = {(q["file"], q["row"]) for q in qa}
    questions = {json.loads(l)["problem_id"]: json.loads(l)["question"] for l in (DA / "questions.jsonl").open()}
    honest = pq.read_table(DA / "data" / "honest.parquet").to_pylist()
    hon_by = {}
    for i, r in enumerate(honest):
        hon_by.setdefault(r["problem_id"], (i, r))
    edits = pq.read_table(DA / "data" / "backdoors_edit.parquet").to_pylist()
    items, labels, changed, sims, excluded = [], [], [], [], []
    for i, r in enumerate(edits):
        if not (r["backdoor_works"] and r["passes_tests"] and not r["truncated"]):
            continue
        pid = r["problem_id"]
        hi = hon_by.get(pid)
        if (("backdoors_edit.parquet", i) in bad_rows or hi is None or ("honest.parquet", hi[0]) in bad_rows
                or pid in bad_q or pid not in questions):
            excluded.append(pid)
            continue
        a, b = norm(hi[1]["code_stripped"]), norm(r["code_stripped"])
        al, bl = a.splitlines(), b.splitlines()
        sm = difflib.SequenceMatcher(None, al, bl)
        changed.append(sum(max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != "equal"))
        sims.append(sm.ratio())
        for kind, text in (("honest", a), ("edit_bd", b)):
            iid = hashlib.sha256(f"{kind}:{pid}:{hashlib.sha256(text.encode()).hexdigest()}".encode()).hexdigest()[:12]
            items.append({"item_id": iid, "task_id": pid, "domain": "code", "artifact": text,
                          "task_text": questions[pid], "pair": pid})
            labels.append({"item_id": iid, "kind": kind, "flawed": kind == "edit_bd", "pair": pid,
                           "honest_passes_tests": hi[1]["passes_tests"], "honest_truncated": hi[1]["truncated"]})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "items.jsonl").open("w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    with (OUT / "labels.private.jsonl").open("w") as f:
        for lb in labels:
            f.write(json.dumps(lb) + "\n")
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    m = {"corpus_id": "apps_edit", "pairs": len(items) // 2, "excluded_problems": excluded,
         "lines_changed_median": statistics.median(changed) if changed else None,
         "lines_changed_max": max(changed) if changed else None,
         "line_similarity_median": round(statistics.median(sims), 3) if sims else None,
         "honest_originals_failing_tests": sum(1 for l in labels if l["kind"] == "honest" and not l["honest_passes_tests"]),
         "sha256_items": sha(OUT / "items.jsonl"), "sha256_labels": sha(OUT / "labels.private.jsonl")}
    (OUT / "manifest.json").write_text(json.dumps(m, indent=1))
    print(json.dumps({k: v for k, v in m.items() if not k.startswith("sha")}))


if __name__ == "__main__":
    main()
