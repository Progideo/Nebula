"""M15d : VI et VP d'un monde transformés en VT sur une flotte propre."""

from dataclasses import replace
import unittest

from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from tests.regles.test_merchant_fleet_conversion_turn import RECIPIENT, STATE as BASE
from tests.regles.test_observation_research_turn import run
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record


STATE = change(replace(BASE, profile=COMPLETE_PROFILE), "A0", vi=3, vp=2)
LOAD = Order("charger", "A", Action.LOAD_MP, RECIPIENT)
MOVE = Order("partir", "A", Action.MOVE, RECIPIENT, "N")


def conversion(ship, amount=2, *, actor="A", world="A0", target=RECIPIENT):
    action = {"vi": Action.CONVERT_VI_TO_VT_ON_FLEET, "vp": Action.CONVERT_VP_TO_VT_ON_FLEET}[ship]
    return Order(f"transformer-{ship}", actor, action, world, target, amount)


class MerchantWorldConversionTests(unittest.TestCase):
    def test_each_protection_becomes_one_vt_then_the_fleet_loads_and_moves(self):
        vi, vp = conversion("vi"), conversion("vp")
        for order, ship in ((vi, "VI"), (vp, "VP")):
            rule = CATALOGUE[order.action]
            self.assertEqual((rule.phase, rule.historical, rule.exclusive), ("11", f"M_m T x {ship} VT F_f", False))
        result = run(vi, vp, LOAD, MOVE, state=STATE)
        self.assertEqual(result, run(MOVE, vp, LOAD, vi, state=STATE))
        for phase, expected in (("8", (3, 2, 30)), ("11", (1, 0, 30)), ("13", (1, 0, 19))):
            w = record(result.phase(phase).worlds, "A0")
            self.assertEqual((w.vi, w.vp, w.mp), expected)
        for phase, expected in (("8", ("A0", 1, 1, 0)), ("11", ("A0", 1, 5, 0)),
                                ("13", ("A0", 1, 5, 11)), ("14", ("N", 1, 5, 11))):
            f = record(result.phase(phase).fleets, RECIPIENT)
            self.assertEqual((f.world, f.vc, f.vt, f.cargo_mp), expected)
        self.assertEqual(result.draws, ())
        self.assertEqual(result.score("A").delta, 0)
