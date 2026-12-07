# T10c · Noms connus dans le rapport officiel

Le profil optatif `noms-connus/1` prolonge `pillage-du-pirate/1` et
publie une rubrique individuelle des pseudonymes connus. Elle reste distincte de la mémoire des rencontres
qui ouvre la messagerie. Les profils précédents n'ajoutent aucune
rubrique. Ce lot ne crée aucun nouvel écran et n'autorise pas encore
les déclarations ni les cadeaux dans le moteur.

Sources : [R02, 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
§ VII.3, p. 42, et § VIII.1, p. 47.
L'[exemple historique de la rencontre et du cadeau](https://nebula.ludimail.net/regles/rencontre-cadeau.html)
place l'acquisition des noms après les cadeaux, à la mise au point.
La [référence du projet, § 5 et A9](reference-jeu-2002.md#5-visibilité-et-parcours-joueur)
distingue connaissance du nom et rencontre web. La rubrique est
directionnelle au sens de `PublishedNames`.

**Périmètre de l'acquisition.** Le cas raccordé est la présence
co-orbitante de flottes non vides effectivement observables à la fin
du tour. Cette même observation permet au pilote de déterminer une
rencontre, mais le registre existant de la messagerie n'est pas une
source de noms. Ni le sondage, ni une trace de passage, ni le seul
signalement d'un monde ne remplissent la rubrique dans ce profil.
Les autres circonstances historiques d'acquisition ne sont pas
extrapolées. Un nom déjà attesté par le rapport précédent reste connu
lorsque le contact cesse.

Le rapport contient uniquement des pseudonymes locaux à la partie.
Une rubrique initiale de confiance est rattachée à un seul joueur
et au tour officiel. Il faut fournir toutes les rubriques ou aucune.
Ainsi une rubrique peut dire que C connaît A sans dire que l'inverse
est vrai. Aucun droit d'échange n'est ajouté sans rencontre mutuelle
officielle et publiée. Au redémarrage, le point de reprise restitue
la rubrique déjà publiée, sans recalcul et sans fournir de nouveaux
champs aux anciens rapports. Une première rencontre au tour 4 ne
permet aucune référence au poids 1 ou 17 du tour 4. Le rapport publié
du tour 4 fournit le nom pour un ordre au tour 5.

La recette `tests/test_published_names_turn.py` vérifie la publication
après redémarrage, la persistance après le départ des flottes,
l'absence de nom issu du seul sondage, l'isolation du tiers, le format
antérieur et la séparation des droits de messagerie.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_published_names_turn.py -v
```
