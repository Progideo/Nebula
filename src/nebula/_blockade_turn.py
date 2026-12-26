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


def _sites(worlds, fleets, alliances=frozenset()):
    by_world = _orbits(fleets)
    sites = {}
    for world in worlds.values():
        site = _site(world, by_world, alliances)
        if site is not None:
            sites[world.id] = site
    return sites


def _restricted(site, available):
    return industry_blockade(site.owner, available, available, available, site.vi, site.vp, site.orbit,
                             alliances=site.allies).available


class BlockadeWindow:
    """Fixe les forces au poids 1, sans figer les stocks de MP de la mise au point."""

    def __init__(self, worlds, fleets, alliances=frozenset()):
        # Lot « Alliances » (NBL-D172) : alliances après le poids 1, fixes pour tout le tour.
        self._alliances = frozenset(alliances)
        self._sites = _sites(worlds, fleets, self._alliances)
        self._checked = set(self._sites.values())  # Sites dont l'orbite a passé `industry_blockade`.
        self.budgets = {
            ident: industry_blockade(s.owner, s.industries, s.population, worlds[ident].mp, s.vi, s.vp, s.orbit,
                                     alliances=s.allies)
            for ident, s in self._sites.items()
        }

    @classmethod
    def from_opening(cls, opening_worlds, opening_fleets, opening_alliances, worlds, fleets, alliances):
        """NBL-D478 (`complet/1`) : budgets relevés à l'ouverture, avant les déclarations du poids 1.

        Le code d'origine fixe les industries libres à la mise au point du tour précédent, celles que le compte rendu
        montre : une paix, une guerre ou une alliance déclarée ce tour ne change que l'activité de la fin du tour.
        """
        window = cls(opening_worlds, opening_fleets, alliances=frozenset(opening_alliances))
        window._alliances = frozenset(alliances)
        window.follow(worlds, fleets)
        return window

    def require_stable(self, worlds, fleets):
        """Comportement antérieur à NBL-D103 : tout changement du relevé fait refuser le tour."""
        if self._sites != _sites(worlds, fleets, self._alliances):
            raise BlockadeOutsideSlice("blocage_industriel_variable_hors_tranche")

    def follow(self, worlds, fleets):
        """NBL-D103 : relevé repris à la fin de chaque phase, pour la seule activité de la mise au point.

        Généralise la reprise de NBL-D50 et NBL-D55 : un site dont l'orbite, le
        propriétaire, la défense, les industries ou la population ont changé
        depuis le dernier relevé est relevé de nouveau face à l'état de cette
        phase ; un site qui n'est plus exposé est retiré, un monde qui le
        devient est ajouté. Le budget des UP (`budgets`), engagé au poids 1, ne
        change pas. Quand rien ne change, le relevé reste identique : un tour
        que `require_stable` laissait passer donne le même résultat.
        """
        self._sites = _sites(worlds, fleets, self._alliances)

    def check(self):
        """NBL-D103 : contrôle du relevé de fin de tour, avant la mise au point.

        Même contrôle d'orbite qu'au poids 1 (`industry_blockade`) pour chaque site
        repris depuis : une orbite hors tranche (flotte neutre armée ou en paix)
        lève `BlockadeOutsideSlice` au lieu de faire échouer le calcul de l'activité.
        Les relevés intermédiaires ne servent à rien d'autre et ne sont pas contrôlés.
        """
        for site in self._sites.values():
            if site not in self._checked:
                _restricted(site, 0)

    def retake(self, worlds, fleets, changed):
        """NBL-D50 et NBL-D55 : relevé repris pour les mondes `changed`.

        Appelé aux étapes de capture et de piratage. La production du tour a
        déjà été engagée sous le blocage du poids 1 ; la mise au point calcule
        l'activité face au propriétaire et à l'orbite de cette étape. Une mine
        est reprise de même (NBL-D51). Depuis NBL-D103, `follow` reprend aussi
        le relevé à la fin de chaque phase : le résultat est le même avec ou sans
        cet appel.
        """
        by_world = _orbits(fleets)
        for ident in changed:
            self._sites.pop(ident, None)
            site = _site(worlds[ident], by_world, self._alliances)
            if site is not None:
                self._sites[ident] = site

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
        propriétaire, NBL-D07) relevée au poids 1, ou reprise à la capture ou
        au piratage, en sont retirées, sans descendre sous 0. Sans relevé sur
        ce monde, `available` est rendu tel quel.
        """
        site = self._sites.get(world.id)
        if site is None:
            return available
        return _restricted(site, available)
