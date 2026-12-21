import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from customer_inactivity.models.save_model import DATA, FEATURES, PR_AUC_VAL, TARGET, make_model
from customer_inactivity.scoring import check_inputs, complete, score

OUT = Path("app/model_v1.json")


def export(model, reference_scores):
    """Le modèle sous forme de nombres : moyenne et écart-type de log1p, coefficients, intercept."""
    scaler, clf = model[1], model[2]
    return {"version": "v1", "features": FEATURES,
            "mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
            "coef": clf.coef_[0].tolist(), "intercept": float(clf.intercept_[0]),
            "reference": "scores des clients de la validation (T = 2011-06-10)",
            "reference_quantiles": np.quantile(reference_scores, np.linspace(0, 1, 101)).round(6).tolist()}


if __name__ == "__main__":
    df = pd.read_parquet(DATA)
    train, val = df[df.split == "train"], df[df.split == "val"]
    assert train["T"].max() <= pd.Timestamp("2011-03-10"), "Seules les dates d'entraînement sont permises"
    model = make_model().fit(train[FEATURES], train[TARGET])
    proba = model.predict_proba(val[FEATURES])[:, 1]
    pr = average_precision_score(val[TARGET], proba)
    assert abs(pr - PR_AUC_VAL) < 1e-4, f"PR-AUC validation {pr:.4f} au lieu de {PR_AUC_VAL}"

    payload = export(model, proba)
    # Contrôles sur toutes les lignes entraînement et validation (le test n'est pas lu).
    rows = df[df.split.isin(["train", "val"])]
    manual = np.array([score(payload, r) for r in rows[FEATURES].to_dict("records")])
    gap = np.abs(manual - model.predict_proba(rows[FEATURES])[:, 1]).max()
    assert gap < 1e-9, f"Score sans scikit-learn différent de {gap:.2e}"
    inputs = rows.drop(columns="avg_basket_180d").to_dict("records")
    bad = sum(bool(check_inputs(r)) for r in inputs)
    assert bad == 0, f"{bad} clients réels violent les règles de saisie"
    basket = np.array([complete(r)["avg_basket_180d"] for r in inputs])
    assert np.allclose(basket, rows["avg_basket_180d"], rtol=1e-9), "avg_basket_180d n'est pas spend_180d / n_invoices_180d"

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    print(f"PR-AUC validation : {pr:.4f} (attendu {PR_AUC_VAL})")
    print(f"Écart maximal avec scikit-learn : {gap:.1e} sur {len(rows)} lignes")
    print(f"Règles de saisie respectées par les {len(rows)} lignes ; avg_basket_180d = spend_180d / n_invoices_180d")
    print("Modèle écrit :", OUT)
