# RAD 0 à 3 · Coordonnées dans le rapport officiel

Le profil `radar-ordinaire/1` reprend les ordres de `transferts-ordinaires/1` et active les quatre niveaux RAD dans les rapports publiés. Le niveau vient de l’état officiel du joueur. Aucun ordre de recherche, nouveau droit ALI, nouvelle classe ou changement d’interface n’est ajouté. Les profils précédents restent au RAD 1.

| Niveau | Ce que le rapport peut localiser | Ce que le niveau ne révèle pas |
| --- | --- | --- |
| RAD 0 | Aucune coordonnée exacte dans le rapport courant. | Les mondes déjà signalés ou vus gardent leurs renseignements habituels, sans position exacte. |
| RAD 1 | Les mondes possédés par le joueur. | Aucune nouvelle position des mondes adverses seulement vus. |
| RAD 2 | RAD 1, plus les mondes ordinaires vus dans le rapport courant, y compris les renseignements d’un sondage ordinaire. | Pas de rencontre, droit de messagerie ou point d’observation déduit du sondage. |
| RAD 3 | RAD 2, plus les coordonnées des voisins directs des mondes ordinaires vus. | Ni propriétaire, ni stock, ni flotte, ni liaison supplémentaire chez un voisin seulement signalé. Aucun voisin du voisin n’est signalé du seul fait de cette localisation. |

Les niveaux supérieurs à zéro conservent les anciennes coordonnées exactes déjà publiées. Observer un monde ne rafraîchit sa position que si le RAD courant peut la localiser. À l’inverse, localiser un ancien monde comme voisin ne rafraîchit ni le détail ni la date de sa dernière observation. Les archives déjà publiées ne sont pas réécrites. Un rapport RAD 0 n’exporte pas une coordonnée présente dans un ancien renseignement d’entrée.

Un trou noir inconnu et un monde ordinaire seulement signalé ont la même projection au RAD 3. Ils peuvent avoir des coordonnées, mais aucune nature révélée. Sonder un trou noir autorise son identification privée, pas la lecture de ses autres liaisons ni une nouvelle position exacte par ce seul fait. Une coordonnée peut toutefois être conservée ou obtenue indépendamment par le RAD 3 depuis un monde ordinaire visible. Les coordonnées acquises ne déclenchent ni relevé de flottes étrangères ni rencontre. Ces droits suivent les observations et rencontres habituelles.

Sources consultées : [R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf), § IV.3.4, p. 17 pour RAD, § III.3, p. 9 et § V.1, p. 22 pour les trous noirs, et [référence § 5](../regles/reference-jeu-2002.md#5-visibilité-et-parcours-joueur). Le [tour zéro](tour-zero.md) possédait déjà les règles de localisation initiale et conserve le même contrat.

La recette compare deux joueurs, prouve qu’une variation du stock/cargo ou des coordonnées invisibles ne modifie pas l’aperçu, et vérifie les niveaux avec un compte rendu après réouverture SQLite. Elle compare aussi le rapport initial et le premier rapport officiel à visibilité identique. Aucun champ de sauvegarde n’est ajouté.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_radar_projection.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```
