"""R02 VI.7 : points des livraisons de marchand, sans reprise concurrente."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, BLACK_HOLE_EMIGRATION_PROFILE, MERCHANT_TRADE_PROFILE, Fleet, FrozenOrders, Order, UnsupportedScenario,
    resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import OwnFleet, preview, project_report
from nebula.publication import PublishedReport
from nebula.turns import Mode
from test_black_hole_traversal import JUMP, STATE as TRAVERSAL, draws, run as run_traversal
from test_observation_research_turn import A_REPORT, B_REPORT, STATE as BASE, prior_view, run
from test_radar_projection import change
from test_research_turn import record
from test_turns import H, TICK


STATE = change(replace(BASE, profile=MERCHANT_TRADE_PROFILE), "B0",
               industries=30, population=30, cap=30)
A, B = (replace(STATE.players[0], role="marchand", car=2), STATE.players[1])
C = replace(A, id="C")
STATE = replace(STATE, players=(A, B, C), fleets=(Fleet("A-vente", "A", "B0", 0, 30, 60),
                                                Fleet("C-vente", "C", "B0", 0, 15, 30),
                                                Fleet("B-orbite", "B", "B0", 2, 0, 0)))
TRADE_A = Order("livraison-A", "A", Action.UNLOAD_MP, "A-vente")
TRADE_C = Order("livraison-C", "C", Action.UNLOAD_MP, "C-vente")
RELOAD = Order("reprise", "B", Action.LOAD_MP, "B-orbite", amount=1)


def reports(state):
    for source, player in ((A_REPORT, "A"), (B_REPORT, "B"), (replace(A_REPORT, player="C"), "C")):
        role = next(p.role for p in state.players if p.id == player)
        view = prior_view(source, state, role)
        own = tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in state.fleets if f.owner == player)
        yield PublishedReport(replace(view, own_fleets=own))


class MerchantTradeTurnTests(unittest.TestCase):
    def test_merchant_delivery_and_traversal_work_together(self):
        state = change(TRAVERSAL, "B0", industries=4)
        players = tuple(replace(p, role="marchand") if p.id == "A" else p for p in state.players)
        merchant = replace(state, players=players, profile=MERCHANT_TRADE_PROFILE,
                           fleets=(*state.fleets, Fleet("A-vente", "A", "B0", 0, 5, 10)))
        result = run_traversal(JUMP, TRADE_A, state=merchant, plan=draws())
        self.assertEqual(result.score("A").total, 56)
        arrived = record(result.final.fleets, "SONDE")
        self.assertEqual((arrived.world, arrived.vc, arrived.vt, arrived.cargo_mp), ("T", 1, 2, 5))

    def test_foreign_delivery_has_the_regulatory_cap_and_is_private(self):
        result = run(TRADE_A, TRADE_C, state=STATE)
        self.assertEqual(result, run(TRADE_C, TRADE_A, state=STATE))
        self.assertEqual([result.score(p).total for p in "ABC"], [280, 0, 140])
        self.assertEqual(result.score("A").motives, (("livraisons_mp", 280),))
        before = record(result.phase("7").worlds, "B0")
        self.assertEqual(record(result.phase("8").worlds, "B0").mp - before.mp, 90)
        self.assertEqual(result.draws, ())
        views = tuple(project_report(result, item.knowledge) for item in reports(STATE))
        self.assertEqual([v.score.total for v in views], [280, 0, 140])
        self.assertEqual(views[1].score.motives, ())
        with self.assertRaisesRegex(UnsupportedScenario, "classe_hors_tranche"):
            run(TRADE_A, state=replace(STATE, profile=BLACK_HOLE_EMIGRATION_PROFILE))

    def test_home_delivery_earns_no_points_same_turn_reload_is_bounded(self):
        fleets = (replace(STATE.fleets[0], world="A0", cargo_mp=10), *STATE.fleets[1:])
        own = replace(STATE, fleets=fleets)
        self.assertEqual(run(TRADE_A, state=own).score("A").total, 0)
        capped = change(replace(STATE, fleets=(replace(STATE.fleets[0], cargo_mp=10), *STATE.fleets[1:])),
                        "B0", industries=4)
        self.assertEqual(run(TRADE_A, state=capped).score("A").total, 56)
        with self.assertRaisesRegex(UnsupportedScenario, "rechargement_mp_commercial_hors_tranche"):
            run(TRADE_A, RELOAD, state=capped)

    def test_fractional_share_uses_d05_with_a_single_collective_cap(self):
        state = change(STATE, "B0", industries=1)
        result = run(replace(TRADE_A, amount=1), replace(TRADE_C, amount=2), state=state)
        self.assertEqual((result.score("A").total, result.score("C").total), (5, 9))
        self.assertEqual(result.draws, ())

    def test_market_must_keep_owner_before_and_after_unload(self):
        neutral = change(STATE, "B0", owner=None, population=29)
        neutral = change(neutral, "T", owner="B", population=11, cap=11, industries=1, mp=3)
        emigration = Order("occupation", "B", Action.EMIGRATE, "T", "B0", amount=1)
        self.assertEqual(record(run(emigration, state=neutral).phase("8").worlds, "B0").owner, "B")
        with self.assertRaisesRegex(UnsupportedScenario, "propriete_du_marche_hors_tranche"):
            run(TRADE_A, emigration, state=neutral)
        later = replace(STATE, fleets=(replace(STATE.fleets[0], peaceful=False), *STATE.fleets[1:]))
        self.assertEqual(record(run(state=later).final.worlds, "B0").owner, "A")
        with self.assertRaisesRegex(UnsupportedScenario, "propriete_du_marche_hors_tranche"):
            run(TRADE_A, state=later)

    def test_brief_neutralisation_cannot_look_like_continuous_market_ownership(self):
        state = change(STATE, "B0", population=1, cap=0)
        state = change(state, "T", owner="B", population=11, cap=11, industries=1, mp=3)
        occupy = Order("reoccupation", "B", Action.EMIGRATE, "T", "B0", amount=1)

        def settle(*orders):
            return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders),
                                lambda key, bound: 0)

        witness = settle(occupy)
        self.assertIsNone(record(witness.phase("initialisation").worlds, "B0").owner)
        self.assertEqual(record(witness.phase("8").worlds, "B0").owner, "B")
        self.assertEqual(record(witness.final.worlds, "B0").owner, "B")
        with self.assertRaisesRegex(UnsupportedScenario, "propriete_du_marche_hors_tranche"):
            settle(TRADE_A, occupy)

    def test_merchant_dep_research_uses_the_correct_bareme_in_engine_and_preview(self):
        # Fin de DEP5 : deux niveaux à 8 UP, non à 10.
        state = replace(STATE, players=(replace(A, dep=5), B, C))
        view = replace(next(reports(state)).knowledge, dep=5)
        investment = Order("dep", "A", Action.RESEARCH_DEP, "A0", amount=16)
        self.assertTrue(preview(view, state.profile, (investment,)).review.accepted)
        excessive = replace(investment, amount=17)
        self.assertFalse(preview(view, state.profile, (excessive,)).review.accepted)
        self.assertEqual(record(run(investment, state=state).players, "A").dep, 7)

    def test_trade_score_published_and_replayed_after_reopening(self):
        now = H - TICK
        clock = lambda: now
        prior = tuple(reports(STATE))
        with TemporaryDirectory() as directory:
            path = Path(directory) / "partie.sqlite"
            with DurableGame.create(path, {p.lower(): p for p in "ABC"}, prior, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as game:
                self.assertEqual(game.submit("a", STATE.turn, (TRADE_A,)).receipt.order_count, 1)
                self.assertEqual(game.submit("c", STATE.turn, (TRADE_C,)).receipt.order_count, 1)
                now = H
                game.close(STATE.turn)
                game.prepare_draws(STATE.turn, {})
                game.resolve(STATE.turn)
                self.assertEqual(game.report("a"), prior[0])
                game.publish(STATE.turn)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual([game.report(p).score.total for p in "abc"], [280, 0, 140])
                actual = game._read()[0]._publication._resolved[STATE.turn].result
                package = capture_replay(game, STATE.turn)
            path.unlink()
        self.assertEqual(replay(package), actual)
