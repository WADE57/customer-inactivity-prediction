# Plan v2 (2026-12-16), écrit avant les tests de robustesse et avant toute construction du test

## Constat du plan v1 (validation, régression logistique)
PR-AUC 0,7547 ; Brier 0,192 contre 0,250 pour le modèle constant ; probabilité moyenne prédite 0,477 pour un taux observé de 0,506 ; classement bon (lift 1,60 pour 20 % de clients contactés).

## Décisions
1. Pas de recalibration : elle s'ajusterait sur une seule date (juin à septembre) alors que le test couvre la haute saison. La calibration du test sera rapportée telle quelle, comme limite.
2. Modèle final : régression logistique à 12 variables entraînée sur l'entraînement seul, sans réentraînement avec la validation.
3. Part de clients contactés : 20 %. C'est une hypothèse de budget, pas un optimum.

## Tests de robustesse, sur la validation uniquement
Ils ne modifient ni le choix du modèle ni ses variables ; ils décrivent la sensibilité du résultat.
- Sans les lignes exactement répétées (décision 2).
- Avec les lignes de code M (Manual) comptées comme achats (décision 3).
- Horizon 60 jours.
- Horizon 180 jours, entraînement restreint aux T ≤ 2010-12-10 : sinon les étiquettes d'entraînement utiliseraient des achats postérieurs à la date de validation (2011-06-10).
- Pour comparer à armes égales : horizon 90 jours avec ce même entraînement restreint.
Règle de lecture : un écart de PR-AUC supérieur à 0,02 avec la référence sera signalé dans le README comme sensibilité, sans changer le modèle.

## Protocole du test (T = 2011-09-09)
- Éligibilité à 180 jours, cible à 90 jours ; la fenêtre s'arrête au 2011-12-08, les données au 2011-12-09 à 12:50.
- Le script de construction et d'évaluation est committé avant d'être lancé, et lancé une seule fois.
- Aucune modification du modèle, des variables ou des paramètres après avoir vu un résultat du test.
- Mesures : PR-AUC, ROC-AUC, Brier, calibration par déciles, précision, rappel et lift pour 20 % de clients contactés.
- Intervalle de confiance de la PR-AUC : bootstrap sur les clients, 1 000 rééchantillonnages, graine fixe.
- Critère (amendement 1) : PR-AUC ≥ p + 0,25 × (1 − p), p = part d'inactifs du test, et PR-AUC supérieure à celle du modèle de référence sur la récence seule. L'échec éventuel sera publié tel quel.
