from dataclasses import replace

from nebula.coloniser import (
    Action, COMPLETE_PROFILE, Fleet, Order,
)
from test_flee_turn import run as resolve
from test_observation_research_turn import STATE as OBS
from test_radar_projection import change
from test_research_turn import record
from parties import avec


STATE = change(replace(OBS, profile=COMPLETE_PROFILE), "A0",
               industries=30, population=100, cap=100, mp=25, vi=3, vp=1)
STATE = avec(STATE, fleets=(Fleet("FA", "A", "A0", 2, 0, 0), Fleet("FB", "B", "A0", 10, 0, 0, False)))
RESEARCH = Order("investir", "A", Action.RESEARCH_CAR, "A0", amount=24)
WAR = Order("blocus", "B", Action.SET_WAR, "FB")


def run(*orders, state=STATE):
    return resolve(*orders, state=state)


def refusal(result, ident="investir"):
    """NBL-D160 (lot P7) : motif de l'issue d'un ordre non appliqué, `None` s'il est appliqué."""
    outcome = next(o for o in result.outcomes if o.id == ident)
    return None if outcome.applied else outcome.reason


def set_fleet(state, ident, **changes):
    return avec(state, fleets=tuple(replace(f, **changes) if f.id == ident else f for f in state.fleets))


def a0(result, phase="mise_au_point"):
    return record(result.phase(phase).worlds, "A0")
