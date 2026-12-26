"""T09z : découvertes et PE de l'Explorateur à la mise au point.

R02 § VI.6 et VI.6.1, pp. 32–33, § VIII.1 p. 47 ; NBL-D30 à D36.
Sans MEVA, le compteur avant observations est celui de l'ouverture.
Avec le profil MEVA, il sort du poids 12 (NBL-D31). Le registre renvoyé
reste privé au moteur.
"""

from dataclasses import replace

from .coloniser import complete_supported
from .exploration import (
    ExplorationInput, ExplorationLedger, ExplorerLedgerEntry, StartPotential,
    ledger_memory, settle_exploration_from_final_state,
)
from .report_mentions import report_mentions
from .shared_scores import StartingWorldPotential, settle_starting_world_potential


def settle_explorers(result, ledger: ExplorationLedger, meva_points=None):
    """Renvoie les motifs de score par Explorateur et le registre suivant.

    `meva_points`, fourni seulement par le profil MEVA, ajoute le motif
    des mises en valeur du poids 12 (R02 § VI.6 : 20 points par MEVA).
    """
    final = result.final
    explorers = frozenset(entry.player for entry in ledger.explorers)

    def located(player):
        # D36 : toute mention du rapport de ce tour vaut localisation. NBL-D393 : dans `complet/1`, seulement un monde
        # décrit ou un trou noir identifié ; un voisin cité par son numéro ne compte pas.
        mentions = report_mentions(result, player)
        return (mentions.described | mentions.identified_holes if complete_supported(result.profile)
                else mentions.all)

    inputs = {
        entry.player: ExplorationInput(ledger_memory(entry), located(entry.player))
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
        explorers, worlds=final.worlds, fleets=final.fleets, protections=complete_supported(result.profile),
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
        if meva_points is not None:
            motives[item.player] += (("mises_en_valeur", meva_points.get(item.player, 0)),)
    remaining = dict((ident, award.remaining) for ident, award in potentials)
    next_ledger = replace(
        ledger, explorers=tuple(entries), counts=discoveries.next_counts,
        starts=tuple(StartPotential(s.world, s.initial_owner, remaining[s.world]) for s in ledger.starts),
    )
    return motives, next_ledger
