# Nébula

Refonte web en Python du jeu de stratégie par correspondance Nébula. Le projet
vise à préserver les mécaniques historiques et à moderniser la préparation des
ordres, l'arbitrage et les échanges entre joueurs.

**État** — dépôt initialisé. Le moteur, l'interface et les parties jouables ne
sont pas encore implémentés.

## Démarrage local

Python 3.12 ou 3.13.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m nebula --version
python -m unittest discover -s tests -v
ruff check .
ruff format --check .
```

## Repères

- [Décisions et sources](docs/decisions.md)
- [Séparation du moteur et du site](docs/architecture.md)
- [Contribuer et travailler avec Codex](CONTRIBUTING.md)
- [Instructions de projet](AGENTS.md)
