"""Situation partagée : des habitants émigrent vers un trou noir (R02 § IV.2 pp. 14–15)."""

from dataclasses import replace

from nebula.partie.known_worlds import WorldIntel
from nebula.regles.orders import Action, Order, Profile
from nebula.regles.state import FrozenOrders, World
from tests.aides.parties import avec, resoudre
from tests.regles.test_local_mining_workforce_turn import STATE as MINES
from tests.regles.test_observation_research_turn import A_REPORT, B_REPORT, prior_view
from tests.regles.test_research_turn import record


PROFILE = Profile(slice="emigration-trou-noir/1")
HOLE = World("BH", ("A0", "N", "RX"), (70, 71), None, 0, 0, 0, 0, 0, 0, kind="trou_noir")
HIDDEN = World("RX", ("BH",), (80, 81), None, 0, 7, 0, 0, 0, 0)
STATE = avec(
    MINES, profile=PROFILE,
    players=tuple(replace(p, rad=2) if p.id == "A" else p for p in MINES.players),
    worlds=tuple(replace(w, links=tuple(sorted((*w.links, "BH"))), cap=5) if w.id in ("A0", "N") else w
                 for w in MINES.worlds) + (HOLE, HIDDEN),
    fleets=tuple(f for f in MINES.fleets if f.id != "FA"),
)


def previous_report(view, role, base):
    known = prior_view(view, STATE, role)
    return avec(known, worlds=tuple(replace(item, links=record(STATE.worlds, base).links)
                                       if item.id == base else item for item in known.worlds) + (WorldIntel("BH"),),
                   own_fleets=tuple(f for f in known.own_fleets if f.id != "FA"))


A = previous_report(A_REPORT, "empereur", "A0")
B = previous_report(B_REPORT, "antiquaire", "N")
PROBE = Order("sonde-a", "A", Action.PROBE_VC, "SONDE", "BH")
MOVE = Order("passage", "A", Action.MOVE, "SONDE", "BH")
GROWTH = (STATE.game, 4, "mise_au_point", "croissance", "A0", 0)


def change(state, ident, **patch):
    return avec(state, worlds=tuple(replace(w, **patch) if w.id == ident else w for w in state.worlds))


def run(*orders, state=STATE):
    def draw(key, bound):
        if key != GROWTH or bound != 10:
            raise AssertionError((key, bound))
        return 9

    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)
