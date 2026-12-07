"""Itinéraire R02 et garde de périmètre des interactions au poids 14."""

from collections import defaultdict
from typing import TYPE_CHECKING, Mapping

if TYPE_CHECKING:
    from .coloniser import Fleet, Order, World


def connected_path(origin: str, path: tuple[str, ...], graph: Mapping[str, tuple[str, ...]]) -> bool:
    """Vérifie chaque liaison, sur le graphe réel ou le seul graphe publié."""
    for step in path:
        if step not in graph.get(origin, ()):
            return False
        origin = step
    return True


def transit_outside_slice(moves: tuple[tuple["Order", tuple[str, ...]], ...],
                          fleets: Mapping[str, "Fleet"], worlds: Mapping[str, "World"]) -> bool:
    """N'admet que les traversées sans protection adverse ni croisement tiers.

    Les flottes en paix n'embusquent pas. Elles restent hors tranche si leur
    présence ferait dépendre les observations de la chronologie d'une traversée.
    Aucun départ ou point d'arrivée n'est considéré comme monde traversé.
    """
    occupants = defaultdict(set)
    for fleet in fleets.values():
        occupants[fleet.world].add(fleet.owner)
    for order, path in moves:
        for step in path:
            occupants[step].add(order.player)
    for order, path in moves:
        for step in path[:-1]:
            world = worlds[step]
            if (world.owner != order.player and (world.vp or world.vi)
                    or occupants[step] - {order.player}):
                return True
    return False
