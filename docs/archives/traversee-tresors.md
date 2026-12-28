# T09n — Traversée directe d’un trou noir avec des trésors

Le profil optatif `tresors-traversee-trou-noir/1` prolonge
`marchand-livraisons-reprises/1`. Il raccorde les pièces embarquées
à la traversée directe déjà résolue selon [D14](../decisions/combat.md#nbl-d14--traversée-dun-trou-noir-et-pertes-de-flotte-acceptée-le-7-décembre-2026).
Une flotte porteuse reste le même support à la sortie, qu’elle
ait perdu zéro, une partie ou la totalité de ses coques.

Le [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§§ III.3–4 p. 9, attribue la perte aux vaisseaux et définit
l’enveloppe comme indestructible. Le § V.3 p. 24 permet à
une flotte, même vide, de porter des trésors sans encombrement.
Combinés avec D14, ces passages conduisent à conserver les pièces
dans l’enveloppe téléportée, indépendamment des MP excédentaires.
Cette interprétation ne change pas D27, qui concerne les tirs.

| Situation | Résultat |
| --- | --- |
| Une pièce se trouve à bord à l’ouverture ou après le poids 12. | Le saut direct au poids 14 amène cette pièce à la sortie tirée, sans transfert ni nouvelle liaison. |
| Deux VC, trois VT, CAR 2 et six MP. | Si un VC et un VT sont perdus, le porteur arrive avec un VC, deux VT, cinq MP et les mêmes pièces. |
| Toutes les coques sont perdues pendant le saut. | L’enveloppe arrive vide de coques et sans MP. Les pièces restent à bord et n’entrent au score que du détenteur final, s’il y en a un. [D15](enveloppes-vides.md) continue de régir l’attribution. |
| La flotte est déjà sans coque avant le saut. | Elle ne quitte pas l’orbite et aucun tirage de traversée n’est effectué pour cet ordre. |

Le bassin de sortie garde tous les mondes ordinaires, y compris
le départ. Une garde ultérieure n’entraîne aucun nouveau tirage.
Le rapport du joueur ne montre que son passage et ses inventaires
propres. Les anciens profils et les trajets à plusieurs sauts
incluant un trou noir ne changent pas.

La [recette](../../tests/regles/test_treasure_black_hole_turn.py) vérifie
les pertes, les rapports distincts et le rejeu du tour.
