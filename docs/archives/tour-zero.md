# Lot 13b — Préparer le tour zéro et ses rapports privés

Cette préparation fige un dossier local de départ. Elle ne publie pas de
partie, n'ouvre pas de tour de dépôt et ne démarre pas un moteur. Il n'y a
ni formulaire d'inscription web ni identité d'affichage publique par compte.

## Sources consultées

- [Référence classique 2002 v1.0](../regles/reference-jeu-2002.md#2-création-paramétrable-de-la-partie)
  §§ 2, 5 et T01/T13. [NBL-D03 et NBL-D06](../decisions/README.md).
- [R02 du 14 septembre 2002](https://nebula.ludimail.net/regles/Regles_Nebula.pdf),
  § II p. 5–6, § III.2–4 p. 9–10, § IV.3.1, 4–6 p. 16–18 et § VIII p. 48.
  Un monde de départ particulièrement industrialisé et cinq flottes sont
  attribués par joueur. Les chiffres des exemples ne fixent pas de dotation.
- [Pilote approuvé § 2](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal)
  et [carte paramétrable](carte-brouillon.md). [Règles](../../.agents/skills/nebula-regles/SKILL.md)
  et [visibilité](../../.agents/skills/nebula-visibilite/SKILL.md).

## Contrat

`freeze_start` prend une carte validée, des paramètres, les choix retenus
par l'arbitre et l'affectation explicite de chaque pseudonyme à un départ.
Le pseudonyme sélectionné est unique et ne peut correspondre à un compte
privé de la partie, après normalisation. Le compte reste privé. Les durées
restent dans l'intervalle annoncé. Le dernier tour est calculé en interne
par moyenne exacte, demi-entier vers le haut. Le dossier conserve la
carte, la graine, la version de génération, les comptes, les choix, le mode
et la version de règles. Aucun de ces éléments privés n'est sérialisé en
bloc dans le rapport joueur.

La dotation distingue départs et autres mondes. C1 à C4 comparent par
sauts ordinaires le nombre de mondes, les industries et la capacité
minière, sans prétendre établir un seuil d'équité ni une distribution
complète des trésors et flottes neutres. En vue initiale, le joueur connaît
son monde, ses flottes et les voisins signalés. Sans RAD, aucune position
exacte. Avec RAD 1–2, seul son départ est visible exactement à ce stade.
Avec RAD 3, les voisins signalés obtiennent leurs positions, sans autres
informations sur eux. Aucun autre départ ni son propriétaire n'est dévoilé.
Un compte ne peut pas lire le rapport d'un autre joueur.

Un trou noir est sans population ni ressources. Au tour zéro, les
voisins sont signalés par identifiant après projection. La nature d'un
trou noir voisin est indiquée seulement à l'explorateur. RAD 3 peut en
autoriser la position exacte indépendamment de la nature. Le voisin
trou noir ne publie aucun voisinage supplémentaire (R02 § III.3 p. 9,
§ IV.3.4 p. 17 et § VI.6.3 p. 35). La traversée reste hors périmètre.
La Chose sans comportement versionné est refusée. Les règles de classes
non prises en charge par le moteur restent des prérequis avant jeu.

## Recette

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_start_*.py' -v
```

Contrôler le choix d'inscription conservé, une moyenne exacte et un cas
12,5 → 13, les dotations et les couronnes, les cinq flottes et les
coordonnées RAD autorisées. Vérifier l'absence de fuite du dernier tour,
des comptes et des départs adverses, ainsi que le refus d'une configuration
incohérente ou impliquant la Chose sans comportement.

La première version sans trous noirs a ajouté six tests. Le contrôle
de la projection initiale d'un trou noir ajoute un test WSGI et SQLite.
Revue indépendante favorable.
