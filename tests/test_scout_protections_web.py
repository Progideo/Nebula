"""Brouillon de sondage et de tir au sol, avec publication SQLite."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, BLOCKADE_PROFILE
from nebula.durable import DurableGame
from nebula.knowledge import BlackHoleIntel
from nebula.publication import PublishedReport
from nebula.runner import Progress, run_due
from nebula.turns import Mode
from nebula.web import create_app
from test_pilot_end_to_end import deposit_form, get_form, options, request
from test_probe_surplus_turn import A as PROBE_A, B_REPORT as PROBE_B, STATE as PROBE
from test_protection_fire_turn import A_REPORT, B_REPORT, STATE as PROTECTION, view
from test_research_turn import MEMBERS, record
from test_turns import H, TICK


A, B = "compte-A", "compte-B"


class ScoutAndProtectionFormsTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.now = H - TICK
        self.clock = lambda: self.now

    def start(self, state, a, b, name="jeu"):
        file = self.home / (name + ".sqlite3")
        game = DurableGame.create(file, MEMBERS, (PublishedReport(a), PublishedReport(b)), clock=self.clock,
                                  mode=Mode.AUTOMATED, first_turn=(state, H))
        self.addCleanup(game.close_connection)
        return game, create_app(game, clock=self.clock, enable_submissions=True)

    def page(self, app, route, account=A):
        status, _, body = request(app, route, account)
        self.assertEqual(status, "200 OK", body)
        return body

    def post(self, app, fields, route="/ordres", status="303 See Other"):
        actual, headers, body = request(app, route, A, fields)
        self.assertEqual(actual, status, body)
        return headers.get("Location")

    def deposit(self, game, app):
        self.assertIsNone(game.receipt(A, 4))
        fields, _ = deposit_form(app, A)
        self.post(app, fields, "/depot")
        self.assertEqual(game.receipt(A, 4).order_count, 1)
        self.now = H
        self.assertEqual(run_due(game, 4, seed="cc" * 32), Progress.PUBLISHED)

    def test_probe_uses_owned_fleet_current_links_and_publishes_private_surplus(self):
        game, app = self.start(PROBE, PROBE_A, PROBE_B)
        fields, html = get_form(self.page(app, "/ordres?monde=A0"), operation="ajouter", action=Action.PROBE_VC.value)
        self.assertEqual(fields["sujet"], "SONDE")
        self.assertEqual(options(html, "cible"), ["H", "N"])
        self.assertIn("Monde à sonder", html)
        self.post(app, dict(fields, cible="X"), status="404 Not Found")
        self.post(app, dict(fields, cible="H", quantite="1"), status="404 Not Found")
        self.assertEqual(self.post(app, dict(fields, cible="H")), "/ordres?rapport=3&monde=A0")
        report = self.page(app, "/ordres?monde=A0")
        self.assertIn("Sonder H avec SONDE", report)
        self.assertIn("La place restante sera vérifiée après la perte du VC.", report)
        preview_fields, _ = get_form(report, operation="apercu")
        self.post(app, preview_fields)
        self.assertIn("Un VC est consommé à la phase 2", self.page(app, "/ordres?monde=A0"))
        self.assertNotIsInstance(record(game.report(A).knowledge.worlds, "H"), BlackHoleIntel)
        self.deposit(game, app)
        self.assertIsInstance(record(game.report(A).knowledge.worlds, "H"), BlackHoleIntel)
        self.assertEqual(record(game.report(A).knowledge.own_fleets, "SONDE").cargo_mp, 3)
        self.assertFalse(game.report(B).orders)
        self.assertNotIn("H", {w.id for w in game.report(B).knowledge.worlds})

    def test_protection_form_has_no_target_parameter_and_only_damages_protections(self):
        game, app = self.start(PROTECTION, view(A_REPORT), view(B_REPORT))
        page = self.page(app, "/ordres?monde=B0")
        fields, html = get_form(page, operation="ajouter", action=Action.FIRE_PROTECTIONS.value)
        self.assertEqual(fields["sujet"], "FA")
        self.assertNotIn('name="cible"', html)
        self.assertNotIn('name="quantite"', html)
        self.assertNotIn('value="tir_protections"', self.page(app, "/ordres?monde=B0", B))
        self.post(app, dict(fields, cible="B0"), status="404 Not Found")
        self.post(app, dict(fields, sujet="FB"), status="404 Not Found")
        self.post(app, fields)
        preview_fields, _ = get_form(self.page(app, "/ordres?monde=B0"), operation="apercu")
        self.post(app, preview_fields)
        before = record(game.report(A).knowledge.worlds, "B0").details
        self.assertIn("Orbite et protections à vérifier à la phase 14.", self.page(app, "/ordres?monde=B0"))
        self.deposit(game, app)
        after = record(game.report(A).knowledge.worlds, "B0").details
        self.assertEqual(after, replace(before, vi=3))

    def test_expired_observation_and_unsupported_profiles_do_not_offer_protections(self):
        current = view(A_REPORT)
        scenarios = (
            (PROTECTION, replace(current, worlds=tuple(replace(w, seen_turn=2) if w.id == "B0" else w
                                                       for w in current.worlds))),
            (replace(PROTECTION, profile=BLOCKADE_PROFILE), current),
        )
        for n, (state, a) in enumerate(scenarios):
            game, app = self.start(state, a, view(B_REPORT), name=str(n))
            page = self.page(app, "/ordres?monde=B0")
            self.assertNotIn('value="tir_protections"', page)
            fields, _ = get_form(page, operation="apercu")
            self.post(app, dict(fields, operation="ajouter", sujet="FA", action=Action.FIRE_PROTECTIONS.value),
                      status="404 Not Found")
            self.assertIsNone(game.receipt(A, 4))
