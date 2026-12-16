import duckdb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from customer_inactivity.features.build import PURCHASES, RETURNS, make_dataset

CONS = "data/interim/transactions_consolidated.parquet"
TRAIN_T = [f"2010-{m:02d}-10" for m in range(6, 13)] + [f"2011-{m:02d}-10" for m in range(1, 4)]
VAL_T = "2011-06-10"
FEATURES = ["recency_days", "tenure_days", "n_invoices_total", "n_invoices_30d",
            "n_invoices_90d", "n_invoices_180d", "spend_90d", "spend_180d",
            "avg_basket_180d", "n_products_180d", "n_returns_180d", "return_amount_180d"]
EXCLUDE = ["POST", "DOT", "M", "m", "C2", "C3", "D", "S", "BANK CHARGES", "ADJUST",
           "ADJUST2", "AMAZONFEE", "CRUK", "TEST001", "TEST002", "B", "GIFT"]
COLUMNS = """Invoice, StockCode, Description, Quantity, InvoiceDate, Price,
    CAST("Customer ID" AS BIGINT) AS customer_id, Country, source_sheet,
    Quantity * Price AS line_amount"""


_con = duckdb.connect()


def build_purchases(path, exclude, dedup=False):
    codes = ", ".join(f"'{c}'" for c in exclude)
    prod = f"TRIM(StockCode) NOT IN ({codes}) AND TRIM(StockCode) NOT LIKE 'gift\\_%' ESCAPE '\\'"
    valid = f"\"Customer ID\" IS NOT NULL AND Invoice NOT LIKE 'C%' AND Quantity > 0 AND Price > 0 AND {prod}"
    sel = "SELECT DISTINCT" if dedup else "SELECT"
    _con.execute(f"COPY ({sel} {COLUMNS} FROM '{CONS}' WHERE {valid}) TO '{path}' (FORMAT PARQUET)")
    return _con.execute(f"SELECT COUNT(*) FROM '{path}'").fetchall()[0][0]


def pipeline():
    return make_pipeline(FunctionTransformer(np.log1p), StandardScaler(), LogisticRegression(max_iter=1000))


def run(name, purchases, target, train_dates=TRAIN_T):
    train = pd.concat([make_dataset(t, purchases, RETURNS) for t in train_dates], ignore_index=True)
    val = make_dataset(VAL_T, purchases, RETURNS)
    out = {"variante": name, "cible": target, "n_train": len(train), "n_val": len(val),
           "part_inactifs_val": round(val[target].mean(), 3)}
    for label, cols in (("logreg_12", FEATURES), ("reference_recence", ["recency_days"])):
        m = pipeline().fit(train[cols], train[target])
        out[f"pr_auc_{label}"] = round(average_precision_score(val[target], m.predict_proba(val[cols])[:, 1]), 4)
    return out


n_base = build_purchases("/tmp/p_base.parquet", EXCLUDE)
assert n_base == 788_206, f"La reconstruction ne redonne pas clean.py : {n_base}"
n_dedup = build_purchases("/tmp/p_dedup.parquet", EXCLUDE, dedup=True)
n_m = build_purchases("/tmp/p_withM.parquet", [c for c in EXCLUDE if c not in ("M", "m")])
print(f"Lignes d'achats valides : base {n_base} | sans répétitions {n_dedup} | avec lignes M {n_m}\n")

short = [t for t in TRAIN_T if t <= "2010-12-10"]
rows = [
    run("base", PURCHASES, "inactive_h90"),
    run("sans_repetitions", "/tmp/p_dedup.parquet", "inactive_h90"),
    run("avec_lignes_M", "/tmp/p_withM.parquet", "inactive_h90"),
    run("horizon_60", PURCHASES, "inactive_h60"),
    run("horizon_90_train_restreint", PURCHASES, "inactive_h90", short),
    run("horizon_180_train_restreint", PURCHASES, "inactive_h180", short),
]
res = pd.DataFrame(rows)
assert abs(res.loc[0, "pr_auc_logreg_12"] - 0.7547) < 1e-4, "La base ne redonne pas 0,7547"
print(res.to_string(index=False))
res.to_csv("reports/metrics/validation_robustness_v1.csv", index=False)
