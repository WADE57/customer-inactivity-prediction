"""Score d'un client avec le modèle V1, sans scikit-learn : numpy seul, pour l'application en ligne."""
import json
from pathlib import Path

import numpy as np


def load_model(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def complete(values):
    """Ajoute avg_basket_180d, qui est par construction spend_180d / n_invoices_180d (voir sql/features.sql)."""
    out = dict(values)
    out["avg_basket_180d"] = out["spend_180d"] / out["n_invoices_180d"]
    return out


def score(model, values):
    """Probabilité d'inactivité à 90 jours, non calibrée : seul le classement est exploitable."""
    x = np.array([values[f] for f in model["features"]], dtype=float)
    z = (np.log1p(x) - np.array(model["mean"])) / np.array(model["scale"])
    return float(1 / (1 + np.exp(-(z @ np.array(model["coef"]) + model["intercept"]))))


def percentile(model, p):
    """Part (entre 0 et 1) des clients de référence dont le score est inférieur à p."""
    q = np.array(model["reference_quantiles"])
    return float(np.interp(p, q, np.linspace(0, 1, len(q))))


def check_inputs(v):
    """Incohérences d'un client éligible. Liste vide si les valeurs sont possibles."""
    errs = []
    if v["n_invoices_180d"] < 1:
        errs.append("Un client éligible a au moins une facture dans les 180 derniers jours.")
    if not v["n_invoices_30d"] <= v["n_invoices_90d"] <= v["n_invoices_180d"] <= v["n_invoices_total"]:
        errs.append("Les nombres de factures doivent vérifier : 30 j ≤ 90 j ≤ 180 j ≤ total.")
    if not 0 <= v["spend_90d"] <= v["spend_180d"]:
        errs.append("Les montants doivent vérifier : 0 ≤ montant 90 j ≤ montant 180 j.")
    if not 0 <= v["recency_days"] <= 180:
        errs.append("La récence d'un client éligible est comprise entre 0 et 180 jours.")
    if v["recency_days"] > v["tenure_days"]:
        errs.append("L'ancienneté ne peut pas être inférieure à la récence.")
    if v["n_products_180d"] < 1:
        errs.append("Un client éligible a acheté au moins un produit dans les 180 derniers jours.")
    if v["n_returns_180d"] < 0 or v["return_amount_180d"] < 0:
        errs.append("Les retours ne peuvent pas être négatifs.")
    return errs
