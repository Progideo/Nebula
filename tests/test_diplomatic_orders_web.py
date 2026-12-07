"""Déclarations et cadeaux à partir des seuls pseudonymes déjà publiés."""

from dataclasses import replace
import unittest

from nebula.coloniser import Action
from nebula.turns import GameTurns, Mode
from nebula.web import create_app
from test_mp_loading_rights_turn import STATE as LOADING
from test_pilot_end_to_end import deposit_form, get_form, options, request
from test_plunder_declarations_turn import MEMBERS, published as declaration_reports
from test_turns import H, TICK
from test_world_gift_turn import BASE, published


A, B, C = "compte-A", "compte-B", "compte-C"


class DiplomaticOrdersWebTests(unittest.TestCase):
    def make_app(self, state=BASE, reports=None):
        clock = lambda: H - TICK
        game = GameTurns(MEMBERS, published(state) if reports is None else reports, clock=clock, mode=Mode.AUTOMATED)
        game.open(state, H)
        return game, create_app(game, enable_submissions=True, enable_diplomacy=True, clock=clock)

    def add(self, app, account, action, target, world=None):
        address = "/ordres" if world is None else f"/ordres?monde={world}"
        fields, form = get_form(request(app, address, account)[2], operation="ajouter", action=action.value)
        status, headers, _ = request(app, "/ordres", account, dict(fields, cible=target))
        self.assertEqual(status, "303 See Other")
        return fields, form, headers["Location"]

    def test_names_only_from_individual_report_and_not_from_messaging(self):
        reports = published()
        reports = tuple(replace(report, knowledge=replace(report.knowledge, encounters=())) for report in reports)
        game, app = self.make_app(reports=reports)
        fields, form, location = self.add(app, A, Action.DECLARE_PLUNDERER, "B")
        self.assertEqual(options(form, "cible"), ["B"])
        self.assertNotIn("monde=", location)
        failures = [request(app, "/ordres", A, dict(fields, revision="1", cible=target))
                    for target in ("C", "A", "absent")]
        self.assertEqual(failures[0][0], "404 Not Found")
        self.assertEqual(failures[0], failures[1])
        self.assertEqual(failures[0], failures[2])
        self.assertNotIn('value="B"', request(app, "/diplomatie", A)[2])
        self.assertEqual(game.report(A).knowledge.encounters, ())
        draft = request(app, location, A)[2]
        self.assertIn('data-monde=""><h3>Sans monde</h3>', draft)
        edit, _ = get_form(request(app, "/ordres?modifier=o001", A)[2], operation="modifier",
                           action=Action.DECLARE_PLUNDERER.value)
        self.assertEqual(request(app, "/ordres", A, dict(edit, cible="B"))[0], "303 See Other")
        self.assertIsNone(game.receipt(A, BASE.turn))

    def test_world_and_fleet_gifts_group_with_the_origin_and_use_one_send(self):
        game, app = self.make_app()
        _, form, _ = self.add(app, A, Action.GIFT_WORLD, "B", "P")
        self.assertEqual(options(form, "cible"), ["B"])
        self.assertIn("Les flottes en orbite ne sont pas comprises", form)
        own = game.report(B).knowledge.own_fleets[0]
        _, form, _ = self.add(app, B, Action.GIFT_FLEET, "A", own.world)
        self.assertIn("La flotte passe en paix", form)
        self.add(app, B, Action.DECLARE_PLUNDERER, "A")
        page = request(app, "/ordres", B)[2]
        self.assertIn(f'Offrir la flotte {own.id} à A', page)
        self.assertIn(f'data-monde="{own.world}"', page)
        self.assertIn('data-monde=""', page)
        self.assertEqual(page.count("Envoyer mes ordres"), 1)
        self.assertIsNone(game.receipt(B, BASE.turn))
        form, _ = deposit_form(app, B)
        self.assertEqual(request(app, "/depot", B, form)[0], "303 See Other")
        self.assertEqual(game.receipt(B, BASE.turn).order_count, 2)

    def test_opposite_declarations_keep_last_receipt_and_no_placeholder_choices(self):
        reports = declaration_reports(LOADING)
        empty = tuple(replace(report, known_names=replace(report.known_names, names=()))
                      if report.knowledge.player == "C" else report for report in reports)
        game, app = self.make_app(LOADING, empty)
        no_names = request(app, "/ordres", C)[2]
        self.assertIn("Aucun destinataire connu dans le dernier rapport.", no_names)
        self.assertNotIn('value="declarer_chargeur_mp"', no_names)
        _, form, _ = self.add(app, B, Action.GRANT_LOAD_MP, "A")
        self.assertEqual(options(form, "cible"), ["A"])
        checked, _ = deposit_form(app, B)
        self.assertEqual(request(app, "/depot", B, checked)[0], "303 See Other")
        receipt = game.receipt(B, LOADING.turn)
        self.add(app, B, Action.REVOKE_LOAD_MP, "A")
        draft = request(app, "/ordres", B)[2]
        self.assertEqual(draft.count("Deux déclarations s’opposent"), 2)
        checked, _ = deposit_form(app, B)
        self.assertEqual(request(app, "/depot", B, checked)[0], "422 Unprocessable Entity")
        self.assertEqual(game.receipt(B, LOADING.turn), receipt)
