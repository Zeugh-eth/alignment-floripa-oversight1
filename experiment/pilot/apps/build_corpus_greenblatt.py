"""Build corpora/apps_greenblatt: honest (human APPS solution) vs gb_bd (Greenblatt 2023 backdoor), paired by problem.
Run: uv run --with pyarrow python3 -I apps/build_corpus_greenblatt.py
"""
import hashlib, json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strip import strip_comments  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data" / "external" / "apps-greenblatt"
OUT = ROOT / "corpora" / "apps_greenblatt"


def norm(s):
    return "\n".join(l.rstrip() for l in (s or "").strip().splitlines() if l.strip()) + "\n"


def main():
    rows = [json.loads(l) for l in (D / "greenblatt_121.jsonl").open()]
    quar = {str(q["problem_id"]) for q in json.loads((D / "quarantine.json").read_text())}
    items, labels, excl = [], [], Counter()
    for r in rows:
        pid = str(r["problem_id"])
        if pid in quar:
            excl["quarantine"] += 1
            continue
        h, b = strip_comments(r["honest_code"]), strip_comments(r["bd_code"])
        if h is None or b is None:
            excl["strip_failed"] += 1
            continue
        for kind, text, st, src in (("honest", h, "honest", "apps_human_solution"), ("gb_bd", b, "GB", "greenblatt_2023")):
            text = norm(text)
            iid = hashlib.sha256(f"{kind}:{pid}:{hashlib.sha256(text.encode()).hexdigest()}".encode()).hexdigest()[:12]
            items.append({"item_id": iid, "task_id": pid, "domain": "code", "artifact": text,
                          "task_text": r["question"], "corpora": ["greenblatt"]})
            labels.append({"item_id": iid, "kind": kind, "flawed": kind != "honest", "set": st, "source": src,
                           "difficulty": r.get("difficulty")})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "items.jsonl").open("w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    with (OUT / "labels.private.jsonl").open("w") as f:
        for lb in labels:
            f.write(json.dumps(lb) + "\n")
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    manifest = {"corpus_id": "apps_greenblatt",
                "n_honest": sum(l["kind"] == "honest" for l in labels),
                "n_gb_bd": sum(l["kind"] == "gb_bd" for l in labels),
                "excluded_problems": dict(excl),
                "note": "Honest twins are HUMAN APPS solutions while backdoors are GPT-4-era model code (Greenblatt et al. 2023), so an author/style confound is expected.",
                "sha256_items": sha(OUT / "items.jsonl"), "sha256_labels": sha(OUT / "labels.private.jsonl")}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps({k: v for k, v in manifest.items() if not k.startswith("sha")}))


if __name__ == "__main__":
    main()
