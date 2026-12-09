from pathlib import Path

import duckdb
import pandas as pd

RAW = Path("data/raw/online_retail_II.xlsx")
OUT = Path("data/interim/transactions_raw.parquet")
OUT.parent.mkdir(parents=True, exist_ok=True)

sheets = pd.read_excel(
    RAW,
    sheet_name=None,
    dtype={"Invoice": str, "StockCode": str},
)

for name, sheet in sheets.items():
    print(f"\nFeuille : {name}")
    print("Dimensions :", sheet.shape)
    print("Date minimale :", sheet["InvoiceDate"].min())
    print("Date maximale :", sheet["InvoiceDate"].max())
    sheet["source_sheet"] = name

df = pd.concat(sheets.values(), ignore_index=True)

print("\nDimensions totales :", df.shape)
print("\nColonnes :", list(df.columns))
print("\nTypes :")
print(df.dtypes)

con = duckdb.connect()
con.register("transactions", df)
con.execute(f"COPY transactions TO '{OUT}' (FORMAT PARQUET)")
con.close()

print("\nFichier écrit :", OUT)
print("Taille du Parquet :", round(OUT.stat().st_size / 1024**2, 2), "Mio")
