"""Garde temporelle et budgets privés du blocage industriel stable."""

from collections import defaultdict
from dataclasses import dataclass

from .industry_blockade import BlockadeOutsideSlice, industry_blockade
from .ordinary_capture import OrbitFleet


@dataclass(frozen=True)
class _Site:
    owner: str
    industries: int
    population: int
    cap: int
    vi: int
    vp: int
    orbit: tuple[OrbitFleet, ...]


def _sites(worlds, fleets):
    by_world = defaultdict(list)
    for fleet in fleets.values():
        by_world[fleet.world].append(OrbitFleet(fleet.id, fleet.owner, fleet.vc, fleet.vt, fleet.peaceful))

    sites = {}
    for world in worlds.values():
        if world.owner is None or not world.industries:
            continue
        orbit = tuple(sorted(by_world.get(world.id, ()), key=lambda f: f.id))
        if not any(f.owner != world.owner and not f.peaceful and f.vc for f in orbit):
            continue
        if world.kind != "ordinaire" or world.mining_capacity:
            raise BlockadeOutsideSlice("blocage_industriel_minier_hors_tranche")
        sites[world.id] = _Site(world.owner, world.industries, world.population, world.cap, world.vi, world.vp, orbit)
    return sites


class BlockadeWindow:
    """Fixe les forces au poids 1, sans figer les stocks de MP de la mise au point."""

    def __init__(self, worlds, fleets):
        self._sites = _sites(worlds, fleets)
        self.budgets = {
            ident: industry_blockade(s.owner, s.industries, s.population, worlds[ident].mp, s.vi, s.vp, s.orbit)
            for ident, s in self._sites.items()
        }

    def require_stable(self, worlds, fleets):
        if self._sites != _sites(worlds, fleets):
            raise BlockadeOutsideSlice("blocage_industriel_variable_hors_tranche")

    def active(self, world, population):
        site = self._sites.get(world.id)
        if site is None:
            return min(world.industries, world.mp, population)
        return industry_blockade(site.owner, world.industries, population, world.mp,
                                 site.vi, site.vp, site.orbit).available
