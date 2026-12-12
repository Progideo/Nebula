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

## T09x — Solde privé des mondes de départ

La [règle R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VI.6 pp. 32–33 et § VIII.1 p. 47, attribue les points du
potentiel d’exploration (PE) aux Explorateurs présents en orbite
d’un monde de départ adverse. `settle_starting_world_potential`
reçoit les mondes attribués à la création de la partie et leur
solde précédent, les Explorateurs concernés et l’état final.
Ce calcul est distinct d’une première observation. Un joueur
peut marquer de nouveau au tour suivant s’il est encore présent.

Il faut au moins un VC ou VT en orbite au résultat. Deux
flottes du même joueur ne doublent pas sa part. Un VI ou VP
sans flotte, une enveloppe vide, un joueur d’une autre classe
ou la propre flotte du titulaire du départ ne comptent pas.
Seuls les mondes explicitement fournis comme départs comptent.

Le titulaire du départ est celui de la création, non le
propriétaire au début du tour. Si le propriétaire final d’un
départ diffère de ce titulaire, le lot est hors périmètre et le
calcul refuse de produire un bilan, sans consommer de tirage.
Il ne tranche pas les effets d’un changement de propriétaire
sur le PE et ne calcule rien au tour zéro.

La primitive existante `explorer_points` crédite les 100 PE du
tour une seule fois par départ et conserve le plafond individuel
de 300. Si le solde antérieur est de 300 et si deux Explorateurs
sont présents, ils marquent 200 chacun et le solde devient
zéro. Sans visite admissible, le crédit reste au monde.
L’arrondi entier D05 et ses tirages sont conservés par monde
dans le résultat, sans dépendre de l’ordre des entrées.

La [recette](../tests/test_shared_scores.py) couvre le plafond,
les départs indépendants, un tour suivant et un départage rejoué.
Le moteur, les profils jouables, le stockage, la MEVA et les
rapports publics ne sont pas modifiés.

## D32 et D34 — Parts égales et départ transféré

[D32](decisions.md) remplace pour le PE le partage D05. `explorer_points`
verse à chaque Explorateur éligible `min(300, ⌊(PE + 100) / n⌋)`,
sans tirage, et laisse le reste au monde. Avec un PE de 300 et trois
Explorateurs : 133 chacun, il reste 1.

[D34](decisions.md) lève le refus d’un départ transféré.
`settle_starting_world_potential` paie tout Explorateur présent sauf
le titulaire initial, que le monde soit à un autre joueur ou neutre.
Les sections précédentes qui décrivent le partage D05 du PE et le refus
d’un départ transféré sont remplacées par ces règles. La
[recette](../tests/test_shared_scores.py) couvre trois Explorateurs,
le plafond, l’ordre des entrées et le départ capturé.
