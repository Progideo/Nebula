"""Ce qu’un joueur virtuel sait au moment de donner ses ordres.

Tout vient de son dernier rapport publié et de sa fiche, comme pour un joueur humain. L’état réel de la partie n’entre
jamais ici.
"""

from collections import deque
from dataclasses import dataclass, field, replace
from typing import Iterable, Optional

from nebula.partie.forecast import suppose
from nebula.partie.known_worlds import BlackHoleIntel
from nebula.partie.own_fiche import OwnFiche
from nebula.partie.publication import PublishedReport
from nebula.regles.orders import CRUEL_TURNS, Action, Order, Profile, is_cruel
from nebula.regles.state import Fleet, Player, Snapshot, World

# Ordres d'un monde qui garnissent une flotte, et ce que coûte un vaisseau.
BUILT = {Action.BUILD_VC: 1, Action.BUILD_VT: 1, Action.ROBOTS_TO_VC: 2, Action.TRANSFER_VI_TO_FLEET: 1}
UNKNOWN_END = 12  # Tours supposés restants quand le dernier tour est secret.


@dataclass
class Situation:
    me: Player
    state: Snapshot  # L'univers supposé, au début du tour à jouer.
    remaining: int  # Tours restants, celui-ci compris.
    worlds: dict[str, World]
    links: dict[str, tuple[str, ...]]
    holes: frozenset[str]
    unseen: frozenset[str]  # Mondes jamais observés.
    fresh: frozenset[str]  # Mondes que montre le dernier rapport.
    fleets: tuple[Fleet, ...]  # Les miennes.
    others: dict[str, list[Fleet]]  # Flottes armées des autres, neutres comprises, par monde.
    met: frozenset[str]  # Joueurs déjà rencontrés.
    foe: Optional[str]  # Cible de mon Jihad.
    _distances: dict[frozenset[str], dict[str, int]] = field(default_factory=dict)

    @property
    def last(self) -> bool:
        return self.remaining <= 1

    def __post_init__(self):
        name = self.me.id
        ordinary = [w for w in self.worlds.values() if w.id not in self.holes]
        self.mine = tuple(w for w in ordinary if w.owner == name)
        self.targets = frozenset(w.id for w in ordinary if w.owner != name)
        self.rivals = frozenset(w.id for w in ordinary if w.owner not in (None, name))
        self.markets = frozenset(w.id for w in ordinary if w.owner != name and w.industries)
        # Mondes qui manquent de MP pour faire tourner leurs industries ; à défaut, tous les mondes industriels.
        self.workshops = (frozenset(w.id for w in self.mine if w.industries >= 3 and w.industries > w.mp * .6)
                          or frozenset(w.id for w in self.mine if w.industries))
        enemies = [f for fleets in self.others.values() for f in fleets if f.owner is not None and f.vc]
        self.observed = next((frozenset(e.observed) for e in self.state.exploration.explorers if e.player == name),
                             frozenset())
        self.improved = dict(self.state.exploration.counts)  # Observations et mises en valeur déjà faites, par monde.
        self.threatened = frozenset(place for f in enemies for place in (f.world, *self.links.get(f.world, ())))

    def launch(self, choice: Iterable[Order]) -> None:
        """Garnit mes flottes comme le font ces ordres : des vaisseaux construits ou reçus partent dans le même tour."""
        for order in choice:
            if order.action in BUILT:
                ships = order.amount // BUILT[order.action]
                self._fill(order.target, **{"vt" if order.action is Action.BUILD_VT else "vc": ships})
            elif order.action is Action.TRANSFER_VC:
                self._fill(order.subject, vc=-order.amount)
                self._fill(order.target, vc=order.amount)
            elif order.action is Action.TRANSFER_VT:
                self._fill(order.subject, vt=-order.amount)
                self._fill(order.target, vt=order.amount)

    def _fill(self, fleet: str, vc: int = 0, vt: int = 0) -> None:
        self.fleets = tuple(replace(f, vc=f.vc + vc, vt=f.vt + vt) if f.id == fleet else f for f in self.fleets)

    def distance(self, start: str, goals: frozenset[str]) -> int:
        """Sauts jusqu'au plus proche des mondes `goals`, sans passer par un trou noir. 9 : au moins neuf, ou jamais."""
        if goals not in self._distances:
            self._distances[goals] = self._spread(goals)
        return min(9, self._distances[goals].get(start, 9))

    def _spread(self, starts: frozenset[str]) -> dict[str, int]:
        found, waiting = dict.fromkeys(starts, 0), deque(starts)
        while waiting:
            place = waiting.popleft()
            for near in self.links.get(place, ()):
                if near not in found and near not in self.holes:
                    found[near] = found[place] + 1
                    waiting.append(near)
        return found

    def enemy_ships(self, world: str) -> int:
        """Vaisseaux des autres joueurs sur ce monde et sur ses voisins."""
        places = (world, *self.links.get(world, ()))
        return sum(f.vc for place in places for f in self.others.get(place, ()) if f.owner is not None)

    def production(self, world: str) -> int:
        """UP d'un de mes mondes : de quoi construire des vaisseaux pour les flottes qui s'y trouvent."""
        return production_units(self.worlds[world]) if self.worlds[world].owner == self.me.id else 0

    def stock(self, world: str) -> int:
        """MP à charger sur un de mes mondes."""
        return self.worlds[world].mp if self.worlds[world].owner == self.me.id else 0

    def armed_fleets(self, world: str) -> list[Fleet]:
        return self.others.get(world, [])


def production_units(world: World) -> int:
    active = world.industries if world.active is None else world.active
    return min(active, world.mp, world.population)


def read_situation(report: PublishedReport, profile: Profile, fiche: OwnFiche) -> Situation:
    known = report.known_names.names if report.known_names is not None else ()
    state, me = suppose(report, profile, fiche, {}, known), fiche.player
    fresh = {w.id for w in report.knowledge.worlds if w.seen_turn == report.knowledge.turn}
    # Un de ses mondes que le dernier rapport ne montre plus est perdu : il est à reprendre.
    worlds = {w.id: replace(w, owner=None) if w.owner == me.id and w.id not in fresh else w for w in state.worlds}
    others: dict[str, list[Fleet]] = {}
    for fleet in state.fleets:
        if fleet.owner != me.id and fleet.vc + fleet.vt:
            others.setdefault(fleet.world, []).append(fleet)
    return Situation(
        me, state, remaining_turns(profile, report.knowledge.turn + 1), worlds,
        {w.id: tuple(near for near in w.links if near in worlds) for w in state.worlds},
        frozenset(w.id for w in state.worlds if w.kind == "trou_noir"),
        frozenset(w.id for w in report.knowledge.worlds if w.details is None and not isinstance(w, BlackHoleIntel)),
        frozenset(fresh),
        tuple(f for f in state.fleets if f.owner == me.id), others,
        frozenset(report.knowledge.encounters) - {me.id}, fiche.jihad.target if fiche.jihad else None)


def remaining_turns(profile: Profile, turn: int) -> int:
    """Le dernier tour n'est connu des joueurs qu'en CRUEL : ailleurs, le joueur virtuel ne le devine pas non plus."""
    return max(1, CRUEL_TURNS - turn + 1) if is_cruel(profile) else UNKNOWN_END


def fleet_cargo(situation: Situation, fleet: Fleet) -> int:
    """Places à bord : une par VC, et le niveau CAR par VT."""
    return fleet.vc + fleet.vt * situation.me.car


def carried_people(situation: Situation, fleet: str) -> Optional[int]:
    return next((c.count for c in situation.state.population_cargo or () if c.fleet == fleet), 0)
