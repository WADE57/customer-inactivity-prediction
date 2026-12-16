import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from customer_inactivity.features.build import make_dataset

DATE = sys.argv[1] if len(sys.argv) > 1 else ""
assert DATE in ("2011-06-10", "2011-09-09"), "Usage : evaluate_test.py 2011-06-10 (répétition) ou 2011-09-09 (test)"
FINAL = DATE == "2011-09-09"
PREFIX = "test" if FINAL else "rehearsal_val"
OUT = Path(f"reports/metrics/{PREFIX}_v1.csv")
OUT_CAL = Path(f"reports/metrics/{PREFIX}_calibration_v1.csv")
TARGET = "inactive_h90"
FEATURES = ["recency_days", "tenure_days", "n_invoices_total", "n_invoices_30d",
            "n_invoices_90d", "n_invoices_180d", "spend_90d", "spend_180d",
            "avg_basket_180d", "n_products_180d", "n_returns_180d", "return_amount_180d"]
CONTACT_FRAC = 0.20
SELF = "src/customer_inactivity/models/evaluate_test.py"

if FINAL:
    if OUT.exists():
        sys.exit(f"{OUT} existe déjà : le test ne s'évalue qu'une seule fois.")
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", SELF], capture_output=True).returncode == 0
    dirty = subprocess.run(["git", "status", "--porcelain", "--", SELF], capture_output=True, text=True).stdout.strip()
    if not tracked or dirty:
        sys.exit("Committez ce script avant de l'exécuter sur le test.")
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    print("Commit exécuté :", head)

train = pd.read_parquet("data/processed/dataset_trainval.parquet").query("split == 'train'")
target_df = make_dataset(DATE)
y = target_df[TARGET].values
print(f"Date {DATE} : {len(target_df)} clients éligibles, part d'inactifs p = {y.mean():.4f}")


def fit(cols):
    m = make_pipeline(FunctionTransformer(np.log1p), StandardScaler(), LogisticRegression(max_iter=1000))
    return m.fit(train[cols], train[TARGET])


p = fit(FEATURES).predict_proba(target_df[FEATURES])[:, 1]
p_ref = fit(["recency_days"]).predict_proba(target_df[["recency_days"]])[:, 1]

pr, pr_ref = average_precision_score(y, p), average_precision_score(y, p_ref)
rng = np.random.default_rng(0)
boot = [average_precision_score(y[i], p[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(1000))]
lo, hi = np.percentile(boot, [2.5, 97.5])
k = int(len(y) * CONTACT_FRAC)
top = y[np.argsort(-p)[:k]]
thr = y.mean() + 0.25 * (1 - y.mean())

res = {"date": DATE, "n": len(y), "p": round(y.mean(), 4),
       "pr_auc": round(pr, 4), "ic95_bas": round(lo, 4), "ic95_haut": round(hi, 4),
       "pr_auc_reference": round(pr_ref, 4), "roc_auc": round(roc_auc_score(y, p), 4),
       "brier": round(brier_score_loss(y, p), 4),
       "brier_constant": round(brier_score_loss(y, np.full(len(y), train[TARGET].mean())), 4),
       "prob_moyenne": round(p.mean(), 4),
       "precision_20": round(top.mean(), 4), "rappel_20": round(top.sum() / y.sum(), 4),
       "lift_20": round(top.mean() / y.mean(), 3),
       "seuil_critere": round(thr, 4), "critere_atteint": bool(pr >= thr and pr > pr_ref)}
cal = (pd.DataFrame({"p": p, "y": y}).assign(decile=lambda d: pd.qcut(d.p.rank(method="first"), 10, labels=False) + 1)
       .groupby("decile").agg(n=("p", "size"), prevu=("p", "mean"), observe=("y", "mean")).round(3))

print(pd.Series(res).to_string())
print(cal.to_string())

if not FINAL:
    assert abs(pr - 0.7547) < 1e-4 and abs(pr_ref - 0.6382) < 1e-4, "La répétition ne redonne pas 0,7547 / 0,6382"
    print("Répétition OK : le code redonne les résultats de validation.")
pd.Series(res).to_frame().T.to_csv(OUT, index=False)
cal.to_csv(OUT_CAL)
print("Écrit :", OUT)
