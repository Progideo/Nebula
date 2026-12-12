"""T09z : découvertes et PE de l'Explorateur à la mise au point.

R02 § VI.6 et VI.6.1, pp. 32–33, § VIII.1 p. 47 ; NBL-D30 à D36.
Aucune MEVA dans ce profil : le compteur avant observations est celui
de l'ouverture. Le registre renvoyé reste privé au moteur.
"""

from .exploration import (
    ExplorationInput, ExplorationLedger, ExplorerLedgerEntry, StartPotential,
    ledger_memory, settle_exploration_from_final_state,
)
from .report_mentions import report_mentions
from .shared_scores import StartingWorldPotential, settle_starting_world_potential


def settle_explorers(result, ledger: ExplorationLedger):
    """Renvoie les motifs de score par Explorateur et le registre suivant."""
    final = result.final
    explorers = frozenset(entry.player for entry in ledger.explorers)
    # D36 : toute mention du rapport de ce tour vaut localisation.
    inputs = {
        entry.player: ExplorationInput(ledger_memory(entry), report_mentions(result, entry.player).all)
        for entry in ledger.explorers
    }
    discoveries = settle_exploration_from_final_state(
        dict(ledger.counts), inputs, worlds=final.worlds, fleets=final.fleets,
    )
    # D33 : le premier crédit de 100 PE a lieu au tour 1, déjà garanti par le
    # moteur. D32 et D34 : parts égales, seul le titulaire initial est exclu.
    potentials = settle_starting_world_potential(
        result.game, result.turn,
        {start.world: StartingWorldPotential(start.initial_owner, start.pe) for start in ledger.starts},
        explorers, worlds=final.worlds, fleets=final.fleets,
    )
    pe_points = dict.fromkeys(explorers, 0)
    for _, award in potentials:
        for player, points in award.points.points:
            pe_points[player] += points

    motives, entries = {}, []
    for item in discoveries.players:
        memory = item.discovery.memory
        entries.append(ExplorerLedgerEntry(item.player, tuple(sorted(memory.localized)),
                                           tuple(sorted(memory.observed))))
        motives[item.player] = (
            ("localisations", item.discovery.localization_points),
            ("observations", item.observation_points),
            ("potentiel_exploration", pe_points[item.player]),
        )
    remaining = dict((ident, award.remaining) for ident, award in potentials)
    next_ledger = ExplorationLedger(
        tuple(entries), discoveries.next_counts,
        tuple(StartPotential(s.world, s.initial_owner, remaining[s.world]) for s in ledger.starts),
    )
    return motives, next_ledger
