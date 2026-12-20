import numpy as np
import pandas as pd

from customer_inactivity.models.save_model import FEATURES, load, make_model, save


def test_model_roundtrip(tmp_path):
    rng = np.random.default_rng(0)
    X = pd.DataFrame(rng.integers(0, 500, (300, len(FEATURES))), columns=FEATURES)
    y = (X["recency_days"] + rng.integers(0, 200, 300) > 350).astype(int)
    model = make_model().fit(X, y)
    save(model, tmp_path / "m.joblib")
    saved = load(tmp_path / "m.joblib")
    assert saved["features"] == FEATURES
    assert np.allclose(saved["model"].predict_proba(X), model.predict_proba(X))
