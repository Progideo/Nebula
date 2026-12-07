"""Recette du parcours approuvé de la fiche à la vérification du brouillon."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import unittest

from nebula.coloniser import Action, EMPTY_FLEET_CAPTURE_TREASURES_PROFILE, TREASURE_WEB_PROFILE
from nebula.knowledge import OwnTreasure, TotalFleet
from nebula.publication import PlayerAccessDenied, PublishedReport, PublishedTreasureReport
from nebula.treasure_inventory import TreasureLocation
from nebula.turns import PlayerTurn
from nebula.web import create_app
from test_coloniser_n import VIEW_A
from test_pilot_end_to_end import get_form, options, request


DEADLINE = datetime(2035, 6, 5, 20, tzinfo=timezone.utc)
ACCOUNT = "testeur-web"
GROUND = tuple(OwnTreasure(f"sol-{i:02}", f"Statue {i:02}", TreasureLocation.WORLD, "A0", "A0")
               for i in range(12))
AFLOAT = OwnTreasure("a-bord", "Tome <fictif>", TreasureLocation.FLEET, "FA", "A0")
FLEETS = (TotalFleet("B3", "Boréal", "A0", 2), TotalFleet("lointaine", "Boréal", "N", 1),
          TotalFleet("neutre", None, "A0", 0))
REPORT = PublishedTreasureReport(VIEW_A, foreign_fleets=FLEETS, own_treasures=(AFLOAT, *GROUND), museum_worlds=("A0",))


class FakeSource:
    def __init__(self, published=REPORT, profile=TREASURE_WEB_PROFILE):
        self.published = published
        self.context = PlayerTurn(4, DEADLINE, published.knowledge, profile, None, False)

    def report(self, account, number=None):
        if account != ACCOUNT:
            raise PlayerAccessDenied()
        if number == 2:
            return PublishedReport(replace(self.published.knowledge, turn=2))
        if number not in (None, 3):
            raise PlayerAccessDenied()
        return self.published

    def player_turn(self, account):
        self.report(account)
        return self.context

    def receipt(self, account, number):
        self.report(account)
        return None

    def submit(self, *args):
        raise AssertionError("La vérification du brouillon ne doit pas déposer.")


class TreasureWebForms(unittest.TestCase):
    def setUp(self):
        self.source = FakeSource()
        self.now = DEADLINE - timedelta(seconds=1)
        self.app = create_app(self.source, enable_submissions=True, clock=lambda: self.now)

    def call(self, route, fields=None):
        return request(self.app, route, ACCOUNT, fields)

    def test_fiche_inventaire_exhaustif_et_liens_vers_la_bonne_piece(self):
        status, _, fiche = self.call("/rapport?tour=3&monde=A0")
        self.assertEqual(status, "200 OK")
        for piece in GROUND:
            self.assertIn(piece.label, fiche)
        self.assertIn("Tome &lt;fictif&gt;", fiche)
        self.assertIn("<h5>Flotte FA</h5>", fiche)
        self.assertIn("<strong>Musée</strong>", fiche)
        self.assertIn("monde=A0&amp;tresor=a-bord#saisie-tresors-decharger_tresor-", fiche)
        self.assertIn("monde=A0&amp;tresor=sol-11#saisie-tresors-charger_tresor-", fiche)
        for private in ("vue_integrale", "Envoyer mes ordres", "Vérifier mes ordres"):
            self.assertNotIn(private, fiche)

        status, _, partiel = self.call("/ordres?rapport=3&monde=A0&tresor=a-bord")
        self.assertEqual(status, "200 OK")
        self.assertIn('<option value="a-bord" selected>', partiel)
        unload, _ = get_form(partiel, operation="ajouter", action=Action.UNLOAD_TREASURE.value)
        self.assertEqual(unload["sujet"], "a-bord")
        load, form = get_form(partiel, operation="ajouter", action=Action.LOAD_TREASURE.value)
        self.assertEqual(load["sujet"], "a-bord")
        self.assertEqual(options(form, "cible"), ["B3"])
        self.assertNotIn('name="quantite"', form)
        self.assertEqual(partiel.count('name="action" value="charger_tresor"'), 1)
        self.assertNotIn("vue_integrale", partiel)

    def test_verification_uniquement_apres_vue_integrale_de_la_revision(self):
        _, _, fiche = self.call("/ordres?rapport=3&monde=A0&tresor=sol-11")
        load, form = get_form(fiche, operation="ajouter", action=Action.LOAD_TREASURE.value)
        self.assertEqual(options(form, "cible"), ["B3", "FA"])
        self.assertEqual(self.call("/ordres", dict(load, cible="lointaine"))[0], "404 Not Found")
        self.assertEqual(self.call("/ordres", dict(load, cible="B3", sujet="pièce-tierce"))[0], "404 Not Found")
        self.assertEqual(self.call("/ordres", dict(load, cible="B3"))[1]["Location"], "/ordres?rapport=3")
        _, _, complete = self.call("/ordres?rapport=3&tresor=sol-11")
        self.assertLess(complete.index('id="saisie-tresors"'), complete.index('id="brouillon"'))
        self.assertLess(complete.index('id="brouillon"'), complete.index("Envoyer mes ordres"))
        check, _ = get_form(complete, field="verifier")
        scope = check.pop("vue_integrale")
        self.assertEqual(self.call("/depot", check)[0], "404 Not Found")
        self.assertEqual(self.call("/depot", dict(check, vue_integrale="contrefaite"))[0], "404 Not Found")
        status, _, dialog = self.call("/depot", dict(check, vue_integrale=scope))
        self.assertEqual(status, "200 OK")
        self.assertIn("Vérifier mes ordres", dialog)
        self.assertIn("Charger Statue 11 sur la flotte B3", dialog)

    def test_ancien_rapport_cloture_et_lecture_seule_ne_creent_pas_d_ordres(self):
        status, _, past = self.call("/rapport?tour=2&monde=A0")
        self.assertEqual(status, "200 OK")
        self.assertNotIn("saisie-tresors", past)
        self.assertEqual(self.call("/ordres?rapport=2&tresor=sol-11")[0], "404 Not Found")
        for denied in ("inconnue", "a-bord"):
            self.assertEqual(self.call(f"/ordres?rapport=3&monde=N&tresor={denied}")[0], "404 Not Found")
        _, _, orders = self.call("/ordres")
        load, _ = get_form(orders, operation="ajouter", action=Action.LOAD_TREASURE.value)
        self.now = DEADLINE
        self.assertNotIn("Charger sur une flotte", self.call("/rapport?monde=A0")[2])
        closed = self.call("/ordres")[2]
        self.assertIn("Brouillon en lecture seule", closed)
        self.assertNotIn("Envoyer mes ordres", closed)
        self.assertNotIn('name="operation"', closed)
        self.assertEqual(self.call("/ordres", dict(load, cible="B3"))[0], "404 Not Found")

        standalone = create_app(self.source, profile=TREASURE_WEB_PROFILE)
        _, _, report = request(standalone, "/rapport?monde=A0", ACCOUNT)
        self.assertIn("Statue 11", report)
        self.assertNotIn("Charger sur une flotte", report)
        self.assertEqual(request(standalone, "/ordres", ACCOUNT, dict(load, cible="B3"))[0], "404 Not Found")

        older_source = FakeSource(PublishedReport(VIEW_A), EMPTY_FLEET_CAPTURE_TREASURES_PROFILE)
        older_app = create_app(older_source, enable_submissions=True, clock=lambda: DEADLINE - timedelta(seconds=1))
        _, _, older_orders = request(older_app, "/ordres", ACCOUNT)
        self.assertNotIn("saisie-tresors", older_orders)
        self.assertNotIn("vue_integrale", older_orders)
        self.assertIn("Envoyer mes ordres", older_orders)


if __name__ == "__main__":
    unittest.main()
