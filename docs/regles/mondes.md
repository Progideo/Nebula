# Les mondes

## Produire

Une **UP** (unité de production) demande une industrie, un habitant et une MP. Un monde a donc autant d’UP que le plus petit de ces trois nombres, moins les
industries bloquées. Le compte se fait à la fin du tour précédent : c’est le nombre d’industries actives que montre le compte rendu.

| Dépense | Coût |
| --- | --- |
| Un VC, VT, VI ou VP | 1 UP |
| Un robot (Robotron), un espion, un point de recherche | 1 UP |
| Une place de population de plus | 1 UP |
| Un habitant ou un robot qui émigre | 1 UP |
| Une industrie | 5 UP ; 4 pour l’Empereur |
| Une industrie faite de VI (poids 7) | 6 VI ; 5 pour le Missionnaire, 4 pour l’Empereur ; aucune UP |

Un robot construit arrive au poids 5 : il ne se transforme pas en VC, VI ou VP et n’émigre pas le même tour (NBL-D443).

Chaque UP consomme une MP. Un monde peut construire des VC et des VT pour toute flotte en orbite, même neutre ou celle d’un autre joueur (NBL-D384).

**Blocage.** Les VC en guerre bloquent des industries, ceux du neutre compris, sauf ceux d’un joueur qui a déclaré le propriétaire allié. Chaque VC au-delà de la défense en bloque une. La
défense vaut 2 par VI, 1 par VP et 1 par VC du propriétaire, même en paix. Un monde neutre se bloque de la même façon, et ses VC neutres le défendent (NBL-D508).

**Un monde pris au poids 5** sert le même tour, aux poids 6 et 7 : ses industries actives construisent des industries, et ses VI se changent en industries (NBL-D507).
Le compte rendu donne les industries actives de tout monde vu.

Fichiers : `regles/phases/production.py`, `regles/industry.py`, `regles/industry_blockade.py`, `regles/order_fit.py`.

## Vivre

- **Croissance** : 10 % par tour jusqu’au plafond, et 2,5 % de plus par mise en valeur de la population. La fraction d’habitant se tire au sort.
- **Pas de croissance** sur un monde neutre, robotisé, pris ou pillé ce tour. Sur un monde entièrement converti, les enfants naissent convertis.
- **Surpopulation** : au début du tour, chaque habitant au-delà du plafond a une chance sur deux de mourir. Les robots ne meurent pas ainsi.
- Un monde sans habitant ni robot est toujours neutre.

Fichiers : `regles/phases/upkeep.py`, `regles/population.py`.

## Extraire

- Un monde possédé extrait chaque tour autant de MP que sa **capacité minière**, s’il a assez d’habitants libres. Un habitant qui a servi à une UP ce tour, ou qui
  vient de naître, n’extrait pas.
- La capacité augmente de 1 tous les sept tours de possession, jusqu’à 10. La capacité gagnée sert dès le tour même.
  Un monde de capacité nulle n’en gagne que par une mise en valeur ou par la Chose.
- Un monde pris ce tour n’extrait rien. Un monde offert extrait (NBL-D386). Dans les deux cas, le compte des sept tours repart de zéro.
- Un monde pillé n’extrait rien pendant quatre tours, celui du pillage compris.

Fichiers : `regles/phases/upkeep.py` (qui extrait, et quand), `regles/mining.py` (combien).

## Mettre en valeur

L’Explorateur sacrifie des VC en orbite (ordre MEVA, poids 12). Chaque VC donne, au choix :

- **population** : 5 places et 2,5 % de croissance de plus, pour toujours ;
- **mine** : trois tours d’avance vers le prochain point de capacité.

Un monde accepte huit améliorations au plus. Chaque première observation du monde par un Explorateur en retire une.

Fichiers : `develop_worlds` dans `regles/phases/production.py`, `regles/meva.py`.

## Chercher

Un point de recherche coûte 1 UP. Les points s’ajoutent d’un tour à l’autre, et un niveau acquis sert dès le poids 3 du même tour.

| Recherche | Effet | Départ | Maximum | Points par niveau |
| --- | --- | --- | --- | --- |
| DEP | Mondes parcourus par tour | 3 | 7 | 10 ; Pirate 9, Marchand 8, Explorateur 6 |
| ATT | Force des tirs | 1 | 10 ; Empereur 12, Explorateur et Marchand 9 | 10 ; Empereur 5, Explorateur et Marchand 12 |
| DEF | Résistance | 1 | 10 ; Antiquaire 12, Explorateur 9, Marchand 8 | 10 ; Antiquaire 5, Pirate 11, Explorateur et Marchand 12 |
| CAR | Places d’un VT | 1 | aucun | 10 ; Antiquaire 8, Marchand 5 |
| RAD | Coordonnées des mondes | 0 | 3 | 5 ; Explorateur 4 |
| ALI | Détail des flottes et des joueurs | 0 | aucun | 5 ; Antiquaire 4, Explorateur 3 |

Fichier : `regles/research.py`.
