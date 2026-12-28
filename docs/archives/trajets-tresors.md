# T09k — Trajet ordinaire d’une flotte porteuse

Le profil optatif `tresors-trajets-ordinaires/1` prolonge
`tresors-web/1`. Un trésor embarqué accompagne sa flotte sur
un itinéraire ordinaire de plusieurs sauts. Le composeur de
trajet et les projections restent les mêmes. Les profils antérieurs
conservent leur comportement, limité au saut direct pour une
flotte porteuse.

Le [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ V.3 p. 24 et § V.5 pp. 25–26, ne donne aucun encombrement aux
trésors et demande au moins un vaisseau pour déplacer la flotte.
Le trajet historique `F_f MM …` emprunte les liaisons dans la limite
du DEP. Selon § VIII.1 pp. 46–47, le chargement de la pièce au
poids 12 précède le trajet au poids 14. Le moteur respecte ces
phases, sans ajouter de syntaxe à l’écran.

| Cas | Résultat attendu |
| --- | --- |
| Itinéraire admis, depuis l’ouverture ou après chargement au poids 12 | Chaque saut est enregistré. Le trésor garde le même support et rejoint l’orbite d’arrivée, y compris lors d’un aller-retour. |
| Aucun vaisseau au moment du mouvement | Le trajet ne se fait pas. La pièce reste sur la flotte qui conserve son orbite. |
| Trou noir, embuscade ou perte partielle de coques sur le porteur | Ce lot ne les ouvre pas. Une embuscade effectivement planifiée sur le porteur reste hors tranche même sans perte. Les autres gardes sur l’orbite et le changement de propriétaire ne sont pas élargies. |
| Publication et tour suivant | Le propriétaire retrouve ses pièces à la nouvelle orbite. Les inventaires adverses restent cachés. Le rapport précédent demeure inchangé et un déchargement ultérieur se fait sur le monde d’arrivée. |

Le [cas de moteur](../../tests/test_treasure_route_turn.py) distingue
la saisie d’un chemin valide, l’effet au poids 14 et les interactions
hors tranche. L’aperçu ne calcule pas les dangers cachés du trajet.
La [recette du pilote](../../tests/test_treasure_route_pilot.py) confirme
le dépôt depuis le composeur, la reprise du résultat et le rejeu des
deux tours sans base SQLite. Le déchargement ultérieur ne modifie
pas l’inventaire du rapport précédent.
