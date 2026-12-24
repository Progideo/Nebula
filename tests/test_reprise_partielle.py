"""NBL-D403 : la lecture partielle rend exactement la lecture entière, et ne masque aucune altération."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.durable import DurableGame
from nebula.service import Settings, advance, create_game
from nebula.start_setup import CLASSIC_ROLES

START = datetime(2027, 1, 10, 20, tzinfo=timezone.utc)


class PartialReadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.now = START - timedelta(days=1)
        game = Path(folder.name) / "partie"
        players = tuple({"courriel": f"j{i}@exemple.test", "pseudonyme": f"Joueur {i}", "classe": role}
                        for i, role in enumerate(sorted(CLASSIC_ROLES)))
        clock = lambda: cls.now  # noqa: E731
        create_game(game, Settings("essai", "https://nebula.exemple.test", 24), players, START, clock=clock, seed=4)
        cls.payloads = []
        for _ in range(3):
            with DurableGame.reopen(game / "partie.sqlite3", clock=clock) as opened:
                cls.payloads.append(opened._read()[2])
            cls.now += timedelta(days=1, hours=1)
            advance(game, clock=clock)

    def setUp(self):
        _checkpoint._known_turns.clear()

    def test_meme_etat_et_meme_texte(self):
        for payload in (*self.payloads, *self.payloads[::-1]):  # Avance, puis revient à un état plus court.
            whole = _checkpoint._decode(_checkpoint._Checkpoint, json.loads(payload))
            self.assertEqual(_checkpoint._read_checkpoint(payload), whole)
            app, plans = _checkpoint.restore(payload, lambda: self.now)
            self.assertEqual(_checkpoint.capture(app, plans), payload)
            _checkpoint._known_turns.clear()
            self.assertEqual(_checkpoint.capture(app, plans), payload)  # Sans rien de gardé.
            _checkpoint.restore(payload, lambda: self.now)

    def test_un_tour_inchange_n_est_pas_relu(self):
        before = _checkpoint._read_checkpoint(self.payloads[1])
        after = _checkpoint._read_checkpoint(self.payloads[2])
        self.assertIs(after.turns[0], before.turns[0])
        self.assertIsNot(after.turns[1], before.turns[1])
        self.assertEqual(len(_checkpoint._known_turns), 3)

    def test_une_alteration_est_vue_apres_une_bonne_lecture(self):
        payload = self.payloads[2]
        _checkpoint.restore(payload, lambda: self.now)
        for broken in (payload.replace('"turn":1', '"turn":9', 1), payload[:-1], payload[:-2], payload + " ]", payload[:-2] + ",]}",
                       payload.replace('"deadline":', '"echeance":', 1), payload.replace('"cap":100', '"cap":true', 1)):
            self.assertNotEqual(broken, payload)
            with self.assertRaises(ValueError):
                _checkpoint.restore(broken, lambda: self.now)


if __name__ == "__main__":
    unittest.main()
