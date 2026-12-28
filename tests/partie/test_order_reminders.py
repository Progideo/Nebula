"""Les rappels à ceux qui n'ont pas envoyé leurs ordres. Aucun envoi réel."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from sqlite3 import OperationalError
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase
from unittest.mock import patch

from nebula.partie.durable import DurableGame
from nebula.partie.notices import (
    REMINDER_H48, REMINDER_H6, NoticeKey, NoticeLedger, NoticeState, reconcile_order_reminders,
    reserve_order_reminder,
)
from nebula.partie.turn_records import Mode
from tests.aides.parties import rapport
from tests.partie.test_publication import ACCOUNT_A, ACCOUNT_B, MEMBERS, STATE, VIEW_C
from tests.partie.test_turns import A_ORDERS, H, TICK, TURN
from tests.regles.test_tour_de_colonisation import VIEW_A, VIEW_B


class OrderReminders(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.game_path = Path(temp.name) / "partie.sqlite"
        self.ledger_path = self.game_path.with_name("avis.sqlite")
        self.now = H - timedelta(days=7)
        self.clock = lambda: self.now
        reports = tuple(rapport(v) for v in (VIEW_A, VIEW_B, VIEW_C))
        self.game = DurableGame.create(
            self.game_path, MEMBERS, reports, clock=self.clock,
            mode=Mode.AUTOMATED, first_turn=(STATE, H),
        )
        self.addCleanup(self.game.close_connection)

    def key(self, player, kind=REMINDER_H48):
        return NoticeKey(STATE.game, TURN, player, kind)

    def test_boundaries_repeat_and_explicit_zero_counts_as_submission(self):
        with NoticeLedger(self.ledger_path) as ledger:
            self.game.submit(ACCOUNT_A, TURN, A_ORDERS)
            self.game.submit(ACCOUNT_B, TURN, ())
            self.now = H - timedelta(hours=48) - TICK
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 0)
            self.now += TICK
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 1)
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 0)
            self.assertIs(ledger.state(self.key("C")), NoticeState.PENDING)
            self.assertIsNone(ledger.state(self.key("A")))
            self.assertIsNone(ledger.state(self.key("B")))
            self.now = H - timedelta(hours=6) - TICK
            self.assertIsNone(ledger.state(self.key("C", REMINDER_H6)))
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 0)
            self.now += TICK
            self.assertIsNone(reserve_order_reminder(self.game, ledger, self.key("C")))
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 1)
            self.assertIs(ledger.state(self.key("C", REMINDER_H6)), NoticeState.PENDING)
            self.now = H
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 0)
            self.assertIsNone(reserve_order_reminder(self.game, ledger, self.key("C", REMINDER_H6)))

    def test_reserve_rechecks_the_committed_submission_and_forbids_direct_reserve(self):
        self.now = H - timedelta(hours=8)
        with NoticeLedger(self.ledger_path) as ledger, DurableGame.reopen(self.game_path, clock=self.clock) as writer:
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 3)
            key = self.key("A")
            self.assertIs(ledger.state(key), NoticeState.PENDING)
            with self.assertRaisesRegex(ValueError, "relance_a_reverifier"):
                ledger.reserve(key)
            writer.submit(ACCOUNT_A, TURN, ())
            self.assertIsNone(reserve_order_reminder(self.game, ledger, key))
            self.assertIs(ledger.state(key), NoticeState.PENDING)
            for unrelated in (
                NoticeKey("ailleurs", TURN, "B", REMINDER_H48),
                NoticeKey(STATE.game, TURN + 1, "B", REMINDER_H48), self.key("absent"),
            ):
                self.assertIsNone(reserve_order_reminder(self.game, ledger, unrelated))
            self.assertIsNotNone(reserve_order_reminder(self.game, ledger, self.key("B")))

    def test_seuil_reverifie_apres_obtention_du_verrou_du_registre(self):
        self.now = H - timedelta(hours=6) - TICK
        with NoticeLedger(self.ledger_path) as ledger:
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 3)
            key = self.key("B")
            connection = ledger._connection

            class DelayedRegistry:
                def __enter__(self):
                    return connection.__enter__()

                def __exit__(self, *exc):
                    return connection.__exit__(*exc)

                def execute(_self, command, *args):
                    result = connection.execute(command, *args)
                    if command == "BEGIN IMMEDIATE":
                        self.now = H - timedelta(hours=6)
                    return result

            with patch.object(ledger, "_connection", DelayedRegistry()):
                self.assertIsNone(reserve_order_reminder(self.game, ledger, key))
            self.assertIs(ledger.state(key), NoticeState.PENDING)

    def test_h48_rate_ne_se_rejoue_pas_au_creneau_h6_et_echec_certain_recontrole(self):
        key = self.key("B", REMINDER_H6)
        self.now = H - timedelta(hours=4)
        with NoticeLedger(self.ledger_path) as ledger:
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 3)
            self.assertIsNone(ledger.state(self.key("B")))
            token = reserve_order_reminder(self.game, ledger, key)
            self.assertIsNotNone(token)
            self.assertTrue(ledger.record(key, token, NoticeState.PENDING))
            self.game.submit(ACCOUNT_B, TURN, ())
            self.assertIsNone(reserve_order_reminder(self.game, ledger, key))

    def test_clock_rewind_after_cutoff_does_not_reopen_reminders(self):
        self.now = H - timedelta(hours=3)
        with NoticeLedger(self.ledger_path) as ledger:
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 3)
            self.now = H
            self.game.close(TURN)
            self.now = H - timedelta(hours=3)
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 0)
            self.assertIsNone(reserve_order_reminder(self.game, ledger, self.key("C", REMINDER_H6)))
            self.assertEqual(self.game.report(ACCOUNT_A).knowledge.turn, TURN - 1)

    def test_crash_apres_le_commit_de_la_reserve_n_autorise_pas_un_second_essai(self):
        self.now = H - timedelta(hours=12)
        key = self.key("B")
        with NoticeLedger(self.ledger_path) as ledger:
            self.assertEqual(reconcile_order_reminders(self.game, ledger, TURN), 3)
            with patch.object(self.game, "_payload", side_effect=RuntimeError("interruption fictive")):
                with self.assertRaisesRegex(RuntimeError, "interruption fictive"):
                    reserve_order_reminder(self.game, ledger, key)
        with DurableGame.reopen(self.game_path, clock=self.clock) as game, NoticeLedger(self.ledger_path) as ledger:
            self.assertIs(ledger.state(key), NoticeState.UNCONFIRMED)
            token = ledger.unconfirmed_attempt(key)
            self.assertIsNotNone(token)
            self.assertIsNone(reserve_order_reminder(game, ledger, key))
            self.assertEqual(ledger.unconfirmed_attempt(key), token)
            self.assertIsNotNone(game.submit(ACCOUNT_B, TURN, ()).receipt)

    def test_registry_retry_and_single_uncertain_attempt_after_restart(self):
        self.now = H - timedelta(hours=12)
        key = self.key("B")
        with NoticeLedger(self.ledger_path) as ledger:
            original = ledger.enqueue

            def commits_then_fails(keys):
                self.assertEqual(original(keys), 3)
                raise OperationalError("interruption fictive après écriture")

            with patch.object(ledger, "enqueue", side_effect=commits_then_fails):
                with self.assertRaises(OperationalError):
                    reconcile_order_reminders(self.game, ledger, TURN)
        barrier = Barrier(2)

        def reserve():
            with DurableGame.reopen(self.game_path, clock=self.clock) as game, NoticeLedger(self.ledger_path) as ledger:
                barrier.wait(timeout=5)
                return reserve_order_reminder(game, ledger, key)

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = tuple(executor.map(lambda _: reserve(), range(2)))
        tokens = [value for value in results if value is not None]
        self.assertEqual(len(tokens), 1)
        with DurableGame.reopen(self.game_path, clock=self.clock) as game, NoticeLedger(self.ledger_path) as ledger:
            self.assertEqual(reconcile_order_reminders(game, ledger, TURN), 0)
            self.assertEqual(ledger.unconfirmed_attempt(key), tokens[0])
            self.assertIsNone(reserve_order_reminder(game, ledger, key))
            self.assertTrue(ledger.record(key, tokens[0], NoticeState.DELIVERED))
            self.assertIsNone(reserve_order_reminder(game, ledger, key))
            self.assertIsNone(game.receipt(ACCOUNT_B, TURN))
