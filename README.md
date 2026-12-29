# Nebula

Nebula est un jeu de stratégie par tours, joué dans un navigateur. C’est la refonte en Python de Nébula, jeu par correspondance dont
les règles de référence datent de 2002. De 7 à 24 joueurs prennent des mondes, construisent des vaisseaux et marquent des points selon leur classe. Une variante, le mode CRUEL, oppose 8 Empereurs.

Chacun prépare ses ordres en secret. À l’échéance, le serveur les joue tous ensemble, puis chaque joueur reçoit un compte rendu qui ne montre que ce
qu’il a le droit de voir.

## Essayer

Python 3.12 ou plus récent suffit, sans rien installer. Depuis la racine du dépôt, cette commande sert une partie fictive :

```sh
PYTHONPATH=src:. python3 -u tests/browser/ecran_de_jeu_fixture.py
```

Elle affiche un lien et une adresse de courriel. Ouvrir le lien, choisir un mot de passe, puis se connecter avec cette adresse. Aucun courriel ne part.
Fermer l’entrée standard (`Ctrl+D`) arrête tout.

## Tester

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -t .       # toute la suite, environ dix minutes
PYTHONPATH=src python3 -m unittest tests.ecrans.test_board_web -v    # un seul fichier
```

Un contrôle signale le code qui devient moins lisible : fonction ou fichier trop long, code inutile, import dans le mauvais sens.
Il demande `ruff` :

```sh
pip install ruff==0.17.8
python3 outils/controle_lisibilite.py
```

GitHub Actions lance la même suite en trois parts (`tests/part_de_suite.py`) et joue en parallèle des parties fictives dans Chromium, Firefox et WebKit.

## Où commencer

| Pour… | Lire |
| --- | --- |
| comprendre comment le code s’organise | [L’architecture](docs/architecture.md) |
| traduire VC, MEVA ou ONR | [Le lexique](docs/lexique.md) |
| jouer seul ou écrire un scénario | [Le tutoriel](docs/guides/tutoriel.md) |
| changer une règle ou un écran | [Changer une règle](docs/guides/changer-une-regle.md) |
| installer ou administrer le site | [Héberger une partie](docs/guides/hebergement.md) |
| revenir à une sauvegarde | [Revenir à une sauvegarde](docs/guides/hebergement.md#revenir-à-une-sauvegarde) |
| connaître une règle du jeu | [Les règles en vigueur](docs/regles/README.md) |
| savoir pourquoi un choix a été fait | [Les décisions](docs/decisions/README.md) |
| travailler avec une IA | [Les consignes](AGENTS.md) |

Les pages de `docs/archives/` racontent les étapes passées du projet. Elles ne décrivent pas toujours le code actuel.
