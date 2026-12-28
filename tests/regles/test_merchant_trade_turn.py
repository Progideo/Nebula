"""R02 VI.7 : points des livraisons de marchand, sans reprise concurrente."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.known_fleets import OwnFleet
from nebula.partie.order_review.review import validate
from nebula.partie.turn_records import Mode
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_black_hole_traversal import JUMP, STATE as TRAVERSAL, draws, run as run_traversal
from tests.regles.test_observation_research_turn import A_REPORT, B_REPORT, STATE as BASE, prior_view, run
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record


STATE = change(replace(BASE, profile=COMPLETE_PROFILE), "B0",
               industries=30, population=30, cap=30)
A, B = (replace(STATE.players[0], role="marchand", car=2), STATE.players[1])
C = replace(A, id="C")
STATE = avec(STATE, players=(A, B, C), fleets=(Fleet("A-vente", "A", "B0", 0, 30, 60),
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
        yield rapport(replace(view, own_fleets=own))


class MerchantTradeTurnTests(unittest.TestCase):
    def test_merchant_delivery_and_traversal_work_together(self):
        state = change(TRAVERSAL, "B0", industries=4)
        players = tuple(replace(p, role="marchand") if p.id == "A" else p for p in state.players)
        merchant = avec(state, players=players, profile=COMPLETE_PROFILE,
                           fleets=(*state.fleets, Fleet("A-vente", "A", "B0", 0, 5, 10)))
        result = run_traversal(JUMP, TRADE_A, state=merchant, plan=draws())
        self.assertEqual(result.score("A").total, 56)
        arrived = record(result.final.fleets, "SONDE")
        self.assertEqual((arrived.world, arrived.vc, arrived.vt, arrived.cargo_mp), ("T", 1, 2, 5))


    def test_fractional_share_uses_d05_with_a_single_collective_cap(self):
        state = change(STATE, "B0", industries=1)
        result = run(replace(TRADE_A, amount=1), replace(TRADE_C, amount=2), state=state)
        self.assertEqual((result.score("A").total, result.score("C").total), (5, 9))
        self.assertEqual(result.draws, ())


    def test_merchant_dep_research_uses_the_correct_bareme_in_engine_and_preview(self):
        # Fin de DEP5 : deux niveaux à 8 UP, non à 10.
        state = avec(STATE, players=(replace(A, dep=5), B, C))
        view = replace(next(reports(state)).knowledge, dep=5)
        investment = Order("dep", "A", Action.RESEARCH_DEP, "A0", amount=16)
        self.assertTrue(validate(view, state.profile, (investment,)).accepted)
        excessive = replace(investment, amount=17)
        self.assertFalse(validate(view, state.profile, (excessive,)).accepted)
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
