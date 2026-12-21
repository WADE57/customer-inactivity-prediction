"""Application : niveau de risque d'inactivité d'un client, d'après le modèle V1 (saisie manuelle)."""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from customer_inactivity.scoring import check_inputs, complete, load_model, percentile, score  # noqa: E402

MODEL_PATH = Path(__file__).resolve().parent / "model_v1.json"


@st.cache_resource
def get_model():
    return load_model(MODEL_PATH)


def risk_level(rank):
    """Niveau de risque d'après le rang du client parmi les clients de référence (0 = le moins à risque, 1 = le plus)."""
    if rank >= 0.8:
        return "élevé", "Parmi les 20 % de clients les plus à risque."
    if rank >= 0.5:
        return "moyen", "Au-dessus de la médiane des clients, sans être parmi les 20 % les plus à risque."
    return "faible", "Dans la moitié des clients la moins à risque."


st.set_page_config(page_title="Risque d'inactivité client", page_icon="📉")
st.title("Risque d'inactivité d'un client")
st.write(
    "Estime si un client risque de **ne rien acheter dans les 90 jours** à venir, "
    "d'après ses 180 derniers jours d'activité. Modèle V1 : régression logistique sur 12 variables, "
    "entraînée sur Online Retail II (clients d'un détaillant en ligne britannique, 2009-2011)."
)

model = get_model()

with st.form("client"):
    st.subheader("Historique du client")
    c1, c2 = st.columns(2)
    with c1:
        recency_days = st.number_input("Jours depuis le dernier achat", 0, 180, 20, help="Entre 0 et 180 pour un client éligible.")
        tenure_days = st.number_input("Ancienneté (jours depuis le premier achat)", 0, 800, 300)
        n_invoices_total = st.number_input("Factures depuis le premier achat", 0, 1000, 8)
        n_invoices_30d = st.number_input("Factures, 30 derniers jours", 0, 1000, 1)
        n_invoices_90d = st.number_input("Factures, 90 derniers jours", 0, 1000, 3)
        n_invoices_180d = st.number_input("Factures, 180 derniers jours", 0, 1000, 5)
    with c2:
        spend_90d = st.number_input("Montant acheté, 90 derniers jours (£)", 0.0, 1_000_000.0, 400.0, step=50.0)
        spend_180d = st.number_input("Montant acheté, 180 derniers jours (£)", 0.0, 1_000_000.0, 900.0, step=50.0)
        n_products_180d = st.number_input("Produits distincts achetés, 180 derniers jours", 0, 5000, 30)
        n_returns_180d = st.number_input("Retours, 180 derniers jours", 0, 1000, 0)
        return_amount_180d = st.number_input("Montant retourné, 180 derniers jours (£)", 0.0, 1_000_000.0, 0.0, step=10.0)
    submitted = st.form_submit_button("Estimer le risque")

if submitted:
    values = {
        "recency_days": recency_days, "tenure_days": tenure_days, "n_invoices_total": n_invoices_total,
        "n_invoices_30d": n_invoices_30d, "n_invoices_90d": n_invoices_90d, "n_invoices_180d": n_invoices_180d,
        "spend_90d": spend_90d, "spend_180d": spend_180d, "n_products_180d": n_products_180d,
        "n_returns_180d": n_returns_180d, "return_amount_180d": return_amount_180d,
    }
    errors = check_inputs(values)
    if errors:
        st.error("Ces valeurs sont incohérentes :")
        for e in errors:
            st.write(f"- {e}")
    else:
        full = complete(values)
        rank = percentile(model, score(model, full))
        level, sentence = risk_level(rank)
        st.subheader(f"Niveau de risque : {level}")
        st.write(sentence)
        st.metric("Classement parmi les clients de référence", f"{rank:.0%}")
        st.caption(f"Panier moyen déduit : £{full['avg_basket_180d']:.2f}")

with st.expander("Comment lire ce résultat"):
    st.markdown(
        "- Le niveau vient du **rang** du client parmi 2 638 clients de référence (validation, 10 juin 2011), "
        "pas d'une probabilité : le modèle classe correctement mais ses probabilités ne sont pas calibrées.\n"
        "- Sur le jeu de test (9 septembre 2011), parmi les 20 % de clients classés les plus à risque, "
        "68 % ont réellement été inactifs, contre 38 % pour l'ensemble des clients.\n"
        "- Le modèle ne dit pas *pourquoi* : les coefficients individuels ne sont pas interprétables "
        "(variables fortement corrélées).\n"
        "- Les données datent de 2009-2011 et concernent un seul détaillant : ne pas utiliser pour une décision réelle."
    )
