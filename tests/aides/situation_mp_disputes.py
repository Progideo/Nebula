"""Situation partagée : plusieurs flottes demandent plus de MP que le monde n'en a (NBL-D05, NBL-D28, NBL-D29)."""

from dataclasses import replace

from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.state import Fleet
from tests.aides.parties import avec
from tests.aides.situation_marchand_recharge import market
from tests.regles.test_merchant_trade_turn import RELOAD
from tests.regles.test_research_turn import record


OWNER = replace(RELOAD, id="demande-proprietaire", amount=6)


def initial(stock, *, authorized=True):
    state = market(stock)
    return avec(state, profile=COMPLETE_PROFILE, mp_loading_grants=(("B", "A"),) if authorized else (),
                   fleets=(*state.fleets, Fleet("A-charge-1", "A", "B0", 6, 0, 0),
                           Fleet("A-charge-2", "A", "B0", 2, 0, 0)))


def key(state, reason, *, phase="13", world="B0"):
    return state.game, state.turn, phase, f"prorata-plus-forts-restes/1/{reason}", world, 0


def cargo(result, fleet):
    return record(result.phase("13").fleets, fleet).cargo_mp


def loads(result, world="B0"):
    return {e.subject: e.amount for e in result.events if e.kind == "chargement_mp" and e.target == world}
