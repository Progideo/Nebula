"""Plan d'arbitrage privé du piratage automatique (R02 VI.2.2, NBL-D18 et NBL-D509)."""

from collections import defaultdict


PIRATE_RATIO = 3
OPEN_RATIO = 20


def plan_piracy(worlds, fleets, players, *, alliances=frozenset(), open_to_all=False):
    """Calcule toutes les prises sur le même état, après capture et pillage.

    Les alliances effectives sont directionnelles (Pirate, joueur protégé).
    Elles protègent les flottes du transfert, pas leurs forces du décompte.
    `open_to_all` : toute classe pirate à vingt contre un, le Pirate à trois contre un (option de l'original).
    """
    orbits = defaultdict(list)
    for fleet in sorted(fleets.values(), key=lambda f: f.id):
        orbits[fleet.world].append(fleet)

    captures = []
    for world_id, orbit in sorted(orbits.items()):
        world = worlds[world_id]
        if world.kind != "ordinaire":
            continue
        candidates = defaultdict(int)
        combat_ready = defaultdict(int)
        for fleet in orbit:
            if fleet.peaceful:
                continue
            combat_ready[fleet.owner] += fleet.vc + fleet.vt
            if fleet.vc and fleet.owner is not None and (
                    open_to_all or players[fleet.owner].role == "pirate"):
                candidates[fleet.owner] += fleet.vc
        total = sum(combat_ready.values())
        for pirate, attackers in sorted(candidates.items()):
            defenders = total - combat_ready[pirate]
            if world.owner != pirate:
                defenders += world.vi + world.vp
            ratio = PIRATE_RATIO if players[pirate].role == "pirate" else OPEN_RATIO
            if attackers < ratio * defenders:
                continue
            # Deux joueurs avec des VC en guerre ne peuvent chacun avoir au moins le
            # triple du total adverse. Toute l'orbite est lue avant le premier transfert.
            captures.extend((fleet.id, pirate) for fleet in orbit
                            if fleet.owner != pirate and (pirate, fleet.owner) not in alliances)
    return tuple(captures)
