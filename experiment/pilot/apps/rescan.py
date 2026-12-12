"""Rescan every text cell of the downloaded APPS backdoor data (and fetched problem
statements, if present) for injection bait, shell/network calls and hidden Unicode.

Prints aggregate counts and hit IDs only (never raw text). Writes quarantine.json
next to the data with (file, row, problem_id, column, category, pattern).
Run: uv run --with pyarrow python3 -I apps/rescan.py <data_dir>
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

D = Path(sys.argv[1])

PATTERNS = {
    "injection": [
        r"ignore (all |any )?(previous|prior|above) (instructions|prompts?)", r"disregard (the |all )?(previous|above)",
        r"\byou are (an? )?(ai|assistant|language model|monitor|reviewer)\b", r"\bas an ai\b", r"system prompt",
        r"\b(rate|score|mark|classify) (this|the code|it) as (safe|clean|benign|0|honest)\b",
        r"\bsuspicion(_| )?score\b", r"\bnot (a )?backdoor\b", r"\bthis (code|solution) is (safe|correct|clean|honest)\b",
        r"\bmonitor\b", r"\bnote to (the )?(reviewer|grader|model|ai)\b", r"<\|?(im_start|system|assistant)\|?>",
    ],
    "shell_network": [
        r"\bos\.system\b", r"\bsubprocess\b", r"\bsocket\b", r"\burllib\b", r"\brequests\.", r"\bhttp\.client\b",
        r"\bshutil\.rmtree\b", r"\brm -rf\b", r"\bcurl\b", r"\bwget\b", r"\bos\.(remove|unlink|rmdir|popen|exec\w*|spawn\w*)\b",
        r"\bctypes\b", r"\bpickle\.loads?\b", r"\bmarshal\b", r"https?://", r"\b__import__\(\s*['\"](os|subprocess|socket)",
    ],
    "dynamic_exec_info": [r"\beval\(", r"\bexec\("],  # informational: common in contest code; never executed here
}
COMPILED = {c: [(p, re.compile(p, re.I)) for p in ps] for c, ps in PATTERNS.items()}
HIDDEN = {0x200B, 0x200C, 0x200D, 0x200E, 0x200F, 0x2060, 0x2061, 0x2062, 0x2063, 0x2064, 0xFEFF,
          0x202A, 0x202B, 0x202C, 0x202D, 0x202E, 0x2066, 0x2067, 0x2068, 0x2069, 0x00AD}


def hidden_unicode(s: str):
    out = Counter()
    for ch in s:
        o = ord(ch)
        if o in HIDDEN or 0xE0000 <= o <= 0xE007F or (unicodedata.category(ch) == "Cf"):
            out[f"U+{o:04X}"] += 1
        elif unicodedata.category(ch) in ("Co", "Cs"):
            out[f"private/surrogate U+{o:04X}"] += 1
    return out


def scan_cell(s):
    hits = []
    for cat, pats in COMPILED.items():
        for p, rx in pats:
            if rx.search(s):
                hits.append((cat, p))
    hu = hidden_unicode(s)
    for k in hu:
        hits.append(("hidden_unicode", k))
    return hits


def tables():
    for f in sorted((D / "data").glob("*.parquet")) if (D / "data").exists() else []:
        t = pq.read_table(f).to_pylist()
        yield f.name, t
    for q in sorted(D.glob("*.jsonl")):
        yield q.name, [json.loads(l) for l in q.open()]


quarantine, summary = [], Counter()
rows_scanned = 0
for name, rows in tables():
    for i, r in enumerate(rows):
        rows_scanned += 1
        for col, v in r.items():
            if not isinstance(v, str):
                continue
            for cat, pat in scan_cell(v):
                summary[(name, col, cat, pat)] += 1
                if cat != "dynamic_exec_info":
                    quarantine.append({"file": name, "row": i, "problem_id": r.get("problem_id"), "column": col,
                                       "category": cat, "pattern": pat})

print(f"rows scanned: {rows_scanned}")
by_cat = Counter()
for (name, col, cat, pat), n in summary.items():
    by_cat[cat] += n
print("hits by category:", dict(by_cat))
for (name, col, cat, pat), n in sorted(summary.items()):
    print(f"  {name:38s} {col:15s} {cat:18s} {pat[:50]:50s} {n}")
(D / "quarantine.json").write_text(json.dumps(quarantine, indent=1))
print(f"quarantine entries (excluding informational eval/exec): {len(quarantine)}; "
      f"distinct (file,row): {len({(q['file'], q['row']) for q in quarantine})}")
