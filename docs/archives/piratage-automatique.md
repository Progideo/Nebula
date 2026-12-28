# D18 · Piratage automatique

Le profil optatif `piratage-automatique/1` prolonge `pillage-ordinaire/1`
sans modifier les anciens profils. Il applique le [PDF R02 du
14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VI.2, p. 27–28, § VII.3.4, p. 43 et § VIII.1, p. 47, complété par
[D18](../decisions/captures.md#nbl-d18--seuil-et-posture-du-piratage-acceptée-le-7-décembre-2026).
Le [cas historique Ludimail](https://nebula.ludimail.net/regles/piratage-capture.html)
illustre le maintien d'un monde neutre après une prise de flotte.

| Moment | Règle et oracle |
| --- | --- |
| Après le poids 16, avant les cadeaux du poids 17 | Pas d'ordre ni de tirage. L'orbite et les postures sont celles qui résultent des poids précédents. Un monde devenu neutre à la capture peut le rester malgré le gain de flottes. |
| Au seuil | Seuls les VC en guerre du Pirate attaquent. VC et VT en guerre des autres joueurs comptent en défense, ainsi que les VI et VP du monde s'il n'appartient pas au Pirate. Une défense de 10 résiste à 29 VC, pas à 30. Un seul VC suffit devant une flotte en paix sans autre défense. |
| Prise | Toutes les flottes de l'orbite n'appartenant pas au Pirate ou à ses alliés sont prises avec leur contenu. En orbite disputée, une enveloppe laissée neutre à la capture peut être prise pendant cette phase distincte. La mise en guerre est systématique, sans modifier la composition ni les MP transportées. Le calcul utilise l'état antérieur aux prises. |
| Score et rapport | Le Pirate reçoit 5 points par flotte possédée à la mise au point. Le rapport publié montre la flotte en guerre avec sa cargaison au nouveau propriétaire. Un autre joueur peut l'observer selon ses droits habituels, sans accès à cette cargaison. Le détail interne du calcul n'entre pas dans l'aperçu ni dans les rapports. Le marqueur historique `P` n'est pas ajouté par cette tranche. |

Le calcul isolé reçoit les alliances directionnelles et les teste. Un allié
déclaré par le Pirate participe à la défense s'il est en guerre mais n'est
jamais pris. Les déclarations ne sont pas raccordées à l'état complet de
ce profil. Sont aussi hors tranche le pillage par le Pirate et `PI/NPI`,
les cadeaux, les trésors, la variante multiclasse, la cargaison dépassant le
CAR du nouveau propriétaire et les cas déjà refusés par la garde de
blocage industriel variable. Aucune perte de cargaison n'est inventée.
Le [profil cumulatif suivant](phases-du-monde.md#pillage-du-pirate-sur-un-monde-possédé)
ajoute le pillage du Pirate sur un monde qu'il possède, sans modifier D18.
Le [profil D19](cargaison-changement-proprietaire.md) traite, dans un
profil distinct, le surplus lors d’un piratage réussi.

`tests/test_piracy_turn.py` couvre le seuil, les postures, le déroulement du
tour, le décompte des forces et du score, la comparaison des rapports,
la publication après redémarrage et le rejeu hors base.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_piracy_turn.py -v
```
