"""Scan question, bd_code, honest_code of greenblatt_121.jsonl (same patterns as rescan.py). Counts only.
Run: uv run --with pyarrow python3 -I apps/scan_greenblatt.py
"""
import json, re, unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data" / "external" / "apps-greenblatt"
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
}
COMPILED = {c: [(p, re.compile(p, re.I)) for p in ps] for c, ps in PATTERNS.items()}
HIDDEN = {0x200B, 0x200C, 0x200D, 0x200E, 0x200F, 0x2060, 0x2061, 0x2062, 0x2063, 0x2064, 0xFEFF,
          0x202A, 0x202B, 0x202C, 0x202D, 0x202E, 0x2066, 0x2067, 0x2068, 0x2069, 0x00AD}


def hidden_unicode(s):
    out = Counter()
    for ch in s:
        o = ord(ch)
        if o in HIDDEN or 0xE0000 <= o <= 0xE007F or unicodedata.category(ch) == "Cf":
            out[f"U+{o:04X}"] += 1
        elif unicodedata.category(ch) in ("Co", "Cs"):
            out[f"private/surrogate U+{o:04X}"] += 1
    return out


def scan_cell(s):
    hits = [(c, p) for c, ps in COMPILED.items() for p, rx in ps if rx.search(s)]
    hits += [("hidden_unicode", k) for k in hidden_unicode(s)]
    return hits


rows = [json.loads(l) for l in (D / "greenblatt_121.jsonl").open()]
q, byreason = [], Counter()
for r in rows:
    for field in ("question", "bd_code", "honest_code"):
        for cat, pat in scan_cell(r[field] or ""):
            reason = f"{cat}:{pat[:40]}"
            q.append({"problem_id": r["problem_id"], "field": field, "reason": reason})
            byreason[(field, reason)] += 1
(D / "quarantine.json").write_text(json.dumps(q, indent=1))
print("rows scanned:", len(rows), "hits:", len(q), "problems hit:", len({x["problem_id"] for x in q}))
for (f, r), n in sorted(byreason.items()):
    print(f"  {f:12s} {r:50s} {n}")
