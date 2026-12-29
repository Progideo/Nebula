# Le déroulement

## Une partie

- De 7 à 24 joueurs, avec au moins un joueur de chacune des sept classes. L’administrateur peut forcer le départ avec moins de joueurs : une IA tient alors
  chaque classe restée libre, ou chaque place vide d’une partie CRUEL (NBL-D515).
- L’univers est tiré au hasard, à raison de 21 mondes par joueur (de 16 à 30, au choix, dans une partie créée par un administrateur). Ses bords se rejoignent. Un monde a de 1 à 8 liaisons ; certains sont des trous noirs.
- Tous les départs se valent à trois sauts : chacun a 3, 7 puis 8 mondes autour de lui, aucun trou noir, presque autant de liaisons, et des mondes de valeur proche (NBL-D504).
- Chacun part avec cinq flottes vides, en guerre, et un monde : 50 populations pour 100 places, 30 industries, 30 MP, 2 de capacité minière, 1 VI et 1 VP.
  Le Robotron a 40 robots au lieu des 50 populations ; celles du Missionnaire sont toutes converties.
- Le dernier tour est la moyenne des vœux des inscrits (de 10 à 40), arrondie au plus proche, la demie au nombre pair (NBL-D466). Une IA n’y compte pas (NBL-D512). Il reste secret jusqu’à la fin.
- Le plus grand score au dernier tour gagne. À égalité, les joueurs sont ex æquo.

Fichiers : `creation/launch.py`, `creation/archive_galaxy.py`, `creation/map_balance.py`, `creation/start_balance.py`, `site/departures.py`.

## Un tour

1. Chacun prépare ses ordres et les envoie. Un nouvel envoi remplace le précédent, jusqu’à l’échéance.
2. À l’échéance, ou plus tôt si l’arbitre clôt le tour (NBL-D513), les derniers ordres envoyés sont figés. Qui n’a rien envoyé ne donne aucun ordre ; ses mondes vivent quand même.
3. Le tour est calculé, puis chacun reçoit son compte rendu.

Un tour est le même calcul pour tous, quel que soit l’ordre des envois. Le hasard est tiré une seule fois et gardé : un tour rejoué donne le même résultat.

L’envoi refuse ce que le joueur pouvait savoir impossible, comme un budget dépassé, ou contraire, comme deux tirs d’une même flotte. En saisie Legacy, l’ordre des lignes départage deux ordres contraires : la première compte, sauf pour une posture ou une déclaration, où c’est la dernière (NBL-D505). Pour le reste, un ordre qui demande trop est réduit à ce qui est possible (NBL-D443). Un ordre devenu impossible est sans effet, avec son motif. Une situation que le
moteur ne sait pas jouer rend sans effet l’ordre en cause ; le tour se termine quand même (NBL-D339).

## Les phases du tour

Le règlement les appelle des « poids ». Dans un même poids, tout se passe en même temps, sauf mention contraire.

| Poids | Ce qui se passe | Fichier de `regles/phases/` |
| --- | --- | --- |
| ouverture | Surpopulation : chaque habitant en trop a une chance sur deux de mourir | `opening.py` |
| 1 | Alliances, autorisations, paix et guerre, embuscades annulées, Jihad | `opening.py` |
| 2 | Sondages | `production.py` |
| 3 | Vaisseaux, robots, recherche, espionnage | `production.py` |
| 4 | Places de population | `production.py` |
| 5 | Émigrations et déchargement de populations et de robots, puis leurs combats | `arrivals.py` |
| 6, 7 | Industries construites, puis VI changés en industries | `production.py` |
| 8, 9, 10 | Déchargement des MP, des PC, puis des trésors | `cargo.py`, `faith.py` |
| 11 | Transferts de vaisseaux ; un vaisseau reçu ne repart pas | `cargo.py` |
| 12 | Chargement des trésors, puis mises en valeur | `cargo.py`, `production.py` |
| 13 | Chargement des populations et des robots, puis des MP | `cargo.py` |
| 14 | Tirs, déplacements et embuscades, attaques de robots, bombes larguées | `combat.py`, `movement.py`, `robots.py`, `bombs.py` |
| 15 | Bombes construites, la Chose, conversions, captures | `bombs.py`, `conquest.py`, `faith.py` |
| 16 | Noms, puis pillages | `conquest.py` |
| 17 | Piratage, puis cadeaux | `conquest.py` |
| mise au point | Naissances, extraction des MP, industries actives, puis points | `upkeep.py`, `scoring.py` |

À retenir :

- Une flotte construite au poids 3 peut partir au poids 14 du même tour. Un monde pris au poids 5 peut construire des industries, transférer, charger ou
  tirer au même tour (NBL-D507).
- Une flotte qui se déplace a déjà chargé : elle ne décharge à son arrivée qu’au tour suivant.
- Une flotte tire, se déplace, attaque avec des robots, largue une bombe **ou** est offerte : un seul de ces ordres par tour.

## Les parties CRUEL

Huit joueurs, tous Empereurs, pendant vingt tours connus de tous. Les règles sont les mêmes, sauf :

- pas de diplomatie, sauf si l’administrateur l’ouvre avant le départ ;
- piratage par tous, à vingt contre un (voir [les prises](prises.md)) ;
- des mondes plus peuplés, et des départs plus égaux entre eux ;
- le score du premier et le rang du joueur paraissent dans le compte rendu des tours 10 et 15.

Décisions NBL-D468 à NBL-D470 et NBL-D509. Fichiers : `creation/start_cruel.py`, `is_cruel` dans `regles/orders.py`.

## Les parties sans diplomatie

L’administrateur ouvre ou ferme la diplomatie à la création, puis jusqu’au départ (NBL-D510). Une partie standard l’a d’ordinaire, une partie CRUEL non. Sans elle :

- ni allié, ni autorisation, ni cadeau, ni message entre joueurs, ni carte ou fiche montrée ;
- aucune flotte en paix, aucune embuscade annulée.

Chacun peut toujours écrire à l’arbitre de la partie, s’il y en a un. Fichier : `game_profile` et `diplomacy_supported` dans `regles/orders.py`.
