"""Nom de monde privé dans le brouillon et public seulement s'il est observé."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase

from nebula.partie.durable_drafts import DurableDraftStore
from nebula.regles.orders import Action, Order, WorldNameOrder
from tests.regles.test_world_naming_turn import prior_reports


NAME = "Étoile & <b>Granite</b> d'Aurore"
ACCOUNT = "compte-A"


class WorldNamingWebTests(TestCase):

    def test_store_does_not_change_legacy_five_field_format(self):
        known = prior_reports()[0].knowledge
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "draft.sqlite"
            store = DurableDraftStore.create(path)
            draft = store.read(ACCOUNT, known)
            first = store.change(ACCOUNT, known, revision=draft.revision, token=draft.token, operation="ajouter",
                                 order=Order("!", "A", Action.SET_PEACE, "FA"))
            stored = store.change(ACCOUNT, known, revision=first.revision, token=first.token, operation="ajouter",
                                  order=WorldNameOrder("!", "A", Action.NAME_WORLD, "A0", name=NAME))
            self.assertEqual(DurableDraftStore.reopen(path).peek(ACCOUNT, known), stored)
            with closing(sqlite3.connect(path)) as db:
                row = json.loads(db.execute("SELECT orders FROM nebula_drafts").fetchone()[0])
            self.assertEqual(row[0], ["o001", Action.SET_PEACE.value, "FA", None, None])
            self.assertEqual(row[1], ["o002", Action.NAME_WORLD.value, "A0", None, None, NAME])
