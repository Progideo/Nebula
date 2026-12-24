"""Formulaires WSGI, vue publiée et dépôt séparé sur SQLite fictive."""

from dataclasses import replace
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, INDUSTRY_PROFILE, ORDINARY_PILOT_PROFILE, POPULATION_PROFILE
from nebula.drafts import DraftStore
from nebula.durable import DurableGame
from nebula.publication import PublishedReport
from nebula.runner import Progress, run_due
from nebula.turns import Mode
from nebula.web import create_app
from test_industry_turn import STATE, revise_view
from test_pilot_end_to_end import deposit_form, get_form, request
from test_research_turn import A, B, MEMBERS, record
from test_route_turn import replace_world
from test_turns import H, TICK


ACCOUNT_A, ACCOUNT_B = "compte-A", "compte-B"
NEW = (Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY, Action.RAISE_POPULATION_CAP)


class IndustryPopulationWeb(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "jeu.sqlite3"
        self.now = H - TICK
        self.clock = lambda: self.now
        self.state = replace_world(STATE, "A0", vi=4)

    def setup_app(self, state=None, own_role=True, *, name="jeu", stale=None):
        state = state or self.state
        a = revise_view(A, state, "empereur" if own_role else None)
        if stale:
            a = replace(a, worlds=tuple(replace(w, seen_turn=a.turn - 1) if w.id == stale else w for w in a.worlds))
        b = revise_view(B, state, "antiquaire" if own_role else None)
        reports = (PublishedReport(a), PublishedReport(b))
        game = DurableGame.create(self.path.with_name(name + ".sqlite3"), MEMBERS, reports, clock=self.clock,
                                  mode=Mode.AUTOMATED, first_turn=(state, H))
        self.addCleanup(game.close_connection)
        store = DraftStore()
        app = create_app(game, drafts=store, clock=self.clock, enable_submissions=True)
        return game, app, store

    def page(self, app, path="/ordres?monde=A0", account=ACCOUNT_A):
        status, _, page = request(app, path, account)
        self.assertEqual(status, "200 OK", page)
        return page

    def add_fields(self, app, action, world="A0", account=ACCOUNT_A):
        return get_form(self.page(app, "/ordres?monde=" + world, account),
                        operation="ajouter", action=action.value)

    def post(self, app, fields, *, path="/ordres", account=ACCOUNT_A, expect="303 See Other"):
        status, headers, page = request(app, path, account, fields)
        self.assertEqual(status, expect, page)
        return headers.get("Location"), page

    def add(self, app, action, amount, *, world="A0"):
        fields, _ = self.add_fields(app, action, world)
        return self.post(app, dict(fields, quantite=str(amount)))[0]

    def calculate(self, app):
        fields, _ = get_form(self.page(app), operation="apercu")
        self.post(app, fields)
        return self.page(app)

    def deposit(self, app, expect="303 See Other"):
        fields, _ = deposit_form(app, ACCOUNT_A)
        return self.post(app, fields, path="/depot", expect=expect)

    def test_industry_draft_edit_preview_then_submit_and_publish(self):
        game, app, store = self.setup_app()
        self.assertIn("Préparer un ordre", self.page(app, "/rapport?monde=A0"))
        initial = self.page(app)
        self.assertNotIn(f'value="{Action.RAISE_POPULATION_CAP.value}"', initial)
        for action, phase in zip(NEW[:2], ("6", "7")):
            fields, html = self.add_fields(app, action)
            self.assertEqual(fields["sujet"], "A0")
            self.assertIn("Nombre d’industries", html)
            self.assertIn(f"Phase {phase}", html)
            self.assertNotIn('name="cible"', html)
            self.assertRegex(html, r'name="quantite".*min="1".*required')
            for forged in (
                dict(fields), dict(fields, quantite=""), dict(fields, quantite="0"),
                dict(fields, quantite="-1"), dict(fields, quantite="1.5"), dict(fields, quantite="1", cible=""),
                dict(fields, quantite="1", cible="A0"), dict(fields, quantite="1", sujet="W1"),
                dict(fields, quantite="1", sujet="inconnu"), dict(fields, quantite="1", joueur="A"),
            ):
                self.post(app, forged, expect="404 Not Found")
            self.post(app, dict(fields, quantite="1"), account=ACCOUNT_B, expect="404 Not Found")
        self.assertEqual(store.read(ACCOUNT_A, game.report(ACCOUNT_A).knowledge).revision, 0)

        self.add(app, Action.BUILD_INDUSTRY, 8)
        self.add(app, Action.CONVERT_VI_TO_INDUSTRY, 2)
        blocked = self.calculate(app)
        self.assertIn("Aperçu bloqué", blocked)
        self.assertIn("Ressources connues insuffisantes pour les ordres de production de ce monde.", blocked)
        self.assertIn("Pas assez de VI", blocked)
        _, refused = self.deposit(app, "422 Unprocessable Entity")
        self.assertIn("Dépôt refusé", refused)
        self.assertIsNone(game.receipt(ACCOUNT_A, 4))

        for row, action in zip(("o001", "o002"), NEW[:2]):
            fields, html = get_form(self.page(app, "/ordres?modifier=" + row), operation="modifier", action=action.value)
            self.assertNotIn('name="cible"', html)
            self.post(app, dict(fields, quantite="1"))
        self.assertIn("Aperçu périmé", self.page(app))
        prepared = self.calculate(app)
        self.assertIn("Aperçu non officiel", prepared)
        self.assertIn("4 unités de production (UP)", prepared)
        self.assertIn("4 VI", prepared)
        self.assertIn("phase 7", prepared)
        self.assertNotIn("Ordre indisponible d’après ce rapport.", prepared)
        self.assertEqual(prepared.count('data-monde="A0"'), 1)
        self.assertIsNone(game.receipt(ACCOUNT_A, 4))
        self.assertNotIn("sur A0", self.page(app, "/ordres", ACCOUNT_B))
        location, _ = self.deposit(app)
        self.assertEqual(game.receipt(ACCOUNT_A, 4).order_count, 2)
        self.assertIn("Ce reçu confirme un dépôt, pas la réussite des ordres.", self.page(app, location))
        self.now = H
        self.assertEqual(run_due(game, 4, {}), Progress.PUBLISHED)
        with DurableGame.reopen(self.path, clock=self.clock) as reopened:
            report = reopened.report(ACCOUNT_A)
            world = record(report.knowledge.worlds, "A0").details
            self.assertEqual((world.industries, world.mp, world.vi), (32, 26, 0))
            self.assertEqual(tuple(o.phase for o in report.orders), ("6", "7"))
            self.assertEqual(reopened.report(ACCOUNT_B).orders, ())

    def test_population_allows_known_positive_raise_then_emigration(self):
        state = replace_world(replace(self.state, profile=POPULATION_PROFILE), "W1", owner="A", industries=2, mp=2)
        game, app, _ = self.setup_app(state)
        for action in NEW:
            self.add_fields(app, action)
        cap, html = self.add_fields(app, Action.RAISE_POPULATION_CAP, "W1")
        self.assertIn("Places à ajouter", html)
        self.assertIn("Phase 4", html)
        self.assertNotIn('name="cible"', html)
        self.post(app, dict(cap, quantite="2", cible="W1"), expect="404 Not Found")
        self.post(app, dict(cap, quantite="2"))
        move, html = self.add_fields(app, Action.EMIGRATE)
        self.assertIn('value="W1"', html)
        self.post(app, dict(move, cible="W1", quantite="2"))
        prepared = self.calculate(app)
        self.assertIn('data-monde="A0"', prepared)
        self.assertIn('data-monde="W1"', prepared)
        self.assertIn("phase 4", prepared)
        self.assertIn("phase 5", prepared)
        self.assertNotIn("Aperçu bloqué", prepared)
        self.assertIsNone(game.receipt(ACCOUNT_A, 4))
        self.deposit(app)
        self.assertEqual(game.receipt(ACCOUNT_A, 4).order_count, 2)
        self.now = H
        self.assertEqual(run_due(game, 4, {}), Progress.PUBLISHED)
        with DurableGame.reopen(self.path, clock=self.clock) as reopened:
            report = reopened.report(ACCOUNT_A)
            target = record(report.knowledge.worlds, "W1").details
            self.assertEqual((target.population, target.cap, target.mp), (12, 12, 0))
            self.assertEqual(tuple(o.phase for o in report.orders), ("4", "5"))

    def test_stale_ownership_is_not_access_and_mortality_budget_stays_conditional(self):
        state = replace_world(replace(self.state, profile=POPULATION_PROFILE), "W1", owner="A", industries=2, mp=2)
        state = replace_world(state, "A0", population=10, cap=7)
        game, app, _ = self.setup_app(state, stale="W1")
        stale = self.page(app, "/ordres?monde=W1")
        owner_fields, _ = self.add_fields(app, Action.RAISE_POPULATION_CAP)
        for action in NEW:
            self.assertNotIn(f'value="{action.value}"', stale)
            self.post(app, dict(owner_fields, action=action.value, sujet="W1", quantite="1"), expect="404 Not Found")
        self.post(app, dict(owner_fields, rapport="2", quantite="1"), expect="404 Not Found")
        self.post(app, dict(owner_fields, quantite="8"))
        prepared = self.calculate(app)
        self.assertIn("Les pertes possibles à l’ouverture peuvent réduire le budget de production.", prepared)
        self.assertIn("L’aperçu ne prédit ni résultat officiel, ni rencontre, ni tirage.", prepared)
        self.assertNotIn("Aperçu bloqué", prepared)
        self.assertIsNone(game.receipt(ACCOUNT_A, 4))

    def test_unpublished_class_and_hidden_variants_do_not_change_preview(self):
        state = replace(self.state, profile=POPULATION_PROFILE)
        secret = replace_world(state, "B0", mp=430912, vi=867)
        secret = replace(secret, players=(state.players[0], replace(state.players[1], role="empereur", car_credit=2)))
        excerpts = []
        for name, scenario in (("base", state), ("variante", secret)):
            game, app, _ = self.setup_app(scenario, own_role=False, name=name)
            self.add(app, Action.BUILD_INDUSTRY, 1)
            self.add(app, Action.CONVERT_VI_TO_INDUSTRY, 1)
            prepared = self.calculate(app)
            self.assertNotIn("classe ne figure pas dans le rapport", prepared)  # La fiche du joueur la donne (NBL-D378).
            self.assertNotIn("4 unités de production (UP)", prepared)
            self.assertNotIn("4 VI", prepared)
            self.assertNotIn("430912", prepared)
            self.assertNotIn("867", prepared)
            self.assertIsNone(game.receipt(ACCOUNT_A, 4))
            excerpts.append(re.sub(r'(name="jeton" value=")[^"]+', r'\1JETON', prepared))
        self.assertEqual(*excerpts)

    def test_pilot_v2_does_not_gain_the_new_forms_or_accept_them_by_post(self):
        state = replace(self.state, profile=ORDINARY_PILOT_PROFILE)
        game, app, store = self.setup_app(state)
        current = self.page(app)
        baseline, _ = self.add_fields(app, Action.BUILD_VI)
        self.assertIn(f'value="{Action.RESEARCH_DEP.value}"', current)
        for action in NEW:
            self.assertNotIn(f'value="{action.value}"', current)
            self.post(app, dict(baseline, action=action.value, quantite="1"), expect="404 Not Found")
        self.assertEqual(store.read(ACCOUNT_A, game.report(ACCOUNT_A).knowledge).orders, ())
        self.assertIsNone(game.receipt(ACCOUNT_A, 4))
