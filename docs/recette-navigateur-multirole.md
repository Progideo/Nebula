# Recette navigateur multi-rôle fictive

Le lanceur ouvre quatre adresses sur `127.0.0.1` avec des ports choisis
par le système. Toutes utilisent la même partie et le même brouillon
privé par compte. Le rôle est fixé pour chaque écoute, jamais à partir
d'un champ, d'une URL ou d'un en-tête envoyé par le navigateur.
Le lanceur n'accepte aucune base existante ni identité réelle. Ses données
temporaires disparaissent à l'arrêt. Ce n'est pas un service
d'authentification ou de production.

Depuis la racine du dépôt :

```sh
PYTHONPATH=src python3 examples/recette_multirole.py
```

Ouvrir les quatre adresses affichées, chacune dans un onglet. L'onglet
administrateur et l'onglet arbitre démarrent sur Préparation. Après le
lancement interne, ajouter `/rapport`, `/ordres` ou `/archive` à l'origine
du joueur et `/arbitrage` à celle de l'arbitre, selon l'étape.

| Étape | Manipulation et contrôle |
| --- | --- |
| Inscription | Dans chaque onglet joueur, remplir trois préférences avec des pseudonymes fictifs distincts, une classe parmi empereur et antiquaire et la durée 2. Chaque joueur ne voit que ses choix. |
| Préparation | Depuis l'administration, générer une carte de largeur 10, hauteur 1, 10 mondes, deux départs, 0 trou noir, densité 0 et graine 1229. Vérifier la carte. Dans l'onglet arbitre, affecter le choix 1 et deux départs différents, valider puis geler. Avant la commande locale `lancer`, le rapport n'est pas ouvert. |
| Rapport et ordres | Vérifier la carte et la fiche latérale du joueur A en fenêtre large puis en fenêtre d'environ 390 pixels. Parcourir les liens au clavier. Les mondes restent dans leurs cases et les liaisons distinctes. Préparer un ordre depuis une fiche, calculer l'aperçu et vérifier l'absence de reçu, puis enlever l'ordre. Les ordres sont regroupés sous le monde concerné. |
| Gel et arbitrage | Pour A, confirmer explicitement zéro ordre depuis Dépôt. B ne dépose rien. Dans le terminal, saisir `clore`. L'arbitre voit le dépôt vide et l'ONR séparément. Un joueur ne peut pas ouvrir `/arbitrage`. Enregistrer l'accord sur le lot en Résolution. Le rapport officiel reste inaccessible à ce stade. Au terminal, saisir `publier` puis rafraîchir le rapport. Une seconde commande `publier` ne crée pas une nouvelle publication. |
| Archive | Saisir `suivant` et recommencer un tour. Après la publication du dernier tour, chaque joueur ouvre son archive et ses rapports précédents. Le brouillon et le dépôt sont fermés; l'arbitre ne peut pas ouvrir une archive de joueur. |

Le terminal contrôle seulement cette simulation (`etat`, `lancer`,
`clore`, `publier`, `suivant`, `quitter`). Le navigateur ne peut pas
appeler ces commandes. Aucune notification n'est envoyée. Ce scénario
utilise `fin-pilote-sans-tresors/1`, distinct des pilotes v2/v3.

Les [tests WSGI/SQLite](../tests/test_recette_multirole.py) vérifient les
rôles, les transitions et les refus sans ouvrir de socket. La
[recette de reprise](recette-pilote-integrale.md) couvre séparément les
incidents de publication. Les tests sans navigateur ne suffisent pas à
constater la lisibilité ni la navigation au clavier.
