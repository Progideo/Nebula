"""Le brouillon de phase 11 n’utilise que les flottes du rapport publié."""

from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, EMPTY_FLEET_CAPTURE_PROFILE, Fleet, ObservationResearchPlayer, Profile
from nebula.drafts import choices
from nebula.durable import DurableGame
from nebula.knowledge import TotalFleet
from nebula.publication import PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_pilot_end_to_end import get_form, options, request
import test_transferts_flottes as legacy
from test_turns import H, TICK
from test_vessel_transfers import A, B, SEEN_B, STATE


_ADDR = "/ordres?monde=WA"
_NEUTRAL = Fleet("NEUTRE", None, "WA", 0, 0, 0, False)
_DISTANT = Fleet("DISTANTE", "B", "WB", 1, 1, 0)
_STATE = replace(STATE, profile=EMPTY_FLEET_CAPTURE_PROFILE, fleets=(*STATE.fleets, _NEUTRAL, _DISTANT),
                 players=tuple(ObservationResearchPlayer(**asdict(player)) for player in STATE.players))


class OrdinaryTransfersWebTests(unittest.TestCase):
    def test_ground_and_fleet_transfers_are_deposited_then_published_by_owner(self):
        now = H - TICK
        clock = lambda: now
        a = PublishedReport(A, (*SEEN_B, TotalFleet("NEUTRE", None, "WA", 0), TotalFleet("DISTANTE", "B", "WB", 2)))
        b = PublishedReport(B, (TotalFleet("FA", "A", "WA", 3),))
        with TemporaryDirectory() as tmp:
            with DurableGame.create(Path(tmp) / "game.sqlite", {"a": "A", "b": "B"}, (a, b), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(_STATE, H)) as db:
                app = create_app(db, clock=clock, enable_submissions=True)
                status, _, page = request(app, _ADDR, "a")
                self.assertEqual(status, "200 OK")
                for action, destinations in ((Action.TRANSFER_VC, ["FB"]), (Action.TRANSFER_VT, ["FB"]),
                                             (Action.TRANSFER_VI_TO_FLEET, ["FA", "FB"]),
                                             (Action.TRANSFER_VP_TO_FLEET, ["FA", "FB"])):
                    _, fragment = get_form(page, operation="ajouter", action=action.value)
                    self.assertEqual(options(fragment, "cible"), destinations)
                for action in (Action.VI_TO_VP, Action.TRANSFER_VC_TO_VI, Action.TRANSFER_VC_TO_VP):
                    _, fragment = get_form(page, operation="ajouter", action=action.value)
                    self.assertNotIn('name="cible"', fragment)
                _, _, visiting = request(app, _ADDR, "b")
                get_form(visiting, operation="ajouter", action=Action.TRANSFER_VC_TO_VI.value)
                self.assertNotIn('value="transferer_vi_vers_vp"', visiting)

                form, _ = get_form(page, operation="ajouter", action=Action.TRANSFER_VC.value)
                for target in ("NEUTRE", "DISTANTE", "FA", "MANQUANTE"):
                    proposed = dict(form, quantite="1", cible=target)
                    self.assertEqual(request(app, "/ordres", "a", proposed)[0], "404 Not Found")

                for action, target in ((Action.VI_TO_VP, None), (Action.TRANSFER_VI_TO_FLEET, "FB"),
                                       (Action.TRANSFER_VC, "FB")):
                    current = request(app, _ADDR, "a")[2]
                    form, _ = get_form(current, operation="ajouter", action=action.value)
                    form["quantite"] = "1"
                    if target is not None:
                        form["cible"] = target
                    self.assertEqual(request(app, "/ordres", "a", form)[0], "303 See Other")

                draft = request(app, _ADDR, "a")[2]
                self.assertIn('data-monde="WA"', draft)
                form, _ = get_form(draft, operation="apercu")
                self.assertEqual(request(app, "/ordres", "a", form)[0], "303 See Other")
                self.assertIn("ne peuvent pas être retransférés", request(app, _ADDR, "a")[2])
                self.assertIsNone(db.receipt("a", 4))
                form, _ = get_form(request(app, "/depot", "a")[2])
                self.assertEqual(request(app, "/depot", "a", form)[0], "303 See Other")
                self.assertEqual(db.receipt("a", 4).order_count, 3)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                self.assertEqual(db.report("a"), a)
                self.assertEqual(db.report("b"), b)
                db.publish(4)
                self.assertEqual(len(db.report("a").orders), 3)
                self.assertEqual(db.report("b").orders, ())
                self.assertIn("FA · 1 VC + 1 VT", request(app, "/rapport?monde=WA", "a")[2])
                self.assertIn("FB · 3 VC + 1 VT", request(app, "/rapport?monde=WA", "b")[2])

    def test_ground_stock_diagnostic_names_the_requested_protection(self):
        clock = lambda: H - TICK
        reports = (PublishedReport(A, SEEN_B), PublishedReport(B))
        for action, ship in ((Action.TRANSFER_VI_TO_FLEET, "VI"), (Action.TRANSFER_VP_TO_FLEET, "VP")):
            with self.subTest(ship=ship), TemporaryDirectory() as tmp:
                with DurableGame.create(Path(tmp) / "stock.sqlite", {"a": "A", "b": "B"}, reports,
                                        clock=clock, mode=Mode.AUTOMATED, first_turn=(_STATE, H)) as db:
                    app = create_app(db, clock=clock, enable_submissions=True)
                    form, _ = get_form(request(app, _ADDR, "a")[2], operation="ajouter", action=action.value)
                    self.assertEqual(request(app, "/ordres", "a", dict(form, cible="FB", quantite="999"))[0],
                                     "303 See Other")
                    form, _ = get_form(request(app, _ADDR, "a")[2], operation="apercu")
                    self.assertEqual(request(app, "/ordres", "a", form)[0], "303 See Other")
                    self.assertIn(f"Pas assez de {ship} connus sur ce monde pour cet ordre.",
                                  request(app, _ADDR, "a")[2])
                    self.assertIsNone(db.receipt("a", 4))

    def test_initial_profile_keeps_its_original_scope(self):
        offered = {option.action for option in choices(A, "WA", Profile(), foreign_fleets=SEEN_B)}
        self.assertIn(Action.VP_TO_VI, offered)
        self.assertFalse(offered & {Action.TRANSFER_VC, Action.TRANSFER_VT, Action.VI_TO_VP, Action.TRANSFER_VI_TO_FLEET})

    def test_fleet_transfer_profile_reads_the_same_public_recipient_list_for_saisie_and_depot(self):
        clock = lambda: H - TICK
        reports = (PublishedReport(legacy.A, legacy.FLEETS_A), PublishedReport(legacy.B, legacy.FLEETS_B),
                   PublishedReport(legacy.C))
        with TemporaryDirectory() as tmp:
            with DurableGame.create(Path(tmp) / "t05.sqlite", legacy.MEMBERS, reports,
                                    clock=clock, mode=Mode.AUTOMATED, first_turn=(legacy.STATE, H)) as db:
                app = create_app(db, clock=clock, enable_submissions=True)
                _, _, page = request(app, "/ordres?monde=A0", "compte-a")
                form, fragment = get_form(page, operation="ajouter", action=Action.TRANSFER_VC.value)
                self.assertEqual(options(fragment, "cible"), ["FB", "FC"])
                self.assertNotIn('value="transferer_vi_vers_vp"', page)
                self.assertEqual(request(app, "/ordres", "compte-a", dict(form, cible="FB", quantite="1"))[0],
                                 "303 See Other")
                deposit, _ = get_form(request(app, "/depot", "compte-a")[2])
                self.assertEqual(request(app, "/depot", "compte-a", deposit)[0], "303 See Other")
                self.assertEqual(db.receipt("compte-a", 4).order_count, 1)
