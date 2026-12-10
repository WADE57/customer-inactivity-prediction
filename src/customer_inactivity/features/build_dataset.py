import duckdb
import pandas as pd

from customer_inactivity.features.build import make_dataset

TRAIN = [f"2010-{m:02d}-10" for m in range(6, 13)] + [f"2011-{m:02d}-10" for m in range(1, 4)]
VAL = ["2011-06-10"]
OUT = "data/processed/dataset_trainval.parquet"
EXPECTED = {"2010-06-10": (2626, 1322), "2011-03-10": (3336, 1929), "2011-06-10": (2638, 1336)}

parts = []
for split, dates in (("train", TRAIN), ("val", VAL)):
    for t in dates:
        d = make_dataset(t)
        d["split"] = split
        parts.append(d)
df = pd.concat(parts, ignore_index=True)

summary = df.groupby("T").agg(split=("split", "first"), eligibles=("customer_id", "size"),
                              inactifs_h90=("inactive_h90", "sum"),
                              pct_h90=("inactive_h90", lambda s: round(100 * s.mean(), 1)))
print(summary.to_string())
print("\nLignes :", len(df), "| colonnes :", len(df.columns))
print("Valeurs manquantes :", int(df.isna().sum().sum()))

for t, (n, k) in EXPECTED.items():
    row = summary.loc[pd.Timestamp(t)]
    assert (row["eligibles"], row["inactifs_h90"]) == (n, k), f"{t} : {row.to_dict()}"
assert df.isna().sum().sum() == 0
assert df["T"].max() == pd.Timestamp("2011-06-10"), "Le test ne doit pas être construit"

con = duckdb.connect()
con.register("df", df)
con.execute(f"COPY df TO '{OUT}' (FORMAT PARQUET)")
con.close()
print("Contrôles OK ->", OUT)
