# Lot 16b — Diplomatie, parcours joueur

Depuis le dernier rapport officiel, « Diplomatie » affiche les joueurs
avec lesquels une rencontre mutuelle est publiée. Le joueur peut ouvrir
un fil privé, choisir des destinataires et répondre dans un fil dont il
fait partie. Former un autre groupe ouvre un autre fil. Un refus du
groupe ne précise jamais quelle paire bloque. Rien n'est envoyé par
courriel ou en dehors de l'application.

## Sources et contrat

[Planche 04 validée](maquettes-nebutil.md), [NBL-D02](../decisions/README.md) et
[couche de conversations](diplomatie-conversations.md). L'application
avec `enable_diplomacy=True` ajoute `/diplomatie`. Le transport fournit
l'identité authentifiée. Les écritures se font par formulaire et jeton
lié au compte, à la partie et à l'opération. La sélection de fil ne
donne aucun droit par elle-même. Le service vérifie toutes les paires
du groupe avant ouverture et en réponse. Les noms et textes sont rendus
en texte échappé, sans identifiant de compte ni adresse de contact.

La démonstration standard utilise l'état après publication du tour
fictif T04 et permet d'ouvrir le menu Diplomatie. Elle utilise une
instance mémoire par lancement, qui ne partage pas les fils avec une
autre instance et les perd au redémarrage.

```sh
PYTHONPATH=src:tests python3 examples/rapport_carte.py --joueur A
```

## Recette

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Python 3.9.6, 116 tests dans la suite intégrée dont six nouveaux.
Revue indépendante et exploitation de vrais formulaires WSGI : contact
après publication, groupe, réponse, jeton invalide et refus neutre
pour un tiers. Aucun rendu navigateur ni transport externe essayé.
