import duckdb

con = duckdb.connect()
con.execute("""
    CREATE VIEW d AS
    SELECT DISTINCT customer_id, CAST(InvoiceDate AS DATE) AS jour
    FROM 'data/processed/purchases_valid.parquet'
""")
print(con.execute("""
    WITH g AS (
        SELECT customer_id,
               date_diff('day', LAG(jour) OVER (PARTITION BY customer_id ORDER BY jour), jour) AS ecart
        FROM d)
    SELECT COUNT(*) AS ecarts,
           quantile_cont(ecart, [0.5, 0.75, 0.9, 0.95]) AS q50_75_90_95,
           ROUND(100.0 * AVG((ecart > 90)::INT), 1) AS pct_ecarts_sup_90j
    FROM g WHERE ecart IS NOT NULL
""").df().to_string(index=False))
con.close()
