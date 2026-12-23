# customer-inactivity-prediction

[![CI](https://github.com/WADE57/customer-inactivity-prediction/actions/workflows/ci.yml/badge.svg)](https://github.com/WADE57/customer-inactivity-prediction/actions/workflows/ci.yml)

Customer inactivity prediction using transactional data, SQL and machine learning on the UCI Online Retail II dataset.

# customer-inactivity-prediction

[![CI](https://github.com/WADE57/customer-inactivity-prediction/actions/workflows/ci.yml/badge.svg)](https://github.com/WADE57/customer-inactivity-prediction/actions/workflows/ci.yml)

Quels clients d'une boutique en ligne vont arrêter d'acheter dans les trois prochains mois ? J'ai essayé d'y répondre avec les données d'un vrai détaillant britannique (UCI Online Retail II), en SQL et en Python.

**Application en ligne : https://customer-inactivity.streamlit.app/** (on saisit l'historique d'un client, elle indique son niveau de risque).

## Objectif

À une date donnée, prédire quels clients n'achèteront rien dans les 90 jours qui suivent, en partant de leur seul historique d'achats. C'est de l'inactivité commerciale, pas une résiliation : ce commerce n'a pas d'abonnement.

Ce qui m'importait surtout, c'était la méthode : écrire les règles avant de voir les résultats, valider dans le temps, éviter les fuites d'information, et ne toucher au jeu de test qu'une seule fois.

## Données

- Source : [Online Retail II](https://archive.ics.uci.edu/dataset/502), UCI Machine Learning Repository, licence CC BY 4.0.
- Citation : Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D
- 1 067 371 lignes de transactions, du 1er décembre 2009 au 9 décembre 2011.
- Les données ne sont pas dans le dépôt. La provenance, l'empreinte SHA-256 et les choix de nettoyage sont dans [`docs/DATA_PROVENANCE.md`](docs/DATA_PROVENANCE.md) et [`docs/DATA_CLEANING_RULES.md`](docs/DATA_CLEANING_RULES.md).

## Comment j'ai procédé

**Nettoyage.** Les deux feuilles Excel se chevauchaient du 1er au 9 décembre 2010 (22 523 lignes identiques) : j'ai retiré le doublon, ce qui laisse 1 044 848 lignes. Environ 1 % des lignes sont répétées à l'intérieur d'une feuille ; je les ai gardées, car une double saisie et un double scan ne se distinguent pas, et un test de robustesse n'y a vu aucun effet. Je n'ai retenu que les achats valides (client identifié, facture non annulée, quantité et prix positifs, sans frais de port, ajustements ni bons cadeaux) : 788 206 lignes, 36 594 factures, 5 852 clients. Les lignes sans identifiant client (22,5 %) sont exclues, faute de pouvoir suivre ces clients.

**Cible.** À une date T, un client est éligible s'il a acheté dans les 180 jours avant T. Il est inactif s'il n'achète rien dans les 90 jours qui suivent.

**Variables.** Douze au total : récence, ancienneté, fréquence, montants, produits distincts, retours. Chacune n'utilise que des achats antérieurs à T. Quatre tests automatiques vérifient qu'aucune ne regarde après.

**Découpage dans le temps.** Entraînement sur des dates T mensuelles du 2010-06-10 au 2011-03-10, validation à T = 2011-06-10, test à T = 2011-09-09, évalué une seule fois.

Les décisions sont écrites avant les résultats, dans l'ordre des commits : [`PROGRESSION_PROJET.md`](docs/PROGRESSION_PROJET.md) (règles et critère de réussite), [`DECISION_4_CIBLE.md`](docs/DECISION_4_CIBLE.md), [`MODELLING_PLAN.md`](docs/MODELLING_PLAN.md), [`ANALYSIS_PLAN_V1.md`](docs/ANALYSIS_PLAN_V1.md) et [`ANALYSIS_PLAN_V2.md`](docs/ANALYSIS_PLAN_V2.md).

## Résultats

### Validation (T = 2011-06-10, 2 638 clients, 50,6 % d'inactifs)

| Modèle | PR-AUC | ROC-AUC |
|---|---|---|
| Constant | 0,506 | 0,500 |
| Référence : récence seule | 0,638 | 0,654 |
| Régression logistique (12 variables) | 0,755 | 0,779 |
| Forêt aléatoire | 0,744 | 0,772 |
| Gradient boosting | 0,757 | 0,776 |

Le gradient boosting ne fait mieux que de 0,002, soit moins que le seuil de 0,01 que je m'étais fixé. J'ai donc gardé la régression logistique, plus simple.

![PR-AUC du modèle et de la référence dans six variantes de la validation](reports/figures/robustesse.png)

### Test (T = 2011-09-09, 2 775 clients, 38,5 % d'inactifs)

| Mesure | Valeur |
|---|---|
| PR-AUC | 0,631 (intervalle à 95 % : 0,601 à 0,660) |
| PR-AUC de la référence (récence seule) | 0,534 |
| Seuil du critère de réussite | 0,539 |
| ROC-AUC | 0,757 |
| Contacter les 20 % de clients les plus à risque | précision 0,678, 35,2 % des inactifs atteints, lift 1,76 |

Le critère de réussite est atteint : la PR-AUC dépasse à la fois la référence et le seuil `p + 0,25 × (1 − p)`, où `p` est la part d'inactifs du test. Le 0,25 est arbitraire, mais je l'ai fixé avant de voir un résultat. Mon critère de départ (1,5 × p) s'est avéré impossible à atteindre ; je l'ai corrigé avant d'entraîner le moindre modèle, et c'est tracé dans `docs/PROGRESSION_PROJET.md`.

Le test n'a été évalué qu'une fois, avec un script commité avant (commit `c369cb1`). Les résultats sont dans [`reports/metrics/`](reports/metrics/), et le détail (calibration par décile, réserves) dans [`docs/RESULTS_V1.md`](docs/RESULTS_V1.md).

![PR-AUC des modèles en validation, puis du modèle contre la référence et le seuil au test](reports/figures/pr_auc.png)

![Calibration par décile : le modèle sous-estime l'inactivité en validation et la surestime au test](reports/figures/calibration.png)

### Coefficients

Les coefficients de la régression logistique sont dans [`docs/COEFFICIENTS_V1.md`](docs/COEFFICIENTS_V1.md). Ils viennent du jeu d'entraînement seul, avec des intervalles obtenus par bootstrap par client. Comme les variables sont très corrélées entre elles, on ne peut pas lire les coefficients un par un, sauf celui de `n_invoices_total`. Cela ne change rien au classement mesuré sur le test.

![Coefficients de la régression logistique avec intervalles à 95 %](reports/figures/coefficients.png)

## Limites

- Les probabilités ne sont pas calibrées. Le modèle sous-estimait l'inactivité à la validation (0,477 prédit pour 0,506 observé) et la surestime au test (0,472 pour 0,385). Seul le classement des clients est utilisable, pas les probabilités brutes.
- Une seule période de test, de septembre à décembre, qui est la haute saison d'un détaillant de cadeaux. Je ne peux rien dire d'une autre saison.
- Un seul détaillant britannique, avec beaucoup de grossistes : rien ne dit que le modèle vaut pour une autre entreprise.
- Inactif à 90 jours ne veut pas dire parti pour de bon : 19,4 % des écarts entre deux achats d'un même client dépassent 90 jours.
- Le modèle prédit l'inactivité, pas l'effet d'une action de fidélisation. La simulation de campagne (`reports/metrics/validation_topk_v1.csv`) repose sur des coûts et des taux de succès inventés ; elle est là pour illustrer, pas pour mesurer.
- Les clients sans identifiant (22,5 % des lignes) sont exclus.

## Application

![Application Streamlit : un client au niveau de risque élevé](docs/images/app.png)

`app/streamlit_app.py` est un formulaire : on saisit à la main les 11 variables d'un client, la douzième (le panier moyen) étant calculée. Il vérifie que les valeurs sont cohérentes, puis affiche un niveau de risque défini par un rang : la position du client parmi les 2 638 clients de référence de la validation. Je n'affiche jamais de probabilité, puisqu'elles ne sont pas calibrées.

L'application est en ligne sur [Streamlit Community Cloud](https://customer-inactivity.streamlit.app/). En local : `pip install -r app/requirements.txt`, puis `streamlit run app/streamlit_app.py`. Elle n'a besoin que de `streamlit` et `numpy`, pas de scikit-learn. Un test automatique du formulaire (`tests/test_app.py`) tourne dans la CI.

## Reproduire

Python 3.14.4 ; les versions des bibliothèques sont figées dans `requirements.txt`.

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

`evaluate_test.py` refuse volontairement de réévaluer le test dès que `reports/metrics/test_v1.csv` existe. Pour rejouer la procédure sur la validation : `PYTHONPATH=src python -m customer_inactivity.models.evaluate_test 2011-06-10`.

Les tests tournent aussi à chaque push et à chaque pull request (GitHub Actions, `.github/workflows/ci.yml`), sans les données.

`save_model` écrit le modèle dans `models/logreg_v1.joblib`, après avoir vérifié qu'il redonne la PR-AUC de validation et les coefficients publiés. Ce fichier n'est pas versionné : un fichier joblib dépend de la version de scikit-learn et ne doit être chargé que s'il vient d'une source sûre.

Le modèle est aussi exporté en JSON (`app/model_v1.json` : les paramètres et 101 percentiles des scores de validation, sans aucune donnée client) avec `PYTHONPATH=src python -m customer_inactivity.models.export_model`. `scoring.py` le lit avec numpy seul et retrouve les prédictions de scikit-learn à 1e-9 près, sur les 33 479 lignes d'entraînement et de validation.

Les figures de `reports/figures/` sont tracées par `viz/make_figures` à partir des CSV de `reports/metrics` seulement (donc sans les données brutes), et je les versionne pour qu'elles s'affichent ici.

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

## Suite possible

Une V2 qui retire les variables redondantes (elles sont fortement corrélées). Elle devra être validée sans réutiliser le test, que j'ai déjà consommé.
