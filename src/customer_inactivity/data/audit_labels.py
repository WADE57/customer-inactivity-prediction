import duckdb
import pandas as pd

con = duckdb.connect()
con.execute("CREATE VIEW p AS SELECT customer_id, InvoiceDate "
            "FROM 'data/processed/purchases_valid.parquet'")

DATES = [f"2010-{m:02d}-10" for m in range(3, 13)] + \
        [f"2011-{m:02d}-10" for m in range(1, 4)] + ["2011-06-10"]

for h in (60, 90, 180):
    print(f"\n=== Horizon {h} jours ===")
    rows = []
    for t in DATES:
        rows.append(con.execute(f"""
            WITH el AS (SELECT DISTINCT customer_id FROM p
                        WHERE InvoiceDate < TIMESTAMP '{t}'),
                 act AS (SELECT DISTINCT customer_id FROM p
                         WHERE InvoiceDate >= TIMESTAMP '{t}'
                           AND InvoiceDate < TIMESTAMP '{t}' + INTERVAL {h} DAY)
            SELECT '{t}' AS T, COUNT(*) AS eligibles,
                   SUM((a.customer_id IS NULL)::INT) AS inactifs,
                   ROUND(100.0 * AVG((a.customer_id IS NULL)::INT), 1) AS pct_inactifs
            FROM el LEFT JOIN act a ON el.customer_id = a.customer_id
        """).df())
    print(pd.concat(rows).to_string(index=False))
con.close()
