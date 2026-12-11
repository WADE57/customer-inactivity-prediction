import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

DATA = "data/processed/dataset_trainval.parquet"
TARGET = "inactive_h90"
FEATURES = ["recency_days", "tenure_days", "n_invoices_total", "n_invoices_30d",
            "n_invoices_90d", "n_invoices_180d", "spend_90d", "spend_180d",
            "avg_basket_180d", "n_products_180d", "n_returns_180d", "return_amount_180d"]

df = pd.read_parquet(DATA)
train, val = df[df.split == "train"], df[df.split == "val"]
y_tr, y_va = train[TARGET].values, val[TARGET].values
assert (df[FEATURES] >= 0).all().all()


def logp():
    return FunctionTransformer(np.log1p)


models = {
    "constant": (DummyClassifier(strategy="prior"), FEATURES),
    "reference_recence": (make_pipeline(logp(), StandardScaler(), LogisticRegression(max_iter=1000)), ["recency_days"]),
    "logreg_12": (make_pipeline(logp(), StandardScaler(), LogisticRegression(max_iter=1000)), FEATURES),
    "random_forest": (RandomForestClassifier(n_estimators=300, min_samples_leaf=20, random_state=0, n_jobs=-1), FEATURES),
    "gradient_boosting": (HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, random_state=0), FEATURES),
}


def recall_top(y, s, frac=0.2):
    k = int(len(y) * frac)
    return y[np.argsort(-s)[:k]].sum() / y.sum()


rows = []
for name, (model, cols) in models.items():
    model.fit(train[cols], y_tr)
    s = model.predict_proba(val[cols])[:, 1]
    rows.append({"modele": name,
                 "pr_auc": round(average_precision_score(y_va, s), 4),
                 "roc_auc": round(roc_auc_score(y_va, s), 4),
                 "rappel_top20": round(recall_top(y_va, s), 3)})

res = pd.DataFrame(rows)
print(f"Entraînement : {len(train)} lignes, {y_tr.mean():.3f} d'inactifs")
print(f"Validation   : {len(val)} lignes, {y_va.mean():.3f} d'inactifs\n")
print(res.to_string(index=False))
res.to_csv("reports/metrics/validation_v1.csv", index=False)
