"""Charger et décharger des MP : quantités, place à bord et ordre des étapes."""

import unittest
from dataclasses import asdict, replace

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.partie.order_review.review import validate
from nebula.partie.projection import project_report
from nebula.regles.errors import UnsupportedScenario
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, FrozenOrders, MiningWorld, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, resoudre


def colony(ident, links, owner, mp, *, population=10, cap=10, industries=5):
    return World(ident, links, (0, 0), owner, population, cap, industries, mp, 0, 0)


A0 = colony("A0", ("B0", "N"), "A", 2)
B0 = colony("B0", ("A0", "N"), "B", 3)
N = colony("N", ("A0", "B0"), None, 5, population=0, cap=3, industries=0)
FA, FB, FC = Fleet("FA", "A", "B0", 2, 1, 4), Fleet("FB", "B", "B0", 1, 2, 1), Fleet("FC", "A", "A0", 1, 2, 2)
STATE = etat("logistique", 4, "r02", COMPLETE_PROFILE, 12,
                 (ObservationResearchPlayer("A", "empereur", 1, 1, 3, 3), ObservationResearchPlayer("B", "antiquaire", 0, 1, 3, 2)),
                 (A0, B0, N), (FA, FB, FC))
UNLOAD = Order("a-prive-decharge", "A", Action.UNLOAD_MP, "FA", amount=3)
LOAD = Order("b-prive-charge", "B", Action.LOAD_MP, "FB")
MOVE = Order("b-prive-mouvement", "B", Action.MOVE, "FB", "N")


def intel(world):
    detail = WorldDetails(world.owner, world.population, world.cap, world.industries, world.mp,
                          world.mining_capacity, world.vp, world.vi)
    return WorldIntel(world.id, 3, world.links, None, detail)


def own(fleet):
    return OwnFleet(fleet.id, fleet.world, fleet.vc, fleet.vt, fleet.cargo_mp)


VIEW_A = Knowledge(STATE.game, "A", 3, 3, (intel(A0), intel(B0), WorldIntel("N")), (own(FA), own(FC)))
VIEW_B = Knowledge(STATE.game, "B", 3, 3, (intel(B0), WorldIntel("A0"), WorldIntel("N")), (own(FB),))


def no_draw(*_):
    raise AssertionError("pas de tirage attendu")


def finish(*orders, state=STATE, draw=no_draw):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


def from_phase(result, phase, ident, attr):
    return next(item for item in getattr(result.phase(phase), attr) if item.id == ident)


def change_world(state, world):
    return avec(state, worlds=tuple(world if w.id == world.id else w for w in state.worlds))


class LogisticsTests(unittest.TestCase):

    def test_unload_all_on_neutral_world_and_repeated_actions_remain_distinct(self):
        state = avec(STATE, fleets=(replace(FA, world="N"), FB, FC))
        result = finish(replace(UNLOAD, amount=None), state=state)
        world = from_phase(result, "8", "N", "worlds")
        self.assertEqual((world.mp, world.owner), (9, None))
        self.assertEqual(from_phase(result, "8", "FA", "fleets").cargo_mp, 0)
        with self.assertRaisesRegex(UnsupportedScenario, "ordres_mp_multiples_hors_tranche"):
            finish(UNLOAD, replace(UNLOAD, id="deuxieme"))

    def test_regular_load_uses_capacity_after_transfer_and_stock_after_construction(self):
        escort = Fleet("FD", "A", "A0", 1, 1, 0)
        state = change_world(avec(STATE, fleets=(*STATE.fleets, escort)), replace(A0, mp=10))
        build = Order("construction", "A", Action.BUILD_VC, "A0", "FC", 1)
        transfers = Order("transfert", "A", Action.TRANSFER_VT, "FD", "FC", 1)
        load = Order("charger", "A", Action.LOAD_MP, "FC")
        result = finish(load, build, transfers, state=state)
        self.assertEqual(from_phase(result, "3", "A0", "worlds").mp, 9)
        self.assertEqual(from_phase(result, "13", "FC", "fleets"), replace(FC, vc=2, vt=3, cargo_mp=11))
        self.assertEqual(from_phase(result, "13", "A0", "worlds").mp, 0)

    def test_parallel_unloads_add_and_weight_eight_can_unblock_weight_eleven(self):
        deposit_a = replace(UNLOAD, amount=None)
        deposit_b = Order("decharger-aussi", "B", Action.UNLOAD_MP, "FB")
        transfers = Order("donner-vc", "A", Action.TRANSFER_VC, "FA", "FB", 1)
        result = finish(transfers, deposit_b, deposit_a)
        self.assertEqual(from_phase(result, "8", "B0", "worlds").mp, 8)
        self.assertEqual(from_phase(result, "11", "FA", "fleets").vc, 1)
        self.assertEqual(from_phase(result, "11", "FB", "fleets").vc, 2)
        self.assertEqual(result, finish(deposit_a, transfers, deposit_b))
        visible = (DetailedFleet("FB", "B", "B0", 1, 2),)
        self.assertTrue(validate(VIEW_A, COMPLETE_PROFILE, (transfers, deposit_a), foreign_fleets=visible).accepted)

    def test_same_fleet_can_unload_then_load_then_leave_on_its_own_world(self):
        unload = Order("decharger", "A", Action.UNLOAD_MP, "FC", amount=1)
        load = Order("charger", "A", Action.LOAD_MP, "FC", amount=2)
        move = Order("partir", "A", Action.MOVE, "FC", "N")
        result = finish(load, move, unload)
        self.assertEqual(from_phase(result, "8", "FC", "fleets").cargo_mp, 1)
        self.assertEqual(from_phase(result, "13", "FC", "fleets").cargo_mp, 3)
        self.assertEqual(from_phase(result, "14", "FC", "fleets").world, "N")
        self.assertEqual(from_phase(result, "14", "A0", "worlds").mp, 1)
        self.assertEqual(from_phase(result, "14", "N", "worlds").mp, N.mp)

    def test_mine_cannot_supply_weight_thirteen_in_the_same_turn(self):
        mine = MiningWorld("A0", A0.links, A0.coordinates, "A", 10, 10, 5, 0, 2, 0, possession_turns=4)
        load = Order("charger", "A", Action.LOAD_MP, "FC")
        result = finish(load, state=change_world(STATE, mine))
        self.assertEqual(result.outcomes[0].reason, "aucune_mp_chargeable")
        self.assertEqual(from_phase(result, "13", "A0", "worlds").mp, 0)
        self.assertEqual(from_phase(result, "mise_au_point", "A0", "worlds").mp, 2)
        self.assertEqual(from_phase(result, "mise_au_point", "FC", "fleets").cargo_mp, FC.cargo_mp)


    def test_empty_cargo_or_full_capacity_automatic_order_does_not_create_mp(self):
        state = avec(STATE, fleets=(replace(FA, cargo_mp=0), replace(FB, cargo_mp=5), FC))
        result = finish(replace(UNLOAD, amount=None), LOAD, state=state)
        self.assertEqual(result.events, ())
        self.assertEqual(tuple(o.applied for o in result.outcomes), (False, False))
        self.assertEqual(from_phase(result, "13", "B0", "worlds").mp, B0.mp)


    def test_a_and_b_see_world_stock_and_only_own_cargo_and_outcomes(self):
        result = finish(UNLOAD, LOAD)
        a, b = (project_report(result, prior) for prior in (VIEW_A, VIEW_B))
        self.assertEqual(a.knowledge.own_fleets[0].cargo_mp, 1)
        self.assertEqual(b.knowledge.own_fleets[0].cargo_mp, 5)
        for report, order, secret in ((a, UNLOAD, LOAD), (b, LOAD, UNLOAD)):
            self.assertEqual(tuple(o.id for o in report.orders), (order.id,))
            self.assertNotIn(secret.id, repr(asdict(report)))
            self.assertTrue(report.foreign_fleets)
            self.assertTrue(all("cargo_mp" not in asdict(f) for f in report.foreign_fleets))
            self.assertEqual(next(w.details.mp for w in report.knowledge.worlds if w.id == "B0"), 2)


if __name__ == "__main__":
    unittest.main()
