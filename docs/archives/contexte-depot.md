# Lot 12a — Contexte joueur pour le dépôt

Préparation du raccord web à `submit`. Ce lot livre uniquement la lecture
du prochain tour, sans ajouter de bouton de dépôt ni changer le moteur.

## Sources et contrat

[Maquettes approuvées](maquettes-nebutil.md), planches 02 et 03,
[clôture et ONR](cloture-onr.md), [reprise SQLite](reprise-durable.md),
[référence classique 2002 v1.0 § 6](../regles/reference-jeu-2002.md#6-gestion-des-parties-et-tours-onr),
et NBL-D04. Contrat de lecture web, sans règle de jeu supplémentaire.

`player_turn(account)` existe sur `GameTurns` et `DurableGame`.
Recherche par compte de transport authentifié, jamais par pseudonyme.
Seul le tour qui suit le dernier rapport publié est retourné, s'il a été
ouvert. La réponse contient son numéro, l'échéance, la connaissance déjà
publiée, le profil public, le seul reçu du joueur et l'indication de gel.
Le reçu peut exister même pour un dépôt vide. Ni les dépôts adverses ni
les ONR, l'instantané réel, les tirages et l'empreinte de gel ne sortent.

Cette lecture ne consulte pas l'horloge et n'écrit rien. L'absence de gel
n'indique pas qu'un dépôt serait encore recevable. L'échéance stricte est
évaluée par `submit` au moment de l'acte, même si la clôture n'a pas tourné.
Un échec de lecture ou l'absence de tour suivant n'ouvre pas de tour.

## Recette

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Python 3.9.6, 49 tests réussis, dont les 2 tests du lot. Revue indépendante.
Ils couvrent le refus d'un tiers, l'absence de tour ouvert, l'invariance
de la vue A lors du dépôt vide de B, le reçu propre après gel et la
réouverture SQLite sans écriture. Pas d'écran ni de déploiement.
