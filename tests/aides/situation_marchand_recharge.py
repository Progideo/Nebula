"""Situation partagée : un Marchand livre des MP puis en recharge au même monde (R02 § VI.7 p. 35, NBL-D05, NBL-D28).
"""

from dataclasses import replace

from nebula.regles.orders import COMPLETE_PROFILE
from tests.aides.parties import avec
from tests.regles.test_merchant_trade_turn import STATE as TRADE_STATE
from tests.regles.test_radar_projection import change


STATE = replace(TRADE_STATE, profile=COMPLETE_PROFILE, treasures=(), plunder_grants=(), mp_loading_grants=())


def market(stock, *, a=6, c=4, capacity=10, industries=30):
    # Les deux marchands ne livrent que leur cargaison, B recharge du sol.
    cargos = {"A-vente": a, "C-vente": c}
    fleets = tuple(replace(f, vc=capacity) if f.id == "B-orbite" else replace(f, cargo_mp=cargos[f.id])
                   for f in STATE.fleets)
    return change(avec(STATE, fleets=fleets), "B0", mp=stock, industries=industries)


def scores(result):
    return tuple(result.score(player).total for player in "AC")
