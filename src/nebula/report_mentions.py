"""Mondes mentionnés par le rapport d'un joueur, sans projeter leur contenu.

R02 § VI.6.1 p. 33 rattache la localisation à ce que le joueur voit sur
son compte rendu. Le moteur et la projection doivent donc partager la
même liste. Ce module ne décide pas quelles mentions rapportent des points.
"""

from collections import defaultdict
from dataclasses import dataclass
from typing import Optional

from ._thing_turn import SHOWN
from .coloniser import PROBE_EVENTS, BlackHoleOutcome, Fleet, Resolution, complete_supported, missionary_conversion_supported


@dataclass(frozen=True)
class ReportMentions:
    """Mondes nouveaux ou rafraîchis par le rapport de ce tour.

    `described` : mondes ordinaires décrits sur leur propre ligne.
    `identified_holes` : trous noirs identifiés par sondage ou traversée.
    `signalled` : voisins et sorties seulement signalés, hors des deux autres.
    La nature d'un voisin trou noir indiquée à l'explorateur reste un signalement.
    """
    described: frozenset[str]
    identified_holes: frozenset[str]
    signalled: frozenset[str]

    @property
    def all(self) -> frozenset[str]:
        return self.described | self.identified_holes | self.signalled


@dataclass(frozen=True)
class FleetTrail:
    """Trace d'une flotte d'un autre joueur sur un monde décrit (R02 p. 53, NBL-D365).

    Départ : `destination` seule ; traversée : les deux ; arrivée : `origin` seule, ou aucune des deux si la flotte
    sort d'un trou noir (« du M_? »).
    """
    fleet: str
    owner: str
    world: str
    origin: Optional[str] = None
    destination: Optional[str] = None


@dataclass(frozen=True)
class ReportScope:
    """Périmètre interne de projection. Ne jamais le servir à un joueur."""
    mentions: ReportMentions
    visible: frozenset[str]
    at_end: frozenset[str]
    empty_landings: frozenset[str]
    own: tuple[Fleet, ...]
    outcomes: tuple[object, ...]


def report_scope(result: Resolution, player: str) -> ReportScope:
    prior_fleets = result.phase("5").fleets
    teleported = {o.passage.fleet for o in result.outcomes if isinstance(o, BlackHoleOutcome)}
    empty_landings = {f.id for f in result.final.fleets if f.id in teleported and not (f.vc or f.vt)}
    own = tuple(f for f in result.final.fleets if f.owner == player)
    at_end = {f.world for f in own if f.id not in empty_landings}
    visible = at_end | {f.world for f in prior_fleets if f.owner == player}
    visible.update(w.id for w in result.final.worlds if w.owner == player)
    visible.update(e.target for e in result.events if e.kind == "emigration" and e.player == player)
    # Lot R6 (NBL-D94) : des robots émigrés renseignent leur propriétaire comme des populations (§ IV.2 p. 14).
    visible.update(e.target for e in result.events if e.kind == "emigration_robots" and e.player == player)
    visible.update(e.target for e in result.events if e.kind == "saut_trajet" and e.player == player)
    if complete_supported(result.profile):
        # NBL-D484 : une flotte renseigne son propriétaire sur le monde où elle arrive, même si un Pirate la prend ensuite.
        visible.update(e.target for e in result.events if e.kind == "deplacement" and e.player == player)
    if missionary_conversion_supported(result.profile):
        # NBL-D49 : l'ancien propriétaire apprend la perte d'un monde par conversion,
        # et le Missionnaire est informé par ses convertis (R02 § VI.4.3 p. 31) des
        # mondes où ils se trouvent en fin de tour ou qu'ils ont quittés ce tour.
        visible.update(e.subject for e in result.events if e.kind == "capture_conversion" and e.target == player)
        visible.update(c.world for c in result.converts if c.faith == player)
        # Lot M5 : la Foi apprend aussi la perte de convertis déconvertis par des PC.
        visible.update(e.subject for e in result.events
                       if e.kind in ("convertis_perdus", "mortalite_convertis", "deconversion")
                       and e.player == player)
    outcomes = tuple(o for o in result.outcomes if o.player == player)
    passages = tuple(o.passage for o in outcomes if isinstance(o, BlackHoleOutcome))
    if complete_supported(result.profile):
        visible.update(p.exit for p in passages)  # NBL-D484 : même si aucun vaisseau n'a survécu au trou noir.
    probed_or_crossed = {e.target for e in result.events if e.kind in PROBE_EVENTS and e.player == player}
    probed_or_crossed.update(p.entrance for p in passages)
    probed_or_crossed.update(e.subject for e in result.events if e.kind == SHOWN and e.player == player)  # NBL-D467.
    visible.update(probed_or_crossed)

    described, holes, neighbours = set(), set(), set()
    for w in result.final.worlds:
        if w.id not in visible:
            continue
        if w.kind == "trou_noir":
            if w.id in probed_or_crossed:
                holes.add(w.id)
            continue
        described.add(w.id)
        neighbours.update(w.links)
    # Une sortie privée sans présence éligible est seulement signalée.
    neighbours.update(p.exit for p in passages)
    mentions = ReportMentions(
        frozenset(described), frozenset(holes), frozenset(neighbours - described - holes),
    )
    return ReportScope(mentions, frozenset(visible), frozenset(at_end), frozenset(empty_landings),
                       own, outcomes)


def report_mentions(result: Resolution, player: str) -> ReportMentions:
    """Liste partagée par le moteur et `project_report` pour un joueur."""
    return report_scope(result, player).mentions


def fleet_trails(result: Resolution, player: str, described: frozenset[str]) -> tuple[FleetTrail, ...]:
    """Traces laissées ce tour par les flottes des autres joueurs dans les mondes que le rapport décrit."""
    starts = {f.id: f.world for f in result.phase("5").fleets}
    steps, owners = defaultdict(list), {}
    for e in result.events:
        # `None` : sortie d'un trou noir, dont l'entrée reste inconnue de l'observateur.
        if e.phase == "14" and e.kind in ("saut_trajet", "deplacement", "traversee_trou_noir", "sortie_trou_noir"):
            if e.kind == "sortie_trou_noir":
                steps[e.subject].append(None)
            steps[e.subject].append(e.target)
            owners[e.subject] = e.player
    trails = []
    for fleet, reached in sorted(steps.items()):
        if owners[fleet] == player:
            continue
        path = [starts[fleet], *reached]
        for index, world in enumerate(path):
            if world in described:
                trails.append(FleetTrail(fleet, owners[fleet], world, path[index - 1] if index else None,
                                         path[index + 1] if index + 1 < len(path) else None))
    return tuple(trails)
