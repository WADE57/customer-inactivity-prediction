# Coefficients de la régression logistique V1

Source : `reports/metrics/coefficients_v1.csv`, produit par `src/customer_inactivity/models/coefficients.py`.

Le modèle est entraîné sur le jeu d'entraînement seul (30 841 lignes, 4 495 clients, 52,5 % d'inactifs). Ni la validation ni le test n'interviennent. Les intervalles à 95 % viennent d'un bootstrap par client (200 tirages), car un même client apparaît à plusieurs dates.

## Résultats

Les coefficients portent sur `log1p(variable)` standardisée : l'odds ratio est le facteur appliqué aux chances d'inactivité pour +1 écart-type, les autres variables restant fixes.

| Variable | Coefficient | IC 95 % | Odds ratio | Signe stable |
|---|---|---|---|---|
| n_invoices_180d | -0,6105 | -1,2621 à -0,1579 | 0,543 | oui |
| n_invoices_total | -0,5832 | -0,6909 à -0,4749 | 0,558 | oui |
| avg_basket_180d | -0,4452 | -0,9882 à -0,0374 | 0,641 | oui |
| spend_180d | 0,4105 | -0,1895 à 1,2429 | 1,508 | non |
| n_returns_180d | -0,2486 | -0,3462 à -0,1352 | 0,780 | oui |
| return_amount_180d | 0,1749 | 0,0708 à 0,2752 | 1,191 | oui |
| tenure_days | 0,0893 | 0,0329 à 0,1491 | 1,093 | oui |
| n_products_180d | -0,0827 | -0,1351 à -0,0314 | 0,921 | oui |
| n_invoices_90d | -0,0809 | -0,1778 à 0,0349 | 0,922 | non |
| n_invoices_30d | -0,0661 | -0,1132 à -0,0116 | 0,936 | oui |
| recency_days | 0,0246 | -0,0507 à 0,0915 | 1,025 | non |
| spend_90d | -0,0192 | -0,1152 à 0,0533 | 0,981 | non |

## Lecture et limites

**Les coefficients pris un à un ne sont pas fiables.** Les variables sont fortement corrélées (|r| > 0,8 après log1p) :

- `n_invoices_total` / `n_invoices_180d` : 0,88
- `n_invoices_90d` / `spend_90d` : 0,87
- `n_returns_180d` / `return_amount_180d` : 0,91
- `recency_days` / `n_invoices_30d` : -0,82

De plus, `avg_basket_180d` est par construction `spend_180d / n_invoices_180d` (voir `sql/features.sql`) : en échelle log, ces trois variables sont presque liées linéairement. D'où l'intervalle très large de `spend_180d`, et les signes opposés de `n_returns_180d` et `return_amount_180d`, qui sont un artefact de colinéarité et non deux effets distincts.

**La récence n'est pas inutile.** Son coefficient est proche de zéro ici parce que d'autres variables portent la même information. Seule, elle donne un PR-AUC de 0,6382 en validation (modèle complet : 0,7547).

**Ce qui est le plus solide** : `n_invoices_total` (-0,58, intervalle étroit de -0,69 à -0,47). À autres variables égales, un client avec un historique de factures plus long devient moins souvent inactif.

**Ces coefficients décrivent une association conditionnelle, pas un effet causal.**

## Conséquence pour le projet

La colinéarité ne dégrade pas le classement mesuré sur le test (PR-AUC 0,631, voir `RESULTS_V1.md`) : elle ne gêne que la lecture individuelle des coefficients. Le modèle V1 reste figé. Retirer des variables redondantes serait une V2, à valider sans réutiliser le test, déjà consommé.
