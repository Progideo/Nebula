"""Oracles du poids 3 et des stocks contractuels au poids 11."""

from dataclasses import replace
from itertools import permutations
import unittest

from nebula.coloniser import (
    Action, CATALOGUE, CONSTRUCTION_PROFILE, CombatPlayer, InvalidTurn, Order,
    SHIPYARD_PROFILE, UnsupportedScenario,
)
from nebula.knowledge import TotalFleet, preview, project_report, validate
from test_construction_vc import BUILD, MOVE, STATE, VIEW_A, VIEW_B, fleet, resolve, world


def player(p):
    return CombatPlayer(p.id, p.role, p.ali, p.rad, p.dep, p.car, p.score)


SHIPYARD = replace(STATE, profile=SHIPYARD_PROFILE, players=tuple(map(player, STATE.players)))
VT = replace(BUILD, id="vt", action=Action.BUILD_VT, amount=1)
VI = Order("vi", "A", Action.BUILD_VI, "A0", amount=1)
VP = replace(VI, id="vp", action=Action.BUILD_VP)


class ShipyardTests(unittest.TestCase):
    def test_build_phase_cost_and_targets_are_explicit(self):
        self.assertEqual([(CATALOGUE[o.action].phase, CATALOGUE[o.action].historical)
                          for o in (VT, VI, VP)],
                         [("3", "M_m C x VT F_f"), ("3", "M_m C x VI"), ("3", "M_m C x VP")])
        orders = (VT, VI, VP, MOVE)
        expected = resolve(orders, SHIPYARD)
        for alternative in permutations(orders):
            self.assertEqual(resolve(alternative, SHIPYARD), expected)
        w = world(expected.phase("3"))
        self.assertEqual((w.mp, w.industries, w.population, w.vi, w.vp), (0, 3, 3, 1, 1))
        f = fleet(expected.phase("3"))
        self.assertEqual((f.world, f.vc, f.vt), ("A0", 0, 1))
        self.assertEqual(fleet(expected.phase("14")).world, "N")
        estimate = preview(VIEW_A, SHIPYARD_PROFILE, orders)
        self.assertFalse(estimate.certain)
        self.assertEqual({effect.order for effect in estimate.conditional}, {o.id for o in orders})
        self.assertEqual({o.id for o in project_report(expected, VIEW_A).orders}, {o.id for o in orders})
        self.assertFalse(project_report(expected, VIEW_B).orders)

    def test_built_vp_is_available_for_later_transfer_and_shares_budget(self):
        transfer = replace(VP, id="transfert", action=Action.VP_TO_VI)
        orders = (VP, transfer, VT)
        self.assertTrue(validate(VIEW_A, SHIPYARD_PROFILE, orders).accepted)
        self.assertFalse(validate(VIEW_A, SHIPYARD_PROFILE, (transfer,)).accepted)
        result = resolve(orders, SHIPYARD)
        self.assertEqual((world(result.phase("3")).vp, world(result.phase("11")).vi), (1, 1))
        self.assertEqual(world(result.phase("11")).vp, 0)
        too_expensive = (replace(VT, amount=3), VI)
        self.assertIn("budget_connu_insuffisant",
                      {d.code for d in validate(VIEW_A, SHIPYARD_PROFILE, too_expensive).diagnostics})
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            resolve(too_expensive, SHIPYARD)

    def test_vt_can_be_transferred_but_not_used_as_vc(self):
        other = replace(fleet(SHIPYARD, "FB"), world="A0")
        state = replace(SHIPYARD, fleets=(fleet(SHIPYARD), other))
        transfer = Order("transfert", "A", Action.TRANSFER_VT, "FA", "FB", 1)
        view = (TotalFleet("FB", "B", "A0", 1),)
        self.assertTrue(validate(VIEW_A, SHIPYARD_PROFILE, (VT, transfer), foreign_fleets=view).accepted)
        result = resolve((VT, transfer), state)
        self.assertEqual((fleet(result.phase("11")).vt, fleet(result.phase("11"), "FB").vt), (0, 2))
        wrong_ship = replace(transfer, action=Action.TRANSFER_VC)
        self.assertFalse(validate(VIEW_A, SHIPYARD_PROFILE, (VT, wrong_ship), foreign_fleets=view).accepted)
        result = resolve((VT, wrong_ship), state)
        self.assertFalse(next(o.applied for o in result.outcomes if o.id == transfer.id))
        self.assertEqual(fleet(result.phase("11")).vt, 1)

    def test_legacy_profile_and_invalid_orders_are_refused(self):
        for o in (VT, VI, VP):
            with self.subTest(action=o.action):
                self.assertFalse(validate(VIEW_A, CONSTRUCTION_PROFILE, (o,)).accepted)
                with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
                    resolve((o,))
        for invalid in (replace(VT, target=None), replace(VI, target="FA"), replace(VP, amount=True)):
            self.assertFalse(validate(VIEW_A, SHIPYARD_PROFILE, (invalid,)).accepted)
            with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                resolve((invalid,), SHIPYARD)
        for invalid in (replace(VI, subject="B0"), replace(VT, target="FB"), replace(VI, subject="N")):
            self.assertFalse(validate(VIEW_A, SHIPYARD_PROFILE, (invalid,)).accepted)
            with self.assertRaisesRegex(InvalidTurn, "construction_source_ou_flotte_invalide"):
                resolve((invalid,), SHIPYARD)

