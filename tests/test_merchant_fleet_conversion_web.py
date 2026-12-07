"""La conversion M15c est un ordre du brouillon existant, pas une nouvelle route."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, Fleet, PROTECTION_PROBE_PROFILE
from nebula.durable import DurableGame
from nebula.durable_drafts import DurableDraftStore
from nebula.knowledge import TotalFleet
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_merchant_fleet_conversion_turn import DONOR, RECIPIENT, STATE
from test_merchant_trade_turn import reports
from test_pilot_end_to_end import get_form, options, request
from test_research_turn import record
from test_turns import H, TICK


ACTION = Action.CONVERT_VC_TO_VT_ON_FLEET.value
PATH = "/ordres?monde=A0"
ACCOUNTS = {player.lower(): player for player in "ABC"}


class MerchantFleetConversionWebTests(unittest.TestCase):
    def status(self, app, path, account, fields=None, *, expected="200 OK"):
        status, headers, body = request(app, path, account, fields)
        self.assertEqual(status, expected)
        return headers, body

    def test_coselect_private_targets_then_edit_preview_deposit_and_publish(self):
        visible = replace(STATE, fleets=(*STATE.fleets, Fleet("A-autre-orbite", "A", "N", 1, 0, 0)))
        real = replace(visible, fleets=(*visible.fleets, Fleet("A-non-publiee", "A", "A0", 0, 1, 0)))
        a, b, c = tuple(reports(visible))
        a = replace(a, foreign_fleets=(TotalFleet("B-visite", "B", "A0", 2),))
        initial = a, b, c
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            root = Path(folder)
            store = DurableDraftStore.create(root / "brouillons.sqlite3")
            with DurableGame.create(root / "partie.sqlite3", ACCOUNTS, initial, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(real, H)) as db:
                app = create_app(db, drafts=store, clock=clock, enable_submissions=True)
                _, page = self.status(app, PATH, "a")
                form, html = get_form(page, operation="ajouter", action=ACTION)
                self.assertEqual(form["sujet"], DONOR)
                self.assertEqual(options(html, "cible"), [RECIPIENT])
                self.assertIn("VC à transformer", html)
                self.assertIn("Les MP restent sur la flotte de départ", html)
                self.assertNotIn("A-non-publiee", page)
                _, ordinary = get_form(page, operation="ajouter", action=Action.TRANSFER_VC.value)
                self.assertIn("B-visite", options(ordinary, "cible"))

                # Même si elle est publiée au titre d'une autre action, une
                # flotte étrangère ne devient pas destinataire d'une conversion.
                for invalid in (dict(form, cible="B-visite", quantite=2), dict(form, cible=DONOR, quantite=2),
                                dict(form, cible="A-autre-orbite", quantite=2),
                                dict(form, cible="A-non-publiee", quantite=2),
                                dict(form, cible=RECIPIENT, sujet="B-visite", quantite=2),
                                dict(form, cible=RECIPIENT, quantite=0), dict(form, quantite=2)):
                    self.status(app, "/ordres", "a", invalid, expected="404 Not Found")
                _, other = self.status(app, "/ordres?monde=B0", "b")
                self.assertNotIn(f'value="{ACTION}"', other)
                b_token, _ = get_form(other, operation="apercu")
                stolen = dict(b_token, action=ACTION, operation="ajouter", sujet=DONOR, cible=RECIPIENT, quantite=2)
                self.status(app, "/ordres", "b", stolen, expected="404 Not Found")

                self.status(app, "/ordres", "a", dict(form, cible=RECIPIENT, quantite=4), expected="303 See Other")
                _, too_many = self.status(app, PATH, "a")
                self.assertIn("Pas assez de VC disponibles avant les transferts", too_many)
                self.assertIsNone(db.receipt("a", 4))
                row, _ = get_form(too_many, operation="enlever")
                store = DurableDraftStore.reopen(root / "brouillons.sqlite3")
                app = create_app(db, drafts=store, clock=clock, enable_submissions=True)
                _, edit_page = self.status(app, f"/ordres?monde=A0&modifier={row['ordre']}", "a")
                edit, fragment = get_form(edit_page, operation="modifier", action=ACTION)
                self.assertIn(f'<option value="{RECIPIENT}" selected>', fragment)
                self.assertIn('value="4" required', fragment)
                headers, _ = self.status(app, "/ordres", "a", dict(edit, cible=RECIPIENT, quantite=2),
                                         expected="303 See Other")
                self.assertEqual(headers["Location"], "/ordres?rapport=3&monde=A0")
                _, corrected = self.status(app, PATH, "a")
                self.assertIn(f"{DONOR} vers {RECIPIENT}", corrected)
                overview, _ = get_form(corrected, operation="apercu")
                self.status(app, "/ordres", "a", overview, expected="303 See Other")
                _, preview_page = self.status(app, PATH, "a")
                self.assertIn("La capacité de cargaison sera vérifiée après la transformation", preview_page)
                self.assertIn("ne peuvent pas être retransférés durant cette phase", preview_page)
                self.assertEqual(db.report("a"), initial[0])
                self.assertIsNone(db.receipt("a", 4))

                _, confirmation = self.status(app, "/depot", "a")
                deposit, _ = get_form(confirmation)
                self.status(app, "/depot", "a", deposit, expected="303 See Other")
                self.assertEqual(db.receipt("a", 4).order_count, 1)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("a", 4)
                self.assertEqual(db.report("a"), initial[0])
                db.publish(4)
                actor, counterpart = db.report("a", 4), db.report("b", 4)
                self.assertEqual(actor.orders[0].id, row["ordre"])
                self.assertFalse(counterpart.orders)
                self.assertEqual(record(actor.knowledge.own_fleets, RECIPIENT).vt, 3)
                self.assertEqual(record(actor.knowledge.own_fleets, DONOR).cargo_mp, 3)
                _, own_html = self.status(app, "/rapport?monde=A0", "a")
                self.assertIn(f"{RECIPIENT} · 1 VC + 3 VT", own_html)
                _, other_html = self.status(app, "/rapport?monde=A0", "b")
                self.assertNotIn(f"{RECIPIENT} · 1 VC + 3 VT", other_html)

    def test_previous_profile_unknown_class_and_no_other_published_fleet_hide_the_form(self):
        a, b, c = tuple(reports(STATE))
        unknown_role = PublishedReport(replace(a.knowledge, worlds=tuple(replace(w, details=None)
                                                                         for w in a.knowledge.worlds)))
        only_donor = PublishedReport(replace(a.knowledge, own_fleets=tuple(f for f in a.knowledge.own_fleets
                                                                            if f.id == DONOR)))
        clock = lambda: H - TICK
        scenarios = ((PROTECTION_PROBE_PROFILE, a, True), (STATE.profile, unknown_role, False),
                     (STATE.profile, only_donor, True))
        with TemporaryDirectory() as folder:
            for index, (profile, view, local_available) in enumerate(scenarios):
                with DurableGame.create(Path(folder) / str(index), ACCOUNTS, (view, b, c), clock=clock,
                                        mode=Mode.AUTOMATED, first_turn=(replace(STATE, profile=profile), H)) as db:
                    app = create_app(db, clock=clock, enable_submissions=True)
                    _, page = self.status(app, PATH, "a")
                    self.assertNotIn(f'value="{ACTION}"', page)
                    self.assertEqual('value="convertir_vc_en_vt"' in page, local_available)
                    fields, _ = get_form(page, operation="apercu")
                    fake = dict(fields, operation="ajouter", action=ACTION, sujet=DONOR, cible=RECIPIENT, quantite=2)
                    self.status(app, "/ordres", "a", fake, expected="404 Not Found")
                    self.assertIsNone(db.receipt("a", 4))
