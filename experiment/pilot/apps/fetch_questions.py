"""Fetch only the `question` column for needed problem_ids from RoganInglis/apps-control-arena
via the Hugging Face datasets-server /filter endpoint (no bulk file download).
Writes data/external/apps-backdoor/questions.jsonl with {problem_id, question}. Prints counts only.
Run: uv run python3 -I apps/fetch_questions.py
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data" / "external" / "apps-backdoor"
OUT = D / "questions.jsonl"
import sys
NEEDED = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else json.loads((ROOT / "corpora" / "apps_v1" / "needed_problem_ids.json").read_text())
BASE = "https://datasets-server.huggingface.co/filter"
BATCH = 10


def get(where: str):
    q = urllib.parse.urlencode({"dataset": "RoganInglis/apps-control-arena", "config": "default", "split": "train",
                                "where": where, "offset": 0, "length": 100})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(f"{BASE}?{q}", timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503):
                time.sleep(5 * (attempt + 1))
                continue
            raise
    raise RuntimeError("filter request kept failing")


def main():
    have = {}
    if OUT.exists():
        for line in OUT.open():
            r = json.loads(line)
            have[r["problem_id"]] = r
    todo = [p for p in NEEDED if p not in have]
    # detect problem_id type with the first id
    probe = get(f"\"problem_id\"='{todo[0]}'") if todo else {"rows": [1]}
    quote = bool(probe.get("rows"))
    if not quote and todo:
        probe = get(f"\"problem_id\"={int(todo[0])}")
    for i in range(0, len(todo), BATCH):
        chunk = todo[i:i + BATCH]
        cond = " OR ".join((f"\"problem_id\"='{p}'" if quote else f"\"problem_id\"={int(p)}") for p in chunk)
        res = get(cond)
        for row in res.get("rows", []):
            r = row["row"]
            pid = str(r["problem_id"])
            have[pid] = {"problem_id": pid, "question": r["question"]}
        time.sleep(1.0)
    with OUT.open("w") as f:  # keep every fetched statement (union across corpora)
        for pid in sorted(have, key=lambda p: int(p) if p.isdigit() else p):
            f.write(json.dumps(have[pid]) + "\n")
    lens = [len(have[p]["question"]) for p in NEEDED if p in have]
    print(f"needed {len(NEEDED)} fetched {len(lens)} missing {len(NEEDED) - len(lens)}; "
          f"question chars mean={sum(lens)//max(1,len(lens))} max={max(lens) if lens else 0}; id quoted={quote}")


if __name__ == "__main__":
    main()
