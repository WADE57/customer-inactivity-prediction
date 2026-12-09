# Provenance des données

- Source : UCI Machine Learning Repository, Online Retail II (dataset 502)
- URL : https://archive.ics.uci.edu/dataset/502
- Auteur : Chen, D. (2012). https://doi.org/10.24432/C5CG6D
- Licence : CC BY 4.0 (attribution obligatoire)
- Téléchargé le : 2026-12-09
- Fichier : data/raw/online_retail_II.xlsx (44 Mo)
- SHA-256 : bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980
- Règle : le fichier brut n'est jamais modifié ; tout nettoyage se fait dans le code.

## Audit du chevauchement des feuilles (2026-12-10)

- Feuille 1 : 525 461 lignes, du 2009-12-01 au 2010-12-09.
- Feuille 2 : 541 910 lignes, du 2010-12-01 au 2011-12-09.
- Période commune (1er au 9 décembre 2010) : 22 523 lignes et 1 088 factures dans chaque feuille.
- Aucune ligne d'une feuille absente de l'autre (0 et 0, répétitions comprises).

### Décision 1 : retirer le chevauchement
Garder la feuille 2010-2011 en entier, et la feuille 2009-2010 uniquement avant le 2010-12-01.
Résultat vérifié par `consolidate.py` : 1 044 848 lignes, 0 facture dans les deux feuilles.

### Décision 2 : conserver les répétitions internes
Lignes en trop : 6 544 (feuille 1 conservée) et 5 268 (feuille 2), soit environ 1 %.
Raison : impossible de distinguer double saisie et double scan (horodatage à la minute, pas d'identifiant de ligne).
Un test de robustesse avec et sans dédoublonnage sera fait plus tard.

## Conservation
Le fichier original est conservé dans `data/raw/` et exclu du dépôt Git (`.gitignore`).
La conversion en Parquet est une étape technique de préparation, pas un nettoyage.
