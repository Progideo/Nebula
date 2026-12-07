"""Parcours WSGI du sondage par VI/VP au départ d'un monde propre."""

from dataclasses import replace
import unittest

from nebula.coloniser import Action, EMPTY_FLEET_CAPTURE_PROFILE
from nebula.knowledge import BlackHoleIntel, WorldIntel
from nebula.publication import PlayerAccessDenied
from test_pilot_end_to_end import deposit_form, get_form, options, request
from test_protection_probes_turn import A as A_VIEW, B as B_VIEW, STATE, change, record, view_initial
import test_scout_protections_web as scout_web
from test_turns import H

A, B = scout_web.A, scout_web.B


class ProtectionProbeFormsTests(unittest.TestCase):
    setUp = scout_web.ScoutAndProtectionFormsTests.setUp
    start = scout_web.ScoutAndProtectionFormsTests.start
    page = scout_web.ScoutAndProtectionFormsTests.page
    post = scout_web.ScoutAndProtectionFormsTests.post

    def _form(self, app, action, world="A0", operation="ajouter", account=A):
        return get_form(self.page(app, f"/ordres?monde={world}", account), operation=operation, action=action.value)

    def test_world_forms_prepare_two_private_probes_and_publish_only_on_command(self):
        game, app = self.start(STATE, A_VIEW, B_VIEW)
        prior = game.report(A), game.report(B)
        for action, destination, ship in ((Action.PROBE_VI, "N", "VI"), (Action.PROBE_VP, "BH", "VP")):
            fields, html = self._form(app, action)
            self.assertEqual(fields["sujet"], "A0")
            self.assertIn("Monde à sonder", html)
            self.assertIn(f"Consomme un {ship} déjà présent sur ce monde", html)
            self.assertNotIn('name="quantite"', html)
            self.assertNotIn("Flotte en orbite", html)
            self.assertEqual(options(html, "cible"), ["BH", "H", "N"])
            for invalid in (dict(fields, cible="RX"), dict(fields, cible=destination, quantite="1"),
                            dict(fields, cible=destination, sujet="SONDE"), dict(fields, cible=destination, flotte="SONDE")):
                self.post(app, invalid, status="404 Not Found")
            self.assertEqual(self.post(app, dict(fields, cible=destination)), "/ordres?rapport=3&monde=A0")

        body = self.page(app, "/ordres?monde=A0")
        self.assertIn("Sonder N avec un VI de A0", body)
        self.assertIn("Sonder BH avec un VP de A0", body)
        fields, _ = get_form(body, operation="apercu")
        self.post(app, fields)
        plan = self.page(app, "/ordres?monde=A0")
        self.assertIn("Un VI est consommé à la phase 2", plan)
        self.assertIn("Un VP est consommé à la phase 2", plan)
        self.assertIn("Le résultat du sondage ne figure que dans votre rapport publié", plan)
        self.assertNotIn("Trou noir identifié", plan)
        self.assertEqual((game.report(A), game.report(B)), prior)
        self.assertIsNone(game.receipt(A, 4))

        fields, _ = deposit_form(app, A)
        self.post(app, fields, "/depot")
        self.assertEqual(game.receipt(A, 4).order_count, 2)
        self.now = H
        game.close(4)
        game.prepare_draws(4, {})
        game.resolve(4)
        with self.assertRaises(PlayerAccessDenied):
            game.report(A, 4)
        self.assertEqual((game.report(A), game.report(B)), prior)
        game.publish(4)
        author, other = game.report(A), game.report(B)
        self.assertEqual(record(author.knowledge.worlds, "BH"), BlackHoleIntel("BH", 4))
        self.assertEqual(record(author.knowledge.worlds, "N").seen_turn, 4)
        self.assertEqual(record(other.knowledge.worlds, "BH"), WorldIntel("BH"))
        self.assertEqual((len(author.orders), other.orders), (2, ()))
        self.assertFalse(author.knowledge.encounters)
        self.assertIn("Trou noir identifié", self.page(app, "/rapport?monde=BH"))
        self.assertNotIn("Trou noir identifié", self.page(app, "/rapport?monde=BH", B))

    def test_requires_current_source_and_opening_count_and_rejects_other_account(self):
        old = replace(STATE, profile=EMPTY_FLEET_CAPTURE_PROFILE)
        stale = replace(A_VIEW, worlds=tuple(replace(w, seen_turn=2) if w.id == "A0" else w for w in A_VIEW.worlds))
        missing = change(STATE, "A0", vi=0)
        for index, (state, view, vp_available) in enumerate(((old, A_VIEW, False), (STATE, stale, False),
                                                            (missing, view_initial(missing), True))):
            game, app = self.start(state, view, B_VIEW, name=f"refus-{index}")
            body = self.page(app, "/ordres?monde=A0")
            self.assertNotIn('value="sonder_vi"', body)
            self.assertEqual('value="sonder_vp"' in body, vp_available)
            fields, _ = get_form(body, operation="apercu")
            draft = dict(fields, operation="ajouter", action="sonder_vi", sujet="A0", cible="BH")
            self.post(app, draft, status="404 Not Found")
            if vp_available:
                build, _ = self._form(app, Action.BUILD_VI)
                self.post(app, dict(build, quantite="1"))
                self.assertNotIn('value="sonder_vi"', self.page(app, "/ordres?monde=A0"))
            self.assertIsNone(game.receipt(A, 4))

        game, app = self.start(STATE, A_VIEW, B_VIEW)
        body = self.page(app, "/ordres?monde=N", B)
        self.assertNotIn('value="sonder_vi"', body)
        fields, _ = get_form(body, operation="apercu")
        forged = dict(fields, operation="ajouter", action="sonder_vi", sujet="A0", cible="BH")
        for account in (B, "compte-tiers"):
            self.assertEqual(request(app, "/ordres", account, forged)[0], "404 Not Found")
        self.assertIsNone(game.receipt(B, 4))

    def test_two_rows_against_one_published_vp_show_linked_error_and_no_receipt(self):
        game, app = self.start(STATE, A_VIEW, B_VIEW)
        for destination in ("BH", "N"):
            fields, _ = self._form(app, Action.PROBE_VP)
            self.post(app, dict(fields, cible=destination))
        body = self.page(app, "/ordres?monde=A0")
        self.assertIn("Pas assez de VP d’ouverture pour ces sondages.", body)
        self.assertIn("Sonder BH avec un VP de A0", body)
        self.assertIn("Sonder N avec un VP de A0", body)
        preview_fields, _ = get_form(body, operation="apercu")
        self.post(app, preview_fields)
        self.assertIn("Aperçu bloqué", self.page(app, "/ordres?monde=A0"))
        self.assertIsNone(game.receipt(A, 4))

    def test_probe_and_transfer_share_the_opening_stock_in_the_same_world_group(self):
        game, app = self.start(STATE, A_VIEW, B_VIEW)
        transfer, _ = self._form(app, Action.VI_TO_VP)
        self.post(app, dict(transfer, quantite="2"))
        probe, _ = self._form(app, Action.PROBE_VI)
        self.post(app, dict(probe, cible="N"))

        body = self.page(app, "/ordres?monde=A0")
        self.assertIn('data-monde="A0"', body)
        self.assertIn("Sonder N avec un VI de A0", body)
        preview, _ = get_form(body, operation="apercu")
        self.post(app, preview)
        body = self.page(app, "/ordres?monde=A0")
        self.assertIn("Aperçu bloqué", body)
        self.assertIn("Pas assez de VI connus sur ce monde pour cet ordre.", body)
        self.assertIsNone(game.receipt(A, 4))

    def test_edit_stays_on_the_origin_world_and_clears_the_previous_preview(self):
        game, app = self.start(STATE, A_VIEW, B_VIEW)
        fields, _ = self._form(app, Action.PROBE_VI)
        self.post(app, dict(fields, cible="N"))
        body = self.page(app, "/ordres?monde=A0")
        preview_fields, _ = get_form(body, operation="apercu")
        self.post(app, preview_fields)
        row, _ = get_form(self.page(app, "/ordres?monde=A0"), operation="enlever")
        edit, html = get_form(self.page(app, f"/ordres?rapport=3&monde=A0&modifier={row['ordre']}"),
                              operation="modifier", action=Action.PROBE_VI.value)
        self.assertEqual(edit["sujet"], "A0")
        self.assertIn('<option value="N" selected>', html)
        self.assertEqual(self.post(app, dict(edit, cible="BH")), "/ordres?rapport=3&monde=A0")
        body = self.page(app, "/ordres?monde=A0")
        self.assertIn("Aperçu périmé", body)
        self.assertIn("Sonder BH avec un VI de A0", body)
        self.assertNotIn("Sonder N avec un VI de A0", body)
        self.assertIsNone(game.receipt(A, 4))
