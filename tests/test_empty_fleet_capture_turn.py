"""D15. Le classement d'une enveloppe n'est pas celui du monde."""

from dataclasses import replace
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    EMPTY_FLEET_CAPTURE_PROFILE as PROFILE, Fleet, MERCHANT_CONVERSION_PROFILE, TRADE_PILOT_PROFILE, UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.knowledge import OwnFleet, WorldIntel, project_report
from nebula.ordinary_capture import CaptureOutsideSlice, CaptureSite, OrbitFleet, classify_ordinary_capture
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_black_hole_traversal import A, B, JUMP, MEMBERS, STATE as BASE, change, draws, record, run
from test_pilot_end_to_end import request
from test_turns import H, TICK
from parite_fuzz import before_p3


STATE = replace(BASE, profile=PROFILE)
A_VT = Fleet("A-transport", "A", "T", 0, 1, 0, peaceful=False)
A_OBSERVE = replace(A_VT, peaceful=True)
B_EMPTY = Fleet("B-enveloppe", "B", "T", 0, 0, 0, peaceful=True)
A_EMPTY = Fleet("A-enveloppe", "A", "T", 0, 0, 0, peaceful=True)
NEUTRAL = Fleet("neutre", None, "T", 0, 0, 0, peaceful=False)


def with_fleets(*fleets, state=STATE):
    return replace(state, fleets=(*state.fleets, *fleets))


def defended(owner="B"):
    return change(STATE, "T", owner=owner, population=5, cap=5, vi=1)


def report_with_fleets(prior, state):
    own = tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in state.fleets if f.owner == prior.player)
    return PublishedReport(replace(prior, own_fleets=own))


class EmptyFleetCaptureTests(unittest.TestCase):
    def test_protected_owner_and_foreign_vt_are_two_camps_without_award(self):
        state = with_fleets(A_VT, B_EMPTY, NEUTRAL, state=defended())
        result = run(state=state)
        self.assertEqual(record(result.final.worlds, "T").owner, "B")
        self.assertEqual(record(result.final.fleets, A_VT.id), A_VT)
        self.assertEqual(record(result.final.fleets, B_EMPTY.id), replace(B_EMPTY, owner=None, peaceful=False))
        self.assertEqual(record(result.final.fleets, NEUTRAL.id), NEUTRAL)
        self.assertEqual([(e.kind, e.subject) for e in result.events if e.phase == "capture"],
                         [("neutralisation_flotte_vide", B_EMPTY.id)])
        for profile in (TRADE_PILOT_PROFILE, MERCHANT_CONVERSION_PROFILE):
            with self.subTest(profile=profile.slice):
                with before_p3(profile), self.assertRaisesRegex(UnsupportedScenario,
                                                                "enveloppe_plusieurs_camps_hors_tranche"):
                    run(state=replace(state, profile=profile))
                # NBL-D105 (lot P3) : là où la base refusait, l'issue est celle de D15.
                fallback = run(state=replace(state, profile=profile))
                self.assertEqual((fallback.final.worlds, fallback.final.fleets),
                                 (result.final.worlds, result.final.fleets))

        # Deux camps en orbite sur un monde non protégé gardent également
        # le classement du monde et celui de l'enveloppe séparés.
        b_war = Fleet("B-armee", "B", "T", 1, 0, 0, peaceful=False)
        unprotected = change(with_fleets(A_VT, b_war, A_EMPTY), "T", owner="B", population=5, cap=5)
        settled = run(state=unprotected)
        self.assertIsNone(record(settled.final.worlds, "T").owner)
        self.assertEqual(record(settled.final.fleets, A_EMPTY.id), replace(A_EMPTY, owner=None, peaceful=False))
        self.assertEqual((project_report(settled, A).knowledge.encounters,
                          project_report(settled, B).knowledge.encounters), (("B",), ("A",)))

    def test_one_camp_takes_empty_envelopes_not_the_uninhabited_world(self):
        initial = with_fleets(A_VT, B_EMPTY, A_EMPTY, NEUTRAL)
        result = run(state=initial)
        self.assertEqual(result, run(state=replace(initial, fleets=tuple(reversed(initial.fleets)))))
        site = record(result.final.worlds, "T")
        self.assertEqual((site.owner, site.population), (None, 0))
        for envelope in (B_EMPTY, NEUTRAL):
            self.assertEqual(record(result.final.fleets, envelope.id), replace(envelope, owner="A", peaceful=False))
        self.assertEqual(record(result.final.fleets, A_EMPTY.id), A_EMPTY)
        self.assertEqual(tuple((e.subject, e.player) for e in result.events if e.kind == "capture_flotte_vide"),
                         ((B_EMPTY.id, "A"), (NEUTRAL.id, "A")))
        with before_p3(TRADE_PILOT_PROFILE), self.assertRaisesRegex(UnsupportedScenario,
                                                                    "enveloppe_monde_sans_population_hors_tranche"):
            run(state=replace(initial, profile=TRADE_PILOT_PROFILE))
        # NBL-D105 (lot P3) : v6 prend les deux enveloppes pour A comme D15, le monde reste neutre.
        fallback = run(state=replace(initial, profile=TRADE_PILOT_PROFILE))
        self.assertEqual((fallback.final.worlds, fallback.final.fleets), (result.final.worlds, result.final.fleets))

    def test_no_camp_neutralizes_and_neutral_protection_and_alliances_are_bounded(self):
        result = run(state=with_fleets(A_OBSERVE, B_EMPTY, NEUTRAL))
        self.assertEqual(record(result.final.fleets, B_EMPTY.id), replace(B_EMPTY, owner=None, peaceful=False))
        self.assertEqual(record(result.final.fleets, NEUTRAL.id), NEUTRAL)
        shielded = with_fleets(A_VT, B_EMPTY, state=change(STATE, "T", vi=1))
        with before_p3(PROFILE), self.assertRaisesRegex(UnsupportedScenario, "enveloppe_protection_neutre_hors_tranche"):
            run(state=shielded)
        # NBL-D105 (lot P3) : le VI du neutre et la VT d'A sont deux camps ; l'enveloppe de B devient neutre.
        self.assertEqual(record(run(state=shielded).final.fleets, B_EMPTY.id),
                         replace(B_EMPTY, owner=None, peaceful=False))
        with self.assertRaisesRegex(CaptureOutsideSlice, "alliances_de_capture_hors_tranche"):
            classify_ordinary_capture(CaptureSite(None, 0, 0, 0), tuple(),
                                      local_alliances=(("A", "B"),), complete_envelopes=True)
        with self.assertRaisesRegex(CaptureOutsideSlice, "flotte_neutre_armee_hors_tranche"):
            classify_ordinary_capture(CaptureSite(None, 0, 0, 0), (OrbitFleet("N", None, 1, 0, False),),
                                      complete_envelopes=True)

    def test_d15_never_changes_the_classification_of_the_world(self):
        envelope = OrbitFleet("E", "B", 0, 0, True)
        for owner, population, vi, a_peace, b_peace in product((None, "P"), (0, 1), (0, 1), (False, True), (False, True)):
            site = CaptureSite(owner, population, vi, 0)
            fleets = (OrbitFleet("FA", "A", 0, 1, a_peace), OrbitFleet("FB", "B", 1, 0, b_peace))
            reference = classify_ordinary_capture(site, fleets)
            if vi and (owner is None or population == 0):
                with self.assertRaisesRegex(CaptureOutsideSlice, "enveloppe_protection_neutre_hors_tranche"):
                    classify_ordinary_capture(site, (*fleets, envelope), complete_envelopes=True)
            else:
                updated = classify_ordinary_capture(site, (*fleets, envelope), complete_envelopes=True)
                self.assertEqual(replace(updated, empty_fleets=()), reference)

    def test_full_black_hole_loss_is_captured_at_exit_but_does_not_create_contact(self):
        initial = with_fleets(A_OBSERVE, state=defended())
        result = run(JUMP, state=initial, plan=draws("T", 5, ()))
        at_exit, final = (record(result.phase(p).fleets, "SONDE") for p in ("14", "capture"))
        self.assertEqual((at_exit.owner, at_exit.world, at_exit.vc, at_exit.vt, at_exit.cargo_mp),
                         ("A", "T", 0, 0, 0))
        self.assertTrue(at_exit.peaceful)
        self.assertEqual(final, replace(at_exit, owner="B", peaceful=False))
        self.assertEqual(record(result.final.worlds, "T").owner, "B")
        a, b = (project_report(result, report_with_fleets(view, initial).knowledge) for view in (A, B))
        self.assertEqual((a.orders[0].id, a.orders[0].passage.exit), (JUMP.id, "T"))
        self.assertNotIn("SONDE", {f.id for f in a.knowledge.own_fleets})
        self.assertFalse(record(b.knowledge.own_fleets, "SONDE").peaceful)
        self.assertFalse(a.knowledge.encounters)
        self.assertFalse(b.knowledge.encounters)
        self.assertFalse(b.orders)
        self.assertEqual(record(b.knowledge.worlds, "BH"), WorldIntel("BH"))

        # Le propriétaire qui n'a qu'une enveloppe vide ne rencontre pas A
        # quand A visite en paix, même sans qu'il y ait eu téléportation.
        ordinary = run(state=with_fleets(A_OBSERVE, B_EMPTY, state=defended()))
        self.assertEqual(record(ordinary.final.fleets, B_EMPTY.id), B_EMPTY)
        self.assertFalse(project_report(ordinary, A).knowledge.encounters)
        self.assertFalse(project_report(ordinary, B).knowledge.encounters)

    def test_sqlite_report_and_replay_keep_the_captured_posture_and_private_result(self):
        initial = defended()
        now = H - TICK
        clock = lambda: now
        reports = tuple(report_with_fleets(view, initial) for view in (A, B))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "arbitrage.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(initial, H)) as db:
                self.assertEqual(db.submit("compte-A", 4, (JUMP,)).receipt.order_count, 1)
                now = H
                db.close(4)
                db.prepare_draws(4, draws("T", 5, ()))
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-B", 4)
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                for account, prior in zip(("compte-A", "compte-B"), reports):
                    self.assertEqual(db.report(account, 3), prior)
                    self.assertFalse(db.report(account).knowledge.encounters)
                self.assertFalse(record(db.report("compte-B").knowledge.own_fleets, "SONDE").peaceful)
                a, b = (request(create_app(db, clock=clock), "/rapport", account)[2]
                        for account in ("compte-A", "compte-B"))
                self.assertIn("Passage par le trou noir", a)
                self.assertNotIn("Passage par le trou noir", b)
                self.assertEqual(record(db.report("compte-A").knowledge.worlds, "T"), WorldIntel("T"))
                dossier = capture_replay(db, 4)
                result = db._read()[0]._publication._resolved[4].result
            path.unlink()
            self.assertEqual(replay(dossier), result)
