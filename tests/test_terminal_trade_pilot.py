"""Pilote v6 fictif : dernière livraison marchande et sortie de trou noir."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    COMBAT_PILOT_PROFILE, MERCHANT_TRADE_PROFILE, TRADE_PILOT_PROFILE, Fleet, UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.knowledge import OwnFleet
from nebula.notices import NoticeLedger
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.runner import Progress, ScheduledOpening, run_scheduled_cycle
from nebula.turns import Mode
from nebula.web import create_app
from test_black_hole_traversal import A, B, JUMP, MEMBERS, STATE as TRAVERSAL, change, draws, record, run
from test_merchant_trade_turn import TRADE_A
from test_pilot_end_to_end import request
from test_turns import H, REFEREE, TICK


BASE = change(TRAVERSAL, "B0", industries=4)
STATE = replace(BASE, profile=TRADE_PILOT_PROFILE, final_turn=BASE.turn,
                players=tuple(replace(p, role="marchand") if p.id == "A" else p for p in BASE.players),
                fleets=(*BASE.fleets, Fleet("A-vente", "A", "B0", 0, 5, 10)))


class TerminalTradePilotTests(unittest.TestCase):
    def test_last_turn_needs_approval_and_never_opens_another_one(self):
        for prior, code in ((MERCHANT_TRADE_PROFILE, "fin_de_partie"), (COMBAT_PILOT_PROFILE, "classe_hors_tranche")):
            with self.assertRaisesRegex(UnsupportedScenario, code):
                run(JUMP, TRADE_A, state=replace(STATE, profile=prior), plan=draws())
        now = H - TICK
        clock = lambda: now
        reports = PublishedReport(replace(A, own_fleets=(*A.own_fleets, OwnFleet("A-vente", "B0", 0, 5, 10)))), PublishedReport(B)
        plan = ScheduledOpening(H + timedelta(days=7), "ne-doit-pas-ouvrir")
        number = STATE.turn
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "pilote.sqlite"
            notices = Path(temporary) / "registre.sqlite"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.REFEREED,
                                    referee=REFEREE, first_turn=(STATE, H)) as game, NoticeLedger(notices) as ledger:
                self.assertEqual(game.submit("compte-A", number, (JUMP, TRADE_A)).receipt.order_count, 2)
                now = H
                result = run_scheduled_cycle(game, ledger, number, plan)
                self.assertIs(result.progress, Progress.WAIT_APPROVAL)
                batch = game.close(number)
                self.assertEqual(batch.onr, ("B",))
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.prepare_draws(number, draws())
                game.resolve(number)
                self.assertIsNone(game.own_archive("compte-A"))
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-A", number)

            with DurableGame.reopen(path, clock=clock) as game, NoticeLedger(notices) as ledger:
                result = run_scheduled_cycle(game, ledger, number, plan)
                self.assertEqual((result.progress, result.notices_prepared, result.next_turn, result.opened),
                                 (Progress.PUBLISHED, 2, None, False))
                self.assertIsNone(game.player_turn("compte-A"))
                self.assertEqual(game.own_archive("compte-A").total, 56)
                self.assertEqual(game.own_archive("compte-B").total, 0)
                app = create_app(game, clock=clock, enable_archive=True)
                a, b = (request(app, "/rapport", player)[2] for player in ("compte-A", "compte-B"))
                self.assertIn("Passage par le trou noir", a)
                self.assertIn("Livraisons de matières premières", a)
                self.assertNotIn("Passage par le trou noir", b)
                self.assertNotIn("Livraisons de matières premières", b)
                self.assertIn("<dt>Points</dt><dd>56</dd>", request(app, "/archive", "compte-A")[2])
                package = capture_replay(game, number)
                expected = game._read()[0]._publication._resolved[number].result
            path.unlink()
        simulated = replay(package)
        self.assertEqual(simulated, expected)
        self.assertEqual(simulated.score("A").total, 56)
        fleet = record(simulated.final.fleets, "SONDE")
        self.assertEqual((fleet.world, fleet.vc, fleet.vt, fleet.cargo_mp), ("T", 1, 2, 5))
