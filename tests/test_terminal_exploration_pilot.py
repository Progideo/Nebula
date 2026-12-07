"""Recette v7 fictive : sondage et enveloppe capturée lors du dernier tour."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, PROBE_CAPTURE_PILOT_PROFILE, PROTECTION_PROBE_PROFILE, UnsupportedScenario
from nebula.durable import DurableGame
from nebula.knowledge import BlackHoleIntel, WorldIntel
from nebula.notices import NoticeLedger
from nebula.publication import PlayerAccessDenied
from nebula.runner import Progress, ScheduledOpening, run_scheduled_cycle
from nebula.turns import Mode
from nebula.web import create_app
from test_black_hole_traversal import A, B, JUMP, MEMBERS, change, draws, record, run
from test_empty_fleet_capture_turn import defended, report_with_fleets
from test_pilot_end_to_end import get_form, request
from test_protection_probes_turn import probe, view_initial
from test_turns import H, REFEREE, TICK


BASE = change(defended(), "A0", vi=1)
STATE = replace(BASE, profile=PROBE_CAPTURE_PILOT_PROFILE, final_turn=BASE.turn)
DRAW_PLAN = draws("T", 5, ())
A_ACCOUNT, B_ACCOUNT = "compte-A", "compte-B"


class TerminalExplorationPilotTests(unittest.TestCase):
    def test_last_turn_keeps_capture_and_probe_private_across_resume_and_replay(self):
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            run(JUMP, probe("vi", target="BH"),
                state=replace(STATE, profile=PROTECTION_PROBE_PROFILE), plan=DRAW_PLAN)
        now = H - TICK
        clock = lambda: now
        number = STATE.turn
        reports = report_with_fleets(view_initial(STATE, A), STATE), report_with_fleets(B, STATE)
        next_opening = ScheduledOpening(H + timedelta(days=7), "aucun-tour-suivant")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "pilote.sqlite"
            notices = Path(folder) / "avis.sqlite"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.REFEREED,
                                    referee=REFEREE, first_turn=(STATE, H)) as game, NoticeLedger(notices) as ledger:
                app = create_app(game, clock=clock, enable_submissions=True, enable_archive=True)
                current = "/ordres?monde=A0"
                for action in (Action.PROBE_VI, Action.MOVE):
                    form, _ = get_form(request(app, current, A_ACCOUNT)[2], operation="ajouter", action=action.value)
                    self.assertEqual(request(app, "/ordres", A_ACCOUNT, dict(form, cible="BH"))[0], "303 See Other")
                form, _ = get_form(request(app, current, A_ACCOUNT)[2], operation="apercu")
                self.assertEqual(request(app, "/ordres", A_ACCOUNT, form)[0], "303 See Other")
                self.assertNotIn("Trou noir identifié", request(app, current, A_ACCOUNT)[2])
                self.assertIsNone(game.receipt(A_ACCOUNT, number))
                deposit, _ = get_form(request(app, "/depot", A_ACCOUNT)[2])
                self.assertEqual(request(app, "/depot", A_ACCOUNT, deposit)[0], "303 See Other")
                self.assertEqual(game.receipt(A_ACCOUNT, number).order_count, 2)

                now = H
                self.assertIs(run_scheduled_cycle(game, ledger, number, next_opening).progress, Progress.WAIT_APPROVAL)
                batch = game.close(number)
                self.assertEqual(batch.onr, ("B",))
                game.authorize(REFEREE, batch.reference, "Recette de finale fictive")
                game.prepare_draws(number, DRAW_PLAN)
                game.resolve(number)
                for account, initial in zip((A_ACCOUNT, B_ACCOUNT), reports):
                    self.assertEqual(game.report(account), initial)
                    self.assertIsNone(game.own_archive(account))
                    with self.assertRaises(PlayerAccessDenied):
                        game.report(account, number)

            with DurableGame.reopen(path, clock=clock) as game, NoticeLedger(notices) as ledger:
                cycle = run_scheduled_cycle(game, ledger, number, next_opening)
                self.assertEqual((cycle.progress, cycle.notices_prepared, cycle.next_turn, cycle.opened),
                                 (Progress.PUBLISHED, 2, None, False))
                app = create_app(game, clock=clock, enable_archive=True)
                a, b = (game.report(account) for account in (A_ACCOUNT, B_ACCOUNT))
                self.assertEqual(record(a.knowledge.worlds, "BH"), BlackHoleIntel("BH", number))
                self.assertEqual(record(a.knowledge.worlds, "A0").details.vi, 0)
                self.assertEqual(record(a.knowledge.worlds, "T"), WorldIntel("T"))
                self.assertEqual(record(b.knowledge.worlds, "BH"), WorldIntel("BH"))
                self.assertFalse(record(b.knowledge.own_fleets, "SONDE").peaceful)
                self.assertFalse(a.knowledge.encounters or b.knowledge.encounters or b.orders)
                self.assertEqual(tuple(o.phase for o in a.orders), ("2", "14"))
                for account, actor in ((A_ACCOUNT, a), (B_ACCOUNT, b)):
                    archive = game.own_archive(account)
                    self.assertEqual((archive.turn, archive.total), (number, actor.score.total))
                    self.assertEqual(request(app, "/archive", account)[0], "200 OK")
                    self.assertIsNone(game.player_turn(account))
                self.assertIn("Passage par le trou noir", request(app, "/rapport?monde=BH", A_ACCOUNT)[2])
                self.assertNotIn("Passage par le trou noir", request(app, "/rapport?monde=T", B_ACCOUNT)[2])
                package = capture_replay(game, number)
                expected = game._read()[0]._publication._resolved[number].result
            path.unlink()
        simulated = replay(package)
        self.assertEqual(simulated, expected)
        fleet = record(simulated.final.fleets, "SONDE")
        self.assertEqual((fleet.owner, fleet.world, fleet.vc, fleet.vt, fleet.peaceful), ("B", "T", 0, 0, False))
