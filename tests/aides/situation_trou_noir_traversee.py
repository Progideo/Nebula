"""Situation partagée : une flotte traverse un trou noir et ressort au hasard (NBL-D14)."""

from dataclasses import replace

from nebula.regles.orders import Action, Order, Profile, RouteOrder
from nebula.regles.state import FrozenOrders
from tests.aides.parties import avec, resoudre
from tests.aides.situation_trou_noir_emigration import A as PRIOR_A, STATE as BASE


PROFILE = Profile(slice="traversee-trou-noir/1")
STATE = avec(BASE, profile=PROFILE,
                players=tuple(replace(p, car=2) if p.id == "A" else p for p in BASE.players),
                fleets=tuple(replace(f, vc=2, vt=3, cargo_mp=6) if f.id == "SONDE" else f for f in BASE.fleets))
A = replace(PRIOR_A, own_fleets=(replace(PRIOR_A.own_fleets[0], vc=2, vt=3, cargo_mp=6),))
JUMP = Order("saut-a", "A", Action.MOVE, "SONDE", "BH")
ROUTE = RouteOrder("route-b", "B", Action.ROUTE, "FB", path=("B0", "T"))
ORDINARY = ("A0", "B0", "N", "RX", "S", "T", "X")


def draw_key(kind, index=0):
    return (STATE.game, 4, "14", f"{kind}_trou_noir_d14", "SONDE", index)


def draws(world="T", lost=2, indices=(0, 1)):
    pairs = {
        draw_key("sortie"): (len(ORDINARY), ORDINARY.index(world)),
        draw_key("nombre_pertes"): (6, lost),
    }
    for index, value in enumerate(indices):
        pairs[draw_key("coque_perdue", index)] = (5 - index, value)
    return pairs


def run(*orders, state=STATE, plan=None, observer=None):
    plan = {} if plan is None else plan

    def draw(key, bound):
        if observer is not None:
            observer.append((key, bound))
        limit, value = plan[key]
        if limit != bound:
            raise AssertionError((key, limit, bound))
        return value

    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)
