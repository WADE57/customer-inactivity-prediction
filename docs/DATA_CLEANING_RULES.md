# Règles de nettoyage (figées le 2026-12-10)

## Décision 3 : définition d'un achat valide
Une ligne est un achat valide si toutes ces conditions sont vraies :
1. `Customer ID` est renseigné ;
2. le numéro de facture ne commence pas par `C` ;
3. la quantité est strictement positive ;
4. le prix est strictement positif ;
5. le code n'est pas dans la liste de non-produits :
   POST, DOT, M, m, C2, C3, D, S, BANK CHARGES, ADJUST, ADJUST2, AMAZONFEE,
   CRUK, TEST001, TEST002, B, GIFT, et tout code commençant par `gift_`.

Les codes `PADS`, `SP1002` et `DCGS*` restent considérés comme des produits.
Les espaces en début ou fin de `StockCode` sont retirés avant la comparaison.

## Résultats finaux (`clean.py`)
- 788 206 lignes valides, 36 594 factures et 5 852 clients.
- 17 642 lignes de retours, pour 2 445 clients.
- 5 942 clients identifiés, dont 90 sans aucun achat valide.
- Parmi les 64 clients sans achat valide selon la règle partielle :
  61 n'ont que des annulations (128 lignes), 3 que des lignes à prix nul.
- 70 lignes à prix nul ont un client connu : elles ne comptent pas comme achat.
- Un code `47503J ` contient un espace final. Il est conservé sans effet sur
  le nettoyage grâce au `TRIM(StockCode)` appliqué avant les comparaisons.

## Choix à tester plus tard
- Les lignes `M` (Manual, 582 clients) sont exclues par prudence :
  test de sensibilité prévu avec et sans exclusion.
- Les répétitions internes sont conservées (décision 2).
- Les annulations avec client sont conservées à part pour une variable de retours.

## Population
Un client est éligible à une date de prédiction s'il a au moins un achat valide
avant cette date. La date de prédiction et la cible seront fixées dans une décision 4.
