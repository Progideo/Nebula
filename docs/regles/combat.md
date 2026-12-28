# Le combat

Tout se passe au poids 14, dans cet ordre : tirs sur les protections, sur les mondes, sur les flottes, puis déplacements et embuscades, attaques de robots, bombes.

## Un tir

1. **Touches** = (VC × ATT + VT × 30) ÷ 100, arrondies au-dessus.
2. **Résistance** de la cible = la moyenne de ses vaisseaux (DEF pour un VC, 70 pour un VT) ÷ 100, multipliée par 1 + cargaison ÷ places. Une
   flotte qui quitte le monde ce tour-ci divise ce nombre par deux, sauf dans une embuscade.
3. **Pertes** = touches × résistance, arrondies au-dessus. Les VC tombent d’abord.

| Niveau | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ATT | 50 | 55 | 61 | 67 | 73 | 81 | 89 | 97 | 107 | 118 | 130 | 143 |
| DEF | 100 | 90 | 81 | 73 | 66 | 59 | 53 | 48 | 43 | 39 | 35 | 31 |

*Exemple.* 10 VC d’ATT 1 tirent sur 20 VC de DEF 1 sans cargaison : 10 × 50 ÷ 100 = 5 touches, résistance 1, donc 5 VC perdus. Si la cible s’en va : 3.

- Les tirs entre flottes sont simultanés : une flotte détruite a tiré. Plusieurs tirs sur une même flotte sont arrondis un par un, puis leurs pertes s’ajoutent (NBL-D383).
- Plusieurs tirs sur un même monde se suivent par numéro de flotte : chacun vise ce que le précédent a laissé (NBL-D438).
- Le neutre se défend avec un niveau 1 partout.

Fichiers : `regles/duel.py`, `regles/combat_turn.py`.

## Les cibles

| Tireur | Cible | Ce qui tombe |
| --- | --- | --- |
| Flotte | Flotte en orbite du même monde | VC, puis VT |
| Flotte | Protections du monde | Moitié VI, moitié VP ; l’unité impaire va aux VP |
| Flotte | Populations | VP, puis habitants ou robots |
| Flotte | Industries | VI, puis industries |
| VI ou VP | Flotte en orbite | VC, puis VT |
| VP | Convertis ou non-convertis de leur propre monde | Autant d’habitants que de touches |

Un habitant, un robot ou une industrie compte comme un VC de défense ; mais sur son propre monde, chaque touche en détruit un (NBL-D440). Un monde vidé de ses habitants devient neutre.

Un **tir conditionnel** part seulement si le propriétaire de la cible (pour des convertis, leur Foi) agresse le tireur ou un de ses alliés, sur ce même monde, par un tir direct, une attaque de
robots ou une bombe. Il n’en déclenche pas d’autre.

Fichiers : `regles/protection_turn.py`, `regles/world_fire_turn.py`, `regles/battery_turn.py`.

## Les embuscades

Une flotte qui **traverse** un monde y subit le tir des flottes en guerre et des VI et VP des autres joueurs, avec une **force doublée**. Ni le départ ni l’arrivée ne
comptent. Le neutre embusque aussi.

N’embusquent pas :

- une flotte en paix, une flotte qui se déplace, ou une flotte ou un groupe de protections qui a reçu un autre ordre exclusif ;
- un joueur qui a déclaré le voyageur **allié** : c’est la déclaration de celui qui embusque qui compte ;
- un joueur qui a annulé ses embuscades, sur ce monde ou partout.

Les tirs se suivent : VP, VI, puis flottes par numéro. Chacun vise ce que le précédent a laissé. Une flotte vidée s’arrête sur place. Ceux qui
embusquent tirent avec les vaisseaux qu’ils avaient avant les tirs du poids 14.

Fichier : `regles/ambush_turn.py`.

## Les robots

Un robot tue quatre habitants ; quatre habitants détruisent un robot, et le reste en détruit un aussi. Robots contre robots, le plus nombreux garde la
différence, moins la somme de tous les autres.

- Une flotte du Robotron transforme des VC en robots, deux par VC, et les lance sur le monde d’orbite.
- Les robots émigrés, déchargés ou construits se battent de la même façon au poids 5. Seule exception : contre des robots construits sur place et seuls à
  arriver, les pertes sont arrondies au plus proche.

Fichiers : `regles/phases/robots.py`, `regles/phases/arrivals.py`.

## Les bombes

Toute classe peut changer 25 VC d’une flotte en une bombe (poids 15), puis la larguer un tour suivant (poids 14). Une flotte n’en porte qu’une. Le monde perd ses
habitants, ses places, ses industries, ses protections, ses MP et sa mine. Son nom et ses trésors restent, et les flottes en orbite ne souffrent pas. Les points perdus ou gagnés sont dans [les classes](classes-et-points.md#points-perdus).

Fichier : `regles/phases/bombs.py`.
