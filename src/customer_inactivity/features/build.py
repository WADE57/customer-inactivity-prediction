from pathlib import Path

import duckdb
import pandas as pd

PURCHASES = "data/processed/purchases_valid.parquet"
RETURNS = "data/processed/returns.parquet"
HORIZONS = (60, 90, 180)
SQL_DIR = Path(__file__).resolve().parents[3] / "sql"


def _date(T):
    return pd.Timestamp(T).strftime("%Y-%m-%d")


def _sql(name, **params):
    """Charge sql/<name>.sql et remplace les paramètres {nom}."""
    return (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8").format(**params)


def features_at(T, purchases=PURCHASES, returns=RETURNS):
    """Variables d'un client éligible à la date T.
    N'utilise que des achats et retours strictement antérieurs à T.
    Éligible = au moins une facture valide dans les 180 jours avant T."""
    ts = f"TIMESTAMP '{_date(T)}'"
    sql = _sql("features", ts=ts, purchases=purchases, returns=returns)
    return duckdb.sql(sql).df()


def labels_at(T, purchases=PURCHASES):
    """Étiquettes : indique si le client a acheté dans [T, T+h). Séparées des variables."""
    ts = f"TIMESTAMP '{_date(T)}'"
    cols = ", ".join(
        f"(BOOL_OR(InvoiceDate < {ts} + INTERVAL {h} DAY))::INT AS active_h{h}"
        for h in HORIZONS)
    sql = _sql("labels", cols=cols, ts=ts, max_h=max(HORIZONS), purchases=purchases)
    return duckdb.sql(sql).df()


def make_dataset(T, purchases=PURCHASES, returns=RETURNS):
    f = features_at(T, purchases, returns)
    lab = labels_at(T, purchases)
    df = f.merge(lab, on="customer_id", how="left")
    for h in HORIZONS:
        df[f"inactive_h{h}"] = 1 - df[f"active_h{h}"].fillna(0).astype(int)
        df = df.drop(columns=f"active_h{h}")
    df.insert(1, "T", pd.Timestamp(T))
    return df
