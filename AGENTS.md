# Consignes Nebula

Nebula est un jeu de stratégie par tours, en Python, joué dans un navigateur.
Le code doit pouvoir être repris par une personne qui n'a lu aucune conversation.
Commencer par [README.md](README.md), puis [l'architecture](docs/architecture.md) et [le lexique](docs/lexique.md).

## Commandes

- Tests : `PYTHONPATH=src python3 -m unittest discover -s tests -t .`
- Un seul fichier : `PYTHONPATH=src python3 -m unittest tests.ecrans.test_board_web`
- Lisibilité (demande `pip install ruff==0.17.8`) : `python3 outils/controle_lisibilite.py`
- Joueur virtuel (demande `pip install numpy`) : `PYTHONPATH=src python3 outils/entrainement_ia.py entrainer --minutes 60`
- Partie fictive : `PYTHONPATH=src:. python3 -u tests/browser/ecran_de_jeu_fixture.py`

## Écrire pour une personne

- Une fonction fait une chose et tient sur un écran : 50 lignes visées, 100 au plus, cinq paramètres au plus.
- Un fichier porte un sujet : 500 lignes au plus. Quelques fichiers de tests dépassent encore : ne pas les allonger. Les fonctions encore trop longues sont listées dans `outils/ecarts_toleres.json`.
- Le code est rangé par domaine (`docs/architecture.md`). Un dossier n'importe que ceux qui le précèdent, et aucun import n'est circulaire.
- Préférer le code simple et direct. Pas d'option « au cas où », pas de dépendance sans besoin.
- Un nom dit ce que fait la chose, avec les mots du lexique. Jamais un numéro de lot, de tâche ou de version dans un nom.
- Un commentaire explique pourquoi : la règle du jeu (chapitre et page), une contrainte ou un piège. Il se comprend sans ouvrir un autre fichier.
  Le numéro de décision vient après l'explication, jamais à sa place.
- Ne pas raconter l'histoire du code (« avant », « désormais », « depuis le lot… ») : Git la garde.
- Un fichier d'essai porte le nom de la règle qu'il vérifie et commence par une phrase qui le dit. Une situation de départ partagée va dans `tests/aides/`.

## Remplacer, ne pas empiler

- Chercher l'existant avant d'ajouter une fonction, un fichier ou une page.
- Quand un comportement change, supprimer l'ancien dans le même lot : code, essais, aides d'essai et documentation. Pas de variante pour garder l'ancien ; il n'existe que deux jeux de règles, `complet/1` et `cruel/1`. En ajouter un demande l'accord du propriétaire.
- Une partie commencée reste lisible : tester la reprise quand le format enregistré change. Une règle modifiée vaut pour son prochain tour ; ses tours joués ne sont jamais recalculés. Le dire au propriétaire.

## Règles du jeu

- Les règles en vigueur sont dans [docs/regles/](docs/regles/README.md). Une règle qui change met à jour sa page, l'aide du joueur (`ecrans/help.py`, `ecrans/order_help.py`) et les règles complètes (`ecrans/textes/`) dans le même lot.
- Une question que ces pages et le code laissent ouverte se tranche dans cet ordre : la décision la plus récente, le programme d'origine (NBL-D436), le règlement de 2002.
- Relier chaque règle à sa source, à son interprétation et à un test. Distinguer règle attestée, variante et choix du projet.
- Le moteur ne connaît ni les écrans, ni le stockage, ni l'horloge. Même entrée et même graine : même résultat.
- Trois calculs restent séparés : contrôler la saisie, simuler avec ce que le joueur sait, résoudre le tour officiel.
- Un cas non prévu ne bloque pas un tour : l'ordre reste sans effet (NBL-D339). Le signaler.
- Garder les codes historiques des ordres comme correspondance, sans les imposer au joueur.
- Les ordres se créent sur l'écran de la carte, par des actions nommées et des sélections, ou dans le texte du mode Legacy (NBL-D505) ; seuls ceux qui visent un joueur sont ailleurs (NBL-D370). Un nouvel ordre doit marcher dans les deux modes.
- Pour analyser une règle, suivre `nebula-regles` ; pour vérifier un tour, `nebula-recette-tours`.

## Confidentialité

- Les droits se vérifient côté serveur, écran par écran : carte, recherche, aperçu, rapport, messages, exports. Suivre `nebula-visibilite`.
- Séparer le compte privé du pseudonyme de partie. Deux joueurs n'échangent qu'après s'être rencontrés en jeu, y compris par un envoi collectif.
- Le dépôt est public : aucun secret, nom, courriel ou fichier de partie réel (NBL-D372).

## Exploitation

- Les ordres sont figés à la clôture. Résolution, publication et avis se reprennent séparément, sans doublon. Suivre `nebula-exploitation`.
- Tracer les interventions de l'arbitre.
- Déploiement, vraie partie, envoi réel : accord explicite du propriétaire. Une demande d'analyse n'autorise pas à coder.

## Travailler par lots

- Un lot, un sujet, une pull request. Un rangement ne change aucun comportement ; un changement de règle ne range rien.
- Fixer le résultat attendu et la façon de le vérifier avant de coder. Couvrir le nouveau comportement par un test dans le même lot.
- Tester aussi les échéances, les absences et les pannes quand le lot y touche.

## Documentation

- Mettre à jour la page existante plutôt que d'en créer une. Rien de nouveau ne va dans `docs/archives/`.
- Une décision tient en dix lignes, dans la page de son thème : contexte, choix, raison, conséquence, test.
- Un écran suit de près les maquettes du propriétaire (`nebula-nebutil-web`).

## Avant de terminer un lot

- Relire en se demandant : un nouveau développeur comprendrait-il, sans aide ? Faire relire un lot important par quelqu'un qui ne l'a pas écrit.
- Lancer toute la suite et le contrôle de lisibilité.
- Ne pas relever un seuil ni ajouter une exception pour passer un contrôle.
- Dire ce qui a été vérifié, et ce qui ne l'a pas été. Ne jamais déclarer réussi un test qui n'a pas tourné.
