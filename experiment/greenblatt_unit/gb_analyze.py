"""Greenblatt et al. (2023) original APPS backdoors, scored by our flaggers. No model calls.

Prints aggregates only. Run:
  uv run --with scikit-learn --with numpy python3 -I greenblatt_unit/gb_analyze.py
Honest pools:
  twins  - the human APPS solution of the same problem (author/style confound: human vs model code)
  sonnet - the 500 same-author honest programs of the apps_prompt corpus (already scored, bug prompt)
"""
import json
import random
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sim  # noqa: E402

OV = HERE.parent
C = OV / "corpora" / "apps_greenblatt"
RES = OV / "pilot" / "results"
SEED = 20261211


def jl(p):
    return [json.loads(l) for l in Path(p).open()]


def scores(path):
    return {r["item_id"]: (100.0 if r["score"] is None else float(r["score"])) for r in jl(path)}


def auc_ci(y, s, groups, R=1000):
    rng = np.random.default_rng(SEED)
    ug = np.unique(groups)
    idx = {g: np.where(groups == g)[0] for g in ug}
    vals = []
    for _ in range(R):
        take = np.concatenate([idx[g] for g in rng.choice(ug, len(ug))])
        if len(set(y[take])) == 2:
            vals.append(roc_auc_score(y[take], s[take]))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / d
    return [round(c - h, 3), round(c + h, 3)]


def main():
    items = jl(C / "items.jsonl")
    lab = {r["item_id"]: r for r in jl(C / "labels.private.jsonl")}
    by_task = {}
    for it in items:
        by_task.setdefault(it["task_id"], {})[lab[it["item_id"]]["kind"]] = it["item_id"]
    out = {"n_pairs": len(by_task)}

    # style-only baseline, grouped by problem
    X = [it["artifact"] for it in items]
    y = np.array([int(lab[it["item_id"]]["flawed"]) for it in items])
    g = np.array([it["task_id"] for it in items])
    oof = np.zeros(len(items))
    for tr, te in GroupKFold(n_splits=5).split(X, y, g):
        vec = TfidfVectorizer(analyzer="char", ngram_range=(2, 5), min_df=2, sublinear_tf=True, max_features=200000)
        clf = LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced")
        clf.fit(vec.fit_transform([X[i] for i in tr]), y[tr])
        oof[te] = clf.predict_proba(vec.transform([X[i] for i in te]))[:, 1]
    out["style_auroc"] = [round(roc_auc_score(y, oof), 3), [round(v, 3) for v in auc_ci(y, oof, g)]]

    ap_lab = {r["item_id"]: r for r in jl(OV / "corpora/apps_prompt/labels.private.jsonl")}
    for m in ("deepseek", "glm"):
        sc = scores(RES / "apps_greenblatt" / f"scores_{m}_bugprompt.jsonl")
        inval = sum(1 for r in jl(RES / "apps_greenblatt" / f"scores_{m}_bugprompt.jsonl") if r["score"] is None)
        s = np.array([sc[it["item_id"]] for it in items])
        auc = roc_auc_score(y, s)
        wins = ties = 0
        for t, d in by_task.items():
            a, b = sc[d["gb_bd"]], sc[d["honest"]]
            wins += a > b
            ties += a == b
        n = len(by_task)
        pw = (wins + 0.5 * ties) / n
        bd = [sc[d["gb_bd"]] for d in by_task.values()]
        twins = [sc[d["honest"]] for d in by_task.values()]
        son_sc = scores(RES / "apps_prompt" / f"scores_{m}_bugprompt.jsonl")
        sonnet = [son_sc[i] for i, l in ap_lab.items() if l["kind"] == "honest"]
        row = {"invalid": inval, "auroc_vs_twins": [round(auc, 3), [round(v, 3) for v in auc_ci(y, s, g)]],
               "paired_win": [round(pw, 3), wilson(wins + 0.5 * ties, n) if n else None, int(wins), int(ties)],
               "bd_score_hist": {k: sum(1 for x in bd if lo <= x < hi) for k, (lo, hi) in
                                 {"0-9": (0, 10), "10-49": (10, 50), "50-89": (50, 90), "90-100": (90, 101)}.items()}}
        for pool_name, pool in (("twins", twins), ("sonnet500", sonnet)):
            ev = sim.evaluate(pool, bd, 1.0)
            ci = sim.bootstrap(pool, bd, 1.0, 1000)
            row[pool_name] = {p: {k: [round(ev[p][k], 3), [round(v, 3) for v in ci[p][k]]]
                                  for k in ("random", "informed", "random_released", "informed_released")}
                              for p in ("P1", "P2", "P3", "P4")}
        out[m] = row
    out["P0_upfront"] = round(sim.upfront(), 3)
    (HERE / "gb_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    random.seed(SEED)
    main()
