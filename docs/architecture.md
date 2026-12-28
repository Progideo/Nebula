# Architecture

Un seul programme Python sert les pages, fait avancer les tours et envoie les courriels. Il garde tout dans des fichiers SQLite. Sa seule dépendance est
le serveur web `waitress`, employé en ligne.

## Le trajet d’un ordre

1. **Le joueur prépare.** L’écran de la carte (`_board_web.py`) enregistre chaque ordre dans un brouillon privé (`drafts.py`, `durable_drafts.py`).
2. **Le site contrôle.** À l’envoi, la page passe par `service.py` et `durable.py` jusqu’à `turns.py`. Celui-ci vérifie le lot avec `knowledge.validate`,
   puis avec les gardes (`_combat_guard.py`), sur ce que le joueur sait seulement : un refus ne doit jamais révéler un secret. Le dernier lot accepté avant
   l’échéance compte.
3. **L’horloge clôt le tour.** `site.py` parcourt les parties d’un site ; `service.advance` fait avancer chacune. `runner.py` gèle les ordres, puis
   enchaîne les étapes suivantes, à travers `durable.py` et `turns.py`.
4. **Le moteur résout.** `publication.py` appelle `fallback.py`, qui appelle `coloniser.resolve_turn`. Celui-ci joue les phases dans l’ordre des poids 1 à 17.
   Si une situation n’est pas prévue, l’ordre en cause reste sans effet et le tour se termine quand même (NBL-D339).
5. **Le résultat est publié.** `publication.py` garde l’état réel et rend à chaque joueur son propre rapport, calculé par `knowledge.project_report`.
   `turn_account.py` en tire le compte rendu, que `_account_html.py` affiche.
6. **Les joueurs sont prévenus.** `notices.py` note les avis à envoyer. `access.py` garde les courriels en attente ; `courier.py` les remet au serveur de courriel.

`durable.py` enregistre chaque étape de la partie, de l’envoi à la publication, avant de passer à la suivante. Après une panne, la partie reprend où elle en était.
Un courriel interrompu en plein envoi n’est pas refait : mieux vaut en perdre un que l’envoyer deux fois.

## Les domaines du code

Tout le code est dans `src/nebula/`. Un module dont le nom commence par `_` est interne : ce n’est pas par lui qu’il faut commencer.

| Domaine | Rôle | Modules à lire d’abord |
| --- | --- | --- |
| Règles | Calculer un tour, sans écran, ni stockage, ni horloge | `fallback.py`, `coloniser.py`, `_combat_turn.py` |
| Création | Tirer l’univers, les départs et les trésors | `launch.py`, `archive_galaxy.py`, `start_setup.py` |
| Partie | Recevoir les ordres, clore, publier, enregistrer | `turns.py`, `knowledge.py`, `publication.py`, `durable.py` |
| Comptes | Connexion, mots de passe, courriels | `access.py`, `_access_web.py`, `courier.py` |
| Écrans | Montrer les pages et lire les formulaires | `web.py`, `_board_web.py`, `_board_html.py` |
| Site | Réunir plusieurs parties et leurs inscriptions | `service.py`, `site.py`, `lobby.py` |

Dans les écrans, `_…_web.py` lit la demande et choisit la réponse ; `_…_html.py` écrit la page.

## Les données d’un tour

- `Snapshot` : l’état réel complet au début d’un tour. Un joueur ne le voit jamais.
- `Order` : un ordre structuré, avec une action nommée. Le catalogue `CATALOGUE` de `coloniser.py` donne sa phase et son code historique.
- `Resolution` : le résultat réel, avec l’état après chaque phase, les événements, les tirages et les points.
- `Knowledge` et `PublishedReport` : ce qu’un joueur sait.
- `Profile` : la variante de règles. Il n’en reste que deux, celles que le site lance : `complet/1` (partie standard) et `cruel/1`
  (NBL-D503). Dans les décisions anciennes, les autres noms de profils désignent des étapes de construction retirées du code.

## Quatre règles à ne pas casser

1. **Le moteur ne connaît que ses entrées.** Même état, mêmes ordres et même graine donnent le même résultat : c’est ce qui permet de rejouer un tour.
2. **Les droits se vérifient sur le serveur.** Une page ne reçoit que ce que son lecteur peut voir.
3. **Une partie commencée reste lisible.** Tout changement du format enregistré (`_checkpoint.py`) doit relire les anciennes parties.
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

Une partie seule, sans site, garde aussi ses comptes dans son propre dossier. Les copies quotidiennes vont dans `sauvegardes/`, à côté du dossier servi.
