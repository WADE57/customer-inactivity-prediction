import duckdb
import pandas as pd

PURCHASES = "data/processed/purchases_valid.parquet"
RETURNS = "data/processed/returns.parquet"
HORIZONS = (60, 90, 180)


def _date(T):
    return pd.Timestamp(T).strftime("%Y-%m-%d")


def features_at(T, purchases=PURCHASES, returns=RETURNS):
    """Variables d'un client éligible à la date T.
    N'utilise que des achats et retours strictement antérieurs à T.
    Éligible = au moins une facture valide dans les 180 jours avant T."""
    ts = f"TIMESTAMP '{_date(T)}'"
    sql = f"""
    WITH hist AS (
        SELECT customer_id, Invoice, StockCode, InvoiceDate, line_amount
        FROM '{purchases}' WHERE InvoiceDate < {ts}),
    inv AS (
        SELECT customer_id, Invoice, MIN(InvoiceDate) AS d, SUM(line_amount) AS amt
        FROM hist GROUP BY customer_id, Invoice),
    agg AS (
        SELECT customer_id,
            date_diff('day', MAX(d), {ts}) AS recency_days,
            date_diff('day', MIN(d), {ts}) AS tenure_days,
            COUNT(*) AS n_invoices_total,
            COUNT(*) FILTER (WHERE d >= {ts} - INTERVAL 30 DAY) AS n_invoices_30d,
            COUNT(*) FILTER (WHERE d >= {ts} - INTERVAL 90 DAY) AS n_invoices_90d,
            COUNT(*) FILTER (WHERE d >= {ts} - INTERVAL 180 DAY) AS n_invoices_180d,
            COALESCE(SUM(amt) FILTER (WHERE d >= {ts} - INTERVAL 90 DAY), 0) AS spend_90d,
            COALESCE(SUM(amt) FILTER (WHERE d >= {ts} - INTERVAL 180 DAY), 0) AS spend_180d,
            AVG(amt) FILTER (WHERE d >= {ts} - INTERVAL 180 DAY) AS avg_basket_180d
        FROM inv GROUP BY customer_id
        HAVING COUNT(*) FILTER (WHERE d >= {ts} - INTERVAL 180 DAY) > 0),
    prod AS (
        SELECT customer_id, COUNT(DISTINCT StockCode) AS n_products_180d
        FROM hist WHERE InvoiceDate >= {ts} - INTERVAL 180 DAY GROUP BY customer_id),
    ret AS (
        SELECT customer_id, COUNT(DISTINCT Invoice) AS n_returns_180d,
               -SUM(line_amount) AS return_amount_180d
        FROM '{returns}'
        WHERE InvoiceDate < {ts} AND InvoiceDate >= {ts} - INTERVAL 180 DAY
        GROUP BY customer_id)
    SELECT a.*, p.n_products_180d,
           COALESCE(r.n_returns_180d, 0) AS n_returns_180d,
           COALESCE(r.return_amount_180d, 0) AS return_amount_180d
    FROM agg a
    JOIN prod p USING (customer_id)
    LEFT JOIN ret r USING (customer_id)
    ORDER BY customer_id
    """
    return duckdb.sql(sql).df()


def labels_at(T, purchases=PURCHASES):
    """Étiquettes : indique si le client a acheté dans [T, T+h). Séparées des variables."""
    ts = f"TIMESTAMP '{_date(T)}'"
    cols = ", ".join(
        f"(BOOL_OR(InvoiceDate < {ts} + INTERVAL {h} DAY))::INT AS active_h{h}"
        for h in HORIZONS)
    sql = f"""
    SELECT customer_id, {cols}
    FROM '{purchases}'
    WHERE InvoiceDate >= {ts} AND InvoiceDate < {ts} + INTERVAL {max(HORIZONS)} DAY
    GROUP BY customer_id
    """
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
