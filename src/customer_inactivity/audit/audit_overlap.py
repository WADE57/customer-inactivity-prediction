import duckdb

con = duckdb.connect()
con.execute(
    "CREATE VIEW t AS SELECT * FROM 'data/interim/transactions_raw.parquet'"
)

def show(title, sql):
    print(f"\n=== {title} ===")
    print(con.execute(sql).df().to_string(index=False))

show("Lignes par feuille dans la période commune (2010-12-01 à 2010-12-09)", """
    SELECT source_sheet, COUNT(*) AS lignes, COUNT(DISTINCT Invoice) AS factures
    FROM t
    WHERE InvoiceDate >= '2010-12-01' AND InvoiceDate < '2010-12-10'
    GROUP BY source_sheet ORDER BY source_sheet
""")

show("Factures présentes dans les deux feuilles", """
    SELECT COUNT(*) AS factures_communes FROM (
        SELECT Invoice FROM t GROUP BY Invoice
        HAVING COUNT(DISTINCT source_sheet) > 1
    )
""")

show("Lignes strictement identiques entre feuilles (hors source_sheet)", """
    SELECT COUNT(*) AS groupes_dupliques_entre_feuilles FROM (
        SELECT Invoice, StockCode, Description, Quantity, InvoiceDate,
               Price, "Customer ID", Country
        FROM t
        GROUP BY ALL
        HAVING COUNT(DISTINCT source_sheet) > 1
    )
""")

show("Lignes strictement identiques au sein d'une même feuille", """
    SELECT source_sheet, SUM(n - 1) AS lignes_en_trop FROM (
        SELECT source_sheet, COUNT(*) AS n FROM t GROUP BY ALL
        HAVING COUNT(*) > 1
    ) GROUP BY source_sheet ORDER BY source_sheet
""")

con.close()
