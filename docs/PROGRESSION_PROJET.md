# Règles méthodologiques (figées le 2026-12-10)

## 1. Validation temporelle
- Séparation chronologique des données, sans mélange aléatoire.
- La période la plus récente est réservée au test final, utilisé une seule fois.
- Période d'observation et période de prédiction sans chevauchement.

## 2. Critère de réussite défini à l'avance
- Métrique principale : PR-AUC (Average Precision).
- Référence : un modèle simple, évalué sur les mêmes données.
- Seuil à atteindre : PR-AUC au moins 1,5 fois la proportion de clients inactifs
  dans la période de test (à ajuster ici AVANT tout résultat, pas après).
- Le test final ne sert jamais à ajuster le modèle.

## 3. Prévention des fuites
- Aucune variable calculée avec une information postérieure à la date de prédiction.
- Prétraitement et sélection de variables ajustés sur l'entraînement uniquement.
- Les achats de la période future (qui définit l'inactivité) n'entrent jamais dans les variables.
