"""Le marchand prépare les conversions planétaires sans élargir sa vue."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, Fleet, MERCHANT_FLEET_CONVERSION_PROFILE
from nebula.durable import DurableGame
from nebula.durable_drafts import DurableDraftStore
from nebula.knowledge import TotalFleet
from nebula.publication import PlayerAccessDenied
from nebula.turns import Mode
from nebula.web import create_app
from test_merchant_world_conversion_turn import DONOR, RECIPIENT, STATE, fleet
from test_merchant_trade_turn import reports
from test_pilot_end_to_end import get_form, options, request
from test_radar_projection import change
from test_research_turn import record
from test_turns import H, TICK


ACCOUNTS = {player.lower(): player for player in "ABC"}
VI = Action.CONVERT_VI_TO_VT_ON_FLEET.value
VP = Action.CONVERT_VP_TO_VT_ON_FLEET.value
PATH = "/ordres?monde=A0"


class MerchantWorldConversionWebTests(unittest.TestCase):
    def status(self, app, path, account="a", fields=None, *, expected="200 OK"):
        status, headers, page = request(app, path, account, fields)
        self.assertEqual(status, expected)
        return headers, page

    def test_choices_edits_and_explicit_deposit_reveal_result_only_at_publication(self):
        visible = replace(STATE, fleets=(*STATE.fleets, Fleet("A-autre-orbite", "A", "N", 1, 0, 0)))
        real = replace(visible, fleets=(*visible.fleets, Fleet("A-non-publiee", "A", "A0", 0, 1, 0)))
        a, b, c = tuple(reports(visible))
        a = replace(a, foreign_fleets=(TotalFleet("B-visite", "B", "A0", 2),))
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            root = Path(folder)
            draft_path = root / "brouillons.sqlite3"
            store = DurableDraftStore.create(draft_path)
            with DurableGame.create(root / "partie.sqlite3", ACCOUNTS, (a, b, c), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(real, H)) as db:
                app = create_app(db, drafts=store, clock=clock, enable_submissions=True)
                _, page = self.status(app, PATH)
                self.assertNotIn("A-non-publiee", page)
                for action, ship in ((VI, "VI"), (VP, "VP")):
                    form, html = get_form(page, operation="ajouter", action=action)
                    self.assertEqual(form["sujet"], "A0")
                    self.assertEqual(options(html, "cible"), sorted((DONOR, RECIPIENT)))
                    self.assertIn(f"{ship} à transformer", html)
                    self.assertIn("sans transférer de MP", html)
                form, _ = get_form(page, operation="ajouter", action=VI)
                for invalid in (dict(form, cible="B-visite", quantite=1),
                                dict(form, cible="A-non-publiee", quantite=1),
                                dict(form, cible="A-autre-orbite", quantite=1),
                                dict(form, sujet=DONOR, cible=RECIPIENT, quantite=1),
                                dict(form, cible=RECIPIENT, quantite=0), dict(form, quantite=1)):
                    self.status(app, "/ordres", fields=invalid, expected="404 Not Found")
                _, b_page = self.status(app, "/ordres?monde=B0", "b")
                self.assertNotIn(f'value="{VI}"', b_page)
                b_fields, _ = get_form(b_page, operation="apercu")
                self.status(app, "/ordres", "b", dict(b_fields, operation="ajouter", action=VP, sujet="A0",
                                                       cible="B-visite", quantite=1), expected="404 Not Found")

                headers, _ = self.status(app, "/ordres", fields=dict(form, cible=RECIPIENT, quantite=4),
                                         expected="303 See Other")
                self.assertEqual(headers["Location"], "/ordres?rapport=3&monde=A0")
                _, page = self.status(app, PATH)
                self.assertIn("Pas assez de VI connus", page)
                remove_fields, _ = get_form(page, operation="enlever")
                app = create_app(db, drafts=DurableDraftStore.reopen(draft_path), clock=clock,
                                 enable_submissions=True)
                _, edit_page = self.status(app, f"/ordres?monde=A0&modifier={remove_fields['ordre']}")
                edit, form_html = get_form(edit_page, operation="modifier", action=VI)
                self.assertIn(f'<option value="{RECIPIENT}" selected>', form_html)
                self.status(app, "/ordres", fields=dict(edit, cible=RECIPIENT, quantite=2), expected="303 See Other")
                _, page = self.status(app, PATH)
                vp, _ = get_form(page, operation="ajouter", action=VP)
                self.status(app, "/ordres", fields=dict(vp, cible=RECIPIENT, quantite=2), expected="303 See Other")
                _, page = self.status(app, PATH)
                overview, _ = get_form(page, operation="apercu")
                self.status(app, "/ordres", fields=overview, expected="303 See Other")
                _, page = self.status(app, PATH)
                self.assertIn(f"A0 vers {RECIPIENT}", page)
                self.assertIn("ne peuvent pas être retransférés durant cette phase", page)
                self.assertIsNone(db.receipt("a", 4))
                self.assertEqual(db.report("a"), a)

                _, deposit_page = self.status(app, "/depot")
                deposit, _ = get_form(deposit_page)
                self.status(app, "/depot", fields=deposit, expected="303 See Other")
                self.assertEqual(db.receipt("a", 4).order_count, 2)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                self.assertEqual(db.report("a"), a)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("a", 4)
                db.publish(4)
                own, other = db.report("a", 4), db.report("b", 4)
                self.assertEqual(record(own.knowledge.own_fleets, RECIPIENT).vt, 5)
                source = record(own.knowledge.worlds, "A0").details
                self.assertEqual((source.vi, source.vp, source.mp), (1, 0, 30))
                self.assertEqual(len(own.orders), 2)
                self.assertFalse(other.orders)
                self.assertFalse(any(hasattr(f, "cargo_mp") for f in other.foreign_fleets))

    def test_neutral_source_needs_a_phase_five_order_and_old_profile_has_no_form(self):
        state = fleet(change(STATE, "N", cap=10, vp=2), RECIPIENT, world="N")
        clock = lambda: H - TICK
        for profile in (STATE.profile, MERCHANT_FLEET_CONVERSION_PROFILE):
            with self.subTest(profile=profile), TemporaryDirectory() as folder:
                real = replace(state, profile=profile)
                with DurableGame.create(Path(folder) / "jeu", ACCOUNTS, tuple(reports(real)), clock=clock,
                                        mode=Mode.AUTOMATED, first_turn=(real, H)) as db:
                    app = create_app(db, clock=clock, enable_submissions=True)
                    _, page = self.status(app, "/ordres?monde=N")
                    if profile != STATE.profile:
                        self.assertNotIn(f'value="{VP}"', page)
                        fields, _ = get_form(page, operation="apercu")
                        self.status(app, "/ordres", fields=dict(fields, action=VP, operation="ajouter", sujet="N",
                                                               cible=RECIPIENT, quantite=2), expected="404 Not Found")
                    else:
                        form, html = get_form(page, operation="ajouter", action=VP)
                        self.assertEqual(options(html, "cible"), [RECIPIENT])
                        self.status(app, "/ordres", fields=dict(form, cible=RECIPIENT, quantite=2),
                                    expected="303 See Other")
                        _, page = self.status(app, "/ordres?monde=N")
                        self.assertIn("Transformation indisponible selon votre classe, le monde et vos flottes publiées", page)
                        _, page = self.status(app, PATH)
                        emigrate, _ = get_form(page, operation="ajouter", action=Action.EMIGRATE.value)
                        self.status(app, "/ordres", fields=dict(emigrate, cible="N", quantite=10),
                                    expected="303 See Other")
                        _, page = self.status(app, "/ordres?monde=N")
                        self.assertIn("La possession du monde et ses vaisseaux seront vérifiés à la phase 11", page)
                        self.assertNotIn("Transformation indisponible selon votre classe, le monde et vos flottes publiées", page)
                    self.assertIsNone(db.receipt("a", 4))
