import duckdb

con = duckdb.connect()
con.execute("CREATE VIEW t AS SELECT * FROM 'data/interim/transactions_consolidated.parquet'")

def show(title, sql):
    print(f"\n=== {title} ===")
    print(con.execute(sql).df().to_string(index=False))

NONPROD = ("'POST','DOT','M','m','C2','D','S','BANK CHARGES','ADJUST',"
           "'AMAZONFEE','CRUK','TEST001','B'")
VALID = (f"Invoice NOT LIKE 'C%' AND Quantity > 0 AND Price > 0 "
         f"AND StockCode NOT IN ({NONPROD}) AND StockCode NOT LIKE 'gift\\_%' ESCAPE '\\'")

show("Liste complète des codes hors format produit classique", """
    SELECT StockCode, MIN(Description) AS exemple, COUNT(*) AS lignes,
           COUNT(DISTINCT "Customer ID") AS clients
    FROM t
    WHERE NOT regexp_matches(StockCode, '^[0-9]{5}[A-Za-z]{0,2}$')
    GROUP BY StockCode ORDER BY lignes DESC
""")

show("Les 70 lignes à prix nul avec client connu (extrait)", """
    SELECT Invoice, StockCode, Description, Quantity, InvoiceDate, "Customer ID"
    FROM t WHERE Price = 0 AND "Customer ID" IS NOT NULL
    ORDER BY InvoiceDate LIMIT 20
""")

show("Pourquoi les 64 clients n'ont aucun achat de base valide", """
    SELECT CASE WHEN Invoice LIKE 'C%' THEN 'annulation'
                WHEN Price = 0 THEN 'prix_nul'
                WHEN Quantity < 0 THEN 'quantite_negative'
                ELSE 'autre' END AS categorie,
           COUNT(*) AS lignes, COUNT(DISTINCT "Customer ID") AS clients
    FROM t
    WHERE "Customer ID" IN (
        SELECT "Customer ID" FROM t WHERE "Customer ID" IS NOT NULL
        GROUP BY "Customer ID"
        HAVING SUM(CASE WHEN Invoice NOT LIKE 'C%' AND Quantity > 0 AND Price > 0
                        THEN 1 ELSE 0 END) = 0)
    GROUP BY 1 ORDER BY lignes DESC
""")

show("Règle complète (avec liste de non-produits)", f"""
    SELECT COUNT(*) AS lignes_client_connu,
           SUM(CASE WHEN {VALID} THEN 1 ELSE 0 END) AS lignes_valides,
           COUNT(DISTINCT CASE WHEN {VALID} THEN Invoice END) AS factures_valides,
           COUNT(DISTINCT "Customer ID") AS clients_total
    FROM t WHERE "Customer ID" IS NOT NULL
""")

show("Clients sans aucun achat valide (règle complète)", f"""
    SELECT COUNT(*) AS clients FROM (
        SELECT "Customer ID" FROM t WHERE "Customer ID" IS NOT NULL
        GROUP BY "Customer ID"
        HAVING SUM(CASE WHEN {VALID} THEN 1 ELSE 0 END) = 0)
""")

con.close()
