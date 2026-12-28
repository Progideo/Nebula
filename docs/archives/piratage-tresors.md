# T09l — Trésors embarqués sur une flotte piratée

Le profil optatif `tresors-piratage/1` reprend
`tresors-trajets-ordinaires/1` et le piratage déjà en place.
Le [règlement R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VI.2.2 p. 28, donne au Pirate la flotte et ce qu’elle transporte.
Selon § VIII.1 p. 47, ce piratage automatique suit la capture
et les pillages et nommages du poids 16, avant les cadeaux du poids 17. La flotte prise
est en guerre conformément à [D18](../decisions/captures.md#nbl-d18--seuil-et-posture-du-piratage-acceptée-le-7-décembre-2026).

| Effet | Oracle |
| --- | --- |
| Forces au seuil | Pour 12 unités défensives, 35 VC pirates en guerre ne suffisent pas. À 36, la flotte est prise sans nouvel ordre ni tirage. |
| Trésors et capacité | Les pièces ordinaires et spéciales restent sur la même flotte et à la même orbite. La prise crédite le seul détenteur final. [D19](../decisions/captures.md#nbl-d19--excédent-de-cargaison-lors-dun-changement-de-propriétaire-acceptée-le-7-décembre-2026) retire seulement les MP excédentaires. Dans la recette, 12 MP deviennent 10 et aucune pièce ne disparaît. |
| Pièces au sol | Le piratage ne change pas le propriétaire d’un monde. Une pièce déjà au sol, y compris après un déchargement, ne suit pas la flotte. |
| Rapport et reprise | Après publication, le Pirate voit les nouvelles pièces dans son inventaire. L’ancien détenteur conserve son rapport précédent mais ne voit pas les pièces dans son inventaire courant. Après réouverture de la partie, le dossier privé permet le rejeu sans la base SQLite. |

Le [cas de recette](../../tests/regles/test_treasure_piracy_turn.py) couvre
le seuil, le changement de propriétaire et la reprise.
Les profils antérieurs gardent leur refus du cas porteur.
Les autres conditions de piratage, d’alliance, de blocage,
de combat et de trajet ne sont pas élargies.
