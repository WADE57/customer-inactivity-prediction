import duckdb

con = duckdb.connect()
con.execute(
    "CREATE VIEW t AS SELECT * FROM 'data/interim/transactions_raw.parquet'"
)

COLS = 'Invoice, StockCode, Description, Quantity, InvoiceDate, Price, "Customer ID", Country'
PERIOD = "InvoiceDate >= '2010-12-01' AND InvoiceDate < '2010-12-10'"

def show(title, sql):
    print(f"\n=== {title} ===")
    print(con.execute(sql).df().to_string(index=False))

show("Lignes de la feuille 1 absentes de la feuille 2 (période commune, répétitions comprises)", f"""
    SELECT COUNT(*) AS lignes FROM (
        SELECT {COLS} FROM t WHERE source_sheet = 'Year 2009-2010' AND {PERIOD}
        EXCEPT ALL
        SELECT {COLS} FROM t WHERE source_sheet = 'Year 2010-2011' AND {PERIOD}
    )
""")

show("Lignes de la feuille 2 absentes de la feuille 1 (période commune, répétitions comprises)", f"""
    SELECT COUNT(*) AS lignes FROM (
        SELECT {COLS} FROM t WHERE source_sheet = 'Year 2010-2011' AND {PERIOD}
        EXCEPT ALL
        SELECT {COLS} FROM t WHERE source_sheet = 'Year 2009-2010' AND {PERIOD}
    )
""")

show("Lignes répétées au sein d'une même feuille (toutes colonnes identiques)", f"""
    SELECT source_sheet, COUNT(*) AS groupes_repetes, SUM(n - 1) AS lignes_en_trop
    FROM (
        SELECT source_sheet, {COLS}, COUNT(*) AS n
        FROM t GROUP BY ALL HAVING COUNT(*) > 1
    )
    GROUP BY source_sheet ORDER BY source_sheet
""")

show("Lignes répétées au sein d'une même feuille, période commune uniquement", f"""
    SELECT source_sheet, SUM(n - 1) AS lignes_en_trop
    FROM (
        SELECT source_sheet, {COLS}, COUNT(*) AS n
        FROM t WHERE {PERIOD} GROUP BY ALL HAVING COUNT(*) > 1
    )
    GROUP BY source_sheet ORDER BY source_sheet
""")

con.close()
