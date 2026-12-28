# Changer une règle ou un écran

## Avant de coder

1. Lire la règle dans [les règles en vigueur](../regles/README.md), puis les [décisions du thème](../decisions/README.md) pour savoir pourquoi.
   La décision la plus récente l’emporte. Le code source du jeu d’origine départage les cas douteux (NBL-D436).
2. Écrire un exemple chiffré : l’état de départ, les ordres, le résultat attendu.

## Où intervenir

| Changement | Fichiers de `src/nebula/` |
| --- | --- |
| Effet d’un ordre pendant le tour | `regles/resolution.py` (l’ordre des phases), puis le fichier de la phase dans `regles/phases/` |
| Barème ou formule | Un petit module par sujet : `regles/world_phase.py` (pillage), `regles/population.py`, `regles/mining.py`, `regles/industry.py`, `regles/research.py`, `regles/meva.py`, `regles/duel.py`, `regles/destruction_scores.py`, `regles/treasure_scores.py` |
| Refus d’un ordre avant l’envoi | `partie/order_review/` (d’après son rapport), `partie/deposit_guard.py` (d’après sa fiche) |
| Ce qu’un joueur voit de l’effet | `partie/projection.py` |
| Texte du compte rendu | `partie/turn_account.py`, `ecrans/account_html.py` |
| Formulaire d’un ordre | `partie/order_choices.py`, `ecrans/world_panel.py`, `ecrans/draft_html.py` ; son libellé : `ecrans/order_labels.py` ; son aide : `ecrans/order_help.py` |
| Message d’un refus ou d’une condition | `ecrans/diagnostic_texts.py` |
| Couleurs, tailles, disposition des pages | `ecrans/charte/`, un fichier par sujet |
| Création des parties | `creation/launch.py`, `creation/archive_galaxy.py` |

Un nouvel ordre a besoin d’une ligne dans `Action` et dans `CATALOGUE` (`regles/orders.py`), avec sa phase et son code historique,
et d’un cas dans `action_supported`, qui dit dans quelles parties il existe.

Exemple : le coût d’un pillage est calculé dans `regles/world_phase.py`, appliqué par `regles/phases/conquest.py` et fixé par NBL-D459.

## Vérifier

1. Écrire d’abord le test de l’exemple chiffré. Si l’effet est visible, comparer les rapports de deux joueurs.
2. Lancer le fichier de test, puis toute la suite.
3. Après un changement du moteur, jouer des parties entières tirées au sort. La commande doit annoncer autant de parties complètes que de parties :

   ```sh
   PYTHONHASHSEED=0 PYTHONPATH=src python3 -m tests.aides.parties_entieres_mesure 11 20
   ```

4. Les parties témoins (`tests/aides/parties_temoins.py`) signalent chaque tour dont le résultat a changé. Si c’est voulu, les mettre à jour :

   ```sh
   PYTHONPATH=src python3 -m tests.aides.parties_temoins
   ```

5. Si le format enregistré change, ouvrir une partie de la version précédente.
6. Pour un écran, l’essayer dans Chromium et Firefox, de 320 à 1 440 pixels de large.

## Terminer

1. Mettre à jour la page de [docs/regles/](../regles/README.md) qui décrit la règle, et la page « Aide » (`ecrans/help.py`) si le joueur doit le savoir.
2. Consigner le choix dans la page de décisions du thème s’il interprète une règle.
3. Retirer l’ancien comportement : code, essais, textes.
