"""Le trajet que « F_12 -> 34 » demande, choisi avec les critères de Nebutil (NBL-D505).

Seuls comptent les mondes traversés, ni le départ ni l'arrivée. Un critère ne départage que les trajets égaux sur tous
ceux qui le précèdent : il ne s'agit pas d'une somme de dangers, comme le tracé proposé sur la carte.
"""

from collections import Counter
from typing import Mapping, Optional

from nebula.partie.annexes import PlayerNote
from nebula.partie.draft_route import graph_of
from nebula.partie.known_worlds import BlackHoleIntel
from .board_paths import ships, world_order

_TRUSTED = ("allie", "fiable")
_Cost = tuple[int, ...]


class Routes:
    """Les trajets d'un joueur, d'après son rapport et ses notes ; la carte n'est lue qu'une fois."""

    def __init__(self, desk):
        self._graph, self._costs, self._limit = graph_of(desk.view), _costs(desk), max(1, desk.view.dep)

    def path(self, origin: str, target: str) -> Optional[tuple[str, ...]]:
        """Départ exclu, arrivée comprise ; `None` si aucun trajet connu ne tient dans la DEP du joueur."""
        if origin == target:
            return None
        reached, found = {origin: ((0,) * 6, ())}, []
        for _ in range(self._limit):
            following: dict[str, tuple[_Cost, tuple[str, ...]]] = {}
            for here, (cost, path) in reached.items():
                for step in self._graph.get(here, ()):
                    if step == target:
                        found.append((cost, (*path, step)))
                        continue
                    candidate = tuple(map(sum, zip(cost, self._costs[step]))), (*path, step)
                    if step not in following or _rank(candidate) < _rank(following[step]):
                        following[step] = candidate
            reached = following
        return min(found, key=_rank)[1] if found else None


def _rank(item: tuple[_Cost, tuple[str, ...]]):
    """À égalité sur tous les critères, les plus petits numéros."""
    return item[0], [world_order(world) for world in item[1]]


def _costs(desk) -> Mapping[str, _Cost]:
    """Par monde : jamais vu, absent du dernier rapport, vaisseaux dont se méfier, à quelqu'un d'autre qu'un ami, pas à
    soi, et un pas de plus."""
    view, notes = desk.view, desk.player_notes

    def trusted(owner: Optional[str]) -> bool:
        return owner is not None and (owner == view.player or notes.get(owner, PlayerNote()).trust in _TRUSTED)

    waiting = Counter()
    for fleet in desk.report.foreign_fleets:
        if not trusted(fleet.owner):
            waiting[fleet.world] += ships(fleet)
    found = {}
    for world in view.worlds:
        details = None if isinstance(world, BlackHoleIntel) else world.details
        owner = None if details is None else details.owner
        if details is not None and not trusted(owner):
            waiting[world.id] += details.vi + details.vp
        found[world.id] = (int(world.seen_turn is None), int(world.seen_turn != view.turn), waiting[world.id],
                           int(not trusted(owner)), int(owner != view.player), 1)
    return found
