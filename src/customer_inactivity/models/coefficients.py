import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

DATA = "data/processed/dataset_trainval.parquet"
OUT = "reports/metrics/coefficients_v1.csv"
TARGET = "inactive_h90"
FEATURES = ["recency_days", "tenure_days", "n_invoices_total", "n_invoices_30d",
            "n_invoices_90d", "n_invoices_180d", "spend_90d", "spend_180d",
            "avg_basket_180d", "n_products_180d", "n_returns_180d", "return_amount_180d"]
N_BOOT = 200

# Entraînement seul : ni la validation ni le test ne sont utilisés ici.
train = pd.read_parquet(DATA).query("split == 'train'").sort_values("customer_id").reset_index(drop=True)
assert train["T"].max() <= pd.Timestamp("2011-03-10"), "Seules les dates d'entraînement sont permises"
X, y = train[FEATURES].values, train[TARGET].values


def fit_coef(X, y):
    m = make_pipeline(FunctionTransformer(np.log1p), StandardScaler(), LogisticRegression(max_iter=1000))
    return m.fit(X, y)[-1].coef_[0]


coef = fit_coef(X, y)

# Un client apparaît à plusieurs dates : on rééchantillonne par client, pas par ligne.
_, start = np.unique(train["customer_id"].values, return_index=True)
bounds = list(start) + [len(train)]
groups = [np.arange(bounds[i], bounds[i + 1]) for i in range(len(start))]
rng = np.random.default_rng(0)
boots = []
for _ in range(N_BOOT):
    pick = rng.integers(0, len(groups), len(groups))
    idx = np.concatenate([groups[i] for i in pick])
    boots.append(fit_coef(X[idx], y[idx]))
lo, hi = np.percentile(np.array(boots), [2.5, 97.5], axis=0)

res = pd.DataFrame({"variable": FEATURES, "coef": coef.round(4),
                    "ic95_bas": lo.round(4), "ic95_haut": hi.round(4),
                    "odds_ratio_par_ecart_type": np.exp(coef).round(3),
                    "signe_stable": (lo > 0) | (hi < 0)})
res = res.reindex(res["coef"].abs().sort_values(ascending=False).index)

corr = pd.DataFrame(np.log1p(X), columns=FEATURES).corr()
pairs = [(a, b, round(corr.loc[a, b], 2)) for i, a in enumerate(FEATURES) for b in FEATURES[i + 1:]
         if abs(corr.loc[a, b]) > 0.8]

print(f"Entraînement : {len(train)} lignes, {len(groups)} clients, {y.mean():.3f} d'inactifs")
print(f"Bootstrap par client : {N_BOOT} tirages\n")
print(res.to_string(index=False))
print("\nPaires de variables très corrélées (|r| > 0,8 après log1p) :")
print("\n".join(f"  {a} / {b} : {r}" for a, b, r in pairs) or "  aucune")
res.to_csv(OUT, index=False)
print("\nÉcrit :", OUT)
