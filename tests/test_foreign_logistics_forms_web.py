"""Formulaires logistiques existants, sans droit calculé avant publication."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import ARMED_NEUTRALS_PROFILE, NEUTRAL_PROTECTED_ENVELOPES_PROFILE, Action
from nebula.drafts import DraftStore
from nebula.durable import DurableGame
from nebula.knowledge import TotalFleet
from nebula.runner import Progress, run_due
from nebula.turns import Mode
from nebula.web import create_app
from test_armed_neutrals_turn import DONOR, NEUTRAL, orbit
from test_mp_loading_rights_turn import A, GRANT, STATE
from test_pilot_end_to_end import get_form, request
from test_plunder_declarations_turn import MEMBERS, published
from test_research_turn import record
from test_turns import H, TICK


class ForeignLogisticsFormsWeb(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.now = H - TICK
        self.store = DraftStore()

    def app_for(self, key, state, reports=None):
        clock = lambda: self.now
        game = DurableGame.create(self.directory / f"{key}.sqlite", MEMBERS, published(state) if reports is None else reports,
                                  clock=clock, mode=Mode.AUTOMATED, first_turn=(state, H))
        self.addCleanup(game.close_connection)
        app = create_app(game, drafts=self.store, clock=clock, enable_submissions=True)
        page = lambda account: request(app, "/ordres?monde=N", account)[2]
        return game, app, page

    def submit_draft(self, app, account):
        page = request(app, "/ordres", account)[2]
        preview, _ = get_form(page, operation="apercu")
        self.assertEqual(request(app, "/ordres", account, preview)[0], "303 See Other")
        self.assertIsNotNone(preview)
        result = request(app, "/ordres", account)[2]
        self.assertIn("Aperçu non officiel", result)
        self.assertNotIn("Aperçu bloqué", result)
        deposit, _ = get_form(request(app, "/depot", account)[2])
        self.assertEqual(request(app, "/depot", account, deposit)[0], "303 See Other")
        return result

    def test_loading_on_an_observed_foreign_world_is_conditional_until_resolution(self):
        account = "compte-A"
        reports = published(STATE)
        game, app, page = self.app_for("charge", STATE, reports)
        granted = replace(STATE, mp_loading_grants=(("B", "A"),))
        _, _, same_page = self.app_for("secret", granted, reports)
        self.assertEqual(page(account), same_page(account))

        fields, form = get_form(page(account), operation="ajouter", action=Action.LOAD_MP.value)
        self.assertIn("dépend de l’autorisation du propriétaire", form)
        self.assertEqual(request(app, "/ordres", account, dict(fields, sujet="flotte-cachée", quantite="2"))[0],
                         "404 Not Found")
        self.assertEqual(request(app, "/ordres", account, dict(fields, quantite="2"))[0], "303 See Other")
        self.assertIsNone(game.receipt(account, 4))
        preview = self.submit_draft(app, account)
        self.assertIn("L’autorisation de charger sur ce monde sera vérifiée à la résolution.", preview)
        self.assertEqual(game.receipt(account, 4).order_count, 1)
        self.assertTrue(game.submit("compte-B", 4, (GRANT,)).review.accepted)
        self.assertEqual(request(app, "/rapport?tour=4", account)[0], "404 Not Found")
        self.now = H
        self.assertEqual(run_due(game, 4, {}), Progress.PUBLISHED)
        self.assertTrue(game.report(account, 4).orders[0].applied)
        self.assertEqual(record(game.report(account, 4).knowledge.own_fleets, A.id).cargo_mp, 2)
        peer = game.report("compte-B", 4)
        self.assertEqual(tuple(o.id for o in peer.orders), (GRANT.id,))

    def test_previous_profile_and_visible_neutral_world_do_not_offer_foreign_loading(self):
        for key, state in (
            ("ancien", replace(STATE, profile=ARMED_NEUTRALS_PROFILE, mp_loading_grants=None)),
            ("neutre", replace(STATE, worlds=tuple(replace(w, owner=None) if w.id == "N" else w
                                                   for w in STATE.worlds))),
        ):
            with self.subTest(key=key):
                _, app, page = self.app_for(key, state)
                self.assertNotIn('value="charger_mp"', page("compte-A"))
                allowed, _ = get_form(page("compte-A"), operation="ajouter", action=Action.UNLOAD_MP.value)
                self.assertEqual(request(app, "/ordres", "compte-A",
                                         dict(allowed, action=Action.LOAD_MP.value, quantite="1"))[0],
                                 "404 Not Found")

    def test_published_neutral_fleet_receives_only_ordinary_vessel_transfers(self):
        state = orbit(DONOR, NEUTRAL)
        reports = list(published(state))
        reports[1] = replace(reports[1], foreign_fleets=(TotalFleet(NEUTRAL.id, None, "N", 0),))
        account = "compte-B"
        _, _, old_page = self.app_for("vieux", replace(state, profile=NEUTRAL_PROTECTED_ENVELOPES_PROFILE), tuple(reports))
        game, app, page = self.app_for("transfert", state, tuple(reports))
        self.assertNotIn('value="enveloppe-neutre"', old_page(account))
        fields, form = get_form(page(account), operation="ajouter", action=Action.TRANSFER_VC.value)
        self.assertIn('value="enveloppe-neutre">enveloppe-neutre · Flotte neutre', form)
        self.assertIn("d’en empêcher la capture", form)
        self.assertNotIn('value="tir_direct"', page(account))
        self.assertEqual(request(app, "/ordres", account, dict(fields, cible="autre-orbite", quantite="1"))[0],
                         "404 Not Found")
        self.assertEqual(request(app, "/ordres", account, dict(fields, cible=NEUTRAL.id, quantite="1"))[0],
                         "303 See Other")
        self.assertIsNone(game.receipt(account, 4))
        self.submit_draft(app, account)
        self.now = H
        self.assertEqual(run_due(game, 4, {}), Progress.PUBLISHED)
        own, other = (game.report(person, 4) for person in (account, "compte-C"))
        self.assertTrue(own.orders[0].applied)
        self.assertEqual(own.knowledge.encounters, ())
        self.assertEqual(record(own.foreign_fleets, NEUTRAL.id).total, 1)
        self.assertFalse(any(f.id == NEUTRAL.id for f in other.foreign_fleets))
