"""T12, annonces internes idempotentes, transport entièrement simulé."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from nebula.durable import DurableGame
from nebula.notices import NoticeKey, NoticeLedger, NoticeState, seed_publication_notices
from nebula.publication import PublishedReport
from nebula.runner import run_due
from nebula.turns import Mode
from test_coloniser_n import VIEW_A, VIEW_B
from test_durable import PLAN
from test_publication import ACCOUNT_A, ACCOUNT_B, MEMBERS, STATE, VIEW_C
from test_turns import A_ORDERS, B_ORDERS, H, TICK, TURN


class TestNotices(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "avis.sqlite3"
        self.game_path = Path(folder.name) / "jeu.sqlite3"
        self.now = H - TICK
        self.clock = lambda: self.now
        self.a = NoticeKey(STATE.game, TURN, "A", "rapport_publie")
        self.b = NoticeKey(STATE.game, TURN, "B", "rapport_publie")

    def test_aucun_avis_avant_publication_et_pas_de_doublon_apres_reprise(self):
        reports = tuple(PublishedReport(v) for v in (VIEW_A, VIEW_B, VIEW_C))
        with DurableGame.create(self.game_path, MEMBERS, reports, clock=self.clock,
                                mode=Mode.AUTOMATED) as game, NoticeLedger(self.path) as ledger:
            game.open(STATE, H)
            game.submit(ACCOUNT_A, TURN, A_ORDERS)
            game.submit(ACCOUNT_B, TURN, B_ORDERS)
            self.assertEqual(seed_publication_notices(game, ledger, TURN), 0)
            self.now = H
            game.close(TURN)
            game.prepare_draws(TURN, PLAN)
            game.resolve(TURN)
            self.assertEqual(seed_publication_notices(game, ledger, TURN), 0)
            run_due(game, TURN)
            self.assertEqual(seed_publication_notices(game, ledger, TURN), 3)
            token = ledger.reserve(self.a)
            self.assertTrue(ledger.record(self.a, token, NoticeState.DELIVERED))
        with DurableGame.reopen(self.game_path, clock=self.clock) as game, NoticeLedger(self.path) as ledger:
            self.assertEqual(seed_publication_notices(game, ledger, TURN), 0)
            self.assertIsNone(ledger.reserve(self.a))
            self.assertIsNotNone(ledger.reserve(self.b))
            self.assertEqual(ledger.state(self.a), NoticeState.DELIVERED)

    def test_reprise_seulement_si_echec_certain_et_retour_inconnu_bloque(self):
        with NoticeLedger(self.path) as first:
            first.enqueue((self.a, self.b))
            token_a = first.reserve(self.a)
            token_b = first.reserve(self.b)
            self.assertTrue(first.record(self.b, token_b, NoticeState.PENDING))
        with NoticeLedger(self.path) as first, NoticeLedger(self.path) as second:
            self.assertEqual(first.state(self.a), NoticeState.UNCONFIRMED)
            self.assertEqual(first.unconfirmed_attempt(self.a), token_a)
            self.assertIsNone(first.unconfirmed_attempt(self.b))
            self.assertIsNone(first.reserve(self.a))
            self.assertFalse(second.record(self.a, "autre-token", NoticeState.DELIVERED))
            fresh = second.reserve(self.b)
            self.assertIsNotNone(fresh)
            self.assertNotEqual(token_b, fresh)
            self.assertIsNone(first.reserve(self.b))
            self.assertFalse(first.record(self.b, token_b, NoticeState.DELIVERED))
            self.assertTrue(first.record(self.a, token_a, NoticeState.DELIVERED))
            self.assertFalse(first.record(self.a, token_a, NoticeState.PENDING))
            self.assertTrue(second.record(self.b, fresh, NoticeState.DELIVERED))
