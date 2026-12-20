from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

DATA = "data/processed/dataset_trainval.parquet"
OUT = Path("models/logreg_v1.joblib")
COEF_CSV = "reports/metrics/coefficients_v1.csv"
TARGET = "inactive_h90"
FEATURES = ["recency_days", "tenure_days", "n_invoices_total", "n_invoices_30d",
            "n_invoices_90d", "n_invoices_180d", "spend_90d", "spend_180d",
            "avg_basket_180d", "n_products_180d", "n_returns_180d", "return_amount_180d"]
PR_AUC_VAL = 0.7547  # validation_v1.csv, modèle logreg_12


def make_model():
    return make_pipeline(FunctionTransformer(np.log1p), StandardScaler(), LogisticRegression(max_iter=1000))


def save(model, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": FEATURES, "target": TARGET,
                 "sklearn_version": sklearn.__version__,
                 "trained_on": "train : T mensuels du 2010-06-10 au 2011-03-10"}, path)


def load(path):
    return joblib.load(path)


if __name__ == "__main__":
    df = pd.read_parquet(DATA)
    train, val = df[df.split == "train"], df[df.split == "val"]
    assert train["T"].max() <= pd.Timestamp("2011-03-10"), "Seules les dates d'entraînement sont permises"
    model = make_model().fit(train[FEATURES], train[TARGET])

    # Contrôles : le modèle sauvegardé est bien le modèle V1 déjà évalué (sans toucher au test).
    pr = average_precision_score(val[TARGET], model.predict_proba(val[FEATURES])[:, 1])
    assert abs(pr - PR_AUC_VAL) < 1e-4, f"PR-AUC validation {pr:.4f} au lieu de {PR_AUC_VAL}"
    ref = pd.read_csv(COEF_CSV).set_index("variable")["coef"]
    assert np.allclose(model[-1].coef_[0], ref.loc[FEATURES].values, atol=1e-4), "Coefficients différents de coefficients_v1.csv"

    save(model, OUT)
    back = load(OUT)["model"]
    assert np.allclose(back.predict_proba(val[FEATURES]), model.predict_proba(val[FEATURES]))
    print(f"PR-AUC validation : {pr:.4f} (attendu {PR_AUC_VAL})")
    print("Coefficients identiques à", COEF_CSV)
    print("Modèle écrit :", OUT)
