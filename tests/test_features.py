import duckdb
import pandas as pd
from pandas.testing import assert_frame_equal

from customer_inactivity.features.build import features_at, make_dataset

T = "2011-01-10"
COLS = ["customer_id", "Invoice", "StockCode", "InvoiceDate", "line_amount"]

HISTORY = [
    (1, "A0", "P1", "2010-11-01 10:00", 50.0),
    (1, "A1", "P2", "2010-12-20 10:00", 100.0),
    (2, "Z1", "P1", "2010-06-01 10:00", 70.0),   # plus de 180 jours avant T
    (3, "B1", "P1", "2010-12-01 10:00", 40.0),
]
FUTURE = [
    (1, "A2", "P1", "2011-01-10 00:00", 10.0),   # exactement à T : futur
    (1, "A3", "P3", "2011-03-01 10:00", 10.0),
    (3, "B2", "P1", "2011-05-01 10:00", 10.0),   # T + 111 jours
]
RETURNS = [
    (1, "C1", "P2", "2010-12-22 10:00", -30.0),
    (1, "C2", "P2", "2011-02-01 10:00", -20.0),  # après T : ne doit pas compter
]


def write(path, rows):
    df = pd.DataFrame(rows, columns=COLS)
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    con = duckdb.connect()
    con.register("tmp", df)
    con.execute(f"COPY tmp TO '{path}' (FORMAT PARQUET)")
    con.close()
    return str(path)


def files(tmp_path):
    base = write(tmp_path / "base.parquet", HISTORY)
    full = write(tmp_path / "full.parquet", HISTORY + FUTURE)
    ret = write(tmp_path / "ret.parquet", RETURNS)
    return base, full, ret


def test_eligibility_uses_180_day_lookback(tmp_path):
    base, full, ret = files(tmp_path)
    assert set(features_at(T, full, ret)["customer_id"]) == {1, 3}


def test_features_ignore_future_purchases(tmp_path):
    base, full, ret = files(tmp_path)
    a = features_at(T, base, ret).sort_values("customer_id").reset_index(drop=True)
    b = features_at(T, full, ret).sort_values("customer_id").reset_index(drop=True)
    assert_frame_equal(a, b)


def test_feature_values(tmp_path):
    _, full, ret = files(tmp_path)
    f = features_at(T, full, ret).set_index("customer_id")
    assert f.loc[1, "recency_days"] == 21
    assert f.loc[1, "n_invoices_total"] == 2
    assert f.loc[1, "spend_180d"] == 150.0
    assert f.loc[1, "n_returns_180d"] == 1
    assert f.loc[1, "return_amount_180d"] == 30.0
    assert f.loc[3, "n_returns_180d"] == 0


def test_labels(tmp_path):
    _, full, ret = files(tmp_path)
    d = make_dataset(T, full, ret).set_index("customer_id")
    assert d.loc[1, ["inactive_h60", "inactive_h90", "inactive_h180"]].tolist() == [0, 0, 0]
    assert d.loc[3, ["inactive_h60", "inactive_h90", "inactive_h180"]].tolist() == [1, 1, 0]
