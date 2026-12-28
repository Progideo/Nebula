# Lot 13a — Carte paramétrable, graphe de brouillon

Périmètre **topologie et emplacements de départ**, avant la dotation et les
vues initiales. Cette bibliothèque ne crée, ne publie et ne lance aucune
partie. Aucun accès HTTP ne renvoie le graphe complet aux joueurs.

## Sources consultées

- [Nébula classique 2002 v1.0](../regles/reference-jeu-2002.md#2-création-paramétrable-de-la-partie),
  §§ 2 et 8, A10 et partie topologique de T01. Base de lecture `b904f4d`.
- [R02, édition du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
  § I, p. 5, § III.1.2, p. 6 et § III.2–3, p. 9. La topologie raccorde les
  bords et admet un à huit liens par monde. Les départs sont particuliers et
  les trous noirs ne comptent pas comme trajets ordinaires.
- Les six sauts sont le seuil déjà retenu par le **profil classique du
  projet** dans la référence § 2, pas un seuil attribué au PDF.

## Contrat

`GalaxySpec` reçoit largeur, hauteur, nombre de mondes, nombre de départs,
nombre de trous noirs et densité de liaisons supplémentaires. Le générateur
`graphe-torique/1` raccorde les bords et utilise une grille à huit voisins,
en supprimant les doublons quand une dimension est petite. Il construit
d'abord un graphe connexe, ajoute des liaisons locales suivant le taux
demandé, puis affecte les emplacements de départ par éloignement sur les
trajets ordinaires. Les choix d'algorithme sont des choix de génération,
pas des règles de résolution. La densité est un taux d'ajout, pas la
promesse d'un nombre exact de liens. Les trous noirs ne sont pas traversés
pour mesurer les distances. Si le générateur ne trouve pas de carte
conforme dans ses essais, il refuse sans réduire l'exigence.

`DraftGalaxy` conserve la graine, la version et la carte réelle de
brouillon. Toute retouche doit être validée. Une retouche peut ajouter
un lien réciproque explicite entre deux cases non adjacentes. La grille
locale est un choix du générateur, pas une contrainte R02 de la carte
retouchée. Le validateur refuse les
boucles, mondes isolés, liens non réciproques et extrémités invalides. Il
refuse aussi une composante ordinaire que seul un passage par les trous
noirs relierait et des départs séparés de moins de six sauts. La fonction
`distances` permet de préparer le contrôle des couronnes.

## Vérification et limites

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_galaxy.py -v
```

Sept tests couvrent la reproductibilité, la traversée d'un bord, les
distances et contraintes de départ, la limite de degré et la séparation
des trajectoires avec ou sans trou noir, les retouches et les entrées
mal formées. Ils ne qualifient que le volet
topologie de T01. La comparaison des couronnes de ressources, les
dotations, l'édition web, les vues projetées du tour zéro, la gestion de
la Chose et les effets d'une traversée restent distincts.
