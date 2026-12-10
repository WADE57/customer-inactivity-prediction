# Plan de modélisation v1 (2026-12-11), écrit avant tout score de modèle

- Entraînement : dates T de 2010-06-10 à 2011-03-10. Évaluation : validation (2011-06-10). Le test n'est pas utilisé.
- Cible : inactive_h90.
- Modèles, hyperparamètres fixés ici, sans recherche :
  1. constant (part d'inactifs de l'entraînement) ;
  2. référence : régression logistique sur log(1 + recency_days) seule ;
  3. régression logistique, 12 variables en log(1 + x), standardisées ;
  4. forêt aléatoire (300 arbres, min_samples_leaf=20) ;
  5. gradient boosting (max_depth=3, learning_rate=0.05, 200 itérations).
- Métrique principale : PR-AUC (average precision) ; en complément ROC-AUC et rappel dans les 20 % de clients les plus à risque.
- Règle de choix : meilleur modèle en PR-AUC de validation ; si l'écart avec la régression logistique est inférieur à 0,01, on garde la plus simple.
- La validation sert à choisir. Aucun réglage supplémentaire sans l'écrire ici avant.
