# T09 — Barèmes partagés des marchands et explorateurs

Primitives de calcul pour des bénéficiaires et apports déjà éligibles.
Le calcul des apports admissibles depuis l'état du jeu et le raccord au
barème du tour restent distincts.

[PDF R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VI.6 p. 32–33, VI.7 p. 35 et VIII.1 p. 47 effectivement consultés.
[Référence classique 2002 v1.0, A8 et T09](reference-jeu-2002.md#8-premiers-cas-de-recette),
[convention d'arrondi approuvée NBL-D05](decisions.md).

- Marchands. Les MP remises à un monde à soi et les MP reprises au même
  tour ne sont pas fournies à la primitive comme éligibles. Sept points
  par MP éligible, avec plafonnement collectif à deux MP par industrie
  présente. Partage de l'enveloppe au prorata. Pour 60 et 30 MP sur
  30 industries, 280 et 140 points.
- Explorateurs. Le monde de départ ajoute 100 PE au compteur courant.
  Le partage est égal entre les explorateurs éligibles, sous le plafond
  de 300 par bénéficiaire. Ne pas compter une présence au départ propre
  ou un sondage seul comme éligibles. Pour 400 après crédit et deux
  explorateurs, 200 chacun. Le reste reste au monde.
- Plus forts restes et éventuel départage rejouable suivent NBL-D05.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_shared_scores.py -v
```

Cette tranche ne calcule pas l'éligibilité depuis les flottes ni les
chargements. Elle ne modifie ni les résultats de points de l'empereur
ni les bonus de fin.
