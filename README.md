# Nebula

Projet de refonte web en Python du jeu de stratégie par correspondance Nébula.

- [Instructions du projet](AGENTS.md)
- [Référence de jeu Nébula classique 2002](docs/reference-jeu-2002.md)
- [Registre des décisions](docs/decisions.md)
- [Lot 5 — Tranche moteur Coloniser N](docs/coloniser-n.md)
- [Lot 6 — Publication et diplomatie (V09)](docs/publication-diplomatie.md)
- [Lot 7 — Clôture des dépôts et ONR](docs/cloture-onr.md)
- [Lot 8 — Stockage durable et reprise après redémarrage](docs/reprise-durable.md)
- [Lot 9 — Maquettes Nebula](docs/maquettes-nebutil.md)
- [Lot 10 — Rapport et carte](docs/rapport-carte-web.md)
- [Lot 11 — Ordres par monde et aperçu](docs/ordres-apercu-web.md)
- [Lot 12a — Contexte de dépôt](docs/contexte-depot.md)
- [Lot 12b — Dépôt et reçu](docs/depot-web.md)
- [Lot 13a — Carte torique de brouillon](docs/carte-brouillon.md)
- [Lot 13b — Préparer le tour zéro](docs/tour-zero.md)
- [Inscription](docs/inscription-web.md), [préparation](docs/preparation-web.md) et [archive privée](docs/archive-pilote.md)
- [Moteur T02 — Construire des VC](docs/construction-vc.md)
- [Suivi arbitre et accord](docs/suivi-arbitre-web.md)
- [Lot 15a — Enchaîner le tour](docs/orchestration-tour.md)
- [Lot 16a — Conversations privées](docs/diplomatie-conversations.md)
- [Lot 16b — Diplomatie joueur](docs/diplomatie-web.md)
- [Recette fictive intégrale](docs/recette-pilote-integrale.md) et [dossier interne de rejeu](docs/dossier-rejeu.md)
- [Héberger une partie](docs/hebergement.md)
- [Conditions d’achèvement](docs/plan-achevement.md)
- [Couverture des phases du classique 2002](docs/couverture-classique.md)
- [Piratage automatique D18](docs/piratage-automatique.md)
- [Journal de reprise](docs/journal-reprise.md)
- [nebula-regles](.agents/skills/nebula-regles/SKILL.md) — spécifier une mécanique
  à partir de la référence approuvée.
- [nebula-recette-tours](.agents/skills/nebula-recette-tours/SKILL.md) — concevoir
  les scénarios de vérification de l'arbitrage et de la visibilité.

La partie jouable en ligne se lance avec `python3 -m nebula.service`. La tranche Python se teste sans dépendance externe depuis la racine du dépôt.
La version de référence est Python 3.12. GitHub Actions lance la même suite en trois parts
(`tests/part_de_suite.py`).

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Pour visualiser le parcours en local avec les données fictives de V09, suivre
[la démonstration Rapport et carte](docs/rapport-carte-web.md#démonstration-locale).

Pour parcourir l’inscription, la préparation, les ordres ou l’archive dans un navigateur local,
lancer la [démonstration fictive du pilote](docs/recette-pilote-integrale.md#vues-de-démonstration).

Ouvrir Codex à la racine du dépôt pour utiliser les skills propres à Nebula.
