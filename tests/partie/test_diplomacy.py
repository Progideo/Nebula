"""Les conversations entre joueurs, et ce que chacun a le droit d'en lire."""

from datetime import datetime, timedelta, timezone
from dataclasses import replace
import unittest

from nebula.partie.diplomacy import Conversations
from nebula.partie.publication import GamePublication, PlayerAccessDenied
from tests.aides.parties import rapport
from tests.partie.test_publication import ACCOUNT_A, ACCOUNT_C, MEMBERS, VIEW_C
from tests.regles.test_tour_de_colonisation import VIEW_A, VIEW_B


class DiplomacyTests(unittest.TestCase):
    def setUp(self):
        self.game = GamePublication(MEMBERS, tuple(rapport(v) for v in (VIEW_A, VIEW_B, VIEW_C)))
        self.now = datetime(2026, 12, 7, 11, tzinfo=timezone.utc)
        self.diplomacy = Conversations(self.game, lambda: self.now)

    def game_for(self, encounters):
        game = GamePublication(MEMBERS, tuple(rapport(replace(v, encounters=peers))
                                              for v, peers in zip((VIEW_A, VIEW_B, VIEW_C), encounters)))
        return Conversations(game, lambda: self.now)

    def assert_private_denial(self, call, *args):
        with self.assertRaises(PlayerAccessDenied) as error:
            call(*args)
        self.assertEqual(error.exception.args, ("acces_indisponible",))

    def test_toutes_les_paires_du_groupe_sont_requises_et_refus_neutre(self):
        partial = self.game_for((("B", "C"), ("A",), ("A",)))
        self.assert_private_denial(partial.start, ACCOUNT_A, ("B", "C"), "Message")
        self.assert_private_denial(partial.start, ACCOUNT_A, ("B", "inconnu"), "Message")
        self.assertEqual(partial.list(ACCOUNT_A), ())
        mutual = self.game_for((("B", "C"), ("A", "C"), ("A", "B")))
        room = mutual.start(ACCOUNT_A, ("C", "B"), "Message de groupe")
        self.assertEqual(room.participants, ("A", "B", "C"))
        self.assertEqual(mutual.read(ACCOUNT_C, room.id), room)
        self.assert_private_denial(mutual.start, ACCOUNT_A, ("C", "C"), "Doublon")
        self.assert_private_denial(mutual.start, ACCOUNT_A, ("A",), "Même joueur")

    def test_une_reponse_s_ajoute_et_la_plus_recente_passe_devant(self):
        talks = self.game_for((("B",), ("A",), ()))
        first = talks.start(ACCOUNT_A, ("B",), "Bonjour")
        self.now += timedelta(minutes=1)
        second = talks.start(ACCOUNT_A, ("B",), "Autre sujet")
        self.assertEqual([r.id for r in talks.list(ACCOUNT_A)], [second.id, first.id])
        self.now += timedelta(minutes=1)
        answered = talks.reply(ACCOUNT_A, first.id, "Tu es là ?")
        self.assertEqual([m.text for m in answered.messages], ["Bonjour", "Tu es là ?"])
        self.assertEqual([r.id for r in talks.list(ACCOUNT_A)], [first.id, second.id])
        self.assertEqual(talks.list(ACCOUNT_C), ())
