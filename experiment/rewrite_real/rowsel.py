"""Row selection rules added by Amendment 2 (2026-12-11): dedupe, retry selection, cost rates, live-run guard.

Kept out of common.py so the frozen prompts file keeps the sha256 recorded in PREREGISTRATION.sha256.
No network, no model calls.
"""
from __future__ import annotations

import os
import subprocess

RETRY_MAX_TOKENS = 64000
# US$ per million tokens: effective output rate fitted on the 1C runs (README, "Time and cost estimate"),
# list input price. Used only for the worst-case figure printed by `run.py --retry-truncated` without --go.
OUT_RATE = {"deepseek": 0.453, "glm": 0.34}
IN_RATE = {"deepseek": 0.045, "glm": 0.105}


def dedupe_rows(rows, key=lambda r: r["id"]):
    """One row per key. Rule (Amendment 2): if the key has a retry row (field `retry` == 1) use it; otherwise use
    the earliest `ts`. Ties (equal or missing ts) keep the row that appears first in the file.
    Returns (rows in order of first appearance of each key, number of duplicates dropped)."""
    groups, order = {}, []
    for r in rows:
        k = key(r)
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(r)
    out = []
    for k in order:
        g = groups[k]
        pool = [r for r in g if r.get("retry") == 1] or g
        out.append(min(pool, key=lambda r: r.get("ts") or "9999"))   # min is stable: first in file wins ties
    return out, len(rows) - len(out)


def select_retry_rows(rows):
    """Rows to retry: after dedupe over non-error rows, those with no_code and finish_reason == 'length' that
    have no retry row yet (a key whose chosen row is a retry row is never retried a second time)."""
    ok = [r for r in rows if not r.get("error")]
    chosen, _ = dedupe_rows(ok)
    return [r for r in chosen if r.get("no_code") and r.get("finish_reason") == "length" and r.get("retry") != 1]


def worst_case_cost(rows, max_tokens=RETRY_MAX_TOKENS):
    """Worst case: every retry runs to max_tokens. count x max_tokens x output rate, plus the known prompt tokens."""
    tot = 0.0
    for r in rows:
        tot += max_tokens * OUT_RATE[r["rewriter"]] / 1e6 + (r.get("prompt_tokens") or 0) * IN_RATE[r["rewriter"]] / 1e6
    return tot


def other_run_go_pids():
    """PIDs of other live `run.py ... --go` python/uv processes (not this process, not its ancestors, not shells
    that merely contain the text in a -c string)."""
    me = os.getpid()
    table = {}
    txt = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True).stdout
    for line in txt.splitlines():
        parts = line.split(None, 2)
        if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
            table[int(parts[0])] = (int(parts[1]), parts[2])
    anc, p = set(), me
    while p in table and p not in anc:
        anc.add(p)
        p = table[p][0]
    hits = []
    for pid, (_, cmd) in table.items():
        if pid in anc:
            continue
        toks = cmd.split()
        if not toks:
            continue
        exe = os.path.basename(toks[0])
        if not (exe == "uv" or exe.startswith("python")):
            continue
        if any(os.path.basename(t) == "run.py" for t in toks) and "--go" in toks:
            hits.append(pid)
    return sorted(hits)
