import duckdb

con = duckdb.connect()
con.execute("CREATE VIEW t AS SELECT * FROM 'data/interim/transactions_raw.parquet'")

COLS = 'Invoice, StockCode, Description, Quantity, InvoiceDate, Price, "Customer ID", Country'

def show(title, sql):
    print(f"\n=== {title} ===")
    print(con.execute(sql).df().to_string(index=False))

show("Doublons internes : répartition par taille de répétition (feuille 2010-2011)", f"""
    SELECT n AS nb_occurrences, COUNT(*) AS groupes FROM (
        SELECT {COLS}, COUNT(*) AS n FROM t
        WHERE source_sheet = 'Year 2010-2011' GROUP BY ALL HAVING COUNT(*) > 1
    ) GROUP BY n ORDER BY n
""")

show("Doublons internes : annulations, ventes, clients manquants (feuille 2010-2011)", f"""
    SELECT
      CASE WHEN Invoice LIKE 'C%' THEN 'annulation' ELSE 'vente' END AS type,
      CASE WHEN "Customer ID" IS NULL THEN 'client manquant' ELSE 'client connu' END AS client,
      SUM(n - 1) AS lignes_en_trop
    FROM (
        SELECT {COLS}, COUNT(*) AS n FROM t
        WHERE source_sheet = 'Year 2010-2011' GROUP BY ALL HAVING COUNT(*) > 1
    ) GROUP BY ALL ORDER BY ALL
""")

show("Exemples de doublons internes (feuille 2010-2011)", f"""
    SELECT {COLS}, COUNT(*) AS n FROM t
    WHERE source_sheet = 'Year 2010-2011'
    GROUP BY ALL HAVING COUNT(*) > 1
    ORDER BY n DESC, Invoice LIMIT 10
""")

con.close()
