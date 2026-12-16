import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

DATA = "data/processed/dataset_trainval.parquet"
TARGET = "inactive_h90"
FEATURES = ["recency_days", "tenure_days", "n_invoices_total", "n_invoices_30d",
            "n_invoices_90d", "n_invoices_180d", "spend_90d", "spend_180d",
            "avg_basket_180d", "n_products_180d", "n_returns_180d", "return_amount_180d"]
COST = 2.0
SUCCESS = (0.05, 0.10, 0.20)
FRACS = (0.1, 0.2, 0.3, 0.4, 0.5)

df = pd.read_parquet(DATA)
train, val = df[df.split == "train"], df[df.split == "val"].copy()
model = make_pipeline(FunctionTransformer(np.log1p), StandardScaler(),
                      LogisticRegression(max_iter=1000))
model.fit(train[FEATURES], train[TARGET])
val["p"] = model.predict_proba(val[FEATURES])[:, 1]
y, p = val[TARGET].values, val["p"].values

pr = average_precision_score(y, p)
print(f"PR-AUC validation : {pr:.4f}")
assert abs(pr - 0.7547) < 1e-4, "Ne redonne pas la PR-AUC de validate.py"

print("\n=== Calibration ===")
const = np.full(len(y), train[TARGET].mean())
print(f"Brier modèle : {brier_score_loss(y, p):.4f} | Brier constant : {brier_score_loss(y, const):.4f}")
print(f"Probabilité moyenne prédite : {p.mean():.3f} | taux observé : {y.mean():.3f}")
val["decile"] = pd.qcut(val["p"].rank(method="first"), 10, labels=False) + 1
cal = val.groupby("decile").agg(n=("p", "size"), prevu=("p", "mean"), observe=(TARGET, "mean")).round(3)
print(cal.to_string())

print("\n=== Erreurs par segment ===")
segs = {
    "recency_days": pd.cut(val["recency_days"], [0, 30, 90, 180], labels=["1-30", "31-90", "91-180"], include_lowest=True),
    "n_invoices_180d": pd.cut(val["n_invoices_180d"], [0, 1, 3, np.inf], labels=["1", "2-3", "4+"], include_lowest=True),
}
for name, s in segs.items():
    g = val.groupby(s, observed=True).agg(n=("p", "size"), observe=(TARGET, "mean"), prevu=("p", "mean")).round(3)
    print(f"\n{name}\n{g.to_string()}")

print("\n=== Ciblage par rang ===")
order = np.argsort(-p)
base = y.mean()
v = val["spend_90d"].mean()
rows = []
for f in FRACS:
    k = int(len(y) * f)
    top = y[order[:k]]
    row = {"part_contactee": f, "clients": k, "precision": round(top.mean(), 3),
           "rappel": round(top.sum() / y.sum(), 3), "lift": round(top.mean() / base, 2)}
    for s in SUCCESS:
        row[f"gain_net_s{int(s * 100)}"] = round(top.sum() * s * v - k * COST)
    rows.append(row)
topk = pd.DataFrame(rows)
print(topk.to_string(index=False))
print(f"\nValeur d'un client retenu (dépense moyenne sur 90 jours avant T) : {v:.0f} £ ; coût par contact : {COST} £")
print("Hypothèses arbitraires : simulation illustrative, pas un résultat mesuré.")

cal.to_csv("reports/metrics/validation_calibration_v1.csv")
topk.to_csv("reports/metrics/validation_topk_v1.csv", index=False)
