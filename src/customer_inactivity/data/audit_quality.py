import duckdb

con = duckdb.connect()
con.execute(
    "CREATE VIEW t AS SELECT * FROM 'data/interim/transactions_consolidated.parquet'"
)

def show(title, sql):
    print(f"\n=== {title} ===")
    print(con.execute(sql).df().to_string(index=False))

show("Valeurs manquantes par colonne", """
    SELECT
      COUNT(*) AS lignes,
      COUNT(*) - COUNT(Description) AS description_manquante,
      COUNT(*) - COUNT("Customer ID") AS client_manquant,
      ROUND(100.0 * (COUNT(*) - COUNT("Customer ID")) / COUNT(*), 2) AS pct_client_manquant
    FROM t
""")

show("Types de lignes (annulation, quantité, prix)", """
    SELECT
      CASE WHEN Invoice LIKE 'C%' THEN 'annulation' ELSE 'facture' END AS type_facture,
      CASE WHEN Quantity < 0 THEN 'quantite_negative'
           WHEN Quantity = 0 THEN 'quantite_nulle'
           ELSE 'quantite_positive' END AS quantite,
      CASE WHEN Price < 0 THEN 'prix_negatif'
           WHEN Price = 0 THEN 'prix_nul'
           ELSE 'prix_positif' END AS prix,
      COUNT(*) AS lignes
    FROM t GROUP BY ALL ORDER BY lignes DESC
""")

show("Codes produit qui ne sont probablement pas des produits", """
    SELECT StockCode, MIN(Description) AS exemple_description,
           COUNT(*) AS lignes, COUNT(DISTINCT Invoice) AS factures
    FROM t
    WHERE NOT regexp_matches(StockCode, '^[0-9]{5}')
    GROUP BY StockCode ORDER BY lignes DESC LIMIT 25
""")

show("Formats de numéro de facture", """
    SELECT CASE WHEN regexp_matches(Invoice, '^[0-9]{6}$') THEN '6 chiffres'
                WHEN regexp_matches(Invoice, '^C[0-9]{6}$') THEN 'C + 6 chiffres'
                ELSE 'autre' END AS format, COUNT(*) AS lignes
    FROM t GROUP BY ALL ORDER BY lignes DESC
""")

show("Clients : connus, manquants, et part des factures", """
    SELECT COUNT(DISTINCT "Customer ID") AS clients_distincts,
           COUNT(DISTINCT Invoice) AS factures,
           COUNT(DISTINCT CASE WHEN "Customer ID" IS NULL THEN Invoice END)
             AS factures_sans_client
    FROM t
""")

con.close()
