# Les classes et les points

Les coûts de recherche et d’industrie propres à chaque classe sont dans [les mondes](mondes.md).

## Points de chaque tour

| Classe | Ce qu’elle seule sait faire | Points |
| --- | --- | --- |
| **Antiquaire** | Confier et recevoir des trésors ; fonder des musées et des familles | Trésors, musées, familles : voir plus bas |
| **Empereur** | Industries et ATT moins chères | 1 pour 10 habitants (robots exceptés), par industrie, par industrie active et par point de capacité minière |
| **Explorateur** | Mettre en valeur ; reconnaître un trou noir voisin | 20 par monde localisé ; 40 à la première observation d’un monde, moins 10 par observation ou mise en valeur déjà faite ; 20 par mise en valeur ; potentiel des départs |
| **Marchand** | Changer des VC, des VI et des VP en VT | 7 par MP livrée sur un monde industrialisé qui n’est pas à lui, même neutre ; 1 par PC déchargé, 15 s’il déconvertit |
| **Missionnaire** | Convertir ; déclarer le Jihad | 5 par monde, 20 de plus s’il est entièrement converti ; 1 pour 10 convertis ; 2 par martyr |
| **Pirate** | Pirater les flottes ; gagner des points en pillant | 5 par flotte ; pillages |
| **Robotron** | Construire, transformer et lancer des robots | 20 par monde robotisé ; 2 par vaisseau, habitant ou industrie détruit ; 200 par bombe larguée |

Précisions :

- **Localisé** : décrit dans le compte rendu, ou trou noir sondé ou traversé. **Observé** : l’Explorateur y finit le tour avec un vaisseau, un VI ou un VP. Une observation compte une
  fois par Explorateur ; son monde de départ ne rapporte rien.
- **Potentiel des départs** : chaque monde de départ gagne 100 par tour. Les Explorateurs présents, sauf celui qui en est parti, se partagent la réserve, 300 au plus chacun.
- **Livraisons** : sur un monde, tous les Marchands réunis sont payés pour deux MP par industrie au plus. Une MP rechargée le même tour ne compte pas.
- **Habitants et convertis** : ceux qui sont à bord de ses flottes comptent aussi (NBL-D394).
- **Martyr** : converti tué par un autre joueur, sauf si ce joueur est la cible du Jihad de sa Foi.
- **Transformer des robots** : 2 robots font un VC, un VI ou un VP (poids 3) ; 12 robots font une industrie (poids 6).

## Points perdus

- Robotron excepté, détruire un habitant coûte 1 point. Larguer une bombe coûte 100 points, **plus** 1 par habitant tué.
- Le Missionnaire perd aussi 1 point par vaisseau détruit. Une industrie détruite ne lui coûte rien.
- Un robot détruit par le tir d’une flotte compte comme un vaisseau (NBL-D441). Détruit autrement, il ne compte pas.
- Quand des robots émigrés ou déchargés l’emportent, la part des victimes qui revient aux robots tombés ne compte pas (NBL-D465).
- Un habitant tué à bord d’une flotte ne coûte et ne rapporte rien, à aucune classe (NBL-D441).

**Le Jihad** vise un joueur déjà rencontré et peut changer après cinq tours. Contre sa cible, le Missionnaire gagne 4 niveaux d’ATT, et 2 points par vaisseau ou
habitant détruit au lieu d’en perdre 1. Les 2 points, mais pas les 4 niveaux d’ATT, valent aussi pour les VI, les VP et les habitants d’un monde **corrompu** par la cible : elle le possède, elle
fut la première à le posséder, ou elle l’a possédé cinq tours en tout. Une bombe sur un tel monde ne coûte rien.
Le Missionnaire, et lui seul, lit dans son rapport lesquels des mondes vus ce tour sont corrompus par sa cible (NBL-D511).

Fichiers : `regles/phases/scoring.py`, `regles/destruction_scores.py`, `regles/jihad_turn.py`, `regles/exploration.py`, `regles/shared_scores.py`.

## Pillages

| Pillage du même monde | 1er | 2e | 3e | 4e | 5e et suivants |
| --- | --- | --- | --- | --- | --- |
| Pirate | +80 | +50 | +40 | +30 | +20 |
| Autre classe | −40 | −25 | −20 | −15 | −10 |

## Trésors

Un trésor rapporte chaque tour à qui possède son monde ou sa flotte. Il porte un nom et un adjectif. Chaque classe en recherche un de chaque :

| Classe | Nom | Adjectif |
| --- | --- | --- |
| Antiquaire | statue | ancien |
| Empereur | couronne | royal |
| Explorateur | arche | perdu |
| Marchand | monnaie | doré |
| Missionnaire | croix | sacré |
| Pirate | épée | brillant |
| Robotron | machine | noir |

| Points par tour | Antiquaire | Autres classes |
| --- | --- | --- |
| Ni le nom ni l’adjectif / l’un des deux / les deux | 15 / 30 / 90 | 0 / 5 / 15 |
| Adjectif « maudit » | rien de moins | −10 |
| Diamants, du petit au gigantesque | 30, 30, 40, 40 | 10, 20, 30, 40 |
| Mangeurs, du petit au gigantesque | 30, 30, 40, 40 | −15, −30, −35, −40 |
| Tome magique | 30 | 0 |
| La Chose | 15 | 0 |

**Collections de l’Antiquaire**, sur un même monde à lui. Un **musée** (12 trésors ou plus) rapporte 100 par tour, et 1 000 à la fin. Une **famille** (5 trésors du même nom, ou
du même adjectif) rapporte à la fin selon sa taille, et un dixième de ce nombre chaque tour :

| Trésors | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Points à la fin | 100 | 150 | 250 | 400 | 600 | 850 | 1 150 | 1 500 | 1 900 | 2 350 |

Une famille de même nom s’arrête à 1 900.

**Au dernier tour**, toute classe gagne aussi :

- 500 par tome possédé au-delà du deuxième ;
- 500 (1 500 pour l’Antiquaire) pour tous les trésors de la partie qui portent le nom qu’elle recherche, et autant pour son adjectif.

**La Chose** agit un tour sur deux environ chez un joueur : elle change son monde, ses technologies ou son score, lui montre des mondes, ou s’en va. Chez un
neutre, elle change de monde à chaque tour. L’administration peut la retirer jusqu’au départ.

Fichiers : `regles/treasure_scores.py`, `regles/treasure_inventory.py`, `regles/thing_turn.py`.
