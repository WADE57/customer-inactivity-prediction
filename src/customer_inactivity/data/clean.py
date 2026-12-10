from pathlib import Path

import duckdb

IN = Path("data/interim/transactions_consolidated.parquet")
OUT_PURCHASES = Path("data/processed/purchases_valid.parquet")
OUT_RETURNS = Path("data/processed/returns.parquet")
OUT_PURCHASES.parent.mkdir(parents=True, exist_ok=True)

NON_PRODUCT_CODES = [
    "POST", "DOT", "M", "m", "C2", "C3", "D", "S", "BANK CHARGES", "ADJUST",
    "ADJUST2", "AMAZONFEE", "CRUK", "TEST001", "TEST002", "B", "GIFT",
]
codes_sql = ", ".join(f"'{c}'" for c in NON_PRODUCT_CODES)

PRODUCT = f"""TRIM(StockCode) NOT IN ({codes_sql})
    AND TRIM(StockCode) NOT LIKE 'gift\\_%' ESCAPE '\\'"""
VALID = f"""\"Customer ID\" IS NOT NULL AND Invoice NOT LIKE 'C%'
    AND Quantity > 0 AND Price > 0 AND {PRODUCT}"""
RETURNS = f"""\"Customer ID\" IS NOT NULL AND Invoice LIKE 'C%'
    AND Quantity < 0 AND Price > 0 AND {PRODUCT}"""

COLUMNS = """Invoice, StockCode, Description, Quantity, InvoiceDate, Price,
    CAST("Customer ID" AS BIGINT) AS customer_id, Country, source_sheet,
    Quantity * Price AS line_amount"""

con = duckdb.connect()
con.execute(f"COPY (SELECT {COLUMNS} FROM '{IN}' WHERE {VALID}) "
            f"TO '{OUT_PURCHASES}' (FORMAT PARQUET)")
con.execute(f"COPY (SELECT {COLUMNS} FROM '{IN}' WHERE {RETURNS}) "
            f"TO '{OUT_RETURNS}' (FORMAT PARQUET)")

n_lines, n_inv, n_cust = con.execute(
    f"SELECT COUNT(*), COUNT(DISTINCT Invoice), COUNT(DISTINCT customer_id) "
    f"FROM '{OUT_PURCHASES}'").fetchone()
bad = con.execute(
    f"SELECT COUNT(*) FROM '{OUT_PURCHASES}' WHERE customer_id IS NULL "
    f"OR Invoice LIKE 'C%' OR Quantity <= 0 OR Price <= 0").fetchone()[0]
n_ret, n_ret_cust = con.execute(
    f"SELECT COUNT(*), COUNT(DISTINCT customer_id) FROM '{OUT_RETURNS}'").fetchone()
period = con.execute(
    f"SELECT MIN(InvoiceDate), MAX(InvoiceDate) FROM '{OUT_PURCHASES}'").fetchone()

print("Achats valides : lignes", n_lines, "| factures", n_inv, "| clients", n_cust)
print("Période des achats valides :", period)
print("Retours : lignes", n_ret, "| clients", n_ret_cust)
print("Lignes invalides dans les achats :", bad)

assert bad == 0, "Des lignes invalides subsistent"
assert 788_205 <= n_lines <= 788_210, f"Lignes hors bornes : {n_lines}"
assert 36_593 <= n_inv <= 36_598, f"Factures hors bornes : {n_inv}"
assert 5_848 <= n_cust <= 5_852, f"Clients hors bornes : {n_cust}"
print("Contrôles OK")
con.close()
