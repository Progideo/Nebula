"""Recette du cycle interne de clôture, résolution et reprise durable."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from nebula.durable import DurableGame, DurabilityError
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.runner import Progress, run_due
from nebula.turns import Mode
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
