"""Nom de monde privé dans le brouillon et public seulement s'il est observé."""

from contextlib import closing
from html import escape
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase

from nebula.coloniser import Action, COMBAT_PILOT_PROFILE, Order, WorldNameOrder
from nebula.drafts import choices
from nebula.durable import DurableGame
from nebula.durable_drafts import DurableDraftStore
from nebula.turns import Mode
from nebula.web import create_app
from test_pilot_end_to_end import deposit_form, get_form, request
from test_turns import H, TICK
from test_world_naming_turn import MEMBERS, STATE, prior_reports


NAME = "Étoile & <b>Granite</b> d'Aurore"
ACCOUNT = "compte-A"


class WorldNamingWebTests(TestCase):
    def test_web_draft_edit_confirmation_and_private_publication(self):
        known = prior_reports()[0].knowledge
        self.assertNotIn(Action.NAME_WORLD, {c.action for c in choices(known, "A0", COMBAT_PILOT_PROFILE)})
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "partie.sqlite"
            drafts = Path(temporary) / "brouillons.sqlite"
            store = DurableDraftStore.create(drafts)
            with DurableGame.create(path, MEMBERS, prior_reports(), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as game:
                app = create_app(game, drafts=store, clock=clock, enable_submissions=True)
                _, _, page = request(app, "/ordres?monde=A0", ACCOUNT)
                self.assertIn("Nommer le monde", page)
                form, _ = get_form(page, operation="ajouter", action=Action.NAME_WORLD.value)
                forged = dict(form, sujet="MONDE-INCONNU", nom="Essai")
                self.assertEqual(request(app, "/ordres", ACCOUNT, forged)[0], "404 Not Found")
                for bad in ({**form, "nom": "première\nseconde"}, dict(form, nom="Essai", cible="A0")):
                    self.assertEqual(request(app, "/ordres", ACCOUNT, bad)[0], "404 Not Found")
                self.assertEqual(request(app, "/ordres", ACCOUNT, dict(form, nom="Provisoire"))[0], "303 See Other")
                status, _, page = request(app, "/ordres?modifier=o001", ACCOUNT)
                self.assertEqual(status, "200 OK")
                self.assertIn('value="Provisoire"', page)
                change, _ = get_form(page, operation="modifier", action=Action.NAME_WORLD.value)
                self.assertEqual(request(app, "/ordres", ACCOUNT, dict(change, nom=NAME))[0], "303 See Other")

            store = DurableDraftStore.reopen(drafts)
            self.assertEqual(store.peek(ACCOUNT, known).orders,
                             (WorldNameOrder("o001", "A", Action.NAME_WORLD, "A0", name=NAME),))
            with DurableGame.reopen(path, clock=clock) as game:
                app = create_app(game, drafts=store, clock=clock, enable_submissions=True)
                _, _, page = request(app, "/ordres", ACCOUNT)
                self.assertIn('data-monde="A0"', page)
                self.assertIn(escape(NAME), page)
                self.assertNotIn(NAME, page)
                self.assertNotIn(escape(NAME), request(app, "/ordres", "compte-B")[2])
                preview, _ = get_form(page, operation="apercu")
                self.assertEqual(request(app, "/ordres", ACCOUNT, preview)[0], "303 See Other")
                _, _, page = request(app, "/depot", ACCOUNT)
                self.assertIn("Aucun reçu pour ce tour", page)
                form, _ = deposit_form(app, ACCOUNT)
                self.assertEqual(request(app, "/depot", ACCOUNT, form)[0], "303 See Other")
                self.assertEqual(game.receipt(ACCOUNT, STATE.turn).order_count, 1)
                now = H
                game.close(STATE.turn)
                game.prepare_draws(STATE.turn, {})
                game.resolve(STATE.turn)
                self.assertNotIn(escape(NAME), request(app, "/rapport?monde=A0", ACCOUNT)[2])
                game.publish(STATE.turn)
                status, _, page = request(app, "/rapport?monde=A0", ACCOUNT)
                self.assertEqual(status, "200 OK")
                self.assertIn(f"<dt>Nom observé</dt><dd>{escape(NAME)}</dd>", page)
                self.assertNotIn(escape(NAME), page.split("</svg>", 1)[0])
                self.assertNotIn(escape(NAME), request(app, "/rapport?monde=A0", "compte-B")[2])
                self.assertNotIn(escape(NAME), request(app, "/rapport?tour=3&monde=A0", ACCOUNT)[2])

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
