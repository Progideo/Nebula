"""Échéances fournies par un opérateur fictif, sans déclencheur ni transport."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from sqlite3 import OperationalError
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from nebula.durable import DurableGame
from nebula.notices import NoticeKey, NoticeLedger, NoticeState
from nebula.publication import PublishedReport
from nebula.runner import Progress, ScheduledOpening, run_scheduled_cycle
from nebula.turns import Mode, TurnFlowError
from test_coloniser_n import VIEW_A, VIEW_B
from test_durable import PLAN
from test_publication import ACCOUNT_A, ACCOUNT_B, MEMBERS, STATE, VIEW_C
from test_research_turn import MEMBERS as FINAL_MEMBERS
from test_terminal_combat_pilot import STATE as FINAL, previous_reports
from test_turns import A_ORDERS, B_ORDERS, H, REFEREE, TICK, TURN


class ScheduledCycleTests(TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "partie.sqlite"
        self.notices = self.path.with_name("avis.sqlite")
        self.now = H - TICK
        self.plan = ScheduledOpening(H + timedelta(days=7), "tour-suivant")

    def clock(self):
        return self.now

    def create(self, **changes):
        def without_mines(view):
            return replace(view, worlds=tuple(
                replace(w, details=replace(w.details, mining_capacity=0)) if w.details is not None else w
                for w in view.worlds
            ))

        worlds = tuple(replace(w, mining_capacity=0) for w in STATE.worlds)
        reports = tuple(PublishedReport(without_mines(v)) for v in (VIEW_A, VIEW_B, VIEW_C))
        game = DurableGame.create(self.path, MEMBERS, reports,
                                  clock=self.clock, mode=Mode.REFEREED, referee=REFEREE,
                                  first_turn=(replace(STATE, worlds=worlds, **changes), H))
        self.addCleanup(game.close_connection)
        game.submit(ACCOUNT_A, TURN, A_ORDERS)
        game.submit(ACCOUNT_B, TURN, B_ORDERS)
        return game

    def approve(self, game):
        self.now = H
        frozen = game.close(TURN)
        self.assertEqual(frozen.onr, ("C",))
        game.authorize(REFEREE, frozen.reference, "Accord fictif")
        game.prepare_draws(TURN, PLAN)

    def test_opening_waits_for_agreement_and_recovers_after_notice_interruption(self):
        game = self.create()
        key = NoticeKey(STATE.game, TURN, "A", "rapport_publie")
        with NoticeLedger(self.notices) as ledger:
            early = run_scheduled_cycle(game, ledger, TURN, self.plan)
            self.assertEqual((early.progress, early.next_turn, early.opened), (Progress.WAIT_DEADLINE, None, False))
            self.assertEqual((early.notices_prepared, early.reminders_prepared), (0, 1))
            self.now = H
            denied = run_scheduled_cycle(game, ledger, TURN, self.plan)
            self.assertEqual((denied.progress, denied.next_turn, denied.opened), (Progress.WAIT_APPROVAL, None, False))
            self.assertIsNone(ledger.state(key))
            self.approve(game)
            with patch.object(ledger, "enqueue", side_effect=OperationalError("incident registre")):
                with self.assertRaisesRegex(OperationalError, "incident registre"):
                    run_scheduled_cycle(game, ledger, TURN, self.plan)
            self.assertEqual(game.report(ACCOUNT_A).knowledge.turn, TURN)
            self.assertIsNone(game.player_turn(ACCOUNT_A))
        with DurableGame.reopen(self.path, clock=self.clock) as restored, NoticeLedger(self.notices) as ledger, \
             patch("nebula.publication.resolve_turn", side_effect=AssertionError("recalcul")), \
             patch("nebula.publication.project_report", side_effect=AssertionError("republication")):
            resumed = run_scheduled_cycle(restored, ledger, TURN, self.plan)
            self.assertEqual((resumed.progress, resumed.notices_prepared, resumed.next_turn, resumed.opened),
                             (Progress.PUBLISHED, 3, TURN + 1, True))
            self.assertEqual(ledger.state(key), NoticeState.PENDING)
            self.assertEqual(restored.report(ACCOUNT_A).knowledge.turn, TURN)
            self.assertEqual(restored.player_turn(ACCOUNT_A).deadline, self.plan.deadline)
            self.assertIsNone(restored.receipt(ACCOUNT_A, TURN + 1))
            repeated = run_scheduled_cycle(restored, ledger, TURN, self.plan)
            self.assertEqual((repeated.notices_prepared, repeated.next_turn, repeated.opened), (0, TURN + 1, False))

    def test_expired_new_deadline_cannot_silently_create_an_onr(self):
        game = self.create()
        self.approve(game)
        with NoticeLedger(self.notices) as ledger:
            with self.assertRaisesRegex(TurnFlowError, "echeance_suivante_expiree"):
                run_scheduled_cycle(game, ledger, TURN, ScheduledOpening(H, "tour-expire"))
            self.assertEqual(game.report(ACCOUNT_A).knowledge.turn, TURN)
            self.assertIsNone(game.player_turn(ACCOUNT_A))
            self.assertTrue(run_scheduled_cycle(game, ledger, TURN, self.plan).opened)
            self.now = self.plan.deadline + TICK
            self.assertFalse(run_scheduled_cycle(game, ledger, TURN, self.plan).opened)
            with self.assertRaisesRegex(TurnFlowError, "tour_deja_ouvert"):
                run_scheduled_cycle(game, ledger, TURN,
                                    ScheduledOpening(self.plan.deadline + timedelta(days=1), "autre"))

    def test_does_not_open_an_unqualified_final_turn(self):
        game = self.create(final_turn=TURN + 1)
        self.approve(game)
        with NoticeLedger(self.notices) as ledger:
            with self.assertRaisesRegex(TurnFlowError, "tour_final_hors_tranche"):
                run_scheduled_cycle(game, ledger, TURN, self.plan)
            self.assertEqual(game.report(ACCOUNT_B).knowledge.turn, TURN)
            self.assertIsNone(game.player_turn(ACCOUNT_B))

    def test_after_the_secret_final_turn_only_archives_are_available(self):
        with DurableGame.create(self.path, FINAL_MEMBERS, previous_reports(), clock=self.clock, mode=Mode.AUTOMATED,
                                first_turn=(FINAL, H)) as game, NoticeLedger(self.notices) as ledger:
            self.now = H
            game.close(TURN)
            game.prepare_draws(TURN, {})
            last = run_scheduled_cycle(game, ledger, TURN, self.plan)
            self.assertEqual((last.progress, last.notices_prepared, last.next_turn, last.opened),
                             (Progress.PUBLISHED, 2, None, False))
            self.assertEqual(game.own_archive("compte-A").turn, TURN)
            self.assertIsNone(game.player_turn("compte-A"))
