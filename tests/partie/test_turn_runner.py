"""La clôture, la résolution et la publication d'un tour reprennent sans doublon après un arrêt."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase
from unittest.mock import patch

from nebula.partie.durable import DurabilityError, DurableGame
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.runner import Progress, run_due
from nebula.partie.turn_records import Mode, TurnFlowError
from tests.aides.parties import rapport
from tests.partie.test_durable import PLAN
from tests.partie.test_publication import ACCOUNT_A, ACCOUNT_B, MEMBERS, STATE, VIEW_C
from tests.partie.test_turns import A_ORDERS, ADMIN, B_ORDERS, H, REFEREE, TICK, TURN
from tests.regles.test_tour_de_colonisation import VIEW_A, VIEW_B


class Cycle(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "partie-fictive.sqlite"
        self.now = H - TICK
        self.reports = tuple(rapport(v) for v in (VIEW_A, VIEW_B, VIEW_C))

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
        with patch("nebula.partie.publication.resolve_turn", side_effect=AssertionError("recalcul")), \
             patch("nebula.partie.publication.project_report", side_effect=AssertionError("republication")):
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
        with patch("nebula.partie.publication.project_report", side_effect=RuntimeError("panne")):
            with self.assertRaisesRegex(RuntimeError, "panne"):
                run_due(game, TURN, PLAN)
        with self.assertRaises(PlayerAccessDenied):
            game.report(ACCOUNT_A, TURN)
        with DurableGame.reopen(self.db, clock=lambda: self.now) as reopened, \
             patch("nebula.partie.publication.resolve_turn", side_effect=AssertionError("recalcul")):
            self.assertEqual(run_due(reopened, TURN), Progress.PUBLISHED)
            self.assertEqual(reopened.report(ACCOUNT_A, TURN).knowledge.turn, 4)

    def test_refuse_un_autre_plan_meme_apres_calcul_ou_publication(self):
        game = self.create(Mode.AUTOMATED)
        self.now = H
        conflicting = {key: (bound, value + 1) for key, (bound, value) in PLAN.items()}
        with patch("nebula.partie.publication.project_report", side_effect=RuntimeError("panne")):
            with self.assertRaisesRegex(RuntimeError, "panne"):
                run_due(game, TURN, PLAN)
        with patch("nebula.partie.publication.resolve_turn", side_effect=AssertionError("recalcul")), \
             patch("nebula.partie.publication.project_report", side_effect=AssertionError("projection")):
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
        with patch("nebula.partie.durable.token_hex", return_value=seed) as random:
            self.assertEqual(run_due(game, TURN, use_system_seed=True), Progress.WAIT_DEADLINE)
            self.now = H
            self.assertEqual(run_due(game, TURN, use_system_seed=True), Progress.WAIT_APPROVAL)
            self.assertFalse(game._read()[1])
            random.assert_not_called()
            batch = game.close(TURN)
            game.authorize(REFEREE, batch.reference, "Accord de recette")
            with patch("nebula.partie.publication.project_report", side_effect=RuntimeError("panne")):
                with self.assertRaisesRegex(RuntimeError, "panne"):
                    run_due(game, TURN, use_system_seed=True)
            plan = game._read()[1][TURN]
            self.assertEqual((plan.seed, plan.reference), (seed, batch.reference))
            with DurableGame.reopen(self.db, clock=lambda: self.now) as reopened, \
                 patch("nebula.partie.publication.resolve_turn", side_effect=AssertionError("recalcul")):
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

        with patch("nebula.partie.durable.token_hex", return_value="e4" * 32) as random, \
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
        with patch("nebula.partie.durable.token_hex", side_effect=AssertionError("autre source")):
            self.assertEqual(run_due(game, TURN, use_system_seed=True), Progress.PUBLISHED)
            self.assertEqual(game._read()[1][TURN], previous)

    def test_api_graine_systeme_respecte_elle_aussi_gel_et_accord(self):
        for mode, actor in ((Mode.REFEREED, REFEREE), (Mode.AUTOMATED_ONR, ADMIN)):
            with self.subTest(mode=mode), TemporaryDirectory() as folder:
                self.db = Path(folder) / "cloture.sqlite"
                self.now = H - TICK
                game = self.create(mode)
                with patch("nebula.partie.durable.token_hex", return_value="e6" * 32) as random:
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
