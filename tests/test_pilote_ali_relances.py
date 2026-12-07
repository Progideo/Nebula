"""Trois tours fictifs : réception, relances, publication privée et reprise."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from nebula.arbitration_replay import ReplayError, capture_replay, replay
from nebula.coloniser import Action
from nebula.durable import DurableGame
from nebula.knowledge import KnownMilitaryTechnology, project_report
from nebula.notices import (
    REMINDER_H6, REMINDER_H48, NoticeKey, NoticeLedger, NoticeState, reserve_order_reminder,
)
from nebula.runner import Progress, ScheduledOpening, run_due, run_open_cycle, run_scheduled_cycle
from nebula.turns import Mode, Role
from nebula.web import create_app
from test_ali_intelligence_turn import A_ALI, B_ALI, seeds, with_levels
from test_pilot_end_to_end import deposit_form, get_form, request
from test_research_turn import record
from test_turns import H


A, B, C = (f"compte-prive-{letter}@pilote.invalid" for letter in "abc")
ADMIN = "administration-privee@pilote.invalid"
MEMBERS = {A: "A", B: "B", C: "C"}
DEADLINE_5 = H + timedelta(days=7)
DEADLINE_6 = DEADLINE_5 + timedelta(days=7)
OPEN_5 = ScheduledOpening(DEADLINE_5, "pilote-tour-5")
OPEN_6 = ScheduledOpening(DEADLINE_6, "pilote-tour-6")


class PiloteAliRelances(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.game_path = Path(folder.name) / "partie.sqlite"
        self.notice_path = Path(folder.name) / "avis.sqlite"
        self.state = replace(with_levels(0, 2), game="pilote-ali-relances")
        self.reports = seeds(self.state)
        self.now = H - timedelta(days=7)
        self.clock = lambda: self.now

    def key(self, tour, player, kind="rapport_publie"):
        return NoticeKey(self.state.game, tour, player, kind)

    def web(self, game):
        return create_app(game, clock=self.clock, enable_submissions=True,
                          enable_refereeing=True, enable_diplomacy=True)

    def post(self, app, path, account, fields, expected="303 See Other"):
        status, headers, body = request(app, path, account, fields)
        self.assertEqual(status, expected, body)
        return headers.get("Location")

    def add_order(self, app, account, world, action, **arguments):
        status, _, body = request(app, f"/ordres?monde={world}", account)
        self.assertEqual(status, "200 OK", body)
        fields, _ = get_form(body, operation="ajouter", action=action.value)
        self.post(app, "/ordres", account, dict(fields, **arguments))

    def leave_publication_interrupted(self):
        with DurableGame.create(self.game_path, MEMBERS, self.reports, clock=self.clock,
                                mode=Mode.AUTOMATED_ONR, administrators=(ADMIN,), first_turn=(self.state, H)) as game:
            app = self.web(game)
            self.add_order(app, A, "P", Action.RESEARCH_ALI, quantite="15")
            fields, _ = deposit_form(app, A)
            receipt_path = self.post(app, "/depot", A, fields)
            status, _, receipt = request(app, receipt_path, A)
            self.assertEqual(status, "200 OK")
            self.assertIn("<dt>Nombre d’ordres</dt><dd>1</dd>", receipt)
            self.add_order(app, C, "H", Action.SET_WAR)
            late_fields, _ = deposit_form(app, C)
            self.assertIsNone(game.receipt(C, 4))

            self.now = H - timedelta(hours=48)
            h48_c = self.key(4, "C", REMINDER_H48)
            h48_b = self.key(4, "B", REMINDER_H48)
            with NoticeLedger(self.notice_path) as ledger:
                waiting = run_open_cycle(game, ledger)
                self.assertEqual((waiting.turn, waiting.progress, waiting.reminders_prepared),
                                 (4, Progress.WAIT_DEADLINE, 2))
                self.assertIsNone(ledger.state(self.key(4, "A", REMINDER_H48)))
                empty, _ = deposit_form(app, B)
                self.post(app, "/depot", B, empty, "422 Unprocessable Entity")
                self.assertIsNone(game.receipt(B, 4))
                receipt_path = self.post(app, "/depot", B, dict(empty, confirmer_vide="oui"))
                self.assertIn("<dt>Nombre d’ordres</dt><dd>0</dd>", request(app, receipt_path, B)[2])
                self.assertIsNone(reserve_order_reminder(game, ledger, h48_b))
                self.assertIs(ledger.state(h48_b), NoticeState.PENDING)
                self.assertEqual(run_open_cycle(game, ledger).reminders_prepared, 0)
                uncertain_h48 = reserve_order_reminder(game, ledger, h48_c)
                self.assertIsNotNone(uncertain_h48)

            self.now = H - timedelta(hours=6)
            h6 = self.key(4, "C", REMINDER_H6)
            with NoticeLedger(self.notice_path) as ledger:
                planned = run_scheduled_cycle(game, ledger, 4)
                self.assertEqual((planned.progress, planned.notices_prepared, planned.reminders_prepared),
                                 (Progress.WAIT_DEADLINE, 0, 1))
                self.assertEqual(run_open_cycle(game, ledger).reminders_prepared, 0)
                self.assertEqual(ledger.unconfirmed_attempt(h48_c), uncertain_h48)
                self.assertIsNone(reserve_order_reminder(game, ledger, h48_c))
                attempt = reserve_order_reminder(game, ledger, h6)
                self.assertIsNotNone(attempt)
                self.assertTrue(ledger.record(h6, attempt, NoticeState.DELIVERED))
                self.assertIsNone(reserve_order_reminder(game, ledger, h6))
                self.assertIsNone(ledger.state(self.key(4, "B", REMINDER_H6)))

            self.now = H
            self.post(app, "/depot", C, late_fields, "409 Conflict")
            self.assertEqual(run_due(game, 4), Progress.WAIT_APPROVAL)
            batch = game.close(4)
            self.assertEqual((batch.onr, batch.required_role), (("C",), Role.ADMINISTRATOR))
            self.assertEqual(tuple((one.player, one.receipt.order_count) for one in batch.accepted),
                             (("A", 1), ("B", 0)))
            self.assertEqual(game.close(4), batch)
            self.assertIsNone(game.receipt(C, 4))
            _, _, controls = request(app, "/arbitrage?tour=4", ADMIN)
            fields, _ = get_form(controls)
            self.assertEqual(fields["empreinte"], batch.reference.digest)
            fields["motif"] = "Constat d’un ONR dans la répétition fictive"
            self.post(app, "/arbitrage", A, fields, "404 Not Found")
            self.assertEqual(run_due(game, 4), Progress.WAIT_APPROVAL)
            self.post(app, "/arbitrage", ADMIN, fields)

            attempted = []

            def fail_second(result, prior, **private):
                attempted.append(prior.player)
                if prior.player == "B":
                    raise RuntimeError("panne avant publication complète")
                return project_report(result, prior, **private)

            with NoticeLedger(self.notice_path) as ledger, \
                    patch("nebula.publication.project_report", side_effect=fail_second):
                with self.assertRaisesRegex(RuntimeError, "avant publication"):
                    run_scheduled_cycle(game, ledger, 4, OPEN_5)
                self.assertEqual(attempted, ["A", "B"])
                self.assertIsNone(ledger.state(self.key(4, "A")))
                for account, initial in zip(MEMBERS, self.reports):
                    self.assertEqual(game.report(account), initial)
                    self.assertEqual(request(app, "/rapport?tour=4", account)[0], "404 Not Found")
                with self.assertRaisesRegex(ReplayError, "tour_non_publie"):
                    capture_replay(game, 4)
            # Résolution déjà durable : l'ordre resté en brouillon n'a pas changé FC.
            outcome = game._read()[0]._publication._resolved[4].result
            self.assertTrue(record(outcome.final.fleets, "FC").peaceful)
            self.assertEqual(tuple(player.ali for player in outcome.players), (3, 2, 0))
            return batch, outcome

    def publish_then_lose_notice_confirmation(self, batch, outcome):
        with DurableGame.reopen(self.game_path, clock=self.clock) as game, NoticeLedger(self.notice_path) as ledger:
            app = self.web(game)
            self.assertEqual(game.close(4), batch)
            with patch("nebula.publication.resolve_turn") as solve, \
                    patch("nebula.publication.project_report", wraps=project_report) as project:
                published = run_scheduled_cycle(game, ledger, 4, OPEN_5)
                self.assertEqual((published.progress, published.notices_prepared, published.next_turn,
                                  published.opened, published.reminders_prepared),
                                 (Progress.PUBLISHED, 3, 5, True, 0))
                again = run_scheduled_cycle(game, ledger, 4, OPEN_5)
                self.assertEqual((again.notices_prepared, again.opened), (0, False))
                solve.assert_not_called()
                self.assertEqual(project.call_count, 3)
            a4 = game.report(A, 4)
            self.assertEqual(a4.known_military, (KnownMilitaryTechnology("B", 9, 7),))
            self.assertEqual(game.report(B, 4).known_military, (KnownMilitaryTechnology("A", 3),))
            self.assertEqual(game.report(C, 4).known_military, ())
            status, _, page = request(app, "/rapport?tour=4", A)
            self.assertEqual(status, "200 OK")
            self.assertIn("B · Défense (DEF) 9 · Attaque (ATT) 7", page)
            self.assertNotIn("13 MP en cargaison", page)
            self.assertNotIn(B, page)
            self.assertNotIn(C, page)
            self.assertEqual(replay(capture_replay(game, 4)), outcome)

            self.assertIsNotNone(game.submit(A, 5, ()).receipt)
            self.assertIsNotNone(game.submit(B, 5, (replace(B_ALI, amount=8),)).receipt)
            self.assertIsNotNone(game.submit(C, 5, ()).receipt)
            self.now = DEADLINE_5
            self.assertEqual(run_due(game, 5, plan={}), Progress.PUBLISHED)
            self.assertEqual(game.close(5).onr, ())
            self.assertIsNone(game.close(5).required_role)
            a5 = game.report(A, 5)
            self.assertEqual(a5.known_names.names, ("B",))
            self.assertEqual(a5.known_military, ())
            self.assertEqual(game.report(B, 5).known_military, (KnownMilitaryTechnology("A", 3, 4),))
            self.assertEqual(game.report(A, 4), a4)
            _, _, masked = request(app, "/rapport?tour=5", A)
            self.assertNotIn("Niveaux militaires connus", masked)
            self.assertNotIn("contre-espionnage", masked)
            staged = run_scheduled_cycle(game, ledger, 5, OPEN_6)
            self.assertEqual((staged.notices_prepared, staged.next_turn, staged.opened), (3, 6, True))
            a_notice, b_notice = (self.key(5, player) for player in ("A", "B"))
            a_attempt = ledger.reserve(a_notice)
            self.assertIsNotNone(a_attempt)
            self.assertTrue(ledger.record(a_notice, a_attempt, NoticeState.DELIVERED))
            b_attempt = ledger.reserve(b_notice)
            self.assertIsNotNone(b_attempt)
            return a4, a5, b_attempt

    def test_third_turn_after_publication_and_notice_failures(self):
        batch, outcome = self.leave_publication_interrupted()
        a4, a5, uncertain = self.publish_then_lose_notice_confirmation(batch, outcome)
        with DurableGame.reopen(self.game_path, clock=self.clock) as game, NoticeLedger(self.notice_path) as ledger:
            a_notice, b_notice, c_notice = (self.key(5, player) for player in "ABC")
            with patch("nebula.publication.resolve_turn") as solve, \
                    patch("nebula.publication.project_report") as project:
                repeated = run_scheduled_cycle(game, ledger, 5, OPEN_6)
                self.assertEqual((repeated.notices_prepared, repeated.opened), (0, False))
                solve.assert_not_called()
                project.assert_not_called()
            self.assertIs(ledger.state(a_notice), NoticeState.DELIVERED)
            self.assertIsNone(ledger.reserve(a_notice))
            self.assertEqual(ledger.unconfirmed_attempt(b_notice), uncertain)
            self.assertIsNone(ledger.reserve(b_notice))
            self.assertIs(ledger.state(c_notice), NoticeState.PENDING)
            # Seul C, jamais tenté, est disponible. La confirmation de B
            # rattache la preuve fictive au premier essai, sans en créer un.
            c_attempt = ledger.reserve(c_notice)
            self.assertIsNotNone(c_attempt)
            self.assertTrue(ledger.record(c_notice, c_attempt, NoticeState.DELIVERED))
            self.assertTrue(ledger.record(b_notice, uncertain, NoticeState.DELIVERED))
            self.assertIsNone(ledger.reserve(b_notice))

            self.assertEqual(game.player_turn(A).deadline, DEADLINE_6)
            self.assertIsNotNone(game.submit(A, 6, (replace(A_ALI, amount=5),)).receipt)
            self.assertIsNotNone(game.submit(B, 6, ()).receipt)
            self.assertIsNotNone(game.submit(C, 6, ()).receipt)
            self.now = DEADLINE_6
            self.assertEqual(run_due(game, 6, plan={}), Progress.PUBLISHED)
            self.assertEqual(game.close(6).onr, ())
            self.assertIsNone(game.close(6).required_role)
            a6 = game.report(A, 6)
            self.assertEqual(a6.known_military, (KnownMilitaryTechnology("B", 9, 7),))
            self.assertEqual((game.report(A, 4), game.report(A, 5)), (a4, a5))
            complete = run_open_cycle(game, ledger)
            self.assertEqual((complete.turn, complete.notices_prepared, complete.reminders_prepared), (None, 3, 0))
            dossiers = tuple(capture_replay(game, n) for n in (4, 5, 6))
            stored = game._read()[0]._publication._resolved
            results = tuple(stored[n].result for n in (4, 5, 6))

        self.game_path.unlink()
        for dossier, result in zip(dossiers, results):
            self.assertEqual(replay(dossier), result)
            for private in (*MEMBERS, ADMIN, "known_military"):
                self.assertNotIn(private, dossier)

        with sqlite3.connect(self.notice_path) as connection:
            columns = {col[1] for col in connection.execute("PRAGMA table_info(notice)")}
            self.assertEqual(columns, {"game", "turn", "player", "kind", "state", "token"})
            rows = tuple(connection.execute("SELECT game, turn, player, kind FROM notice"))
        reminders = {(4, "B", REMINDER_H48), (4, "C", REMINDER_H48), (4, "C", REMINDER_H6)}
        publications = {(turn, player, "rapport_publie") for turn in (4, 5, 6) for player in "ABC"}
        self.assertCountEqual(rows, [(self.state.game, *key) for key in reminders | publications])
        self.assertNotIn("@", repr(rows))
