import numpy as np
import pandas as pd

from customer_inactivity.models.export_model import export
from customer_inactivity.models.save_model import FEATURES, make_model
from customer_inactivity.scoring import check_inputs, complete, load_model, percentile, score

OK = {"recency_days": 20, "tenure_days": 300, "n_invoices_total": 8, "n_invoices_30d": 1, "n_invoices_90d": 3,
      "n_invoices_180d": 5, "spend_90d": 400.0, "spend_180d": 900.0, "n_products_180d": 30,
      "n_returns_180d": 0, "return_amount_180d": 0.0}


def _fitted():
    rng = np.random.default_rng(0)
    X = pd.DataFrame(rng.integers(1, 500, (400, len(FEATURES))), columns=FEATURES)
    y = (X["recency_days"] + rng.integers(0, 200, 400) > 350).astype(int)
    model = make_model().fit(X, y)
    return X, model


def test_scoring_without_sklearn_matches_sklearn(tmp_path):
    X, model = _fitted()
    ref = model.predict_proba(X)[:, 1]
    path = tmp_path / "m.json"
    import json
    path.write_text(json.dumps(export(model, ref)), encoding="utf-8")
    payload = load_model(path)
    got = np.array([score(payload, r) for r in X.to_dict("records")])
    assert np.abs(got - ref).max() < 1e-9


def test_percentile_is_monotone_and_bounded():
    X, model = _fitted()
    ref = model.predict_proba(X)[:, 1]
    payload = export(model, ref)
    assert percentile(payload, ref.min() - 1) == 0.0
    assert percentile(payload, ref.max() + 1) == 1.0
    assert percentile(payload, np.median(ref)) < percentile(payload, np.quantile(ref, 0.9))
    assert abs(percentile(payload, np.median(ref)) - 0.5) < 0.02


def test_complete_adds_average_basket():
    assert complete(OK)["avg_basket_180d"] == 900.0 / 5


def test_check_inputs():
    assert check_inputs(OK) == []
    assert check_inputs({**OK, "n_invoices_90d": 0})
    assert check_inputs({**OK, "spend_90d": 1000.0})
    assert check_inputs({**OK, "recency_days": 400, "tenure_days": 500})
    assert check_inputs({**OK, "recency_days": 400})
    assert check_inputs({**OK, "n_invoices_180d": 0, "n_invoices_90d": 0, "n_invoices_30d": 0})
