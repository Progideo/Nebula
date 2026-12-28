"""Les conversations enregistrées se retrouvent, et les droits sont vérifiés à chaque lecture."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.durable_conversations import DurableConversations
from nebula.partie.publication import GamePublication
from tests.aides.parties import rapport
from tests.partie.test_publication import ACCOUNT_A, ACCOUNT_B, ACCOUNT_C, MEMBERS, VIEW_C
from tests.partie.test_turns import H
from tests.regles.test_tour_de_colonisation import VIEW_A, VIEW_B


def source(*, full=False, game=None):
    views = (VIEW_A, VIEW_B, VIEW_C)
    if game is not None:
        views = tuple(replace(v, game=game) for v in views)
    if full:
        views = tuple(replace(v, encounters=tuple(sorted({"A", "B", "C"} - {v.player}))) for v in views)
    return GamePublication(MEMBERS, tuple(rapport(v) for v in views))


class DurableConversationsTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "messages.sqlite3"
        self.clock = lambda: H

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
