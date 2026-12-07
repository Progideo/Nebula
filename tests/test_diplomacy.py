"""V09, conversations internes en mémoire et isolation des joueurs."""

from datetime import datetime, timezone
from dataclasses import asdict, replace
import unittest

from nebula.diplomacy import Conversations
from nebula.publication import GamePublication, PlayerAccessDenied, PublishedReport
from test_coloniser_n import DRAWS, VIEW_A, VIEW_B
from test_publication import ACCOUNT_A, ACCOUNT_B, ACCOUNT_C, BATCH, MEMBERS, STATE, VIEW_C


class DiplomacyTests(unittest.TestCase):
    def setUp(self):
        self.game = GamePublication(MEMBERS, tuple(PublishedReport(v) for v in (VIEW_A, VIEW_B, VIEW_C)))
        self.now = datetime(2026, 12, 7, 11, tzinfo=timezone.utc)
        self.diplomacy = Conversations(self.game, lambda: self.now)

    def assert_private_denial(self, call, *args):
        with self.assertRaises(PlayerAccessDenied) as error:
            call(*args)
        self.assertEqual(error.exception.args, ("acces_indisponible",))

    def test_rencontre_n_ouvre_rien_avant_publication(self):
        self.assert_private_denial(self.diplomacy.start, ACCOUNT_A, ("B",), "Bonjour")
        self.game._resolve(STATE, BATCH, lambda key, bound: DRAWS[key])
        self.assert_private_denial(self.diplomacy.start, ACCOUNT_A, ("B",), "Bonjour")
        self.game.publish(STATE.turn)
        room = self.diplomacy.start(ACCOUNT_A, ("B",), "Après la rencontre.")
        self.assertEqual(room.participants, ("A", "B"))
        self.assertEqual(room.messages[0].at, self.now)
        self.assertEqual(self.diplomacy.read(ACCOUNT_B, room.id), room)
        self.assertEqual(self.diplomacy.list(ACCOUNT_A), (room,))
        self.assertEqual(self.diplomacy.list(ACCOUNT_C), ())
        self.assert_private_denial(self.diplomacy.read, ACCOUNT_C, room.id)
        self.assert_private_denial(self.diplomacy.reply, ACCOUNT_C, room.id, "C ne peut pas.")
        self.assert_private_denial(self.diplomacy.read, ACCOUNT_A, "existe-ou-non")
        for private in MEMBERS:
            self.assertNotIn(private, repr(asdict(room)))
        updated = self.diplomacy.reply(ACCOUNT_B, room.id, "Bien reçu.")
        self.assertEqual(tuple(m.author for m in updated.messages), ("A", "B"))
        self.assertEqual(self.diplomacy.read(ACCOUNT_A, room.id), updated)

    def test_toutes_les_paires_du_groupe_sont_requises_et_refus_neutre(self):
        def game_for(encounters):
            game = GamePublication(MEMBERS, tuple(
                PublishedReport(replace(v, encounters=peers))
                for v, peers in zip((VIEW_A, VIEW_B, VIEW_C), encounters)))
            return Conversations(game, lambda: self.now)

        partial = game_for((("B", "C"), ("A",), ("A",)))
        self.assert_private_denial(partial.start, ACCOUNT_A, ("B", "C"), "Message")
        self.assert_private_denial(partial.start, ACCOUNT_A, ("B", "inconnu"), "Message")
        self.assertEqual(partial.list(ACCOUNT_A), ())
        mutual = game_for((("B", "C"), ("A", "C"), ("A", "B")))
        room = mutual.start(ACCOUNT_A, ("C", "B"), "Message de groupe")
        self.assertEqual(room.participants, ("A", "B", "C"))
        self.assertEqual(mutual.read(ACCOUNT_C, room.id), room)
        self.assert_private_denial(mutual.start, ACCOUNT_A, ("C", "C"), "Doublon")
        self.assert_private_denial(mutual.start, ACCOUNT_A, ("A",), "Même joueur")
