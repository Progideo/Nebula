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


def _site(world, by_world):
    # NBL-D51 et NBL-D55 : une mine industrielle est relevée comme un monde
    # ordinaire (budget du poids 1, industries actives de la mise au point).
    # Un trou noir n'a ni propriétaire ni industrie : seul un monde ordinaire passe.
    if world.owner is None or not world.industries:
        return None
    orbit = tuple(sorted(by_world.get(world.id, ()), key=lambda f: f.id))
    if not any(f.owner != world.owner and not f.peaceful and f.vc for f in orbit):
        return None
    return _Site(world.owner, world.industries, world.population, world.cap, world.vi, world.vp, orbit)


def _sites(worlds, fleets):
    by_world = _orbits(fleets)
    sites = {}
    for world in worlds.values():
        site = _site(world, by_world)
        if site is not None:
            sites[world.id] = site
    return sites


def _restricted(site, available):
    return industry_blockade(site.owner, available, available, available, site.vi, site.vp, site.orbit).available


def settled_activity(world, fleets):
    """NBL-D55 : industries actives qu'une mise au point sans D13 publie pour `world`.

    L'orbite relevée en fin de tour est celle de l'instantané suivant (le relevé
    est stable hors des étapes de capture et de piratage, où il est repris) :
    `min(industries, population, MP)` moins les UP que cette orbite bloque.
    """
    maximum = min(world.industries, world.population, world.mp)
    site = _site(world, _orbits(fleets))
    return maximum if site is None else _restricted(site, maximum)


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

    def retake(self, worlds, fleets, changed):
        """NBL-D50 et NBL-D55 : relevé repris pour les mondes `changed`.

        Appelé aux étapes de capture et de piratage. La production du tour a
        déjà été engagée sous le blocage du poids 1 ; la mise au point calcule
        l'activité face au propriétaire et à l'orbite de cette étape. Une mine
        est reprise de même (NBL-D51).
        """
        by_world = _orbits(fleets)
        for ident in changed:
            self._sites.pop(ident, None)
            site = _site(worlds[ident], by_world)
            if site is not None:
                self._sites[ident] = site

    def active(self, world, population):
        site = self._sites.get(world.id)
        if site is None:
            return min(world.industries, world.mp, population)
        return industry_blockade(site.owner, world.industries, population, world.mp,
                                 site.vi, site.vp, site.orbit).available

    def restrict(self, world, available):
        """NBL-D51 et NBL-D55 : retire le blocage relevé d'une activité déjà calculée.

        `available` est l'activité d'une mine à la mise au point : celle de D13
        là où D13 s'applique, sinon `min(industries, population, MP)` après
        l'extraction. Elle ne dépasse ni la population ni le stock ; le blocage
        porte sur elle comme sur `min(industries, population, MP)` d'un monde
        ordinaire : les UP adverses au-delà de la défense (2 VI + VP + VC du
        propriétaire, NBL-D07) relevée au poids 1, ou reprise à la capture ou
        au piratage, en sont retirées, sans descendre sous 0. Sans relevé sur
        ce monde, `available` est rendu tel quel.
        """
        site = self._sites.get(world.id)
        if site is None:
            return available
        return _restricted(site, available)
