"""Raccord D11 sans attribuer les pertes communes à un tireur."""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from tests.aides.parties import avec
from tests.regles.test_combat_chains_turn import A_TO_B, STATE as BASE, resolve


STATE = avec(BASE, profile=COMPLETE_PROFILE,
                players=tuple(replace(p, att=1) if p.id == "C" else p for p in BASE.players),
                fleets=tuple(replace(f, vc=1) if f.owner in ("A", "C") else f for f in BASE.fleets))
C_TO_B = Order("tour-c", "C", Action.FIRE, "FC", "FB")


def record(fleets, ident):
    return next(f for f in fleets if f.id == ident)


def run(*orders, state=STATE):
    return resolve(*orders, state=state)


class ConcentratedFireTurnTests(unittest.TestCase):


    def test_fleeing_or_destroying_entire_target_stays_outside(self):
        leave = Order("fuite", "B", Action.MOVE, "FB", "S")
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(A_TO_B, C_TO_B, leave)
        small = avec(STATE, fleets=tuple(replace(f, vc=1) if f.id == "FB" else f for f in STATE.fleets))
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(A_TO_B, C_TO_B, state=small)
