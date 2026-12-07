"""Droits réévalués et conversations retrouvées sur un stockage privé."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import parse_qs

from nebula.diplomacy import ConversationStorageError
from nebula.durable_conversations import DurableConversations
from nebula.publication import GamePublication, PlayerAccessDenied, PublishedReport
from nebula.web import create_app
from test_coloniser_n import DRAWS, VIEW_A, VIEW_B
from test_diplomacy_web import _token
from test_pilot_end_to_end import request
from test_publication import ACCOUNT_A, ACCOUNT_B, ACCOUNT_C, BATCH, MEMBERS, STATE, VIEW_C
from test_turns import H


def source(*, full=False, game=None):
    views = (VIEW_A, VIEW_B, VIEW_C)
    if game is not None:
        views = tuple(replace(v, game=game) for v in views)
    if full:
        views = tuple(replace(v, encounters=tuple(sorted({"A", "B", "C"} - {v.player}))) for v in views)
    return GamePublication(MEMBERS, tuple(PublishedReport(v) for v in views))


class DurableConversationsTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "messages.sqlite3"
        self.clock = lambda: H

    def test_publication_then_web_message_and_reply_after_reopening(self):
        game = source()
        store = DurableConversations.create(self.db, game, self.clock)
        for phase in ("avant résolution", "calculé non publié"):
            with self.subTest(phase=phase), self.assertRaises(PlayerAccessDenied):
                store.start(ACCOUNT_A, ("B",), "Trop tôt")
            if phase == "avant résolution":
                game._resolve(STATE, BATCH, lambda key, bound: DRAWS[key])
        game.publish(STATE.turn)
        app = create_app(game, enable_diplomacy=True, clock=self.clock, conversation_store=store)
        opening = request(app, "/diplomatie", ACCOUNT_A)[2]
        sent = request(app, "/diplomatie", ACCOUNT_A, dict(operation="ouvrir", destinataire="B",
                       message="<Dialogue fictif>", jeton=_token(opening, "ouvrir")))
        self.assertEqual(sent[0], "303 See Other")
        location = sent[1]["Location"]
        ident = parse_qs(location.split("?", 1)[1])["fil"][0]
        reopened = DurableConversations.reopen(self.db, game, self.clock)
        app = create_app(game, enable_diplomacy=True, clock=self.clock, conversation_store=reopened)
        b = request(app, location, ACCOUNT_B)[2]
        self.assertIn("&lt;Dialogue fictif&gt;", b)
        self.assertNotIn(ACCOUNT_A, b)
        c = request(app, location, ACCOUNT_C)[0:3:2]
        self.assertEqual(c[0], "404 Not Found")
        self.assertEqual(c, request(app, "/diplomatie?fil=" + "0" * 32, ACCOUNT_C)[0:3:2])
        res = request(app, "/diplomatie", ACCOUNT_B, dict(operation="repondre", fil=ident,
                      message="Réponse", jeton=_token(b, "repondre")))
        self.assertEqual(res[0], "303 See Other")
        self.assertEqual(tuple(m.text for m in store.read(ACCOUNT_A, ident).messages),
                         ("<Dialogue fictif>", "Réponse"))

    def test_group_access_is_checked_again_and_other_games_are_isolated(self):
        game = source(full=True)
        store = DurableConversations.create(self.db, game, self.clock)
        room = store.start(ACCOUNT_A, ("B", "C"), "Trois joueurs")
        silent = DurableConversations.reopen(self.db, source(), self.clock)
        self.assertEqual(silent.list(ACCOUNT_A), ())
        with self.assertRaises(PlayerAccessDenied):
            silent.reply(ACCOUNT_A, room.id, "Droit désormais absent")
        different = DurableConversations.reopen(self.db, source(full=True, game="autre-partie"), self.clock)
        self.assertEqual(different.list(ACCOUNT_A), ())
        with self.assertRaises(PlayerAccessDenied):
            different.read(ACCOUNT_A, room.id)
        self.assertEqual(store.read(ACCOUNT_A, room.id), room)
        with self.assertRaisesRegex(TypeError, "source_de_conversations_incompatible"):
            create_app(source(full=True), enable_diplomacy=True, conversation_store=store)

    def test_concurrent_distinct_instances_keep_both_replies(self):
        game = source(full=True)
        store = DurableConversations.create(self.db, game, self.clock)
        room = store.start(ACCOUNT_A, ("B", "C"), "Début")
        second = DurableConversations.reopen(self.db, game, self.clock)
        with ThreadPoolExecutor(max_workers=2) as workers:
            b = workers.submit(store.reply, ACCOUNT_B, room.id, "B répond")
            c = workers.submit(second.reply, ACCOUNT_C, room.id, "C répond")
            b.result(timeout=5)
            c.result(timeout=5)
        result = store.read(ACCOUNT_A, room.id)
        self.assertEqual(result.messages[0].text, "Début")
        self.assertCountEqual([(m.author, m.text) for m in result.messages[1:]],
                              [("B", "B répond"), ("C", "C répond")])

    def test_database_failure_rolls_back_start_and_returns_neutral_503(self):
        game = source(full=True)
        store = DurableConversations.create(self.db, game, self.clock)
        app = create_app(game, enable_diplomacy=True, clock=self.clock, conversation_store=store)
        opening = request(app, "/diplomatie", ACCOUNT_A)[2]
        with sqlite3.connect(self.db) as db:
            db.execute("""CREATE TRIGGER panne BEFORE INSERT ON messages
                          BEGIN SELECT RAISE(ABORT,'détail interne'); END""")
        status, _, body = request(app, "/diplomatie", ACCOUNT_A, dict(operation="ouvrir", destinataire="B",
                                  message="Ne doit pas rester", jeton=_token(opening, "ouvrir")))
        self.assertEqual(status, "503 Service Unavailable")
        self.assertNotIn("détail interne", body)
        self.assertNotIn("Ne doit pas rester", body)
        self.assertEqual(store.list(ACCOUNT_A), ())
        self.assertEqual(store.list(ACCOUNT_B), ())
        self.db.unlink()
        with self.assertRaises(ConversationStorageError):
            DurableConversations.reopen(self.db, game, self.clock)
