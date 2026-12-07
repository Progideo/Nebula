"""Les tirs du brouillon ne lisent que les rapports déjà publiés."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, Profile
from nebula.drafts import DraftStore
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet, TotalFleet
from nebula.turns import Mode
from nebula.web import create_app
from test_combat_chains_turn import STATE, own_report
from test_pilot_end_to_end import get_form, options, request
from test_turns import H, TICK


class CombatFormsWebTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.now = H - TICK
        self.store = DraftStore()

    def app(self, reports=None, *, db="jeu", store=None, runtime=True):
        reports = reports or tuple(own_report(p) for p in "ABC")
        clock = lambda: self.now
        game = DurableGame.create(self.path / (db + ".sqlite"), dict(zip("abc", "ABC")), reports,
                                  clock=clock, mode=Mode.AUTOMATED,
                                  first_turn=(STATE, H) if runtime else None)
        self.addCleanup(game.close_connection)
        app = create_app(game, enable_submissions=runtime, clock=clock, drafts=store or self.store,
                         profile=None if runtime else Profile())
        return game, app

    def page(self, app, path="/ordres?monde=N", account="a"):
        status, _, page = request(app, path, account)
        self.assertEqual(status, "200 OK")
        return page

    def order(self, app, target, *, account="a", action=Action.FIRE, path="/ordres?monde=N", operation="ajouter"):
        fields, form = get_form(self.page(app, path, account), operation=operation, action=action.value)
        self.assertIn("Flotte visée", form)
        self.assertNotIn('name="quantite"', form)
        self.assertIn("Phase 14", form)
        result = request(app, "/ordres", account, dict(fields, cible=target))
        self.assertEqual(result[0], "303 See Other")
        self.assertEqual(result[1]["Location"], "/ordres?rapport=3&monde=N")
        return result[1]["Location"]

    def calculate(self, app, account="a"):
        fields, _ = get_form(self.page(app, account=account), operation="apercu")
        self.assertEqual(request(app, "/ordres", account, fields)[0], "303 See Other")
        return self.page(app, "/ordres?monde=N#apercu", account)

    def test_three_tirs_groupes_par_monde_en_brouillon_et_appliques_apres_depot(self):
        game, app = self.app()
        for account, target in (("a", "FB"), ("b", "FC"), ("c", "FA")):
            page = self.page(app, self.order(app, target, account=account), account)
            self.assertIn('class="order-group" data-monde="N"', page)
            self.assertIn(" vise " + target, page)
            self.assertIsNone(game.receipt(account, 4))
        preview = self.calculate(app)
        self.assertIn("Les pertes éventuelles ne sont pas calculées", preview)
        self.assertNotIn("FC vise", preview)
        self.assertIsNone(game.receipt("a", 4))
        for account in "abc":
            fields, _ = get_form(self.page(app, "/depot", account))
            self.assertEqual(request(app, "/depot", account, fields)[0], "303 See Other")
            self.assertEqual(game.receipt(account, 4).order_count, 1)
        self.now = H
        game.close(4)
        game.prepare_draws(4, {})
        game.resolve(4)
        self.assertEqual(game.report("a").knowledge.turn, 3)
        game.publish(4)
        self.assertEqual(tuple(game.report(p).knowledge.own_fleets[0].vc for p in "abc"), (1, 7, 7))
        self.assertEqual(game.report("a").foreign_fleets,
                         (DetailedFleet("FB", "B", "N", 7, 0), DetailedFleet("FC", "C", "N", 7, 0)))

    def test_conditions_et_exclusivite_sans_depot_implicite(self):
        game, app = self.app()
        self.order(app, "FB", action=Action.CONDITIONAL_FIRE)
        details = self.calculate(app)
        self.assertIn("Le tir dépend d’une agression directe. Son déclenchement n’est pas prédit.", details)
        self.order(app, "FC", action=Action.CONDITIONAL_FIRE, path="/ordres?modifier=o001", operation="modifier")
        edited = self.page(app)
        self.assertIn("FA vise FC", edited)
        self.assertIn("Aperçu périmé", edited)
        self.order(app, "FB")
        blocked = self.calculate(app)
        self.assertIn("Ordres exclusifs pour une même flotte.", blocked)
        self.assertIn("Aperçu bloqué", blocked)
        fields, _ = get_form(self.page(app, "/depot"))
        self.assertEqual(request(app, "/depot", "a", fields)[0], "422 Unprocessable Entity")
        self.assertIsNone(game.receipt("a", 4))

    def test_cibles_hors_orbite_neutres_inconnues_et_parametres_refuses(self):
        a, b, c = tuple(own_report(p) for p in "ABC")
        report = replace(a, foreign_fleets=(*a.foreign_fleets,
                         TotalFleet("autre-orbite", "B", "S", 6), TotalFleet("neutre", None, "N", 3)))
        game, app = self.app((report, b, c))
        form, html = get_form(self.page(app), operation="ajouter", action=Action.FIRE.value)
        self.assertEqual(options(html, "cible"), ["FB", "FC"])
        unknown = request(app, "/ordres", "a", dict(form, cible="inconnue"))
        self.assertEqual(unknown[0], "404 Not Found")
        for change in ({"cible": "autre-orbite"}, {"cible": "neutre"}, {"cible": "FA"},
                       {"cible": "FB", "sujet": "FB"}, {"cible": "FB", "quantite": "1"},
                       {"cible": "FB", "rapport": "2"}):
            denied = request(app, "/ordres", "a", {**form, **change})
            self.assertEqual((denied[0], denied[2]), (unknown[0], unknown[2]))
        self.assertEqual(request(app, "/ordres", "absent", dict(form, cible="FB"))[0], "404 Not Found")
        self.assertEqual(self.store.read("a", report.knowledge).revision, 0)
        self.assertIsNone(game.receipt("a", 4))

    def test_schema_conserve_profil_sans_combat_et_ne_depend_pas_de_composition(self):
        a, b, c = tuple(own_report(p) for p in "ABC")
        _, active = self.app((a, b, c))
        modified = replace(a, foreign_fleets=tuple(replace(f, vc=1, vt=23) for f in a.foreign_fleets))
        _, similar = self.app((modified, b, c), db="compare")
        self.assertEqual(self.page(active), self.page(similar))
        form, _ = get_form(self.page(active), operation="ajouter", action=Action.FIRE.value)
        _, legacy = self.app((a, b, c), db="legacy", runtime=False)
        self.assertNotIn('value="tir_direct"', self.page(legacy))
        self.assertEqual(request(legacy, "/ordres", "a", dict(form, cible="FB"))[0], "404 Not Found")
