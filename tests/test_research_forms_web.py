"""Recette des formulaires de recherche sur un service SQLite temporaire."""

from dataclasses import replace
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, ORDINARY_PILOT_PROFILE
from nebula.drafts import DraftStore
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet, OwnFleet, TotalFleet
from nebula.local_pilot import next_snapshot
from nebula.publication import PublishedReport
from nebula.runner import Progress, run_due
from nebula.turns import Mode
from nebula.web import create_app
from test_combat_research_turn import A_REPORT as COMBAT_A, B_REPORT as COMBAT_B, STATE as COMBAT
from test_combat_tour import FIRE_B
from test_pilot_end_to_end import get_form, request
from test_research_turn import MEMBERS, STATE as LEGACY, record
from test_observation_research_turn import A_REPORT as RADAR_A, B_REPORT as RADAR_B, STATE as RADAR
from test_turns import H, TICK


A, B = "compte-A", "compte-B"
ACTIONS = (Action.RESEARCH_ATT, Action.RESEARCH_DEF, Action.RESEARCH_RAD, Action.RESEARCH_ALI)
NEW = {
    Action.RESEARCH_ATT: "Rechercher l’attaque (ATT)",
    Action.RESEARCH_DEF: "Rechercher la défense (DEF)",
    Action.RESEARCH_RAD: "Rechercher le radar (RAD)",
    Action.RESEARCH_ALI: "Étudier les civilisations (ALI)",
}


class ResearchFormsWeb(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.now = H - TICK
        self.clock = lambda: self.now

    def setup_app(self, state, a, b, *, name="fictive", public_foreign=((), ())):
        path = self.folder / (name + ".sqlite3")
        initial = tuple(PublishedReport(v, f) for v, f in zip((a, b), public_foreign))
        game = DurableGame.create(path, MEMBERS, initial, clock=self.clock,
                                  mode=Mode.AUTOMATED, first_turn=(state, H))
        self.addCleanup(game.close_connection)
        store = DraftStore()
        return game, create_app(game, clock=self.clock, drafts=store, enable_submissions=True), store

    def page(self, app, path="/ordres?monde=A0", account=A):
        status, _, page = request(app, path, account)
        self.assertEqual(status, "200 OK", page)
        return page

    def post(self, app, form, *, path="/ordres", account=A, expect="303 See Other"):
        status, headers, page = request(app, path, account, form)
        self.assertEqual(status, expect, page)
        return headers.get("Location"), page

    def order_form(self, app, action):
        return get_form(self.page(app), operation="ajouter", action=action.value)

    def add(self, app, action, amount):
        fields, html = self.order_form(app, action)
        self.assertIn(NEW[action], html)
        self.assertIn("Unités de production à investir", html)
        self.assertIn("Phase 3", html)
        self.assertNotIn('name="cible"', html)
        self.assertRegex(html, r'name="quantite".*min="1".*step="1".*required')
        location, _ = self.post(app, dict(fields, quantite=str(amount)))
        self.assertEqual(location, "/ordres?rapport=3&monde=A0")

    def calculate(self, app):
        fields, _ = get_form(self.page(app), operation="apercu")
        self.post(app, fields)
        return self.page(app)

    def deposit(self, app):
        fields, _ = get_form(self.page(app, "/depot"))
        location, _ = self.post(app, fields, path="/depot")
        return self.page(app, location)

    def test_att_def_draft_preview_deposit_and_resolution(self):
        a = replace(COMBAT_A, own_fleets=(OwnFleet("FA", "A0", 20, 0, 0),))
        b = replace(COMBAT_B, own_fleets=(OwnFleet("FB", "A0", 20, 0, 0),))
        seen = ((DetailedFleet("FB", "B", "A0", 20, 0),), (TotalFleet("FA", "A", "A0", 20),))
        game, app, _ = self.setup_app(COMBAT, a, b, public_foreign=seen)
        self.assertIn("Préparer un ordre", self.page(app, "/rapport?monde=A0"))
        self.add(app, Action.RESEARCH_ATT, 5)
        self.add(app, Action.RESEARCH_DEF, 10)
        prepared = self.calculate(app)
        self.assertIn("Aperçu non officiel", prepared)
        self.assertIn("Le crédit ATT", prepared)
        self.assertIn("Le crédit DEF", prepared)
        self.assertIn("Le crédit déjà acquis ne figure pas dans le rapport.", prepared)
        self.assertNotIn("Aperçu bloqué", prepared)
        self.assertEqual(prepared.count('data-monde="A0"'), 1)
        self.assertIsNone(game.receipt(A, 4))
        self.assertIsNone(game.receipt(B, 4))
        fields, html = get_form(self.page(app, "/ordres?modifier=o002"), operation="modifier",
                                action=Action.RESEARCH_DEF.value)
        self.assertNotIn('name="cible"', html)
        self.post(app, dict(fields, quantite="10"))
        self.assertIn("Aperçu périmé", self.page(app))
        self.post(app, dict(fields, quantite="9"), expect="409 Conflict")
        self.assertIn("Le crédit DEF", self.calculate(app))
        self.assertIn("Ce reçu confirme un dépôt, pas la réussite des ordres.", self.deposit(app))
        self.assertEqual(game.receipt(A, 4).order_count, 2)
        self.assertIsNotNone(game.submit(B, 4, (FIRE_B,)).receipt)
        self.assertEqual(game.report(A).knowledge.turn, 3)
        self.now = H
        self.assertEqual(run_due(game, 4, {}), Progress.PUBLISHED)
        with DurableGame.reopen(self.folder / "fictive.sqlite3", clock=self.clock) as db:
            own = db.report(A)
            self.assertEqual(tuple((o.phase, o.applied) for o in own.orders), (("3", True), ("3", True)))
            self.assertEqual(record(own.knowledge.own_fleets, "FA").vc, 11)
            next_player = record(next_snapshot(db, 4, "combat-suite").players, "A")
            self.assertEqual((next_player.att, next_player.defence), (2, 2))
            self.assertEqual(len(db.report(B).orders), 1)

    def test_rad_ali_only_change_the_published_report(self):
        seen = ((TotalFleet("FB", "B", "N", 3),), (TotalFleet("FA", "A", "N", 2),))
        game, app, _ = self.setup_app(RADAR, RADAR_A, RADAR_B, public_foreign=seen)
        self.add(app, Action.RESEARCH_RAD, 15)
        self.add(app, Action.RESEARCH_ALI, 5)
        prepared = self.calculate(app)
        self.assertIn("Le crédit RAD", prepared)
        self.assertIn("Le crédit ALI", prepared)
        self.assertIn("L’aperçu ne prédit ni résultat officiel", prepared)
        self.assertNotIn("2 VC + 1 VT", prepared)
        self.assertNotIn("crédit acquis", self.page(app, "/ordres", B))
        self.assertIsNone(game.receipt(A, 4))

        self.deposit(app)
        self.assertEqual(game.receipt(A, 4).order_count, 2)
        self.assertEqual(game.report(A).foreign_fleets, seen[0])
        self.assertEqual(request(app, "/rapport?tour=4&monde=N", A)[0], "404 Not Found")
        self.now = H
        self.assertEqual(run_due(game, 4, {}), Progress.PUBLISHED)
        with DurableGame.reopen(self.folder / "fictive.sqlite3", clock=self.clock) as db:
            own = db.report(A)
            self.assertEqual(tuple(o.phase for o in own.orders), ("3", "3"))
            self.assertEqual(own.foreign_fleets, (DetailedFleet("FB", "B", "N", 2, 1),))
            self.assertEqual(record(own.knowledge.worlds, "S").coordinates, (2, 3))
            self.assertIsNone(record(own.knowledge.worlds, "S").details)
            self.assertEqual(db.report(B).foreign_fleets, seen[1])
            self.assertEqual(db.report(A, 3).foreign_fleets, seen[0])

    def test_old_profiles_disable_the_right_actions_and_reject_post_forgery(self):
        for name, state, a, b, expected in (
            ("pilote", replace(LEGACY, profile=ORDINARY_PILOT_PROFILE), COMBAT_A, COMBAT_B, ()),
            ("combat", COMBAT, COMBAT_A, COMBAT_B, ACTIONS[:2]),
            ("observation", RADAR, RADAR_A, RADAR_B, ACTIONS),
        ):
            with self.subTest(profile=name):
                game, app, store = self.setup_app(state, a, b, name=name)
                page = self.page(app)
                fields, _ = self.order_form(app, Action.RESEARCH_DEP)
                for action in ACTIONS:
                    if action in expected:
                        self.assertIn(f'value="{action.value}"', page)
                    else:
                        self.assertNotIn(f'value="{action.value}"', page)
                        self.post(app, dict(fields, action=action.value, quantite="1"), expect="404 Not Found")
                self.assertEqual(store.read(A, game.report(A).knowledge).orders, ())
                self.assertIsNone(game.receipt(A, 4))

    def test_stale_report_and_unexpected_parameters_do_not_change_draft(self):
        memory = replace(RADAR_A, worlds=tuple(replace(w, seen_turn=2) if w.id == "A0" else w
                                              for w in RADAR_A.worlds))
        game, app, store = self.setup_app(RADAR, memory, RADAR_B, name="memoire")
        combat, app2, store2 = self.setup_app(RADAR, RADAR_A, RADAR_B, name="courant")
        current, _ = self.order_form(app2, Action.RESEARCH_RAD)
        stale, _ = self.order_form(app, Action.VP_TO_VI)
        for action in ACTIONS:
            self.assertNotIn(f'value="{action.value}"', self.page(app))
            self.post(app, dict(stale, action=action.value, quantite="1"), expect="404 Not Found")
            hidden = dict(current, action=action.value, quantite="1")
            for bad in (
                dict(hidden, rapport="2"), dict(hidden, sujet="N"), dict(hidden, sujet="B0"),
                dict(hidden, action=action.value, sujet="ABSENT"), dict(hidden, quantite=""),
                dict(hidden, quantite="0"), dict(hidden, quantite="-2"), dict(hidden, quantite="1.5"),
                dict(hidden, niveau="1"), dict(hidden, credit="0"), dict(hidden, joueur="A"),
                dict(hidden, cible=""), dict(hidden, cible="A0"),
            ):
                self.post(app2, bad, expect="404 Not Found")
            empty = dict(hidden)
            empty.pop("quantite")
            self.post(app2, empty, expect="404 Not Found")
            self.post(app2, hidden, account=B, expect="404 Not Found")
        self.assertEqual(store.read(A, game.report(A).knowledge).orders, ())
        self.assertEqual(store2.read(A, combat.report(A).knowledge).orders, ())

    def test_hidden_levels_and_credits_cannot_change_draft_or_preview(self):
        advanced = replace(RADAR.players[0], att=2, att_credit=4, defence=4, def_credit=4,
                           rad=2, rad_credit=4, ali=1, ali_credit=4)
        variants = ((RADAR.players[0], "normal"), (advanced, "avance"))
        pages = []
        for player, name in variants:
            state = replace(RADAR, players=(player, RADAR.players[1]))
            game, app, _ = self.setup_app(state, RADAR_A, RADAR_B, name=name)
            for action in ACTIONS:
                self.add(app, action, 1)
            self.assertIsNone(game.receipt(A, 4))
            page = self.calculate(app)
            pages.append(re.sub(r'(name="jeton" value=")[^"]+', r'\1JETON', page))
            for secret in ("att_credit", "def_credit", "rad_credit", "ali_credit", "niveau acquis", "niveau garanti"):
                self.assertNotIn(secret, page)
        self.assertEqual(*pages)
