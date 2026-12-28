# Lot 10 — Rapport et carte Nebula

Première tranche web du parcours joueur, en lecture seule. L’écran affiche le
dernier rapport publié du joueur, permet de revenir à ses rapports antérieurs
et relie la sélection d’un événement de capture à la case et à la fiche du
monde, dans le même tour. Aucun calcul, aucun ordre, aucune publication ni
notification ne sont déclenchés par une requête web.

## Sources consultées et version

- [Maquettes Nebula validées le 7 décembre 2026](maquettes-nebutil.md), planche
  01 et remarques sur la carte, révision examinée `3943d93`.
- [Référence Nébula classique 2002 v1.0](../regles/reference-jeu-2002.md#5-visibilité-et-parcours-joueur),
  § 5 et [NBL-D02](../decisions/README.md), limites des renseignements RAD et ALI. Le lot ne modifie ni leur
  interprétation ni la projection existante.
- [Lot 6 — Publication et diplomatie](publication-diplomatie.md), oracle V09
  et service `GamePublication.report`. La différence de carte et de flotte
  reprend V06 dans [la spécification approuvée du lot 2 v1](https://chatgpt.com/library?file_id=libfile_fde3_f-5e88d12bdf008191ab89ce9037e17ce5_72ea1bff1f588191993ad969985db4cb&account_id=personal).
- [AGENTS.md](../../AGENTS.md), [procédure de conception](../../.agents/skills/nebula-nebutil-web/SKILL.md),
  [procédure de visibilité](../../.agents/skills/nebula-visibilite/SKILL.md) et
  [conception du lot 3](https://chatgpt.com/library?file_id=libfile_fde3_f-989f77370090819197a7b2490647cbca_72ea1bff1f588191993ad969985db4cb&account_id=personal),
  § 3 et 5. Le [scénario pilote approuvé](https://chatgpt.com/library?file_id=libfile_fde3_f-635ee339e8a881919e92eb0513094d9c_72ea1bff1f588191993ad969985db4cb&account_id=personal), § 4, fixe la séparation entre résultat privé et publication.

## Contrat de lecture

`nebula.web.create_app(source)` fournit un adaptateur WSGI pour une seule
partie. Il consulte l’interface `source.report(compte, tour)`, qui renvoie
un `PublishedReport`. `GamePublication`, `GameTurns` et `DurableGame`
exposent cette lecture. L’adaptateur n’interroge pas l’état réel de la partie.
Une intégration SQLite conserve la contrainte d’une connexion par fil
d’exécution décrite au [lot 8](reprise-durable.md).

Le transport hôte renseigne `REMOTE_USER` **après authentification**. Un
paramètre, un en-tête envoyé par le client ou un pseudonyme de partie ne
constitue pas une identité. Ce lot ne fournit ni formulaire de connexion ni
configuration de déploiement.

| Requête GET ou HEAD | Effet |
| --- | --- |
| `/rapport` (ou `/`) | Dernier rapport publié du compte. |
| `/rapport?tour=3` | Rapport propre du tour demandé, si publié. |
| `/rapport?tour=4&monde=N` | Sélection de N dans le même rapport, seulement si l’identifiant fait partie de sa projection. |

Le dessin n’utilise que le graphe publié. Chaque case contient son
identifiant et les traits suivent les liaisons connues. En l’absence de
coordonnées publiées, le placement est schématique. Le panneau
latéral distingue un renseignement daté, un monde seulement signalé et une
valeur connue nulle. Les indications de flotte utilisent la projection
publiée, en distinguant le détail, le total et la cargaison propre.

## Démonstration locale

Depuis la racine du dépôt, exécuter la commande suivante puis ouvrir
[http://127.0.0.1:8765/rapport](http://127.0.0.1:8765/rapport).

```sh
PYTHONPATH=src:tests python3 examples/rapport_carte.py --joueur A
```

Pour comparer avec la vue de B, fermer la première instance avec Ctrl+C,
puis relancer avec `--joueur B`. Le script utilise les données fictives V09
en mémoire et injecte un compte fixe au démarrage, jamais depuis une
requête. Il ne se substitue pas à l’authentification d’une application
déployée et n’écoute que sur la boucle locale.

## Critères de recette

| Cas | Résultat attendu |
| --- | --- |
| Rapport courant et historique | Un résultat résolu mais non publié reste inaccessible. La navigation dans un rapport historique ne réactualise ni les mondes, ni les rencontres, ni les résultats du tour. |
| Événement et carte | La capture de N et sa case ouvrent la même fiche, dans le même rapport. Les seules liaisons affichées raccordent les bords des cases connues. Aucun renseignement détaillé n’est attaché à un libellé flottant. |
| Différentes vues de N | A connaît les coordonnées et la composition de FB. B ne connaît pas les coordonnées et voit seulement le total de FA. Aucun ne reçoit la cargaison de l’autre. |
| Accès neutre et rendu privé | Pas de sélection de compte via HTTP, ni de fuite d’identifiant ou d’état caché dans les pages ou les réponses de refus. Les réponses joueur ne sont pas mises en cache. |
| Lecture seule | Pas de saisie, d’aperçu, de dépôt, de messagerie, d’arbitrage ni d’exécution de tour via le web. |

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

La suite locale sur Python 3.9.6 passe **47 tests** (37 précédents et
10 web), dont les projections A/B de V06/V09, l’invariance de la page
quand seul un stock caché change, et la relecture des rapports après
réouverture de SQLite. La démonstration A/B a été vérifiée en appel WSGI
sans socket. Le rendu dans un navigateur n’a pas été vérifié ici.

Les coutures toriques et la lisibilité d’une carte dense ne sont pas
qualifiées par cette tranche. Les écrans de saisie par monde, d’aperçu et
de dépôt relèvent d’un lot distinct. Aucune partie réelle n’est lancée.
