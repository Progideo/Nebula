"""Qui prend une flotte vide ? La réponse peut différer de celle du monde (NBL-D15)."""

from dataclasses import replace
from itertools import product
import unittest

from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import WorldIntel
from nebula.partie.projection import project_report
from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.ordinary_capture import CaptureSite, OrbitFleet, classify_ordinary_capture
from nebula.regles.state import Fleet
from tests.aides.parties import avec, rapport
from tests.aides.situation_trou_noir_emigration import B, change
from tests.aides.situation_trou_noir_traversee import A, JUMP, STATE as BASE, draws, run
from tests.regles.test_research_turn import record


STATE = replace(BASE, profile=COMPLETE_PROFILE)
A_VT = Fleet("A-transport", "A", "T", 0, 1, 0, peaceful=False)
A_OBSERVE = replace(A_VT, peaceful=True)
B_EMPTY = Fleet("B-enveloppe", "B", "T", 0, 0, 0, peaceful=True)
A_EMPTY = Fleet("A-enveloppe", "A", "T", 0, 0, 0, peaceful=True)
NEUTRAL = Fleet("neutre", None, "T", 0, 0, 0, peaceful=False)


def with_fleets(*fleets, state=STATE):
    return avec(state, fleets=(*state.fleets, *fleets))


def defended(owner="B"):
    return change(STATE, "T", owner=owner, population=5, cap=5, vi=1)


def report_with_fleets(prior, state):
    own = tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in state.fleets if f.owner == prior.player)
    return rapport(replace(prior, own_fleets=own))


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
        for profile in (COMPLETE_PROFILE, COMPLETE_PROFILE):
            with self.subTest(profile=profile.slice):
                # Là où la base refusait, l'issue est celle de NBL-D15 (NBL-D105).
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
        self.assertEqual(result, run(state=avec(initial, fleets=tuple(reversed(initial.fleets)))))
        site = record(result.final.worlds, "T")
        self.assertEqual((site.owner, site.population), (None, 0))
        for envelope in (B_EMPTY, NEUTRAL):
            self.assertEqual(record(result.final.fleets, envelope.id), replace(envelope, owner="A", peaceful=False))
        self.assertEqual(record(result.final.fleets, A_EMPTY.id), A_EMPTY)
        self.assertEqual(tuple((e.subject, e.player) for e in result.events if e.kind == "capture_flotte_vide"),
                         ((B_EMPTY.id, "A"), (NEUTRAL.id, "A")))
        # V6 prend les deux enveloppes pour A comme NBL-D15, le monde reste neutre (NBL-D105).
        fallback = run(state=replace(initial, profile=COMPLETE_PROFILE))
        self.assertEqual((fallback.final.worlds, fallback.final.fleets), (result.final.worlds, result.final.fleets))

    def test_no_camp_neutralizes_and_neutral_protection_and_alliances_are_bounded(self):
        result = run(state=with_fleets(A_OBSERVE, B_EMPTY, NEUTRAL))
        self.assertEqual(record(result.final.fleets, B_EMPTY.id), replace(B_EMPTY, owner=None, peaceful=False))
        self.assertEqual(record(result.final.fleets, NEUTRAL.id), NEUTRAL)
        shielded = with_fleets(A_VT, B_EMPTY, state=change(STATE, "T", vi=1))
        # Le VI du neutre et la VT d'A sont deux camps ; l'enveloppe de B devient neutre (NBL-D105).
        self.assertEqual(record(run(state=shielded).final.fleets, B_EMPTY.id),
                         replace(B_EMPTY, owner=None, peaceful=False))

    def test_d15_never_changes_the_classification_of_the_world(self):
        envelope = OrbitFleet("E", "B", 0, 0, True)
        for owner, population, vi, a_peace, b_peace in product((None, "P"), (0, 1), (0, 1), (False, True), (False, True)):
            site = CaptureSite(owner, population, vi, 0)
            fleets = (OrbitFleet("FA", "A", 0, 1, a_peace), OrbitFleet("FB", "B", 1, 0, b_peace))
            reference = classify_ordinary_capture(site, fleets)
            updated = classify_ordinary_capture(site, (*fleets, envelope))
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
