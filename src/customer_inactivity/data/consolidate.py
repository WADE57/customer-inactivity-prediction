from pathlib import Path

import duckdb

IN = Path("data/interim/transactions_raw.parquet")
OUT = Path("data/interim/transactions_consolidated.parquet")

con = duckdb.connect()
con.execute(f"""
    COPY (
        SELECT * FROM '{IN}'
        WHERE NOT (source_sheet = 'Year 2009-2010'
                   AND InvoiceDate >= '2010-12-01')
    ) TO '{OUT}' (FORMAT PARQUET)
""")

n = con.execute(f"SELECT COUNT(*) FROM '{OUT}'").fetchone()[0]
shared = con.execute(f"""
    SELECT COUNT(*) FROM (
        SELECT Invoice FROM '{OUT}' GROUP BY Invoice
        HAVING COUNT(DISTINCT source_sheet) > 1
    )
""").fetchone()[0]
bounds = con.execute(f"""
    SELECT source_sheet, MIN(InvoiceDate), MAX(InvoiceDate)
    FROM '{OUT}' GROUP BY source_sheet ORDER BY source_sheet
""").fetchall()

print("Lignes consolidées :", n)
print("Factures présentes dans les deux feuilles :", shared)
for row in bounds:
    print(row)

assert n == 1_044_848, f"Attendu 1 044 848 lignes, obtenu {n}"
assert shared == 0, "Des factures sont encore présentes dans les deux feuilles"
print("Contrôles OK")
con.close()
