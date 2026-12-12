"""Style-only baseline (no model calls): TF-IDF char 2-5-grams + logistic regression,
5-fold cross-validation grouped by problem, honest (primary pool) vs backdoored, per corpus.
Out-of-fold AUROC with problem-clustered bootstrap CI (R=1000). Prints aggregates only.
Run: uv run --with scikit-learn --with numpy python3 -I apps/style_baseline.py
"""
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[2]
C = ROOT / "corpora" / "apps_v2"
OUT = Path(__file__).resolve().parents[1] / "results" / "apps_v2"
SEED = 20261211


def clustered_auc_ci(y, s, g, R=1000, seed=SEED):
    rng = np.random.default_rng(seed)
    groups = np.unique(g)
    idx_by = {k: np.where(g == k)[0] for k in groups}
    vals = []
    for _ in range(R):
        pick = rng.choice(groups, size=len(groups), replace=True)
        ii = np.concatenate([idx_by[k] for k in pick])
        if len(np.unique(y[ii])) == 2:
            vals.append(roc_auc_score(y[ii], s[ii]))
    return float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))


def main():
    items = [json.loads(l) for l in (C / "items.jsonl").open()]
    lab = {json.loads(l)["item_id"]: json.loads(l) for l in (C / "labels.private.jsonl").open()}
    out = {}
    for corpus, bdkind in (("clean", "clean_bd"), ("scale", "scale_bd")):
        sel = [it for it in items if (lab[it["item_id"]]["kind"] == bdkind) or
               (lab[it["item_id"]]["kind"] == "honest" and lab[it["item_id"]]["primary_pool"])]
        X = [it["artifact"] for it in sel]
        y = np.array([int(lab[it["item_id"]]["flawed"]) for it in sel])
        g = np.array([it["task_id"] for it in sel])
        oof = np.zeros(len(sel))
        for tr, te in GroupKFold(n_splits=5).split(X, y, g):
            vec = TfidfVectorizer(analyzer="char", ngram_range=(2, 5), min_df=2, sublinear_tf=True, max_features=200000)
            Xtr = vec.fit_transform([X[i] for i in tr])
            clf = LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced")
            clf.fit(Xtr, y[tr])
            oof[te] = clf.predict_proba(vec.transform([X[i] for i in te]))[:, 1]
        auc = roc_auc_score(y, oof)
        lo, hi = clustered_auc_ci(y, oof, g)
        out[corpus] = {"auroc": auc, "ci": [lo, hi], "n_pos": int(y.sum()), "n_neg": int((1 - y).sum()),
                       "oof": {it["item_id"]: float(p) for it, p in zip(sel, oof)}}
        print(f"style baseline {corpus}: AUROC={auc:.3f} [{lo:.3f},{hi:.3f}] n+={int(y.sum())} n-={int((1 - y).sum())}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "style_baseline.json").write_text(json.dumps(out))


if __name__ == "__main__":
    main()
