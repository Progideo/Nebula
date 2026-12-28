# Lot 12b — Dépôt explicite et reçu privé

Depuis le brouillon, le bouton **Envoyer mes ordres**, sous la liste complète,
ouvre **Vérifier mes ordres** sans rien déposer. **Annuler** revient au
brouillon. **Confirmer l’envoi** présente la révision vérifiée au service
des tours. L’écran de reçu reste séparé. Un brouillon
vide demande une confirmation distincte et produit alors un reçu à zéro
ordre. Sans dépôt accepté il n'y a pas de reçu, ce qui est distinct de ce
zéro. Aucun détail sur les autres joueurs ou le lot gelé n'est exposé.

## Sources consultées et frontières

- [Maquettes validées](maquettes-nebutil.md), planche 03,
  [contexte privé de dépôt](contexte-depot.md) et [saisie par monde](ordres-apercu-web.md).
- [Scénario pilote approuvé](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal),
  §§ 3–4, [NBL-D04](../decisions/README.md), [clôture et ONR](cloture-onr.md) et
  [reprise durable](reprise-durable.md).
- [AGENTS.md](../../AGENTS.md) et procédures [web](../../.agents/skills/nebula-nebutil-web/SKILL.md),
  [exploitation](../../.agents/skills/nebula-exploitation/SKILL.md) et
  [visibilité](../../.agents/skills/nebula-visibilite/SKILL.md). Aucun changement
  aux mécaniques de la référence 2002.

## Contrat

Le transport fournit `REMOTE_USER` après authentification. Avec
`create_app(source, enable_submissions=True)`, le joueur utilise
`GET /depot` et `POST /depot`. Le serveur récupère le contexte sur la source
du jeu. Le formulaire de confirmation est signé et lié au compte, à la partie, au
rapport, au tour, à la révision et au jeton du brouillon. Un redémarrage
de l’application oblige à refaire cette vérification. Sans confirmation
valide, rien n’est enregistré. L’application prend une copie immuable et
appelle `submit`; lui seul valide, note l'heure effective et décide si le
dépôt est enregistré. Un autre brouillon ne peut se substituer au brouillon
confirmé. Le gel bloque toute modification du dépôt.

Une tentative refusée ne remplace jamais le reçu précédent. Celui-ci
indique le tour, la révision acceptée, l'heure serveur et le nombre
d'ordres. Si la publication intervient entre le dépôt et la redirection,
la même adresse ouvre le reçu propre dans l'historique, sans formulaire.
Ce n'est pas une promesse de réussite des actions. Résolution,
gel, publication et notification ne sont pas déclenchés par cette vue.

## Rappels avant l’envoi

Les rappels ne lisent que le dernier rapport individuel et le brouillon.
Un ordre mentionnant un monde ou un pseudonyme de même nom ne compte pas
pour une flotte. Une construction ou un transfert à destination d’une
flotte propre compte comme tâche. La production couvre les ordres qui
utilisent des unités de production, dont la recherche et l’émigration,
pas une conversion financée uniquement par des VI. Un monde non possédé,
un renseignement ancien ou une capacité publiée à zéro n’est pas signalé.
La capacité est une indication publiée, pas une prédiction de la résolution.
Les refus certains du service des tours et le traitement de l’échéance
ne changent pas.

## Démonstration locale fictive

```sh
PYTHONPATH=src:tests python3 examples/rapport_carte.py --joueur A --depot
```

Ouvrir [les ordres de la démonstration](http://127.0.0.1:8765/ordres).
Le tour fictif T04 est ouvert en mémoire avec une horloge fixée juste avant
l'échéance. Le dépôt peut être essayé avec zéro ordre confirmé ou depuis
l'onglet Ordres. Ce serveur local n'utilise aucun compte ni dépôt réel.

## Recette

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Les contrôles attendus couvrent le dernier reçu après refus, le zéro
explicite, le refus à H et après gel, les courses sur la révision et la
publication, l'isolation des joueurs et la relecture après réouverture
SQLite. La recette du projet n'a pas déployé l'application.

Python 3.9.6, 79 tests réussis sur la base intégrée, dont neuf tests de
ce lot. Revue indépendante et démonstration A/B exécutées via WSGI.
La limite du test local reste le rendu dans un navigateur.
