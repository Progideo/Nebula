"""Raccord D11 sans attribuer les pertes communes à un tireur."""

from dataclasses import asdict, replace
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, CONCENTRATED_FIRE_PROFILE, Fleet, Order, PROBE_SURPLUS_PROFILE, UnsupportedScenario
from nebula.duel import NavalForce, resolve_concentrated
from nebula.durable import DurableGame
from nebula.knowledge import OwnFleet
from nebula.publication import PublishedReport
from nebula.turns import Mode
from test_combat_chains_turn import A_TO_B, STATE as BASE, own_report, resolve
from test_turns import H, TICK
from parite_fuzz import before_p8


STATE = replace(BASE, profile=CONCENTRATED_FIRE_PROFILE,
                players=tuple(replace(p, att=1) if p.id == "C" else p for p in BASE.players),
                fleets=tuple(replace(f, vc=1) if f.owner in ("A", "C") else f for f in BASE.fleets))
C_TO_B = Order("tour-c", "C", Action.FIRE, "FC", "FB")


def record(fleets, ident):
    return next(f for f in fleets if f.id == ident)


def run(*orders, state=STATE):
    return resolve(*orders, state=state)


class ConcentratedFireTurnTests(unittest.TestCase):
    def test_two_half_shots_round_once_and_do_not_credit_either_shooter(self):
        result = run(A_TO_B, C_TO_B)
        self.assertEqual(result, run(C_TO_B, A_TO_B))
        self.assertEqual(record(result.phase("13").fleets, "FB").vc, 12)
        self.assertEqual(record(result.final.fleets, "FB").vc, 11)
        self.assertEqual(result.scores, run().scores)
        self.assertEqual({(o.id, o.applied) for o in result.outcomes}, {(A_TO_B.id, True), (C_TO_B.id, True)})
        self.assertEqual([(e.subject, e.target, e.amount) for e in result.events if e.kind == "tir_concentre"],
                         [("FB", None, 2)])
        losses = [e for e in result.events if e.kind == "perte_vc_combat"]
        self.assertEqual([(e.subject, e.target, e.amount) for e in losses], [("FB", None, 1)])
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "tirs_concentres_hors_tranche"):
            run(A_TO_B, C_TO_B, state=replace(STATE, profile=PROBE_SURPLUS_PROFILE))
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(A_TO_B, C_TO_B, state=replace(STATE, profile=PROBE_SURPLUS_PROFILE))

    def test_active_conditional_joins_group_but_inactive_does_not(self):
        state = replace(STATE, fleets=(*STATE.fleets, Fleet("FC2", "C", "N", 16, 0, 0)))
        reply = replace(C_TO_B, action=Action.CONDITIONAL_FIRE)
        aggression = Order("tour-b", "B", Action.FIRE, "FB", "FC2")
        calm = run(reply, A_TO_B, state=state)
        self.assertFalse(any(e.kind == "tir_concentre" for e in calm.events))
        self.assertFalse(next(o for o in calm.outcomes if o.id == reply.id).applied)
        result = run(reply, aggression, A_TO_B, state=state)
        self.assertEqual(record(result.final.fleets, "FB").vc, 11)
        self.assertEqual(record(result.final.fleets, "FC2").vc, 9)
        self.assertEqual([e.amount for e in result.events if e.kind == "tir_concentre"], [2])
        for batch in permutations((reply, aggression, A_TO_B)):
            self.assertEqual(result, run(*batch, state=state))

    def test_mixed_fleet_effective_defence_and_surplus_apply_once(self):
        shooters = (NavalForce(1, 0, 0, 50, 100, 1),) * 2
        target = NavalForce(2, 2, 6, 50, 100, 2)
        survivor, damage = resolve_concentrated(shooters, target)
        self.assertEqual((survivor.vc, survivor.vt, survivor.cargo), (0, 2, 4))
        self.assertEqual((damage.hit, damage.vc_lost, damage.vt_lost, damage.cargo_lost), (1, 2, 0, 2))
        fleets = tuple(replace(f, vc=2, vt=2, cargo_mp=6) if f.id == "FB" else f for f in STATE.fleets)
        players = tuple(replace(p, car=2) if p.id == "B" else p for p in STATE.players)
        result = run(A_TO_B, C_TO_B, state=replace(STATE, fleets=fleets, players=players))
        actual = record(result.final.fleets, "FB")
        self.assertEqual((actual.vc, actual.vt, actual.cargo_mp), (0, 2, 4))
        self.assertEqual([(e.target, e.amount) for e in result.events if e.kind == "perte_mp_combat"], [(None, 2)])

    def test_fleeing_or_destroying_entire_target_stays_outside(self):
        leave = Order("fuite", "B", Action.MOVE, "FB", "S")
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "fuite_combat_non_isole_hors_tranche"):
            run(A_TO_B, C_TO_B, leave)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(A_TO_B, C_TO_B, leave)
        small = replace(STATE, fleets=tuple(replace(f, vc=1) if f.id == "FB" else f for f in STATE.fleets))
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "combat_flotte_detruite_hors_tranche"):
            run(A_TO_B, C_TO_B, state=small)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(A_TO_B, C_TO_B, state=small)

    def test_replay_and_private_reports_after_sqlite_reopen(self):
        reports = []
        for player in "ABC":
            prior = own_report(player)
            own = next(f for f in STATE.fleets if f.owner == player)
            knowledge = replace(prior.knowledge, own_fleets=(OwnFleet(own.id, own.world, own.vc, 0, 0),))
            reports.append(PublishedReport(knowledge, prior.foreign_fleets))
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as directory:
            path = Path(directory) / "tirs-groupes.sqlite3"
            with DurableGame.create(path, dict(zip("abc", "ABC")), tuple(reports), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                for account, order in (("a", A_TO_B), ("c", C_TO_B)):
                    self.assertEqual(game.submit(account, 4, (order,)).receipt.order_count, 1)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                self.assertEqual(game.report("b").knowledge.own_fleets[0].vc, 12)
                game.publish(4)
            with DurableGame.reopen(path, clock=clock) as game:
                a, b, c = (game.report(p) for p in "abc")
                self.assertEqual(b.knowledge.own_fleets[0].vc, 11)
                self.assertFalse(b.orders)
                self.assertTrue(a.orders[0].id.endswith(A_TO_B.id))
                self.assertTrue(c.orders[0].id.endswith(C_TO_B.id))
                self.assertNotIn(C_TO_B.id, repr(asdict(a)))
                self.assertNotIn(A_TO_B.id, repr(asdict(c)))
                official = game._read()[0]._publication._resolved[4].result
                package = capture_replay(game, 4)
            path.unlink()
            self.assertEqual(replay(package), official)
