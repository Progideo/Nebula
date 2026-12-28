"""Chemins, dangers et distances de la carte, tirés du seul rapport publié et des notes privées du joueur (NBL-D374)."""

from collections import deque
from dataclasses import dataclass
from typing import Mapping, Optional

from nebula.partie.annexes import PlayerNote
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet
from nebula.partie.known_worlds import BlackHoleIntel

LEVELS = ("sûr", "à surveiller", "risqué", "dangereux", "trou noir")
_TRUST = {"allie": 0, "fiable": 1, "inconnu": 2, "mefiance": 3, "hostile": 3}


@dataclass(frozen=True)
class Danger:
    level: int
    reasons: tuple[str, ...] = ()

    @property
    def text(self) -> str:
        return LEVELS[self.level] + (f" : {', '.join(self.reasons)}" if self.reasons else "")


def world_order(ident: str) -> tuple:
    """Les numéros dans l'ordre des nombres, puis les autres identifiants."""
    return (0, int(ident), ident) if ident.isascii() and ident.isdigit() else (1, 0, ident)


def ships(fleet) -> int:
    return fleet.vc + fleet.vt if isinstance(fleet, DetailedFleet) else fleet.total


def dangers(view: Knowledge, foreign_fleets, notes: Mapping[str, PlayerNote]) -> dict[str, Danger]:
    """Ce qui peut embusquer une flotte de passage : vaisseaux d'autrui en orbite, protections d'un monde d'autrui.

    Le neutre embusque aussi (NBL-D347). C'est un repère, pas une prévision : le rapport a un tour de retard.
    """
    def threat(owner: Optional[str]) -> int:
        return 2 if owner is None else _TRUST[notes.get(owner, PlayerNote()).trust]

    present: dict[str, list] = {}
    for fleet in foreign_fleets:
        if ships(fleet):
            present.setdefault(fleet.world, []).append(fleet)
    found = {}
    for world in view.worlds:
        if isinstance(world, BlackHoleIntel):
            found[world.id] = Danger(4, ("sortie au hasard, pertes possibles",))
            continue
        level, reasons = 0, []
        if world.seen_turn != view.turn:
            level = 1
            reasons.append("jamais observé" if world.seen_turn is None else f"observé au tour {world.seen_turn}")
        details = world.details
        if details is not None and details.owner != view.player and details.vi + details.vp:
            level = max(level, threat(details.owner))
            reasons.append(f"{details.vi + details.vp} protections "
                           f"{'neutres' if details.owner is None else 'de ' + details.owner}")
        for fleet in present.get(world.id, ()):
            level = max(level, threat(fleet.owner))
            reasons.append(f"flotte {fleet.id} {'neutre' if fleet.owner is None else 'de ' + fleet.owner}")
        found[world.id] = Danger(level, tuple(reasons))
    return found


def distances(graph: Mapping[str, tuple[str, ...]], origin: str, limit: int) -> dict[str, int]:
    """Nombre de déplacements jusqu'à chaque monde atteignable, départ exclu."""
    found, queue = {origin: 0}, deque((origin,))
    while queue:
        here = queue.popleft()
        if found[here] == limit:
            continue
        for step in graph.get(here, ()):
            if step not in found:
                found[step] = found[here] + 1
                queue.append(step)
    del found[origin]
    return found


def best_path(graph: Mapping[str, tuple[str, ...]], origin: str, target: str, limit: int,
              risks: Mapping[str, Danger], *, safest: bool) -> Optional[tuple[str, ...]]:
    """Le plus court chemin, ou le moins risqué qui tient dans `limit` déplacements. Départ exclu, arrivée comprise."""
    # Meilleur coût par monde et par nombre de sauts : un détour sûr plus long reste comparable.
    layers = [{origin: (0, ())}]
    for _ in range(limit):
        layer: dict[str, tuple[int, tuple[str, ...]]] = {}
        for here, (cost, path) in layers[-1].items():
            for step in graph.get(here, ()):
                if step == origin or step in path:
                    continue
                candidate = (cost + risks[step].level, (*path, step))
                known = layer.get(step)
                if known is None or (candidate[0], [world_order(w) for w in candidate[1]]) < (
                        known[0], [world_order(w) for w in known[1]]):
                    layer[step] = candidate
        layers.append(layer)
    options = [layer[target] for layer in layers[1:] if target in layer]
    if not options:
        return None
    return min(options, key=lambda item: (item[0], len(item[1])) if safest else (len(item[1]), item[0]))[1]
