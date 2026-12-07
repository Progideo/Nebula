"""La conversion locale emprunte le brouillon privé puis le dépôt explicite."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, MERCHANT_TRADE_PROFILE
from nebula.durable import DurableGame
from nebula.durable_drafts import DurableDraftStore
from nebula.publication import PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_merchant_conversion_turn import STATE, reports
from test_pilot_end_to_end import get_form, request
from test_turns import H, TICK


_PATH = "/ordres?monde=A0"
_ACCOUNTS = {player.lower(): player for player in "ABC"}
_LABEL = "Transformer des VC en VT"


class MerchantConversionWebTests(unittest.TestCase):
    def test_only_a_published_merchant_can_edit_and_deposit_the_conversion(self):
        now = H - TICK
        clock = lambda: now
        initial = tuple(reports(STATE))
        with TemporaryDirectory() as folder:
            root = Path(folder)
            store = DurableDraftStore.create(root / "drafts")
            with DurableGame.create(root / "game", _ACCOUNTS, initial, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                app = create_app(db, drafts=store, clock=clock, enable_submissions=True)
                _, _, owner_page = request(app, _PATH, "a")
                form, fragment = get_form(owner_page, operation="ajouter", action=Action.CONVERT_VC_TO_VT.value)
                self.assertIn(_LABEL, fragment)
                self.assertIn("VC à transformer", fragment)
                self.assertEqual(form["sujet"], "A-port")
                self.assertNotIn('name="cible"', fragment)
                self.assertNotIn("B-visite", fragment)
                self.assertNotIn(_LABEL, request(app, _PATH, "b")[2])
                for request_data in (dict(form, quantite="2", cible="A-transport"),
                                     dict(form, quantite="2", sujet="B-visite"),
                                     dict(form, quantite="0")):
                    self.assertEqual(request(app, "/ordres", "a", request_data)[0], "404 Not Found")
                self.assertEqual(request(app, "/ordres", "a", dict(form, quantite="2"))[0], "303 See Other")
                self.assertIsNone(db.receipt("a", 4))
                store = DurableDraftStore.reopen(root / "drafts")
                app = create_app(db, drafts=store, clock=clock, enable_submissions=True)
                before = request(app, _PATH, "a")[2]
                self.assertIn("Transformer des VC en VT sur A-port", before)
                self.assertNotIn(_LABEL, request(app, _PATH, "b")[2])
                overview, _ = get_form(before, operation="apercu")
                self.assertEqual(request(app, "/ordres", "a", overview)[0], "303 See Other")
                self.assertIn("ne peuvent pas être retransférés", request(app, _PATH, "a")[2])
                self.assertIsNone(db.receipt("a", 4))
                deposit, _ = get_form(request(app, "/depot", "a")[2])
                self.assertEqual(request(app, "/depot", "a", deposit)[0], "303 See Other")
                self.assertEqual(db.receipt("a", 4).order_count, 1)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                self.assertIn("A-port · 3 VC + 1 VT", request(app, "/rapport?monde=A0", "a")[2])
                db.publish(4)
                self.assertIn("A-port · 1 VC + 3 VT", request(app, "/rapport?monde=A0", "a")[2])
                self.assertNotIn("A-port · 1 VC + 3 VT", request(app, "/rapport?monde=A0", "b")[2])

    def test_no_conversion_form_when_class_is_unknown_or_profile_is_older(self):
        a, b, c = tuple(reports(STATE))
        unknown = PublishedReport(replace(a.knowledge, worlds=tuple(replace(w, details=None) for w in a.knowledge.worlds)))
        clock = lambda: H - TICK
        with TemporaryDirectory() as folder:
            for i, (profile, view) in enumerate(((STATE.profile, unknown), (MERCHANT_TRADE_PROFILE, a))):
                state = replace(STATE, profile=profile)
                with DurableGame.create(Path(folder) / str(i), _ACCOUNTS, (view, b, c), clock=clock,
                                        mode=Mode.AUTOMATED, first_turn=(state, H)) as db:
                    app = create_app(db, clock=clock, enable_submissions=True)
                    status, _, html = request(app, _PATH, "a")
                    self.assertEqual(status, "200 OK")
                    self.assertNotIn(_LABEL, html)
