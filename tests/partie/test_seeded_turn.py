"""T11 : même graine plus même lot signifie mêmes tirages, sans plan manuel."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from nebula.partie.durable import DurabilityError, DurableGame
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.runner import Progress, run_due
from nebula.partie.turn_records import Mode
from nebula.regles.turn_random import joint_seed_value
from tests.aides.parties import rapport
from tests.partie.test_durable import PLAN
from tests.partie.test_publication import ACCOUNT_A, ACCOUNT_B, MEMBERS, STATE, VIEW_C
from tests.partie.test_turns import A_ORDERS, B_ORDERS, H, TICK, TURN
from tests.regles.test_coloniser_n import VIEW_A, VIEW_B

SEED = "ab" * 32


class SeededTurn(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "seeded.sqlite3"
        self.now = H - TICK
        self.clock = lambda: self.now
        self.reports = tuple(rapport(v) for v in (VIEW_A, VIEW_B, VIEW_C))

    def create(self):
        game = DurableGame.create(self.path, MEMBERS, self.reports, clock=self.clock, mode=Mode.AUTOMATED)
        self.addCleanup(game.close_connection)
        game.open(STATE, H)
        game.submit(ACCOUNT_A, TURN, A_ORDERS)
        game.submit(ACCOUNT_B, TURN, B_ORDERS)
        return game

    def test_algorithme_v1_deterministe_et_domaine_sep_are(self):
        digest = "3b" * 32
        key = ("coloniser-n", 4, "mise_au_point", "croissance", "A0", 0)
        bound = 10**15
        a = joint_seed_value(SEED, digest, key, bound)
        self.assertEqual(a, 289500743690424)  # Vecteur figé pour graine-shake256/1.
        self.assertEqual(a, joint_seed_value(SEED, digest, key, bound))
        self.assertNotEqual(a, joint_seed_value("aa"*32, digest, key, bound))
        self.assertNotEqual(a, joint_seed_value(SEED, digest, (*key[:5], 1), bound))
        self.assertNotEqual(a, joint_seed_value(SEED, "11"*32, key, bound))
        self.assertEqual(joint_seed_value(SEED, digest, key, 1), 0)
        with self.assertRaises(ValueError):
            joint_seed_value("non-hex", digest, key, bound)

    def test_graine_scellee_et_reprise_apres_panne_de_publication(self):
        game = self.create()
        self.assertEqual(run_due(game, TURN, seed=SEED), Progress.WAIT_DEADLINE)
        self.now = H
        batch = game.close(TURN)
        game.prepare_seed(TURN, SEED)
        with DurableGame.reopen(self.path, clock=self.clock) as reopened:
            with self.assertRaisesRegex(DurabilityError, "deja_fixe"):
                reopened.prepare_seed(TURN, "aa"*32)
            with self.assertRaisesRegex(DurabilityError, "deja_fixe"):
                reopened.prepare_draws(TURN, PLAN)
            reopened.resolve(TURN)
            with self.assertRaises(PlayerAccessDenied):
                reopened.report(ACCOUNT_A, TURN)
            app, plans, _ = reopened._read()
            actual = app._publication._resolved[TURN].result
            self.assertTrue(actual.draws)
            self.assertEqual(actual.draws[0].value, joint_seed_value(
                SEED, batch.reference.digest, actual.draws[0].key, actual.draws[0].bound))
            self.assertEqual(plans[TURN].seed, SEED)
        with DurableGame.reopen(self.path, clock=self.clock) as reopened, \
             patch("nebula.partie.publication.resolve_turn", side_effect=AssertionError("recalcul")):
            self.assertEqual(run_due(reopened, TURN, seed=SEED), Progress.PUBLISHED)
            self.assertNotIn(SEED, repr(reopened.report(ACCOUNT_A, TURN)))
            with self.assertRaisesRegex(DurabilityError, "deja_fixe"):
                run_due(reopened, TURN, seed="aa"*32)

    def test_runner_sans_plan_manuel_et_sans_secret_dans_rapport(self):
        game = self.create()
        self.now = H
        with self.assertRaisesRegex(ValueError, "sources_aleatoires_incompatibles"):
            run_due(game, TURN, PLAN, seed=SEED)
        self.assertEqual(run_due(game, TURN, seed=SEED), Progress.PUBLISHED)
        self.assertNotIn(SEED, repr(game.report(ACCOUNT_B, TURN)))
