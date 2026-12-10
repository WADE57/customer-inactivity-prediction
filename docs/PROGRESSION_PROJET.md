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

## Amendement 1 (2026-12-11), avant tout modèle
Constat : à l'horizon 90 jours, la part d'inactifs atteint 68,0 % à la date de
validation (2011-06-10). Le seuil « 1,5 × part d'inactifs » dépasserait alors 1,
alors qu'une PR-AUC ne dépasse pas 1. Il est impossible à satisfaire.
La part d'inactifs de la période de test n'a pas été mesurée.

Nouveau critère (remplace la règle 2) :
- PR-AUC test ≥ p + 0,25 × (1 − p), p = part d'inactifs de la période de test ;
- et PR-AUC supérieure à celle d'un modèle de référence fondé sur la seule récence.
Le coefficient 0,25 est un choix arbitraire, fixé avant tout résultat de modèle.
