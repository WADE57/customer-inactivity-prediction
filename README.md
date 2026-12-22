# customer-inactivity-prediction

[![CI](https://github.com/WADE57/customer-inactivity-prediction/actions/workflows/ci.yml/badge.svg)](https://github.com/WADE57/customer-inactivity-prediction/actions/workflows/ci.yml)

Customer inactivity prediction using transactional data, SQL and machine learning on the UCI Online Retail II dataset.

**Application en ligne : https://customer-inactivity.streamlit.app/** (formulaire de saisie, niveau de risque par rang).

## Objectif

Prédire quels clients d'un détaillant en ligne n'achèteront **rien dans les 90 jours** suivant une date de référence, à partir de leur seul historique d'achats. Il s'agit d'inactivité commerciale, pas de résiliation contractuelle : ce commerce n'a pas d'abonnement.

Le projet insiste sur la méthode : règles fixées avant de voir les résultats, validation dans le temps, absence de fuite d'information, et un jeu de test évalué une seule fois.

## Données

- **Source :** [Online Retail II](https://archive.ics.uci.edu/dataset/502), UCI Machine Learning Repository. Licence CC BY 4.0.
- **Citation :** Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D
- **Contenu :** 1 067 371 lignes de transactions d'un détaillant britannique, du 1er décembre 2009 au 9 décembre 2011.
- Les données ne sont pas dans le dépôt. Provenance, empreinte SHA-256 et décisions de nettoyage : [`docs/DATA_PROVENANCE.md`](docs/DATA_PROVENANCE.md) et [`docs/DATA_CLEANING_RULES.md`](docs/DATA_CLEANING_RULES.md).

## Démarche

| Étape | Résultat vérifié |
|---|---|
| Consolidation des deux feuilles Excel | Un chevauchement du 1er au 9 décembre 2010 (22 523 lignes identiques dans les deux feuilles) a été retiré : 1 044 848 lignes. |
| Doublons internes | Environ 1 % des lignes sont répétées. Elles sont conservées, car une double saisie et un double scan sont indiscernables. Un test de robustesse n'y voit aucun effet. |
| Achats valides | Client identifié, facture non annulée, quantité et prix positifs, hors frais de port, ajustements et bons cadeaux : 788 206 lignes, 36 594 factures, 5 852 clients. 22,5 % des lignes n'ont pas d'identifiant client et sont exclues. |
| Cible | À une date T, un client est éligible s'il a acheté dans les 180 jours avant T. Il est inactif s'il n'achète rien dans les 90 jours suivants. |
| Variables | 12 variables (récence, ancienneté, fréquence, montants, produits distincts, retours), calculées avec les seuls achats **antérieurs** à T. Quatre tests automatiques vérifient l'absence de fuite. |
| Découpage dans le temps | Entraînement : dates T mensuelles du 2010-06-10 au 2011-03-10. Validation : T = 2011-06-10. Test : T = 2011-09-09, évalué une seule fois. |

Les décisions sont documentées avant les résultats, dans l'ordre des commits :
[`PROGRESSION_PROJET.md`](docs/PROGRESSION_PROJET.md) (règles et critère de réussite), [`DECISION_4_CIBLE.md`](docs/DECISION_4_CIBLE.md), [`MODELLING_PLAN.md`](docs/MODELLING_PLAN.md), [`ANALYSIS_PLAN_V1.md`](docs/ANALYSIS_PLAN_V1.md) et [`ANALYSIS_PLAN_V2.md`](docs/ANALYSIS_PLAN_V2.md).

## Résultats

### Validation (T = 2011-06-10, 2 638 clients, 50,6 % d'inactifs)

| Modèle | PR-AUC | ROC-AUC |
|---|---|---|
| Constant | 0,506 | 0,500 |
| Référence : récence seule | 0,638 | 0,654 |
| Régression logistique (12 variables) | 0,755 | 0,779 |
| Forêt aléatoire | 0,744 | 0,772 |
| Gradient boosting | 0,757 | 0,776 |

Le gradient boosting ne dépasse la régression logistique que de 0,002, moins que le seuil de 0,01 fixé à l'avance : la **régression logistique** est retenue, car plus simple.

![PR-AUC du modèle et de la référence dans six variantes de la validation](reports/figures/robustesse.png)

### Test (T = 2011-09-09, 2 775 clients, 38,5 % d'inactifs)

| Mesure | Valeur |
|---|---|
| PR-AUC | **0,631** (intervalle à 95 % : 0,601 à 0,660) |
| PR-AUC de la référence (récence seule) | 0,534 |
| Seuil du critère de réussite | 0,539 |
| ROC-AUC | 0,757 |
| Contacter les 20 % de clients les plus à risque | précision 0,678, 35,2 % des inactifs atteints, lift 1,76 |

**Le critère de réussite est atteint** : PR-AUC supérieure à la référence et au seuil `p + 0,25 × (1 − p)`, avec `p` la part d'inactifs du test. Le coefficient 0,25 est un choix arbitraire, fixé avant tout résultat. Le critère initial (1,5 × p) s'est révélé impossible à satisfaire et a été amendé avant tout modèle, ce qui est tracé dans `docs/PROGRESSION_PROJET.md`.

Le test a été évalué une seule fois, avec le script committé au préalable (commit `c369cb1`). Les résultats sont dans [`reports/metrics/`](reports/metrics/). Détail complet, calibration par décile et réserves : [`docs/RESULTS_V1.md`](docs/RESULTS_V1.md).

![PR-AUC des modèles en validation, puis du modèle contre la référence et le seuil au test](reports/figures/pr_auc.png)

![Calibration par décile : le modèle sous-estime l'inactivité en validation et la surestime au test](reports/figures/calibration.png)

### Coefficients du modèle

Les coefficients de la régression logistique (entraînée sur le jeu d'entraînement seul, intervalles par bootstrap par client) sont dans [`docs/COEFFICIENTS_V1.md`](docs/COEFFICIENTS_V1.md). Les variables sont fortement corrélées : les coefficients pris un à un ne sont pas interprétables, à l'exception de `n_invoices_total`. Cela n'affecte pas le classement mesuré sur le test.

![Coefficients de la régression logistique avec intervalles à 95 %](reports/figures/coefficients.png)

## Limites

- **Les probabilités ne sont pas calibrées.** Le modèle sous-estimait l'inactivité à la validation (0,477 prédit pour 0,506 observé) et la surestime au test (0,472 pour 0,385). Seul le **classement** des clients est exploitable, pas les probabilités brutes.
- **Une seule période de test**, de septembre à décembre, haute saison pour un détaillant de cadeaux. Rien n'est démontré pour une autre saison.
- **Un seul détaillant britannique**, avec beaucoup de grossistes. Le modèle ne se généralise pas à d'autres entreprises.
- **L'inactivité à 90 jours n'est pas un départ définitif** : 19,4 % des écarts entre deux achats d'un même client dépassent 90 jours.
- **Le modèle prédit l'inactivité, pas l'effet d'une action de fidélisation.** La simulation de campagne sur la validation (dans `reports/metrics/validation_topk_v1.csv`) repose sur des hypothèses arbitraires de coût et de succès. Elle est illustrative et n'est pas un résultat mesuré.
- Clients sans identifiant (22,5 % des lignes) exclus.

## Reproduire

Python 3.14.4 ; versions des bibliothèques figées dans `requirements.txt`.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Placer online_retail_II.xlsx dans data/raw/ (voir docs/DATA_PROVENANCE.md)
python src/customer_inactivity/data/convert_raw.py
python src/customer_inactivity/data/consolidate.py
python src/customer_inactivity/data/clean.py
PYTHONPATH=src python -m customer_inactivity.features.build_dataset
PYTHONPATH=src python -m customer_inactivity.models.validate
PYTHONPATH=src python -m customer_inactivity.models.analyze
PYTHONPATH=src python -m customer_inactivity.models.robustness
PYTHONPATH=src python -m customer_inactivity.models.coefficients
PYTHONPATH=src python -m customer_inactivity.models.save_model
PYTHONPATH=src python -m customer_inactivity.viz.make_figures
python -m pytest -q
```

`evaluate_test.py` refuse volontairement de réévaluer le test une fois `reports/metrics/test_v1.csv` présent. La répétition sur la validation se relance avec `PYTHONPATH=src python -m customer_inactivity.models.evaluate_test 2011-06-10`.

Les tests tournent aussi automatiquement à chaque push et chaque pull request (GitHub Actions, `.github/workflows/ci.yml`), sans les données.

Le modèle V1 (régression logistique entraînée sur le jeu d'entraînement seul) est écrit dans `models/logreg_v1.joblib` par `save_model`, après contrôle qu'il redonne la PR-AUC de validation et les coefficients publiés. Le fichier n'est pas versionné. Un fichier joblib dépend de la version de scikit-learn et ne doit être chargé que s'il provient d'une source de confiance.

Le modèle est aussi exporté en JSON (`app/model_v1.json`, paramètres et 101 percentiles des scores de validation, aucune donnée client) par `PYTHONPATH=src python -m customer_inactivity.models.export_model`. `scoring.py` le lit avec numpy seul et redonne les prédictions de scikit-learn à 1e-9 près sur les 33 479 lignes d'entraînement et de validation.

Les figures de `reports/figures/` sont tracées par `viz/make_figures` à partir des seuls CSV de `reports/metrics` (sans les données brutes) et sont versionnées pour s'afficher dans ce README.

## Application

![Application Streamlit : un client au niveau de risque élevé](docs/images/app.png)

`app/streamlit_app.py` est un formulaire (saisie manuelle des 11 variables d'un client, la 12ᵉ, le panier moyen, étant déduite). Il vérifie la cohérence des valeurs et affiche un **niveau de risque par rang**, c'est-à-dire la position du client parmi les 2 638 clients de référence de la validation, jamais une probabilité (non calibrée). L'application est déployée sur [Streamlit Community Cloud](https://customer-inactivity.streamlit.app/). Lancement en local : `pip install -r app/requirements.txt` puis `streamlit run app/streamlit_app.py`. L'application dépend de `streamlit` et `numpy` seulement, pas de scikit-learn. Un test automatique du formulaire (`tests/test_app.py`) tourne dans la CI.

## Structure

```
docs/        provenance, règles de nettoyage, décisions, plans datés, résultats
sql/         requêtes SQL des variables et des étiquettes (exécutées avec DuckDB)
src/customer_inactivity/
  data/      conversion, consolidation, nettoyage
  audit/     audits de qualité et de la cible (lecture seule)
  features/  variables et jeu de données (sans fuite)
  models/    validation, analyse, robustesse, coefficients, sauvegarde, évaluation du test
  viz/       figures tracées à partir des CSV de métriques
app/         application Streamlit et modèle exporté en JSON
tests/       tests : anti-fuite, sauvegarde et export du modèle, figures, application
reports/     métriques
.github/     intégration continue (pytest)
```

## Suites prévues

- Piste V2 : retirer les variables redondantes (colinéarité), à valider sans réutiliser le test déjà consommé.
