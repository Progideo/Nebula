"""Blocage industriel des mondes d'une partie : budget de production et industries actives."""

from collections import defaultdict
from dataclasses import dataclass

from .industry_blockade import industry_blockade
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
    # Lot « Alliances » (NBL-D172) : paires (déclarant, allié) qui visent le propriétaire, vide hors `alliances/1`.
    allies: frozenset = frozenset()


def _orbits(fleets):
    by_world = defaultdict(list)
    for fleet in fleets.values():
        by_world[fleet.world].append(OrbitFleet(fleet.id, fleet.owner, fleet.vc, fleet.vt, fleet.peaceful))
    return by_world


def _site(world, by_world, alliances=frozenset()):
    # NBL-D51 et NBL-D55 : une mine industrielle est relevée comme un monde
    # ordinaire (budget du poids 1, industries actives de la mise au point).
    # Un trou noir n'a ni propriétaire ni industrie : seul un monde ordinaire passe.
    if world.owner is None or not world.industries:
        return None
    orbit = tuple(sorted(by_world.get(world.id, ()), key=lambda f: f.id))
    # R02 § IV.7 p. 22 et § VII.3.1 p. 42 : un joueur qui a déclaré le propriétaire allié ne bloque pas.
    if not any(f.owner != world.owner and not f.peaceful and f.vc and (f.owner, world.owner) not in alliances
               for f in orbit):
        return None
    allies = frozenset(pair for pair in alliances if pair[1] == world.owner)
    return _Site(world.owner, world.industries, world.population, world.cap, world.vi, world.vp, orbit, allies)


class BlockadeWindow:
    """Blocage industriel de tous les mondes à un instant du tour (R02 § IV.7 p. 22).

    Le moteur en relève un à l'ouverture, pour les budgets de production (`budgets`), et un à la fin du tour, pour les
    industries actives du tour suivant (`active`, `restrict`)."""

    def __init__(self, worlds, fleets, alliances=frozenset()):
        alliances = frozenset(alliances)
        by_world = _orbits(fleets)
        found = ((world.id, _site(world, by_world, alliances)) for world in worlds.values())
        self._sites = {ident: site for ident, site in found if site is not None}
        self.budgets = {
            ident: industry_blockade(s.owner, s.industries, s.population, worlds[ident].mp, s.vi, s.vp, s.orbit,
                                     alliances=s.allies)
            for ident, s in self._sites.items()
        }

    def active(self, world, population):
        site = self._sites.get(world.id)
        if site is None:
            return min(world.industries, world.mp, population)
        return industry_blockade(site.owner, world.industries, population, world.mp,
                                 site.vi, site.vp, site.orbit, alliances=site.allies).available

    def restrict(self, world, available):
        """NBL-D51 et NBL-D55 : retire le blocage relevé d'une activité déjà calculée.

        `available` est l'activité d'une mine à la mise au point : celle de D13
        là où D13 s'applique, sinon `min(industries, population, MP)` après
        l'extraction. Elle ne dépasse ni la population ni le stock ; le blocage
        porte sur elle comme sur `min(industries, population, MP)` d'un monde
        ordinaire : les UP adverses au-delà de la défense (2 VI + VP + VC du
        propriétaire, NBL-D07) en sont retirées, sans descendre sous 0. Sans
        blocage sur ce monde, `available` est rendu tel quel.
        """
        site = self._sites.get(world.id)
        if site is None:
            return available
        return industry_blockade(site.owner, available, available, available, site.vi, site.vp, site.orbit,
                                 alliances=site.allies).available
