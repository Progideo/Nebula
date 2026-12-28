"""Situation partagée : plusieurs flottes demandent plus de MP que le monde n'en a (NBL-D05, NBL-D28, NBL-D29)."""


from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.state import Fleet
from tests.aides.parties import avec
from tests.aides.situation_marchand_recharge import market


def initial(stock, *, authorized=True):
    state = market(stock)
    return avec(state, profile=COMPLETE_PROFILE, mp_loading_grants=(("B", "A"),) if authorized else (),
                   fleets=(*state.fleets, Fleet("A-charge-1", "A", "B0", 6, 0, 0),
                           Fleet("A-charge-2", "A", "B0", 2, 0, 0)))
