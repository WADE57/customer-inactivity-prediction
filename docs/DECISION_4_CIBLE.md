# Décision 4 : éligibilité, cible et découpage (2026-12-11)

- Éligibilité à la date T : au moins un achat valide dans les 180 jours avant T.
- Cible : aucun achat valide dans les 90 jours après T (inactif = 1).
- Sensibilité : horizons de 60 et 180 jours (sauf test).
- Entraînement : T mensuels du 2010-06-10 au 2011-03-10.
- Validation : T = 2011-06-10 (fenêtre jusqu'au 2011-09-08).
- Test : T = 2011-09-09 (fenêtre jusqu'au 2011-12-08), utilisé une seule fois.
- Variables : calculées avec les achats strictement antérieurs à T.

## Mesures qui justifient l'éligibilité à 180 jours (horizon 90 jours)
- Tous les clients ayant déjà acheté : part d'inactifs de 39,9 % à 69,3 %, 68,0 % à la validation.
- Achat dans les 365 jours : 63,3 % à 68,9 % de décembre 2010 à juin 2011, 64,2 % à la validation.
- Achat dans les 180 jours : 38,7 % à 64,6 %, 50,6 % à la validation.

## Limites
- Fenêtres de cible qui se recouvrent entre T mensuels ; pas de validation croisée aléatoire.
- Une seule saison d'automne dans l'entraînement ; la validation n'a pas la saison du test.
- Part d'inactifs du test non mesurée à ce jour.
