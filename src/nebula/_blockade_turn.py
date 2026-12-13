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


def _orbits(fleets):
    by_world = defaultdict(list)
    for fleet in fleets.values():
        by_world[fleet.world].append(OrbitFleet(fleet.id, fleet.owner, fleet.vc, fleet.vt, fleet.peaceful))
    return by_world


def _site(world, by_world, mines=False):
    if world.owner is None or not world.industries:
        return None
    orbit = tuple(sorted(by_world.get(world.id, ()), key=lambda f: f.id))
    if not any(f.owner != world.owner and not f.peaceful and f.vc for f in orbit):
        return None
    # NBL-D51 : avec `mines`, une mine industrielle est relevée comme un monde
    # ordinaire (budget du poids 1) ; sa mise au point ne lit pas ce relevé.
    if world.kind != "ordinaire" or world.mining_capacity and not mines:
        raise BlockadeOutsideSlice("blocage_industriel_minier_hors_tranche")
    return _Site(world.owner, world.industries, world.population, world.cap, world.vi, world.vp, orbit)


def _sites(worlds, fleets, skip=frozenset(), mines=False):
    by_world = _orbits(fleets)
    sites = {}
    for world in worlds.values():
        if world.id in skip:
            continue
        site = _site(world, by_world, mines)
        if site is not None:
            sites[world.id] = site
    return sites


class BlockadeWindow:
    """Fixe les forces au poids 1, sans figer les stocks de MP de la mise au point."""

    def __init__(self, worlds, fleets, *, mines=False):
        self._mines = mines
        self._sites = _sites(worlds, fleets, mines=mines)
        self._unsurveyed = frozenset()
        self.budgets = {
            ident: industry_blockade(s.owner, s.industries, s.population, worlds[ident].mp, s.vi, s.vp, s.orbit)
            for ident, s in self._sites.items()
        }

    def require_stable(self, worlds, fleets):
        if self._sites != _sites(worlds, fleets, self._unsurveyed, self._mines):
            raise BlockadeOutsideSlice("blocage_industriel_variable_hors_tranche")

    def retake(self, worlds, fleets, changed):
        """NBL-D50 : relevé repris à l'étape de capture pour les mondes qui changent de propriétaire.

        La production du tour a déjà été engagée sous le blocage du poids 1 ;
        la mise au point calcule l'activité face au nouveau propriétaire. Une
        mine n'a pas de relevé : sa mise au point n'utilise pas le blocage.
        """
        by_world = _orbits(fleets)
        for ident in changed:
            self._sites.pop(ident, None)
            world = worlds[ident]
            if world.mining_capacity:
                self._unsurveyed |= {ident}
                continue
            site = _site(world, by_world)
            if site is not None:
                self._sites[ident] = site

    def active(self, world, population):
        site = self._sites.get(world.id)
        if site is None:
            return min(world.industries, world.mp, population)
        return industry_blockade(site.owner, world.industries, population, world.mp,
                                 site.vi, site.vp, site.orbit).available
