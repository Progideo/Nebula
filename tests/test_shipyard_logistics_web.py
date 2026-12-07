import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from nebula.coloniser import Action, SHIPYARD_PROFILE
from nebula.drafts import DraftStore
from nebula.durable import DurableGame
from nebula.publication import PublishedReport
from nebula.runner import Progress, run_due
from nebula.turns import Mode
from nebula.web import create_app
from test_mp_logistics import STATE, VIEW_A, VIEW_B
from test_pilot_end_to_end import get_form, request
from test_research_turn import A as A_RESEARCH, B as B_RESEARCH, STATE as RESEARCH_STATE
from test_turns import H, TICK


class ShipyardLogisticsWeb(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "jeu.sqlite"
        self.now = H - TICK
        self.store = DraftStore()

    def setup_app(self, profile=STATE.profile):
        reports = tuple(PublishedReport(k) for k in (VIEW_A, VIEW_B))
        game = DurableGame.create(self.path, {"compte-a": "A", "compte-b": "B"}, reports,
                                  clock=lambda: self.now, mode=Mode.AUTOMATED)
        self.addCleanup(game.close_connection)
        game.open(replace(STATE, profile=profile), H)
        return game, create_app(game, drafts=self.store, clock=lambda: self.now, enable_submissions=True)

    def form(self, app, alias, world, action):
        page = request(app, f"/ordres?monde={world}", alias)[2]
        return get_form(page, operation="ajouter", action=action.value)

    def test_named_forms_group_orders_then_submit_real_phase_operations(self):
        game, app = self.setup_app()
        a, b = "compte-a", "compte-b"
        c, ff = self.form(app, a, "A0", Action.BUILD_VT)
        self.assertIn('value="FC"', ff)
        for unavailable in ('value="FA"', 'value="FB"'):
            self.assertNotIn(unavailable, ff)
        for denied in ("FA", "FB", "hors-rapport"):
            self.assertEqual(request(app, "/ordres", a, dict(c, cible=denied, quantite="1"))[0], "404 Not Found")
        self.assertEqual(request(app, "/ordres", a, dict(c, cible="FC", quantite="1"))[0], "303 See Other")
        c2, _ = self.form(app, a, "A0", Action.BUILD_VP)
        self.assertEqual(request(app, "/ordres", a, dict(c2, quantite="1"))[0], "303 See Other")
        u, _ = self.form(app, a, "B0", Action.UNLOAD_MP)
        self.assertEqual(request(app, "/ordres", a, dict(u, quantite=""))[0], "303 See Other")
        self.assertNotIn('value="charger_mp"', request(app, "/ordres?monde=B0", a)[2])
        self.assertEqual(request(app, "/ordres", a, dict(u, action="charger_mp"))[0], "404 Not Found")
        load, field = self.form(app, b, "B0", Action.LOAD_MP)
        self.assertIn("Quantité de MP (facultative)", field)
        self.assertEqual(request(app, "/ordres", b, dict(load, quantite="0"))[0], "404 Not Found")
        self.assertEqual(request(app, "/ordres", b, dict(load, quantite=""))[0], "303 See Other")
        move, _ = self.form(app, b, "B0", Action.MOVE)
        self.assertEqual(request(app, "/ordres", b, dict(move, cible="N"))[0], "303 See Other")

        for account, expected_count in ((a, 3), (b, 2)):
            p, _ = get_form(request(app, "/ordres", account)[2], operation="apercu")
            self.assertEqual(request(app, "/ordres", account, p)[0], "303 See Other")
            page = request(app, "/ordres", account)[2]
            self.assertIn("Aperçu non officiel", page)
            self.assertNotIn("Aperçu bloqué", page)
            deposit, _ = get_form(request(app, "/depot", account)[2])
            self.assertEqual(request(app, "/depot", account, deposit)[0], "303 See Other")
            self.assertEqual(game.receipt(account, 4).order_count, expected_count)
        a_page = request(app, "/ordres", a)[2]
        self.assertIn('data-monde="A0"', a_page)
        self.assertIn('data-monde="B0"', a_page)
        self.assertIn("sur la flotte FC", a_page)
        self.assertIn("Quantité maximale", a_page)
        self.assertEqual(request(app, "/rapport?tour=4", a)[0], "404 Not Found")
        self.now = H
        self.assertEqual(run_due(game, 4, {}), Progress.PUBLISHED)
        self.assertEqual(tuple(o.phase for o in game.report(a).orders), ("3", "3", "8"))
        self.assertEqual(tuple(o.phase for o in game.report(b).orders), ("13", "14"))

    def test_legacy_profile_does_not_enable_mp_forms_or_accept_hidden_fields(self):
        _, app = self.setup_app(SHIPYARD_PROFILE)
        a = "compte-a"
        page = request(app, "/ordres?monde=B0", a)[2]
        self.assertNotIn('value="decharger_mp"', page)
        straight, _ = self.form(app, a, "B0", Action.MOVE)
        self.assertEqual(request(app, "/ordres", a, dict(straight, action="decharger_mp"))[0], "404 Not Found")
        self.assertEqual(request(app, "/ordres", a, dict(straight, action="rechercher_dep", sujet="A0",
                                                          quantite="10"))[0], "404 Not Found")
        self.assertEqual(request(app, "/ordres", a, dict(straight, cible="N", secret=""))[0], "404 Not Found")
        self.assertEqual(self.store.read(a, VIEW_A).orders, ())

    def test_research_inputs_are_private_and_only_the_published_result_awards_depth(self):
        a, b = "compte-a", "compte-b"
        reports = tuple(PublishedReport(k) for k in (A_RESEARCH, B_RESEARCH))
        with DurableGame.create(self.path, {a: "A", b: "B"}, reports, clock=lambda: self.now,
                                mode=Mode.AUTOMATED, first_turn=(RESEARCH_STATE, H)) as game:
            app = create_app(game, clock=lambda: self.now, enable_submissions=True)
            for action in (Action.RESEARCH_DEP, Action.RESEARCH_CAR):
                fields, html = self.form(app, a, "A0", action)
                self.assertIn("Unités de production à investir", html)
                self.assertEqual(request(app, "/ordres", a, dict(fields, quantite=""))[0], "404 Not Found")
                self.assertEqual(request(app, "/ordres", a, dict(fields, sujet="B0", quantite="10"))[0], "404 Not Found")
                self.assertEqual(request(app, "/ordres", a, dict(fields, quantite="10"))[0], "303 See Other")
            fields, _ = get_form(request(app, "/ordres", a)[2], operation="apercu")
            self.assertEqual(request(app, "/ordres", a, fields)[0], "303 See Other")
            page = request(app, "/ordres", a)[2]
            self.assertIn('data-monde="A0"', page)
            self.assertIn("Le crédit déjà acquis ne figure pas dans le rapport.", page)
            self.assertNotIn("Ordre indisponible d’après ce rapport.", page)
            self.assertIn("Le crédit déjà acquis et le plafond DEP seront vérifiés en résolution.", page)
            self.assertNotIn("sera acquis", page)
            self.assertNotIn("Rechercher le déplacement (DEP) sur A0", request(app, "/ordres", b)[2])
            self.assertEqual(game.report(a).knowledge.dep, 3)
            deposit, _ = get_form(request(app, "/depot", a)[2])
            self.assertEqual(request(app, "/depot", a, deposit)[0], "303 See Other")
            self.now = H
            self.assertEqual(run_due(game, 4, {}), Progress.PUBLISHED)
            self.assertEqual(game.report(a).knowledge.dep, 4)
            self.assertEqual(game.report(b).knowledge.dep, 3)
            self.assertEqual(game.report(b).orders, ())
