"""Situation partagée : des VC adverses en guerre bloquent les industries d'un monde (R02 § IV.7 pp. 21–22)."""

from dataclasses import replace

from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet
from tests.aides.parties import avec
from tests.regles.test_flee_turn import run as resolve
from tests.regles.test_observation_research_turn import STATE as OBS
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record


STATE = change(replace(OBS, profile=COMPLETE_PROFILE), "A0",
               industries=30, population=100, cap=100, mp=25, vi=3, vp=1)
STATE = avec(STATE, fleets=(Fleet("FA", "A", "A0", 2, 0, 0), Fleet("FB", "B", "A0", 10, 0, 0, False)))
RESEARCH = Order("investir", "A", Action.RESEARCH_CAR, "A0", amount=24)
WAR = Order("blocus", "B", Action.SET_WAR, "FB")


def run(*orders, state=STATE):
    return resolve(*orders, state=state)


def refusal(result, ident="investir"):
    """Motif de l'issue d'un ordre non appliqué, `None` s'il est appliqué (NBL-D160)."""
    outcome = next(o for o in result.outcomes if o.id == ident)
    return None if outcome.applied else outcome.reason


def set_fleet(state, ident, **changes):
    return avec(state, fleets=tuple(replace(f, **changes) if f.id == ident else f for f in state.fleets))


def a0(result, phase="mise_au_point"):
    return record(result.phase(phase).worlds, "A0")
