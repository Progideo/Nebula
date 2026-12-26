"""NBL-D403 : la lecture partielle rend exactement la lecture entière, et ne masque aucune altération."""

from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Union
import unittest
from unittest.mock import patch

from nebula import _checkpoint, turns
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
        _checkpoint._known_games.clear()

    def test_meme_etat_et_meme_texte(self):
        for payload in (*self.payloads, *self.payloads[::-1]):  # Avance, puis revient à un état plus court.
            whole = _checkpoint._decode(_checkpoint._Checkpoint, json.loads(payload))
            self.assertEqual(_checkpoint._read_checkpoint(payload), whole)
            app, plans = _checkpoint.restore(payload, lambda: self.now)
            self.assertEqual(_checkpoint.capture(app, plans), payload)
            _checkpoint._known_games.clear()
            self.assertEqual(_checkpoint.capture(app, plans), payload)  # Sans rien de gardé.
            _checkpoint.restore(payload, lambda: self.now)

    def test_un_tour_inchange_n_est_pas_relu(self):
        before = _checkpoint._read_checkpoint(self.payloads[1])
        after = _checkpoint._read_checkpoint(self.payloads[2])
        self.assertIs(after.turns[0], before.turns[0])
        self.assertIsNot(after.turns[1], before.turns[1])
        self.assertEqual([len(turns) for turns in _checkpoint._known_games.values()], [3])

    def test_les_copies_exactes_sont_partagees_sans_confondre_les_types(self):
        """NBL-D432 : une seule valeur par contenu dans un tour ; 1 et vrai restent distincts."""
        turn = _checkpoint._read_checkpoint(self.payloads[2]).turns[0]
        first, second = turn.result.phases[:2]
        self.assertTrue(any(a is b for a in first.worlds for b in second.worlds))
        self.assertIsNone(_checkpoint._reading.values)  # Rien n'est gardé d'un tour à l'autre.
        _checkpoint._reading.values = {}
        self.addCleanup(setattr, _checkpoint._reading, "values", None)
        read = _checkpoint._decoder(tuple[Union[bool, int], ...])
        self.assertEqual([type(v) for v in (*read([1, 0]), *read([True, False]))], [int, int, bool, bool])
        self.assertIs(read([1000, 0]), read([1000, 0]))

    def test_l_empreinte_d_un_lot_ne_change_pas(self):
        """NBL-D433 : l'empreinte commencée d'avance est celle du texte entier."""
        initial = _checkpoint._read_checkpoint(self.payloads[2]).turns[0].initial
        fields = {name: value for name, value in asdict(initial).items() if value is not None}
        whole = json.dumps(("nebula/lot-gele/1", fields, "fin"), sort_keys=True, separators=(",", ":")).encode("ascii")
        for _ in range(2):
            begun = turns._snapshot_digest(initial).copy()
            begun.update(b'"fin"]')
            self.assertEqual(begun.hexdigest(), sha256(whole).hexdigest())

    def test_deux_parties_ne_se_chassent_pas(self):
        other = self.payloads[2].replace("Joueur 1", "Joueuse 1")
        first, second = _checkpoint._read_checkpoint(self.payloads[2]), _checkpoint._read_checkpoint(other)
        with patch.object(_checkpoint, "_KNOWN_GAMES", 2):
            self.assertIs(_checkpoint._read_checkpoint(self.payloads[2]).turns[1], first.turns[1])
            self.assertIs(_checkpoint._read_checkpoint(other).turns[1], second.turns[1])
            _checkpoint._read_checkpoint(self.payloads[2].replace("Joueur 1", "Autre 1"))
            self.assertEqual(len(_checkpoint._known_games), 2)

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
