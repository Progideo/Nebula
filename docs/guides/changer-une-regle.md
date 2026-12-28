# Changer une règle ou un écran

## Avant de coder

1. Lire la règle dans [la référence](../regles/reference-jeu-2002.md), puis les [décisions du thème](../decisions/README.md). Une décision plus récente
   l’emporte sur la référence. Le code source du jeu d’origine départage les cas douteux (NBL-D436).
2. Écrire un exemple chiffré : l’état de départ, les ordres, le résultat attendu.

## Où intervenir

| Changement | Fichiers |
| --- | --- |
| Effet d’un ordre pendant le tour | `coloniser.py` et le module de la phase, `_…_turn.py` |
| Barème ou formule | Un petit module par sujet : `world_phase.py` (pillage), `population.py`, `mining.py`, `industry.py`, `research.py`, `meva.py`, `duel.py`, `destruction_scores.py`, `treasure_scores.py` |
| Refus d’un ordre avant l’envoi | `knowledge.py` (`validate`) |
| Ce qu’un joueur voit de l’effet | `knowledge.py` (`project_report`) |
| Texte du compte rendu | `turn_account.py`, `_account_html.py` |
| Formulaire d’un ordre | `drafts.py` (`choices`), `_world_panel.py`, `_draft_html.py` |
| Création des parties | `launch.py`, `archive_galaxy.py` |

Un nouvel ordre a besoin d’une ligne dans `Action` et dans `CATALOGUE` (`coloniser.py`), avec sa phase et son code historique,
et d’un cas dans `action_supported`, qui dit dans quelles parties il existe.

Exemple : le coût d’un pillage est calculé dans `world_phase.py`, appliqué par `coloniser.py` et fixé par NBL-D459.

## Vérifier

1. Écrire d’abord le test de l’exemple chiffré. Si l’effet est visible, comparer les rapports de deux joueurs.
2. Lancer le fichier de test, puis toute la suite.
3. Après un changement du moteur, jouer des parties entières tirées au sort. La commande doit annoncer autant de parties complètes que de parties :

   ```sh
   PYTHONHASHSEED=0 PYTHONPATH=src:tests python3 tests/parties_entieres_mesure.py 11 20
   ```

4. Les parties témoins (`tests/parties_temoins.py`) signalent chaque tour dont le résultat a changé. Si c’est voulu, les mettre à jour :

   ```sh
   python3 tests/parties_temoins.py
   ```

5. Si le format enregistré change, ouvrir une partie de la version précédente.
6. Pour un écran, l’essayer dans Chromium et Firefox, de 320 à 1 440 pixels de large.

## Terminer

Consigner le choix dans la page du thème s’il interprète une règle, puis mettre à jour la page « Aide » (`_help.py`) si le joueur doit le savoir.
