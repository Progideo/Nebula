# Architecture

Un seul programme Python sert les pages, fait avancer les tours et envoie les courriels. Il garde tout dans des fichiers SQLite. Sa seule dépendance est
le serveur web `waitress`, employé en ligne.

## Le trajet d’un ordre

1. **Le joueur prépare.** L’écran de la carte enregistre (`ecrans/board_web.py`, puis `ecrans/order_actions.py`) chaque ordre dans un brouillon privé (`partie/drafts.py`, `partie/durable_drafts.py`).
2. **Le site contrôle.** À l’envoi, la page passe par `site/game_source.py` et `partie/durable.py` jusqu’à `partie/turns.py`. Celui-ci fait contrôler le lot
   par `partie/deposit_review.py` : le contrôle du brouillon (`partie/order_review/`), puis les gardes. Le joueur n’est jugé que sur ce qu’il sait : un refus ne doit jamais révéler un secret. Le dernier lot accepté avant
   l’échéance compte.
3. **L’horloge clôt le tour.** `site/site.py` parcourt les parties d’un site ; `game_folder.advance` fait avancer chacune. `partie/runner.py` gèle les ordres, puis
   enchaîne les étapes suivantes, à travers `partie/durable.py` et `partie/turns.py`.
4. **Le moteur résout.** `partie/publication.py` appelle `regles/fallback.py`, qui appelle `resolution.resolve_turn`. Celui-ci est le
   sommaire du tour : il joue les phases dans l’ordre des poids 1 à 17, chacune dans un fichier de `regles/phases/`.
   Si une situation n’est pas prévue, l’ordre en cause reste sans effet et le tour se termine quand même (NBL-D339).
5. **Le résultat est publié.** `partie/publication.py` garde l’état réel et rend à chaque joueur son propre rapport, calculé par `partie/projection.py`.
   `partie/turn_account.py` en tire le compte rendu, que `ecrans/account_html.py` affiche.
6. **Les joueurs sont prévenus.** `partie/notices.py` note les avis à envoyer. `comptes/access.py` garde les courriels en attente ; `comptes/courier.py` les remet au serveur de courriel.

`partie/durable.py` enregistre chaque étape de la partie, de l’envoi à la publication, avant de passer à la suivante. Après une panne, la partie reprend où elle en était.
Un courriel interrompu en plein envoi n’est pas refait : mieux vaut en perdre un que l’envoyer deux fois.

## Les domaines du code

Tout le code est dans `src/nebula/`, un dossier par domaine. Un dossier n’importe que lui-même et ceux qui sont **au-dessus de lui** dans
ce tableau ; `outils/controle_lisibilite.py` le vérifie. Les tests sont rangés dans les mêmes dossiers, sous `tests/`.
Leurs aides, parties tirées au sort et situations de départ, sont dans `tests/aides/`. Ce que calcule `regles/` est décrit dans [les règles en vigueur](regles/README.md).

| Dossier | Rôle | Modules à lire d’abord |
| --- | --- | --- |
| `regles/` | Calculer un tour, sans écran, ni stockage, ni horloge | `orders.py`, `state.py`, `result.py`, puis `resolution.py` |
| `partie/` | Recevoir les ordres, clore, publier, enregistrer | `turns.py`, `knowledge.py`, `projection.py`, `durable.py` |
| `ia/` | Donner les ordres d’une place sans joueur | `seats.py`, `player.py`, `world_choices.py`, `traits.py` |
| `creation/` | Tirer l’univers, les départs et les trésors | `launch.py`, `archive_galaxy.py`, `start_setup.py`, `first_turn.py` |
| `ecrans/` | Montrer les pages et lire les formulaires | `board_web.py`, `desk.py`, `board_html.py`, `page_shell.py` |
| `comptes/` | Connexion, mots de passe, courriels | `access.py`, `access_web.py`, `courier.py` |
| `tutoriel/` | Guider une partie privée hors du hall | `web.py`, `games.py`, `progress.py`, `scenarios/general.py` |
| `site/` | Réunir plusieurs parties et leurs inscriptions | `game_folder.py`, `site.py`, `lobby.py`, `lobby_web.py` |

`service.py`, hors des dossiers, est la commande qui lance le tout : `python3 -m nebula.service`. Le serveur l’emploie, son adresse ne change pas.

Un nom qui commence par `_` ne sert qu’à l’intérieur du projet : ce n’est pas par lui qu’il faut commencer. Les noms de fichiers disent la suite :

- `regles/phases/` joue le tour, un fichier par sujet ; tous travaillent sur le même objet `Turn` (`phases/turn.py`), l’état du tour en cours.
- `regles/…_turn.py` joue une partie du tour ; le même nom sans `_turn` porte le barème ou la formule.
- `partie/order_review/` contrôle un lot d’ordres, un fichier par sujet ; `review.py` en est le sommaire.
- `partie/known_….py` décrit ce qu’un joueur sait : des mondes, des flottes, des trésors.
- `ecrans/…_web.py` lit la demande et choisit la réponse ; `ecrans/…_html.py` écrit la page.

### L’écran de jeu

`board_web.py` dit quelle fonction répond à chaque adresse. Toutes reçoivent un `Desk` (`desk.py`) : le rapport, le brouillon et les notes d’un joueur, lus une
seule fois par `desks.py`.

| Partie de l’écran | Fichiers de `ecrans/` |
| --- | --- |
| Choisir ce que montre la page : un monde, un trajet, un placement | `map_page.py` |
| Assembler la page ; son en-tête ; ses avis | `board_html.py`, `board_header.py`, `notices.py` |
| La carte et ses réglages | `board_map.py`, `map_frame.py` |
| La fiche d’un monde, les flottes, les trésors | `world_panel.py`, `fleet_panels.py`, `treasure_forms.py` |
| Les ordres préparés, les rappels | `draft_list.py` |
| Écrire un ordre : formulaire, libellé, aide, message de contrôle | `draft_html.py`, `order_labels.py`, `order_help.py`, `diagnostic_texts.py` |
| Le mode Legacy : lire et montrer le texte des ordres (écriture dans `partie/order_text.py`, pré-remplissage dans `partie/order_prefill.py`) | `legacy_orders.py`, `legacy_html.py`, `legacy_refusals.py`, `legacy_paths.py`, `legacy_web.py` |
| Enregistrer ce que le joueur envoie | `order_actions.py`, `board_actions.py`, `uploads.py` |

Le style et le petit script de toutes les pages sont dans `ecrans/charte/`. `page_shell.py` les place dans chaque page, avec leur empreinte :
le navigateur refuse tout autre style ou script. Sans script, chaque page reste complète.

### Les règles à lire

La page « Aide » (`help.py`) porte les règles simplifiées. Les règles complètes (`/regles`) et l’histoire du jeu (`/histoire`) sont des textes HTML
dans `ecrans/textes/`, un fichier par chapitre : on les modifie sans toucher au code. `rulebook.py` les assemble, fait le sommaire à partir des titres et
remplace les repères : `<!--tableau NOM-->` par un barème lu dans le moteur, `<!--ordres ACTION …-->` par les deux saisies de chaque ordre.

### L’accueil et l’administration

`site/lobby.py` réunit tout ce que l’on peut faire avant une partie et autour d’elle : `enrolments.py` (s’inscrire), `game_settings.py` (régler, inviter, renommer), `referees.py`,
`departures.py` (partir, clore), `archives.py`, `people.py` (rôles, blocages). Ces fichiers partagent la base de `lobby_store.py`.
`lobby_web.py` dit quelle page ou quelle action répond à chaque adresse : `player_pages.py`, `game_pages.py`, `user_pages.py`, `lobby_actions.py`.

### Le joueur virtuel

Une IA tient chaque place vide d’une partie (NBL-D515). `ia/seats.py` envoie ses ordres dès l’ouverture du tour, par le même contrôle que ceux des joueurs.
`ia/situation.py` ne lit que son rapport et sa fiche. `ia/world_choices.py` et `ia/fleet_choices.py` dressent les choix possibles, `ia/traits.py` décrit chacun par des
nombres, `ia/judgement.py` les note avec les réglages appris de `ia/reglages.json`, et `ia/player.py` prend le meilleur. `outils/entrainement_ia.py` refait ces réglages.

## Les données d’un tour

- `Snapshot` : l’état réel complet au début d’un tour. Un joueur ne le voit jamais.
- `Order` : un ordre structuré, avec une action nommée. Le catalogue `CATALOGUE` de `regles/orders.py` donne sa phase et son code historique.
- `Resolution` : le résultat réel, avec l’état après chaque phase, les événements, les tirages et les points.
- `Knowledge` et `PublishedReport` : ce qu’un joueur sait.
- `Profile` : la variante de règles. Il n’en reste que deux, celles que le site lance : `complet/1` (partie standard) et `cruel/1`
  (NBL-D503). `variants` y note seulement une diplomatie contraire à l’usage (NBL-D510). Dans les décisions anciennes, les autres noms de profils désignent des étapes de construction retirées du code.

## Quatre règles à ne pas casser

1. **Le moteur ne connaît que ses entrées.** Même état, mêmes ordres et même graine donnent le même résultat : c’est ce qui permet de rejouer un tour.
2. **Les droits se vérifient sur le serveur.** Une page ne reçoit que ce que son lecteur peut voir.
3. **Une partie commencée reste lisible.** Tout changement du format enregistré (`partie/checkpoint_format.py`) doit relire les anciennes parties.
4. **Un lot gelé ne change plus.** Ni l’arbitre ni l’administrateur ne modifient les ordres d’un joueur.

## Les fichiers d’une partie

| Fichier ou dossier | Contenu |
| --- | --- |
| `site.json`, `comptes.sqlite3` | Le site : son adresse, les comptes, les inscriptions et les courriels en attente |
| `parties/N/partie.sqlite3` | Les états, les ordres et les résultats d’une partie |
| `parties/N/brouillons.sqlite3` | Les ordres préparés mais pas encore envoyés |
| `parties/N/conversations.sqlite3` | Les messages entre joueurs |
| `parties/N/carnets.sqlite3` | Les notes privées et les fichiers chargés |
| `parties/N/avis.sqlite3` | Les avis de tour préparés |
| `parties/N/reglages.json` | Les réglages de la partie : échéances, durée d’un tour |
| `tutoriels/scénario/empreinte/reprise.json` | Version du scénario, tour demandé et dossiers à ouvrir ou à restaurer |
| `tutoriels/scénario/empreinte/dossier/` | Partie en cours ou copie du tour précédent avec `partie.sqlite3`, `brouillons.sqlite3`, `conversations.sqlite3` et `carnets.sqlite3` |

Une partie seule, sans site, garde aussi ses comptes dans son propre dossier. Les copies quotidiennes vont dans `sauvegardes/`, à côté du dossier servi.
