"""Recette du formulaire sans JavaScript, de la carte au dépôt explicite."""

from dataclasses import replace
from html import unescape
import json
from pathlib import Path
from re import escape, search, sub
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urlencode, urlsplit

from nebula.coloniser import DUEL_PROFILE, RESEARCH_PROFILE, ROUTE_PROFILE, Action, Order, RouteOrder
from nebula.drafts import DraftStore
from nebula.durable import DurableGame
from nebula.durable_drafts import DurableDraftStore
from nebula.knowledge import BlackHoleIntel, WorldDetails, WorldIntel
from nebula.publication import GamePublication, PublishedReport
from nebula.turns import GameTurns, Mode
from nebula.web import create_app
from test_durable_drafts import post
from test_pilot_end_to_end import deposit_form, get_form
from test_publication import ACCOUNT_A, ACCOUNT_B
from test_route_turn import A, B, STATE, replace_world
from test_turns import H, TICK
from test_web import request


MEMBERS = {ACCOUNT_A: "A", ACCOUNT_B: "B"}


def href(page, title):
    link = search(r'<a href="([^"]+)">' + escape(title) + '</a>', page)
    if link is None:
        raise AssertionError(f"lien absent : {title}")
    return unescape(link[1])


def browse(app, url, **kwargs):
    parts = urlsplit(url)
    return request(app, parts.query, path=parts.path, **kwargs)


def route_url(path, fleet="FA", **other):
    return "/ordres?" + urlencode({"rapport": 3, "monde": "A0", "itineraire": fleet,
                                  "chemin": json.dumps(path), **other})


class RouteFormsWeb(unittest.TestCase):
    def test_route_gets_never_initialize_or_modify_a_draft(self):
        source = GamePublication(MEMBERS, (PublishedReport(A), PublishedReport(B)))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "lecture.sqlite3"
            disk = DurableDraftStore.create(path)

            def disk_rows():
                with sqlite3.connect(path) as db:
                    return db.execute("SELECT * FROM nebula_drafts").fetchall()

            for store, inspect in ((disk, disk_rows), (DraftStore(), None)):
                with self.subTest(backend=type(store).__name__):
                    app = create_app(source, profile=ROUTE_PROFILE, drafts=store)
                    self.assertEqual(browse(app, route_url(("W1", "inconnu")))["status"], "404 Not Found")
                    self.assertEqual(browse(app, "/ordres?rapport=3&modifier=o001")["status"], "404 Not Found")
                    direct = browse(app, route_url(("W1", "W2")))
                    self.assertEqual(direct["status"], "303 See Other")
                    self.assertEqual(direct["headers"]["Location"], "/ordres?rapport=3&monde=A0#saisie")
                    if inspect is not None:
                        self.assertEqual(inspect(), [])
                    self.assertIsNone(store.peek(ACCOUNT_A, A))
                    self.assertEqual(browse(app, direct["headers"]["Location"])["status"], "200 OK")
                    initial = inspect() if inspect is not None else store.peek(ACCOUNT_A, A)
                    self.assertTrue(initial)
                    for steps in ((), ("W1",), ("W1", "W2")):
                        self.assertEqual(browse(app, route_url(steps))["status"], "200 OK")
                    self.assertEqual(browse(app, route_url(("W1", "inconnu")))["status"], "404 Not Found")
                    self.assertEqual(inspect() if inspect is not None else store.peek(ACCOUNT_A, A), initial)

    def test_flow_wgsi_and_sqlite_route_is_ordered_editable_and_official_only_after_deposit(self):
        now = H - TICK
        clock = lambda: now
        reports = (PublishedReport(A), PublishedReport(B))
        with TemporaryDirectory() as folder:
            game_path = Path(folder) / "partie.sqlite3"
            drafts_path = Path(folder) / "brouillons.sqlite3"
            drafts = DurableDraftStore.create(drafts_path)
            with DurableGame.create(game_path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as game:
                app = create_app(game, drafts=drafts, enable_submissions=True, clock=clock)
                sheet = browse(app, "/rapport?tour=3&monde=A0")["body"]
                orders = browse(app, href(sheet, "Préparer un ordre ici"))["body"]
                start = href(orders, "Préparer un itinéraire pour FA")
                page = browse(app, start)["body"]
                self.assertNotIn('name="chemin"', page)
                self.assertIn("Le DEP publié permet de préparer jusqu’à 3 sauts.", page)
                page = browse(app, href(page, "Ajouter l’étape W1"))["body"]
                self.assertNotIn("Ajouter l’étape EXCLUSIF_A", page)
                self.assertNotIn("Ajouter l’étape W3", page)
                page = browse(app, href(page, "Ajouter l’étape W2"))["body"]
                page = browse(app, href(page, "Ajouter l’étape W3"))["body"]
                self.assertNotIn("Ajouter l’étape", page)
                self.assertEqual(drafts.read(ACCOUNT_A, A).orders, ())
                line, _ = get_form(page, operation="ajouter", action=Action.ROUTE.value)
                self.assertEqual(json.loads(line["chemin"]), ["W1", "W2", "W3"])
                saved = post(app, "/ordres", line)
                self.assertEqual(saved["status"], "303 See Other")
                page = browse(app, saved["headers"]["Location"])["body"]
                self.assertIn('data-monde="A0"', page)
                self.assertIn("Itinéraire FA · A0 → W1 → W2 → W3", page)
                preview, _ = get_form(page, operation="apercu")
                calculated = post(app, "/ordres", preview)
                self.assertEqual(calculated["status"], "303 See Other")
                preview_page = browse(app, calculated["headers"]["Location"])["body"]
                self.assertIn("Aperçu non officiel", preview_page)
                self.assertIn("Aucune embuscade ni observation n’est prédite.", preview_page)
                self.assertIsNone(game.receipt(ACCOUNT_A, 4))
                self.assertEqual(drafts.read(ACCOUNT_A, A).orders,
                                 (RouteOrder("o001", "A", Action.ROUTE, "FA", path=("W1", "W2", "W3")),))

            with DurableGame.reopen(game_path, clock=clock) as game:
                drafts = DurableDraftStore.reopen(drafts_path)
                app = create_app(game, drafts=drafts, enable_submissions=True, clock=clock)
                previous = drafts.read(ACCOUNT_A, A)
                self.assertIs(type(previous.orders[0]), RouteOrder)
                edit = browse(app, "/ordres?rapport=3&modifier=o001")["body"]
                fields, _ = get_form(edit, operation="modifier", action=Action.ROUTE.value)
                self.assertEqual(json.loads(fields["chemin"]), ["W1", "W2", "W3"])
                patch = browse(app, href(edit, "Retirer la dernière étape"))["body"]
                self.assertEqual(drafts.read(ACCOUNT_A, A), previous)
                fields, _ = get_form(patch, operation="modifier", action=Action.ROUTE.value)
                self.assertEqual(json.loads(fields["chemin"]), ["W1", "W2"])
                edited = post(app, "/ordres", fields)
                self.assertEqual(edited["status"], "303 See Other")
                self.assertIn("Aperçu périmé", browse(app, edited["headers"]["Location"])["body"])
                self.assertEqual(drafts.read(ACCOUNT_A, A).orders, (replace(previous.orders[0], path=("W1", "W2")),))
                self.assertIsNone(game.receipt(ACCOUNT_A, 4))
                deposit, _ = deposit_form(app, ACCOUNT_A)
                self.assertEqual(post(app, "/depot", deposit, account=ACCOUNT_B)["status"], "404 Not Found")
                accepted = post(app, "/depot", deposit)
                self.assertEqual(accepted["status"], "303 See Other")
                self.assertIn("<dt>Nombre d’ordres</dt><dd>1</dd>", browse(app, accepted["headers"]["Location"])["body"])
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                game.publish(4)
                self.assertEqual(game.report(ACCOUNT_A).knowledge.own_fleets[0].world, "W2")
                self.assertNotIn("W2", {world.id for world in game.report(ACCOUNT_B).knowledge.worlds})

    def test_get_and_post_share_neutral_refusal_and_use_only_published_dep(self):
        published = replace(A, worlds=(replace(A.worlds[0], details=WorldDetails("A", 10, 10, 10, 10, 0, 0, 0)),
                                       replace(A.worlds[1], links=("A0", "W2", "TN")), A.worlds[2],
                                       replace(A.worlds[3], seen_turn=3, links=("W2", "W4")), WorldIntel("W4"),
                                       BlackHoleIntel("TN", 3)))
        source = GamePublication(MEMBERS, (PublishedReport(published), PublishedReport(B)))
        with TemporaryDirectory() as folder:
            store = DurableDraftStore.create(Path(folder) / "draft.sqlite3")
            app = create_app(source, profile=RESEARCH_PROFILE, drafts=store)
            page = browse(app, "/ordres?rapport=3&monde=A0")["body"]
            research, _ = get_form(page, operation="ajouter", action=Action.RESEARCH_DEP.value)
            self.assertEqual(post(app, "/ordres", dict(research, quantite=7))["status"], "303 See Other")
            current = store.read(ACCOUNT_A, published)
            fields = dict(operation="ajouter", rapport=3, revision=current.revision, jeton=current.token,
                          action=Action.ROUTE.value, sujet="FA")
            expected = browse(app, "/ordres?monde=jamais-connu")
            self.assertEqual(expected["status"], "404 Not Found")
            for path in (("W1", "EXCLUSIF_A"), ("W1", "inconnu"), ("W1", "W3"), ("W1", "TN"),
                         ("A0", "W1"), ("W1", "W2", "W3", "W4")):
                with self.subTest(path=path):
                    self.assertEqual(browse(app, route_url(path)), expected)
                    self.assertEqual(post(app, "/ordres", dict(fields, chemin=json.dumps(path))), expected)
            for bad in ("\"W1\"", '{"0":"W1","1":"W2"}', '["W1",4]', "[", '["W1"]'):
                with self.subTest(payload=bad):
                    self.assertEqual(post(app, "/ordres", dict(fields, chemin=bad)), expected)
            self.assertEqual(post(app, "/ordres", dict(fields, chemin='["W1","W2"]', cible="W2")), expected)
            self.assertEqual(browse(app, route_url(("W1",), fleet="FB")), expected)
            self.assertEqual(browse(app, route_url(("W1",), monde="W2")), expected)
            self.assertEqual(browse(app, route_url(("W1",), rapport=2)), expected)
            self.assertEqual(post(app, "/ordres", dict(fields, chemin='["W1","W2"]', rapport=2)), expected)
            self.assertEqual(store.read(ACCOUNT_A, published), current)

    def test_preview_does_not_depend_on_an_unpublished_protection(self):
        def rendered(state):
            reports = (PublishedReport(A), PublishedReport(B))
            game = GameTurns(MEMBERS, reports, clock=lambda: H - TICK, mode=Mode.AUTOMATED)
            game.open(state, H)
            app = create_app(game, enable_submissions=True, clock=lambda: H - TICK)
            self.assertEqual(browse(app, "/ordres?monde=A0")["status"], "200 OK")
            page = browse(app, route_url(("W1", "W2", "W3")))["body"]
            line, _ = get_form(page, operation="ajouter", action=Action.ROUTE.value)
            saved = post(app, "/ordres", line)
            preview, _ = get_form(browse(app, saved["headers"]["Location"])["body"], operation="apercu")
            calculate = post(app, "/ordres", preview)
            body = browse(app, calculate["headers"]["Location"])["body"]
            self.assertIsNone(game.receipt(ACCOUNT_A, 4))
            self.assertNotIn("EXCLUSIF_A", body)
            return sub(r'name="jeton" value="[^"]+"', 'name="jeton" value="fictif"', body)

        self.assertEqual(rendered(STATE), rendered(replace_world(STATE, "W2", vp=1)))

    def test_legacy_profile_and_existing_five_field_draft_remain_unchanged(self):
        source = GamePublication(MEMBERS, (PublishedReport(A), PublishedReport(B)))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "ancien.sqlite3"
            store = DurableDraftStore.create(path)
            start = store.read(ACCOUNT_A, A)
            old = '[["o001","deplacer","FA","W1",null]]'
            with sqlite3.connect(path) as db:
                db.execute("UPDATE nebula_drafts SET revision=1, next_id=2, orders=?", (old,))
            store = DurableDraftStore.reopen(path)
            original = store.read(ACCOUNT_A, A)
            self.assertEqual(original.orders, (Order("o001", "A", Action.MOVE, "FA", "W1"),))
            app = create_app(source, profile=DUEL_PROFILE, drafts=store)
            page = browse(app, "/ordres?monde=A0")["body"]
            self.assertIn("Déplacer FA de A0 vers W1", page)
            self.assertNotIn("Préparer un itinéraire", page)
            self.assertEqual(browse(app, route_url(("W1", "W2")))["status"], "404 Not Found")
            rejected = post(app, "/ordres", dict(rapport=3, jeton=start.token, revision=1, operation="ajouter",
                                                  action=Action.ROUTE.value, sujet="FA", chemin='["W1","W2"]'))
            self.assertEqual(rejected["status"], "404 Not Found")
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT orders FROM nebula_drafts").fetchone()[0], old)
                self.assertEqual(db.execute("SELECT version FROM nebula_draft_format").fetchone(), (1,))

            modern = create_app(source, profile=ROUTE_PROFILE, drafts=store)
            page = browse(modern, route_url(("W1", "W2")))["body"]
            route, _ = get_form(page, operation="ajouter", action=Action.ROUTE.value)
            self.assertEqual(post(modern, "/ordres", route)["status"], "303 See Other")
            mixed = DurableDraftStore.reopen(path).read(ACCOUNT_A, A)
            self.assertEqual(mixed.orders, (*original.orders,
                                           RouteOrder("o002", "A", Action.ROUTE, "FA", path=("W1", "W2"))))
            with sqlite3.connect(path) as db:
                fields = json.loads(db.execute("SELECT orders FROM nebula_drafts").fetchone()[0])
                self.assertEqual(fields, [*json.loads(old), ["o002", Action.ROUTE.value, "FA", None, None, ["W1", "W2"]]])
