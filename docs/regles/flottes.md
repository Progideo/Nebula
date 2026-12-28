# Les flottes

## Les vaisseaux

| Vaisseau | Où | Ce qu’il fait |
| --- | --- | --- |
| VC | Flotte | Combat, porte 1 unité |
| VT | Flotte | Porte autant d’unités que le niveau CAR, combat mal |
| VI | Monde | Protège les industries |
| VP | Monde | Protège les populations |

- **Transferts** (poids 11) : entre flottes en orbite du même monde, entre un monde et une flotte, ou entre les VI et les VP d’un monde. On donne ses vaisseaux à
  qui l’on veut, neutre compris (NBL-D392, NBL-D449). Un VI ou un VP qui rejoint une flotte devient un VC, et l’inverse. Tous les départs se font avant les arrivées.
- Le **Marchand** seul change des VC, des VI et des VP en VT.
- Une flotte sans vaisseau existe encore : elle ne bouge pas et ne tire pas, mais peut recevoir des vaisseaux et larguer la bombe qu’elle porte (NBL-D350).
- Une flotte **en guerre** peut prendre un monde, tendre une embuscade, bloquer des industries, pirater et convertir. Une flotte **en paix** ne fait rien de tout
  cela, mais peut tirer sur ordre.

Fichier : `regles/vessel_transfers.py`.

## Se déplacer

- Une flotte parcourt au plus autant de liaisons que le niveau DEP de son joueur. Un monde traversé peut lui tendre une [embuscade](combat.md#les-embuscades).
- **Trou noir** : la flotte y perd un nombre de vaisseaux tiré au sort, de zéro à tous, puis ressort sur un monde ordinaire au hasard. Son trajet s’arrête là.
- **Sonder** (poids 2) dépense un VC, un VI ou un VP, et montre un monde voisin tel qu’il est en fin de tour. La cible n’en sait rien.

Fichiers : `regles/phases/movement.py`, `regles/black_hole_turn.py`.

## Transporter

Une MP, un habitant ou un robot prend une place. Une flotte a une place par VC, et le niveau CAR de son joueur par VT.

| Cargaison | Charger | Décharger |
| --- | --- | --- |
| MP | Poids 13 : sur son monde, ou avec l’autorisation du propriétaire | Poids 8 : partout |
| PC (des MP) | | Poids 9 : partout ; chaque PC a une chance sur deux de déconvertir un habitant, et disparaît |
| Habitants, robots | Poids 13 : sur son monde, ou avec l’autorisation du propriétaire | Poids 5 : sur son monde, avec l’autorisation du propriétaire, ou sur un monde neutre sans habitant |
| Trésor | Poids 12 : voir ci-dessous | Poids 10 : sur le monde d’orbite, quel que soit son propriétaire |

- Quand les MP manquent, les flottes du propriétaire se servent d’abord, dans l’ordre de leurs numéros. Le reste se tire au sort, une MP à la fois (NBL-D479).
- Seul un Missionnaire charge des convertis, et de sa seule Foi.
- Sur une flotte, les habitants, les robots et les MP se chargent dans l’ordre de saisie : les premiers demandés prennent la place (NBL-D480).
- Un monde vidé par un chargement reste à son propriétaire pendant les combats, puis devient neutre.
- Le déchargement d’habitants s’arrête à 10 au-delà du plafond, émigrés du tour compris. L’émigration, elle, n’a pas de limite.
- Une flotte qui perd des vaisseaux perd, au prorata, ce qui ne tient plus à bord (NBL-D464).
- Un trésor ne prend pas de place. Il passe d’un monde à une flotte du même joueur. Toute autre remise est réservée aux Antiquaires : ils confient un trésor à
  toute flotte en orbite, et leurs flottes peuvent en recevoir d’un autre joueur (NBL-D358, NBL-D450).

Fichiers : `regles/phases/cargo.py`, `regles/logistics_turn.py`, `regles/treasure_inventory.py`.
