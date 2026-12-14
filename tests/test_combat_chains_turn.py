from dataclasses import asdict, replace
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, COMBAT_CHAINS_PROFILE, Fleet, FrozenOrders, InvalidTurn, OBSERVATION_RESEARCH_PROFILE,
    ObservationResearchPlayer, Order, Snapshot, UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet, Knowledge, OwnFleet, TotalFleet, WorldIntel, preview
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import Mode
from test_turns import H, TICK
from parite_fuzz import before_p8


STATE = Snapshot(
    "tirs-cycle", 4, "r02", COMBAT_CHAINS_PROFILE, 10,
    (ObservationResearchPlayer("A", "empereur", 1, 0, 3, 1),
     ObservationResearchPlayer("B", "antiquaire", 0, 0, 3, 1, att=2),
     ObservationResearchPlayer("C", "empereur", 0, 0, 3, 1, att=3, defence=2)),
    (World("N", ("S",), (0, 1), None, 0, 0, 0, 0, 0, 0),
     World("S", ("N",), (1, 1), None, 0, 0, 0, 0, 0, 0)),
    (Fleet("FA", "A", "N", 10, 0, 0), Fleet("FB", "B", "N", 12, 0, 0),
     Fleet("FC", "C", "N", 14, 0, 0)),
)
A_TO_B = Order("tour-a", "A", Action.FIRE, "FA", "FB")
B_TO_C = Order("tour-b", "B", Action.FIRE, "FB", "FC")
C_TO_A = Order("tour-c", "C", Action.FIRE, "FC", "FA")


def no_draw(*_):
    raise AssertionError("aucun tirage attendu")


def resolve(*orders, state=STATE):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), no_draw)


def own_report(viewer):
    own = next(f for f in STATE.fleets if f.owner == viewer)
    cls = DetailedFleet if viewer == "A" else TotalFleet
    visible = tuple(cls(f.id, f.owner, f.world, f.vc, 0) if viewer == "A"
                    else cls(f.id, f.owner, f.world, f.vc)
                    for f in STATE.fleets if f.owner != viewer)
    knowledge = Knowledge(STATE.game, viewer, STATE.turn - 1, 3,
                          (WorldIntel("N", 3, ("S",)), WorldIntel("S")),
                          (OwnFleet(own.id, own.world, own.vc, 0, 0),))
    return PublishedReport(knowledge, visible)


def counts(frame):
    return tuple(f.vc for f in frame.fleets)


class CombatChainsTests(unittest.TestCase):
    def test_cycle_all_fires_use_initial_strength(self):
        # A attaque à 50%, B à 55%, C à 61%; C défend à 90%.
        # A enlève 5 VC à B, B en enlève 7 à C, C en enlève 9 à A.
        result = resolve(A_TO_B, B_TO_C, C_TO_A)
        self.assertEqual(counts(result.phase("13")), (10, 12, 14))
        self.assertEqual(counts(result.phase("14")), (1, 7, 7))
        self.assertEqual(result.final.fleets, result.phase("14").fleets)
        self.assertEqual({(o.id, o.phase, o.applied) for o in result.outcomes},
                         {(o.id, "14", True) for o in (A_TO_B, B_TO_C, C_TO_A)})
        self.assertCountEqual(
            [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == "perte_vc_combat"],
            [("FB", "B", "FA", 5), ("FC", "C", "FB", 7), ("FA", "A", "FC", 9)],
        )
        for batch in permutations((A_TO_B, B_TO_C, C_TO_A)):
            self.assertEqual(result, resolve(*batch))
        self.assertEqual(result.scores, resolve().scores)

    def test_chain_and_inactive_conditional(self):
        chain = resolve(A_TO_B, B_TO_C)
        self.assertEqual(counts(chain.final), (10, 7, 7))
        inactive = replace(C_TO_A, action=Action.CONDITIONAL_FIRE)
        result = resolve(A_TO_B, B_TO_C, inactive)
        self.assertEqual(result.final, chain.final)
        self.assertEqual(next(o for o in result.outcomes if o.id == inactive.id).reason, "condition_non_remplie")
        triggered = replace(C_TO_A, action=Action.CONDITIONAL_FIRE, target="FB")
        other = resolve(B_TO_C, triggered)
        self.assertEqual(counts(other.final), (10, 3, 7))

    def test_guards_on_concentration_destruction_and_movement(self):
        focused = replace(C_TO_A, target="FB")
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "tirs_concentres_hors_tranche"):
            resolve(A_TO_B, focused)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        resolve(A_TO_B, focused)
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "tirs_concentres_hors_tranche"):
            resolve(A_TO_B, B_TO_C, replace(focused, action=Action.CONDITIONAL_FIRE))
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        resolve(A_TO_B, B_TO_C, replace(focused, action=Action.CONDITIONAL_FIRE))
        destroyed = replace(STATE, fleets=(replace(STATE.fleets[0], vc=9), *STATE.fleets[1:]))
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "combat_flotte_detruite_hors_tranche"):
            resolve(A_TO_B, B_TO_C, C_TO_A, state=destroyed)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        resolve(A_TO_B, B_TO_C, C_TO_A, state=destroyed)
        mover = Order("fuite", "B", Action.MOVE, "FB", "S")
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "fuite_combat_hors_tranche"):
            resolve(A_TO_B, mover)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        resolve(A_TO_B, mover)
        with self.assertRaisesRegex(InvalidTurn, "ordres_exclusifs"):
            resolve(B_TO_C, mover)

    def test_existing_observation_profile_keeps_duels_only(self):
        old = replace(STATE, profile=OBSERVATION_RESEARCH_PROFILE)
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "combat_multilateral_hors_tranche"):
            resolve(A_TO_B, B_TO_C, state=old)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        resolve(A_TO_B, B_TO_C, state=old)
        older, current = resolve(A_TO_B, state=old), resolve(A_TO_B)
        self.assertEqual(replace(current, profile=older.profile), older)

    def test_replay_and_reports_after_sqlite_reopening(self):
        prior = tuple(own_report(player) for player in "ABC")
        published_a = prior[0]
        before = preview(published_a.knowledge, STATE.profile, (A_TO_B,), foreign_fleets=published_a.foreign_fleets)
        self.assertTrue(before.review.accepted)
        self.assertFalse(before.certain)
        expected = resolve(A_TO_B, B_TO_C, C_TO_A)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "cycles.sqlite"
            now = H - TICK
            clock = lambda: now
            with DurableGame.create(path, dict(zip("abc", "ABC")), prior, clock=clock,
                                    mode=Mode.AUTOMATED) as game:
                game.open(STATE, H)
                for account, order in zip("abc", (A_TO_B, B_TO_C, C_TO_A)):
                    self.assertEqual(game.submit(account, STATE.turn, (order,)).receipt.order_count, 1)
                now = H
                frozen = game.close(STATE.turn)
                game.prepare_draws(STATE.turn, {})
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(STATE.turn), frozen)
                game.resolve(STATE.turn)
                self.assertEqual(game.report("a").knowledge.turn, 3)
                game.publish(STATE.turn)
                official = game._read()[0]._publication._resolved[STATE.turn].result
                package = capture_replay(game, STATE.turn)
            with DurableGame.reopen(path, clock=clock) as game:
                actual = tuple(game.report(id_) for id_ in "abc")
                with self.assertRaises(PlayerAccessDenied):
                    game.report("autre")
            path.unlink()
            self.assertEqual(replay(package), official)
        self.assertEqual(replace(official, outcomes=expected.outcomes), expected)
        for account, report in zip("ABC", actual):
            self.assertEqual(len(report.orders), 1)
            self.assertTrue(report.orders[0].id.endswith("tour-" + account.lower()))
            self.assertTrue(all("cargo_mp" not in asdict(f) for f in report.foreign_fleets))
        self.assertEqual(actual[0].foreign_fleets, (DetailedFleet("FB", "B", "N", 7, 0),
                                                   DetailedFleet("FC", "C", "N", 7, 0)))
        self.assertEqual(actual[1].foreign_fleets, (TotalFleet("FA", "A", "N", 1),
                                                   TotalFleet("FC", "C", "N", 7)))
