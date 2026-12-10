import duckdb

con = duckdb.connect()
con.execute("CREATE VIEW t AS SELECT * FROM 'data/interim/transactions_consolidated.parquet'")


def show(title, sql):
    print(f"\n=== {title} ===")
    print(con.execute(sql).df().to_string(index=False))


show("Les 6 factures au format inhabituel", """
    SELECT Invoice, StockCode, Description, Quantity, Price, "Customer ID"
    FROM t
    WHERE NOT regexp_matches(Invoice, '^[0-9]{6}$')
      AND NOT regexp_matches(Invoice, '^C[0-9]{6}$')
""")

show("L'annulation à quantité positive", """
    SELECT * FROM t WHERE Invoice LIKE 'C%' AND Quantity > 0
""")

show("Lignes à prix nul : clients et descriptions", """
    SELECT Quantity < 0 AS qte_negative,
           "Customer ID" IS NULL AS client_manquant,
           Description IS NULL AS description_manquante,
           COUNT(*) AS lignes
    FROM t WHERE Price = 0 GROUP BY ALL ORDER BY lignes DESC
""")

show("Part des lignes valides parmi les clients identifiés", """
    SELECT COUNT(*) AS lignes_client_connu,
           SUM(CASE WHEN Invoice NOT LIKE 'C%' AND Quantity > 0 AND Price > 0
                    THEN 1 ELSE 0 END) AS lignes_achat_valide
    FROM t WHERE "Customer ID" IS NOT NULL
""")

show("Clients identifiés sans aucun achat valide", """
    SELECT COUNT(*) AS clients FROM (
        SELECT "Customer ID" FROM t WHERE "Customer ID" IS NOT NULL
        GROUP BY "Customer ID"
        HAVING SUM(CASE WHEN Invoice NOT LIKE 'C%' AND Quantity > 0 AND Price > 0
                        THEN 1 ELSE 0 END) = 0
    )
""")

con.close()
