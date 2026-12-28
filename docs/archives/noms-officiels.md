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
La [référence du projet, § 5 et A9](../regles/reference-jeu-2002.md#5-visibilité-et-parcours-joueur)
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

## T10d · Rattacher les noms au lot gelé

Le profil optatif `noms-geles/1` prolonge `noms-connus/1`. À
l'ouverture, le serveur requiert un rapport publié au tour précédent
avec une rubrique de noms pour chaque joueur, y compris les rubriques
vides. Au gel, il relit ces seules publications, sans prendre un
rapport non publié, une rencontre web ou une donnée de saisie pour
source. Le lot moteur conserve cette rubrique pour chaque joueur,
même si celui-ci n'a déposé aucun ordre. Le jeu, le tour source,
le pseudonyme du rapport et les noms doivent être rattachés au bon
joueur et à la bonne partie. Les doublons et les noms hors partie
sont refusés.

Les noms et leurs rubriques sont triés par pseudonyme, sans changer
leur appartenance. Le gel conserve le SHA-256 de cet ensemble en plus
du SHA-256 du lot avant liaison. La référence finale est le SHA-256
des deux empreintes sous `nebula/lot-gele/2`. Ainsi une autorisation
ou un plan aléatoire préparés pour un lot avec d'autres noms ne
peuvent pas valoir pour ce lot. À résolution et à reprise, la liaison
est comparée aux sources officielles. À publication, la projection
du tour suivant reprend la rubrique de ce gel, jamais un brouillon.

Le dossier interne `nebula/rejeu-arbitrage/2` conserve la preuve
nécessaire au rejeu hors base. Il contrôle sa cohérence avec la
référence gelée et les identités, sans prétendre fournir une signature
externe. Il ne contient pas les rapports complets, les comptes ou les
preuves de rencontre web. Les anciens profils, points de reprise et
dossiers v1 gardent leur forme et leurs empreintes.

Cette liaison prépare les poids 1 et 17 de R02 (§ VII.3, p. 42 et
§ VIII.1, p. 47). Elle n'active ni déclaration, ni cadeau, ni nouvel
écran. Un nom connu pendant le tour 4 n'apparaît que dans le gel du
tour 5, à condition que le rapport 4 ait été publié.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_frozen_names_turn.py -v
```
