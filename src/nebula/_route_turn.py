"""Itinéraire R02 et garde de périmètre des interactions au poids 14."""

from collections import defaultdict
from typing import TYPE_CHECKING, AbstractSet, Mapping, Optional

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
                          fleets: Mapping[str, "Fleet"], worlds: Mapping[str, "World"], *,
                          crossings: bool = False, exclusive: Optional[AbstractSet[str]] = None) -> bool:
    """N'admet que les traversées sans protection adverse ni croisement tiers.

    Les flottes en paix n'embusquent pas. Elles restent hors tranche si leur
    présence ferait dépendre les observations de la chronologie d'une traversée.
    Aucun départ ou point d'arrivée n'est considéré comme monde traversé.

    `crossings` (lot K, NBL-D206 ; lot L, NBL-D208, profils de `crossed_routes_supported`) : le mouvement d'une
    flotte d'un autre joueur qui arrive sur un monde traversé, ou le traverse aussi, n'est pas une interaction : une
    flotte qui se déplace a reçu un ordre exclusif et ne fait pas d'embuscade (R02 § VII.1.5 p. 40) ; les
    déplacements du poids 14 sont simultanés (§ VIII p. 45). Seules les flottes présentes avant les déplacements et
    les protections comptent encore. Sans lui, ces mouvements lèvent.

    `exclusive` (lot Q, bloc D, avec `crossings`) : flottes dont un ordre exclusif est resté au lot après le poids 1.
    Q25 (NBL-D246) : une flotte d'un autre camp présente sur le monde traversé n'interagit pas si elle n'a aucun
    vaisseau après les tirs, si elle est en paix (§ VII.3.4 p. 43), si elle part (mouvement) ou si elle a un ordre
    exclusif (§ VII.1.5 p. 40 : elle ne fait pas d'embuscade) ; seule une flotte en guerre immobile sans ordre
    exclusif, qui ferait l'embuscade que ces profils n'ont pas, compte encore. Q22 (NBL-D244) : les protections d'un
    autre joueur (non neutre) ne comptent plus ici ; `_ambush_turn.plan_shield_ambushes` les fait embusquer.
    """
    if exclusive is not None:
        moving = {order.subject for order, _ in moves}
        standing = defaultdict(set)
        for fleet in fleets.values():
            if (fleet.vc + fleet.vt and not fleet.peaceful and fleet.id not in moving
                    and fleet.id not in exclusive):
                standing[fleet.world].add(fleet.owner)
        for order, path in moves:
            for step in path[:-1]:
                world = worlds[step]
                if (world.owner is None and (world.vp or world.vi)
                        or standing[step] - {order.player}):
                    return True
        return False
    occupants = defaultdict(set)
    for fleet in fleets.values():
        occupants[fleet.world].add(fleet.owner)
    if not crossings:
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
