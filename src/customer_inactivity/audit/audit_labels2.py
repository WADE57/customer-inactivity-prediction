import duckdb
import pandas as pd

con = duckdb.connect()
con.execute("CREATE VIEW p AS SELECT customer_id, InvoiceDate "
            "FROM 'data/processed/purchases_valid.parquet'")

DATES = [f"2010-{m:02d}-10" for m in range(3, 13)] + \
        [f"2011-{m:02d}-10" for m in range(1, 4)] + ["2011-06-10"]
H = 90

for lookback in (None, 365, 180):
    label = "tous les clients ayant déjà acheté" if lookback is None \
        else f"achat dans les {lookback} jours avant T"
    print(f"\n=== Éligibilité : {label} (horizon {H} jours) ===")
    rows = []
    for t in DATES:
        cond = "" if lookback is None else \
            f"AND InvoiceDate >= TIMESTAMP '{t}' - INTERVAL {lookback} DAY"
        rows.append(con.execute(f"""
            WITH el AS (SELECT DISTINCT customer_id FROM p
                        WHERE InvoiceDate < TIMESTAMP '{t}' {cond}),
                 act AS (SELECT DISTINCT customer_id FROM p
                         WHERE InvoiceDate >= TIMESTAMP '{t}'
                           AND InvoiceDate < TIMESTAMP '{t}' + INTERVAL {H} DAY)
            SELECT '{t}' AS T, COUNT(*) AS eligibles,
                   SUM((a.customer_id IS NULL)::INT) AS inactifs,
                   ROUND(100.0 * AVG((a.customer_id IS NULL)::INT), 1) AS pct_inactifs
            FROM el LEFT JOIN act a ON el.customer_id = a.customer_id
        """).df())
    print(pd.concat(rows).to_string(index=False))
con.close()
