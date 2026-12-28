"""Adaptation du domaine ordinaire à un état privé de fin de tour."""

from collections import defaultdict

from .ordinary_capture import CaptureSite, OrbitFleet, classify_ordinary_capture


def posture_conflicts(orders, actions):
    groups = defaultdict(list)
    for order in orders:
        if order.action in actions:
            groups[order.subject].append(order)
    return tuple(sorted(tuple(sorted(o.id for o in group)) for group in groups.values()
                        if len({o.action for o in group}) > 1))


def plan_ordinary_capture(worlds, fleets, *, alliances=frozenset()):
    """Paires (monde, décision) pour tous les mondes ordinaires, calculées avant d'appliquer la moindre attribution.

    La décision d'un monde entièrement converti ou robotisé ne vaut que pour ses enveloppes vides : l'appelant ne change
    pas son propriétaire (NBL-D48, NBL-D76)."""
    by_world = defaultdict(list)
    for fleet in fleets.values():
        by_world[fleet.world].append(OrbitFleet(fleet.id, fleet.owner, fleet.vc, fleet.vt, fleet.peaceful))
    return tuple((world, classify_ordinary_capture(CaptureSite(world.owner, world.population, world.vi, world.vp),
                                                   tuple(by_world.get(world.id, ())), alliances=alliances))
                 for world in worlds.values() if world.kind == "ordinaire")
