# Résultats V1 : évaluation sur le jeu de test

Ce document consigne les résultats de l'évaluation finale. Les règles (critère de succès, split, modèle) ont été écrites et committées avant ces résultats : voir `PROGRESSION_PROJET.md` (Amendement 1), `MODELLING_PLAN.md` et `ANALYSIS_PLAN_V1.md`.

Le test a été exécuté **une seule fois**, avec le script `src/customer_inactivity/models/evaluate_test.py` tel qu'il était au commit `c369cb1`. Aucun réglage n'a été fait après avoir vu ces chiffres.

Source des valeurs : `reports/metrics/test_v1.csv` et `reports/metrics/test_calibration_v1.csv`.

## 1. Protocole

| Élément | Valeur |
|---|---|
| Date de référence du test | T = 2011-09-09 |
| Entraînement | 10 dates mensuelles, de 2010-06-10 à 2011-03-10 |
| Validation (sélection du modèle) | T = 2011-06-10 |
| Modèle | régression logistique, 12 variables (log1p + StandardScaler) |
| Référence à battre | régression logistique sur `recency_days` seule |
| Clients éligibles au test | 2 775 |
| Part d'inactifs au test (p) | 0,3849 |

## 2. Critère de succès (Amendement 1)

Le test est réussi si, à la fois :

1. PR-AUC test ≥ p + 0,25 × (1 − p) = **0,5386** ;
2. PR-AUC test > PR-AUC de la référence sur la récence seule (**0,5336**).

| Mesure | Valeur |
|---|---|
| PR-AUC du modèle | **0,6310** |
| IC 95 % (bootstrap) | 0,6010 – 0,6602 |
| PR-AUC de la référence (récence seule) | 0,5336 |
| Seuil du critère | 0,5386 |
| **Critère atteint** | **Oui** |

Le modèle dépasse le seuil de 0,092 point et la référence de 0,097 point.

L'intervalle de confiance ne reflète que le bruit d'échantillonnage des 2 775 clients. Il ne mesure ni l'incertitude liée au choix de la période de test, ni celle liée au coefficient 0,25 (voir section 6).

## 3. Autres mesures

| Mesure | Modèle | Référence ou constante |
|---|---|---|
| ROC-AUC | 0,7569 | n/a |
| Brier | 0,2000 | 0,2565 (prédiction constante = p) |
| Probabilité moyenne prédite | 0,4722 | 0,3849 observé |

### Ciblage des 20 % de clients les plus à risque

| Mesure | Valeur |
|---|---|
| Précision | 0,6775 |
| Rappel | 0,3521 |
| Lift | 1,76 |

En contactant les 20 % de clients les mieux classés, on touche environ 35 % des clients qui deviennent inactifs, avec 1,76 fois plus d'inactifs que par tirage au hasard.

## 4. Calibration : le modèle surestime le risque

Le modèle surestime la probabilité d'inactivité dans les 10 déciles du test.

| Décile | n | Prévu | Observé |
|---|---|---|---|
| 1 | 278 | 0,074 | 0,036 |
| 2 | 277 | 0,199 | 0,137 |
| 3 | 278 | 0,303 | 0,194 |
| 4 | 277 | 0,391 | 0,289 |
| 5 | 278 | 0,472 | 0,356 |
| 6 | 277 | 0,539 | 0,473 |
| 7 | 277 | 0,599 | 0,487 |
| 8 | 278 | 0,655 | 0,522 |
| 9 | 277 | 0,710 | 0,603 |
| 10 | 278 | 0,780 | 0,752 |

La probabilité moyenne prédite est 0,4722 pour 0,3849 observé.

Sur la validation (T = 2011-06-10), le modèle était proche de l'équilibre (0,4774 prédit pour 0,5064 observé), avec une légère sous-estimation. Au test, le sens de l'écart s'inverse : la part d'inactifs a baissé (0,5064 à 0,3849) alors que le modèle, entraîné sur des périodes à taux plus élevé, ne s'y est pas adapté.

**Conséquence :** le **classement** des clients est exploitable (PR-AUC, ROC-AUC, lift), mais les **probabilités brutes ne le sont pas** telles quelles. Un seuil fixé à 0,5 donnerait de mauvais résultats. Aucune recalibration n'a été faite : elle supposerait de la régler sur des données qui n'ont pas servi au test.

## 5. Contexte : validation et choix du modèle

Résultats sur la validation (T = 2011-06-10, p = 0,5064), utilisés pour choisir le modèle :

| Modèle | PR-AUC | ROC-AUC | Rappel top 20 % |
|---|---|---|---|
| Constante | 0,5064 | 0,5000 | 0,207 |
| Référence récence | 0,6382 | 0,6540 | 0,277 |
| Régression logistique (12 variables) | 0,7547 | 0,7785 | 0,320 |
| Random forest | 0,7441 | 0,7716 | 0,313 |
| Gradient boosting | 0,7569 | 0,7759 | 0,325 |

Règle du plan : le boosting n'est retenu que s'il dépasse la régression logistique d'au moins 0,01 de PR-AUC. L'écart est de 0,0022, donc la régression logistique est conservée (plus simple et interprétable).

Le PR-AUC baisse entre validation (0,7547) et test (0,6310), mais p baisse aussi (0,5064 à 0,3849), et le PR-AUC d'un modèle sans information est égal à p. L'écart au niveau de base est de 0,248 en validation et de 0,246 au test, donc le gain par rapport au hasard est stable.

## 6. Réserves

- **Une seule période de test.** Un seul T (2011-09-09), avec un horizon de 90 jours qui couvre la haute saison de fin d'année pour ce détaillant. Le résultat ne dit rien d'une autre saison.
- **Coefficient 0,25 arbitraire.** Il a été fixé avant les résultats pour remplacer le critère initial 1,5 × p, impossible à atteindre dès que p dépasse 66,7 %. Un autre coefficient aurait pu donner un autre verdict. Le deuxième critère (battre la référence) est indépendant de ce choix et est lui aussi atteint.
- **Pas d'intervalle de confiance sur l'écart avec la référence.** L'écart de 0,097 est donné sans incertitude propre.
- **Pas de simulation financière sur le test.** Aucun gain monétaire n'est estimé ici.
- **Probabilités non calibrées** (section 4) : seul le classement est utilisable.
- **Un seul détaillant**, britannique, avec une clientèle en partie professionnelle (grossistes).
- **22,52 % des lignes sans Customer ID** sont exclues : les résultats ne valent que pour les clients identifiés.
- **Pas de test de dérive** de la distribution des variables entre train et test.

## 7. Reproduction

Depuis la racine du dépôt, une fois les données préparées comme décrit dans le README :

```bash
PYTHONPATH=src python -m customer_inactivity.features.build_dataset
PYTHONPATH=src python -m customer_inactivity.models.evaluate_test 2011-06-10
```

La seconde commande est la répétition sur la validation : elle vérifie que le code redonne les résultats de validation (PR-AUC 0,7547, référence 0,6382) et réécrit `reports/metrics/rehearsal_val_v1.csv`.

Le test lui-même a été lancé une seule fois, avec la même commande et la date `2011-09-09`, au commit `c369cb1`. Le script refuse de le relancer tant que `reports/metrics/test_v1.csv` existe, et exige que le script soit commité. Ce fichier ne doit pas être supprimé pour « essayer » d'autres réglages : le test a servi une fois.
