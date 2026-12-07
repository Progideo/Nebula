"""Recette du cycle interne de clôture, résolution et reprise durable."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from sqlite3 import OperationalError
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase
from unittest.mock import patch

from nebula.durable import DurableGame, DurabilityError
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.notices import NoticeKey, NoticeLedger, NoticeState
from nebula.runner import GameCycle, Progress, run_due, run_open_cycle
from nebula.turns import Mode, TurnFlowError
from test_coloniser_n import VIEW_A, VIEW_B
from test_durable import PLAN
from test_publication import ACCOUNT_A, ACCOUNT_B, MEMBERS, STATE, VIEW_C
from test_turns import ADMIN, A_ORDERS, B_ORDERS, H, REFEREE, TICK, TURN


class Cycle(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "partie-fictive.sqlite"
        self.now = H - TICK
        self.reports = tuple(PublishedReport(v) for v in (VIEW_A, VIEW_B, VIEW_C))

    def create(self, mode):
        game = DurableGame.create(self.db, MEMBERS, self.reports,
                                  clock=lambda: self.now, mode=mode,
                                  administrators=(ADMIN,), referee=REFEREE)
        self.addCleanup(game.close_connection)
        game.open(STATE, H)
        game.submit(ACCOUNT_A, TURN, A_ORDERS)
        game.submit(ACCOUNT_B, TURN, B_ORDERS)
        return game

    def test_echeance_plan_et_rejeu_sans_nouveau_calcul(self):
        game = self.create(Mode.AUTOMATED)
        self.assertEqual(run_due(game, TURN, PLAN), Progress.WAIT_DEADLINE)
        self.now = H
        self.assertEqual(run_due(game, TURN), Progress.WAIT_DRAWS)
        self.assertEqual(run_due(game, TURN, PLAN), Progress.PUBLISHED)
        self.assertEqual(game.report(ACCOUNT_A).knowledge.turn, 4)
        with patch("nebula.publication.resolve_turn", side_effect=AssertionError("recalcul")), \
             patch("nebula.publication.project_report", side_effect=AssertionError("republication")):
            self.assertEqual(run_due(game, TURN), Progress.PUBLISHED)

    def test_attend_arbitre_ou_garde_onr_sans_deposer_ni_autoriser(self):
        for mode, actor in ((Mode.REFEREED, REFEREE), (Mode.AUTOMATED_ONR, ADMIN)):
            with self.subTest(mode=mode):
                self.now = H - TICK
                with TemporaryDirectory() as folder:
                    self.db = Path(folder) / "partie-fictive.sqlite"
                    game = self.create(mode)
                    self.now = H
                    self.assertEqual(run_due(game, TURN, PLAN), Progress.WAIT_APPROVAL)
                    with self.assertRaises(PlayerAccessDenied):
                        game.report(ACCOUNT_A, TURN)
                    frozen = game.close(TURN)
                    self.assertEqual(frozen.onr, ("C",))
                    game.authorize(actor, frozen.reference, "Recette")
                    self.assertEqual(run_due(game, TURN), Progress.WAIT_DRAWS)
                    self.assertEqual(run_due(game, TURN, PLAN), Progress.PUBLISHED)

    def test_echec_publication_reprend_apres_reouverture_sans_recalcul(self):
        game = self.create(Mode.AUTOMATED)
        self.now = H
        with patch("nebula.publication.project_report", side_effect=RuntimeError("panne")):
            with self.assertRaisesRegex(RuntimeError, "panne"):
                run_due(game, TURN, PLAN)
        with self.assertRaises(PlayerAccessDenied):
            game.report(ACCOUNT_A, TURN)
        with DurableGame.reopen(self.db, clock=lambda: self.now) as reopened, \
             patch("nebula.publication.resolve_turn", side_effect=AssertionError("recalcul")):
            self.assertEqual(run_due(reopened, TURN), Progress.PUBLISHED)
            self.assertEqual(reopened.report(ACCOUNT_A, TURN).knowledge.turn, 4)

    def test_refuse_un_autre_plan_meme_apres_calcul_ou_publication(self):
        game = self.create(Mode.AUTOMATED)
        self.now = H
        conflicting = {key: (bound, value + 1) for key, (bound, value) in PLAN.items()}
        with patch("nebula.publication.project_report", side_effect=RuntimeError("panne")):
            with self.assertRaisesRegex(RuntimeError, "panne"):
                run_due(game, TURN, PLAN)
        with patch("nebula.publication.resolve_turn", side_effect=AssertionError("recalcul")), \
             patch("nebula.publication.project_report", side_effect=AssertionError("projection")):
            with self.assertRaisesRegex(DurabilityError, "plan_de_tirages_deja_fixe"):
                run_due(game, TURN, conflicting)
        with self.assertRaises(PlayerAccessDenied):
            game.report(ACCOUNT_A, TURN)
        self.assertEqual(run_due(game, TURN), Progress.PUBLISHED)
        with self.assertRaisesRegex(DurabilityError, "plan_de_tirages_deja_fixe"):
            run_due(game, TURN, conflicting)

    def test_graine_systeme_apres_accord_et_reutilisee_apres_panne(self):
        game = self.create(Mode.REFEREED)
        seed = "e3" * 32
        with patch("nebula.durable.token_hex", return_value=seed) as random:
            self.assertEqual(run_due(game, TURN, use_system_seed=True), Progress.WAIT_DEADLINE)
            self.now = H
            self.assertEqual(run_due(game, TURN, use_system_seed=True), Progress.WAIT_APPROVAL)
            self.assertFalse(game._read()[1])
            random.assert_not_called()
            batch = game.close(TURN)
            game.authorize(REFEREE, batch.reference, "Accord de recette")
            with patch("nebula.publication.project_report", side_effect=RuntimeError("panne")):
                with self.assertRaisesRegex(RuntimeError, "panne"):
                    run_due(game, TURN, use_system_seed=True)
            plan = game._read()[1][TURN]
            self.assertEqual((plan.seed, plan.reference), (seed, batch.reference))
            with DurableGame.reopen(self.db, clock=lambda: self.now) as reopened, \
                 patch("nebula.publication.resolve_turn", side_effect=AssertionError("recalcul")):
                self.assertEqual(run_due(reopened, TURN, use_system_seed=True), Progress.PUBLISHED)
                self.assertEqual(reopened._read()[1][TURN], plan)
                self.assertNotIn(seed, repr(reopened.report(ACCOUNT_A)))
            random.assert_called_once_with(32)

    def test_deux_orchestrateurs_conservent_une_seule_graine(self):
        self.create(Mode.AUTOMATED)
        self.now = H
        ready = Barrier(2, timeout=10)

        def advance():
            with DurableGame.reopen(self.db, clock=lambda: self.now) as game:
                ready.wait()
                progress = run_due(game, TURN, use_system_seed=True)
                return progress, game._read()[1][TURN], game.report(ACCOUNT_A, TURN)

        with patch("nebula.durable.token_hex", return_value="e4" * 32) as random, \
             ThreadPoolExecutor(2) as workers:
            first, second = workers.submit(advance), workers.submit(advance)
            a, b = first.result(timeout=15), second.result(timeout=15)
        self.assertEqual(a, b)
        self.assertEqual(a[0], Progress.PUBLISHED)
        random.assert_called_once_with(32)

    def test_graine_systeme_ne_modifie_pas_un_plan_manuel(self):
        game = self.create(Mode.AUTOMATED)
        self.now = H
        with self.assertRaisesRegex(ValueError, "sources_aleatoires_incompatibles"):
            run_due(game, TURN, PLAN, use_system_seed=True)
        with self.assertRaisesRegex(ValueError, "sources_aleatoires_incompatibles"):
            run_due(game, TURN, seed="e5" * 32, use_system_seed=True)
        game.close(TURN)
        game.prepare_draws(TURN, PLAN)
        previous = game._read()[1][TURN]
        with patch("nebula.durable.token_hex", side_effect=AssertionError("autre source")):
            self.assertEqual(run_due(game, TURN, use_system_seed=True), Progress.PUBLISHED)
            self.assertEqual(game._read()[1][TURN], previous)

    def test_api_graine_systeme_respecte_elle_aussi_gel_et_accord(self):
        for mode, actor in ((Mode.REFEREED, REFEREE), (Mode.AUTOMATED_ONR, ADMIN)):
            with self.subTest(mode=mode), TemporaryDirectory() as folder:
                self.db = Path(folder) / "cloture.sqlite"
                self.now = H - TICK
                game = self.create(mode)
                with patch("nebula.durable.token_hex", return_value="e6" * 32) as random:
                    with self.assertRaisesRegex(TurnFlowError, "tour_non_gele"):
                        game.ensure_random_plan(TURN)
                    self.now = H
                    batch = game.close(TURN)
                    self.assertTrue(batch.onr)
                    with self.assertRaisesRegex(TurnFlowError, "autorisation_requise"):
                        game.ensure_random_plan(TURN)
                    self.assertFalse(game._read()[1])
                    random.assert_not_called()
                    game.authorize(actor, batch.reference, "Accord de recette")
                    game.ensure_random_plan(TURN)
                    game.ensure_random_plan(TURN)
                    self.assertEqual(game._read()[1][TURN].reference, batch.reference)
                    random.assert_called_once_with(32)

    def test_cycle_tour_ouvert_attend_puis_prepare_les_avis(self):
        game = self.create(Mode.AUTOMATED_ONR)
        path = self.db.with_name("avis.sqlite")
        key_a = NoticeKey(STATE.game, TURN, "A", "rapport_publie")
        with NoticeLedger(path) as ledger, patch("nebula.durable.token_hex", return_value="71" * 32) as gen:
            self.assertEqual(run_open_cycle(game, ledger), GameCycle(TURN, Progress.WAIT_DEADLINE, 0, reminders_prepared=1))
            self.now = H
            self.assertEqual(run_open_cycle(game, ledger), GameCycle(TURN, Progress.WAIT_APPROVAL, 0))
            self.assertIsNone(ledger.state(key_a))
            gen.assert_not_called()
            batch = game.close(TURN)
            game.authorize(ADMIN, batch.reference, "Vérification d’absence fictive")
            self.assertEqual(run_open_cycle(game, ledger), GameCycle(TURN, Progress.PUBLISHED, 3))
            self.assertEqual(run_open_cycle(game, ledger), GameCycle(None, None, 0))
            self.assertEqual(ledger.state(key_a), NoticeState.PENDING)
            gen.assert_called_once_with(32)

    def test_cycle_rattrape_avis_apres_commit_sans_tour_ouvert(self):
        game = self.create(Mode.AUTOMATED)
        self.now = H
        path = self.db.with_name("avis.sqlite")
        with NoticeLedger(path) as ledger, patch.object(ledger, "enqueue", side_effect=OperationalError("avis")):
            with self.assertRaisesRegex(OperationalError, "avis"):
                run_open_cycle(game, ledger)
        with DurableGame.reopen(self.db, clock=lambda: self.now) as reopened, NoticeLedger(path) as ledger, \
             patch("nebula.publication.resolve_turn", side_effect=AssertionError("recalcul")), \
             patch("nebula.publication.project_report", side_effect=AssertionError("republication")):
            self.assertEqual(reopened.report(ACCOUNT_A, TURN).knowledge.turn, TURN)
            self.assertIsNone(reopened.player_turn(ACCOUNT_A))
            self.assertEqual(run_open_cycle(reopened, ledger), GameCycle(None, None, 3))
            self.assertEqual(run_open_cycle(reopened, ledger), GameCycle(None, None, 0))
