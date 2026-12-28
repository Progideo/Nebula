"""Les avis d'un tour partent une seule fois, même après une reprise. Aucun envoi réel."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from nebula.partie.notices import NoticeKey, NoticeLedger, NoticeState
from tests.partie.test_publication import STATE
from tests.partie.test_turns import H, TICK, TURN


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
