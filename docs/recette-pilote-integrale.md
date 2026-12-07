# Lot 14d · Recette intégrale du pilote fictif

[La recette](../tests/test_pilot_end_to_end.py) joint sur de vraies connexions SQLite les écrans [Inscription](inscription-web.md), [Préparation](preparation-web.md), [Dépôt](depot-web.md), [Suivi arbitre](suivi-arbitre-web.md) et [Archive](archive-pilote.md). Elle utilise les formulaires effectivement rendus par WSGI et les commandes internes séparées de lancement, de résolution et de publication. Les trois bases et toutes les identités sont temporaires ou fictives. Aucun serveur réseau, aucun transport de notification et aucun déploiement ne sont utilisés.

| Étape | Preuve attendue |
| --- | --- |
| Inscription et carte | Trois préférences par compte. L’administrateur génère la carte, crée une liaison ramenant les départs à moins de six sauts, constate l’échec du contrôle, puis rétablit la carte. L’arbitre voit les rangs et départs validés sans identifiants de compte. |
| Gel et amarrage | Une erreur SQLite injectée après la tentative de verrouillage laisse les inscriptions ouvertes. La reprise gèle le dossier et les inscriptions ensemble. Les durées retenues de 1 et 2 donnent 2 tours selon NBL-D06. La base du pilote et les rapports n’apparaissent qu’après l’appel interne explicite à `provision_pilot`. |
| Tours et publication | Un joueur ajoute puis enlève un ordre, confirme la révision vide et reçoit un reçu à zéro ordre. L’autre reste ONR. Aux deux échéances, l’accord de l’arbitre porte sur l’empreinte du lot exact. Au dernier tour, une panne pendant la seconde projection laisse les deux anciens rapports inchangés et aucune archive consultable. |
| Reprise, archive et rejeu | Après réouverture, le résultat déjà calculé est publié sans nouveau calcul ni double publication. Chaque compte n’archive que son résultat et ses anciens rapports, sans nouveau dépôt. Le dossier interne rejoue à l’identique, avec ordre et tirages, après suppression de la base temporaire du pilote. |
| Avis de publication | Avant commit, aucun avis n’est préparé. Après commit, un avis par joueur. La réouverture du registre ne recrée pas les avis et ne permet pas de réserver de nouveau un avis confirmé ou incertain. Une confirmation ultérieure est enregistrée avec le jeton initial. Aucun transport n’est simulé au-delà de ces états. |

La durée rapprochée est limitée à cette recette `fin-pilote-sans-tresors/1`. Elle ne qualifie pas l’ensemble des règles classiques ni une mise en exploitation réelle.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_pilot_end_to_end.py -v
PYTHONPATH=src python3 -m unittest discover -s tests -q
```

## Vues de démonstration

Depuis la racine du dépôt, le script local ne lit aucune base existante. Il
crée uniquement des fichiers SQLite temporaires et utilise le même rendu web
que la recette. Le rôle est fixé au démarrage et ne peut pas être choisi par
une requête. Ce script ne fournit pas une authentification de production.

```sh
PYTHONPATH=src python3 examples/parcours_pilote.py --vue inscription
```

Ouvrir l’adresse locale affichée. Pour changer de vue, arrêter le script et
remplacer `inscription` par `preparation`, `affectations`, `ordres` ou `archive`. Le
serveur écoute uniquement sur `127.0.0.1`. Chaque démarrage repart de données
fictives. Le test vérifie les cinq pages en mémoire WSGI et ne qualifie pas le
rendu dans un navigateur.
