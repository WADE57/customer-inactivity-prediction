# Plan d'analyse v1 (2026-12-16), écrit avant tout résultat

## Modèle analysé
Régression logistique à 12 variables (log(1 + x), standardisées), entraînée sur les dates T de 2010-06-10 à 2011-03-10.
Choisie par la règle du plan de modélisation : le gradient boosting dépasse la régression logistique de moins de 0,01 en PR-AUC de validation.

## Analyses, sur la validation (T = 2011-06-10) uniquement
1. Contrôle de cohérence : la PR-AUC doit redonner 0,7547.
2. Calibration : Brier du modèle et d'un modèle constant, moyenne prédite contre taux observé, table par déciles de probabilité.
3. Erreurs par segment : récence (1-30, 31-90, 91-180 jours) et factures sur 180 jours (1, 2-3, 4 et plus), avec effectif, taux observé et probabilité moyenne.
4. Ciblage par rang : précision, rappel et lift en contactant 10, 20, 30, 40 et 50 % des clients les plus à risque.
5. Simulation d'une campagne de fidélisation (illustrative, pas un résultat) :
   - coût par contact : 2 £ ;
   - taux de succès : 5, 10 ou 20 % des clients réellement inactifs contactés ;
   - valeur d'un client retenu : dépense moyenne sur 90 jours avant T des clients de la validation.
   Ces hypothèses sont arbitraires. Le modèle prédit l'inactivité, pas l'effet d'une action de fidélisation.

## Règles
- Aucun réglage du modèle et aucune recalibration à ce stade : on constate et on documente. Toute recalibration sera décrite dans un plan v2 avant d'être faite.
- Le ciblage se fait par rang et non par seuil de probabilité, car la calibration est probablement décalée (52,5 % d'inactifs à l'entraînement contre 50,6 % à la validation).
- La part de clients contactés sera fixée par le budget, pas en maximisant le gain simulé sur la validation.
- Le test (T = 2011-09-09) n'est pas utilisé.
