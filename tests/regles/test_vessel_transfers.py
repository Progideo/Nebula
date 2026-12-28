"""Transférer des vaisseaux entre flottes et protections, dans un tour entier (R02 § V.4)."""

import unittest
from dataclasses import asdict, replace

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.partie.order_review.review import validate
from nebula.partie.projection import project_report
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, resoudre


WA = World("WA", ("WB", "N"), (0, 0), "A", 10, 10, 2, 7, 0, 2, 3)
WB = World("WB", ("WA", "N"), (1, 0), "B", 10, 10, 0, 0, 0, 1, 1)
N = World("N", ("WA", "WB"), (2, 0), None, 0, 3, 0, 0, 0, 0)
FA = Fleet("FA", "A", "WA", 2, 1, 1)
FB = Fleet("FB", "B", "WA", 1, 1, 1)
STATE = etat("echanges", 4, "r02", COMPLETE_PROFILE, 12,
                 (ObservationResearchPlayer("A", "empereur", 1, 1, 3, 1), ObservationResearchPlayer("B", "antiquaire", 0, 1, 3, 1)),
                 (WA, WB, N), (FA, FB))


def known(world):
    return WorldIntel(world.id, 3, world.links, None, WorldDetails(
        world.owner, world.population, world.cap, world.industries, world.mp, world.mining_capacity, world.vp, world.vi,
    ))


A = Knowledge(STATE.game, "A", 3, 3, (known(WA), WorldIntel("WB"), WorldIntel("N")),
              (OwnFleet("FA", "WA", 2, 1, 1),))
B = Knowledge(STATE.game, "B", 3, 3, (known(WA), known(WB), WorldIntel("N")),
              (OwnFleet("FB", "WA", 1, 1, 1),))
SEEN_B = (DetailedFleet("FB", "B", "WA", 1, 1),)


def draw(key, bound):
    if key[2:4] != ("mise_au_point", "croissance") or bound != 10:
        raise AssertionError("tirage inattendu")
    return 9


def run(*orders, state=STATE):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


def at(result, ident, *, phase="11", kind="worlds"):
    return next(item for item in getattr(result.phase(phase), kind) if item.id == ident)


class OrdinaryTransfersTests(unittest.TestCase):
    def test_five_exact_historical_forms_and_transfers_to_other_players(self):
        cases = ((Action.VI_TO_VP, "A", "WA", None, "M_m T x VI VP", (2, 3, 2, 1)),
                 (Action.TRANSFER_VI_TO_FLEET, "A", "WA", "FB", "M_m T x VI F_f", (2, 2, 2, 2)),
                 (Action.TRANSFER_VP_TO_FLEET, "A", "WA", "FB", "M_m T x VP F_f", (3, 1, 2, 2)),
                 (Action.TRANSFER_VC_TO_VI, "B", "FB", None, "F_f T x VC VI", (4, 2, 2, 0)),
                 (Action.TRANSFER_VC_TO_VP, "B", "FB", None, "F_f T x VC VP", (3, 3, 2, 0)))
        for action, player, source, target, historical, expected in cases:
            with self.subTest(action=action):
                order = Order("ordre", player, action, source, target, 1)
                self.assertEqual(CATALOGUE[action].historical, historical)
                result = run(order)
                world = at(result, "WA")
                a = at(result, "FA", kind="fleets")
                b = at(result, "FB", kind="fleets")
                self.assertEqual((world.vi, world.vp, a.vc, b.vc), expected)
                self.assertEqual((world.owner, a.owner, b.owner, b.cargo_mp), ("A", "A", "B", 1))
                self.assertEqual(result.outcomes[0].phase, "11")
                self.assertTrue(result.outcomes[0].applied)

    def test_combined_transfers_are_simultaneous_and_conserve_ships(self):
        orders = (
            Order("vi-vp", "A", Action.VI_TO_VP, "WA", amount=1),
            Order("vp-vi", "A", Action.VP_TO_VI, "WA", amount=2),
            Order("vice-vers-b", "A", Action.TRANSFER_VI_TO_FLEET, "WA", "FB", 2),
            Order("vc-vers-protection", "B", Action.TRANSFER_VC_TO_VP, "FB", amount=1),
            Order("vt-vers-a", "B", Action.TRANSFER_VT, "FB", "FA", 1),
            Order("vc-vers-b", "A", Action.TRANSFER_VC, "FA", "FB", 1),
        )
        # FB ne garde aucune place avant les réceptions. Sa cargaison est vide dans ce cas.
        state = avec(STATE, fleets=(FA, replace(FB, cargo_mp=0)))
        result = run(*orders, state=state)
        self.assertEqual(result, run(*reversed(orders), state=state))
        self.assertEqual((at(result, "WA").vi, at(result, "WA").vp), (2, 2))
        self.assertEqual((at(result, "FB", kind="fleets").vc, at(result, "FB", kind="fleets").vt), (3, 0))
        self.assertEqual((at(result, "FA", kind="fleets").vc, at(result, "FA", kind="fleets").vt), (1, 2))
        for frame in result.phases:
            self.assertEqual(sum(w.vi + w.vp for w in frame.worlds) + sum(f.vc + f.vt for f in frame.fleets), 12)


    def test_possession_and_stock_are_read_after_capture_and_construction(self):
        capture = Order("z-emigration", "A", Action.EMIGRATE, "WA", "N", 1)
        use = Order("a-vi", "A", Action.TRANSFER_VI_TO_FLEET, "N", "FA", 1)
        state = avec(STATE, worlds=(WA, WB, replace(N, vi=1)), fleets=(replace(FA, world="N"), FB))
        with_capture = run(capture, use, state=state)
        self.assertEqual((at(with_capture, "N").owner, at(with_capture, "N").vi), ("A", 0))
        self.assertEqual(at(with_capture, "FA", kind="fleets").vc, 3)
        without = run(use, state=state)
        self.assertEqual(without.outcomes[0].reason, "possession_requise")
        view = replace(A, own_fleets=(replace(A.own_fleets[0], world="N"),))
        self.assertTrue(validate(view, COMPLETE_PROFILE, (use, capture)).accepted)

        build = Order("construction", "A", Action.BUILD_VI, "WA", amount=1)
        transfer = Order("transfer", "A", Action.VI_TO_VP, "WA", amount=4)
        self.assertEqual(at(run(transfer, build), "WA").vp, 6)
        self.assertTrue(validate(A, COMPLETE_PROFILE, (transfer, build)).accepted)


    def test_known_orbital_positions_only_and_privacy_of_enemy_fleet_and_order(self):
        transfer = Order("prive-a", "A", Action.TRANSFER_VP_TO_FLEET, "WA", "FB", 1)
        enemy = Order("prive-b", "B", Action.TRANSFER_VC_TO_VI, "FB", amount=1)
        self.assertTrue(validate(A, COMPLETE_PROFILE, (transfer,), foreign_fleets=SEEN_B).accepted)
        hidden = validate(A, COMPLETE_PROFILE, (transfer,))
        self.assertFalse(hidden.accepted)
        self.assertEqual(hidden, validate(A, COMPLETE_PROFILE, (replace(transfer, target="inconnu"),)))
        alternate = (replace(SEEN_B[0], vc=91, vt=3),)
        self.assertEqual(validate(A, COMPLETE_PROFILE, (transfer,), foreign_fleets=SEEN_B),
                         validate(A, COMPLETE_PROFILE, (transfer,), foreign_fleets=alternate))
        result = run(transfer, enemy)
        view_a, view_b = (project_report(result, own) for own in (A, B))
        self.assertEqual(tuple(o.id for o in view_a.orders), (transfer.id,))
        self.assertEqual(tuple(o.id for o in view_b.orders), (enemy.id,))
        self.assertNotIn("prive-b", repr(asdict(view_a)))
        self.assertNotIn("prive-a", repr(asdict(view_b)))
        self.assertTrue(all("cargo_mp" not in asdict(x) for x in view_a.foreign_fleets))
        self.assertEqual(view_b.knowledge.own_fleets[0].cargo_mp, FB.cargo_mp)


if __name__ == "__main__":
    unittest.main()
