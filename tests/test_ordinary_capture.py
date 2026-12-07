from dataclasses import replace
from itertools import permutations
import unittest

from nebula.ordinary_capture import (
    CaptureDecision, CaptureOutsideSlice, CaptureSite, EmptyFleetDecision, OrbitFleet,
    WorldCaptureReason, classify_ordinary_capture,
)


def fleet(ident, owner, vc=0, vt=0, *, peaceful=False):
    return OrbitFleet(ident, owner, vc, vt, peaceful)


A = fleet("Fa", "A", 2)
B = fleet("Fb", "B", 0, 7)
EMPTY = fleet("Fe", "D", peaceful=True)
NEUTRAL = fleet("Fn", None)
UNPROTECTED = CaptureSite("P", 7, 0, 0)


class OrdinaryCaptureTests(unittest.TestCase):
    def test_single_player_in_war_captures_populated_world_and_all_empty_envelopes(self):
        own_vt = fleet("Fa2", "A", vt=2)
        third = replace(B, peaceful=True)
        forces = (A, own_vt, third, EMPTY, NEUTRAL)
        expected = CaptureDecision("A", WorldCaptureReason.CAPTURE, ("A",),
                                   (EmptyFleetDecision("Fe", "A"), EmptyFleetDecision("Fn", "A")))
        for former in ("P", None):
            world = replace(UNPROTECTED, owner=former)
            for order in permutations(forces):
                self.assertEqual(classify_ordinary_capture(world, order), expected)
        self.assertIsNone(NEUTRAL.owner)
        self.assertEqual(EMPTY.owner, "D")
        self.assertTrue(third.peaceful)

    def test_no_warship_neutralizes_empty_fleets_but_changes_no_populated_world_owner(self):
        forces = (EMPTY, NEUTRAL, replace(A, peaceful=True), replace(B, peaceful=True))
        for owner in ("P", None):
            world = replace(UNPROTECTED, owner=owner)
            self.assertEqual(classify_ordinary_capture(world, forces),
                             CaptureDecision(owner, WorldCaptureReason.NO_HOSTILE, (),
                                             (EmptyFleetDecision("Fe", None), EmptyFleetDecision("Fn", None))))

    def test_only_current_owner_keeps_unprotected_world_and_can_take_empty_fleets(self):
        world = replace(UNPROTECTED, owner="A")
        decision = classify_ordinary_capture(world, (A, EMPTY))
        self.assertEqual(decision, CaptureDecision("A", WorldCaptureReason.NO_HOSTILE, ("A",),
                                                   (EmptyFleetDecision("Fe", "A"),)))

    def test_protection_prevents_world_capture_and_is_itself_a_warship(self):
        for vi, vp in ((1, 0), (0, 1), (1, 1)):
            official = CaptureSite("P", 7, vi, vp)
            self.assertEqual(classify_ordinary_capture(official, (A,)),
                             CaptureDecision("P", WorldCaptureReason.PROTECTED, ("A", "P"), ()))
            # R-L01 : la protection du propriétaire suffit si elle est le seul camp encore en guerre.
            self.assertEqual(classify_ordinary_capture(official, (replace(A, peaceful=True), NEUTRAL)),
                             CaptureDecision("P", WorldCaptureReason.PROTECTED, ("P",),
                                             (EmptyFleetDecision("Fn", "P"),)))
            neutral = replace(official, owner=None)
            self.assertEqual(classify_ordinary_capture(neutral, (A,)),
                             CaptureDecision(None, WorldCaptureReason.PROTECTED, (None, "A"), ()))

    def test_two_war_owners_neutralize_a_populated_unprotected_world_without_arbitrary_winner(self):
        for former in (None, "A", "B", "P"):
            world = replace(UNPROTECTED, owner=former)
            expected = CaptureDecision(None, WorldCaptureReason.CONTESTED, ("A", "B"), ())
            self.assertEqual(classify_ordinary_capture(world, (A, B)), expected)
            self.assertEqual(classify_ordinary_capture(world, (B, A)), expected)

    def test_population_zero_is_neutral_even_with_one_candidate_or_remaining_protections(self):
        for owner in ("P", None):
            bare = CaptureSite(owner, 0, 0, 0)
            self.assertEqual(classify_ordinary_capture(bare, (A,)),
                             CaptureDecision(None, WorldCaptureReason.NO_POPULATION, ("A",), ()))
            guarded = replace(bare, vi=1)
            self.assertEqual(classify_ordinary_capture(guarded, (A,)),
                             CaptureDecision(None, WorldCaptureReason.NO_POPULATION, (None, "A"), ()))
        self.assertEqual(classify_ordinary_capture(bare, (EMPTY,)),
                         CaptureDecision(None, WorldCaptureReason.NO_POPULATION, (),
                                         (EmptyFleetDecision("Fe", None),)))

    def test_ambiguous_envelopes_are_not_arbitrarily_captured_or_neutralized(self):
        cases = (
            (UNPROTECTED, (A, B, EMPTY), "enveloppe_plusieurs_camps_hors_tranche"),
            (replace(UNPROTECTED, vi=1), (A, EMPTY), "enveloppe_plusieurs_camps_hors_tranche"),
            (replace(UNPROTECTED, vi=1), (EMPTY,), "enveloppe_tierce_sur_monde_protege_hors_tranche"),
            (CaptureSite(None, 7, 1, 0), (EMPTY,), "enveloppe_protection_neutre_hors_tranche"),
            (CaptureSite(None, 7, 1, 0), (A, EMPTY), "enveloppe_protection_neutre_hors_tranche"),
            (CaptureSite(None, 0, 0, 0), (A, EMPTY), "enveloppe_monde_sans_population_hors_tranche"),
        )
        for world, fleets, error in cases:
            for ordering in permutations(fleets):
                with self.subTest(world=world, forces=ordering):
                    with self.assertRaisesRegex(CaptureOutsideSlice, error):
                        classify_ordinary_capture(world, ordering)

    def test_non_ordinary_cases_and_invalid_phase_inputs_are_distinct(self):
        with self.assertRaisesRegex(CaptureOutsideSlice, "type_de_monde_hors_tranche"):
            classify_ordinary_capture(replace(UNPROTECTED, kind="trou_noir"), ())
        with self.assertRaisesRegex(CaptureOutsideSlice, "alliances_de_capture_hors_tranche"):
            classify_ordinary_capture(UNPROTECTED, (A, B), local_alliances=(("A", "B"),))
        with self.assertRaisesRegex(CaptureOutsideSlice, "flotte_neutre_armee_hors_tranche"):
            classify_ordinary_capture(UNPROTECTED, (replace(NEUTRAL, vc=1),))
        for world, forces in ((replace(UNPROTECTED, population=True), ()),
                              (replace(UNPROTECTED, vi=-1), ()), (replace(UNPROTECTED, owner=""), ()),
                              (UNPROTECTED, (A, A)), (UNPROTECTED, (replace(A, vc=-1),)),
                              (UNPROTECTED, (replace(NEUTRAL, peaceful=True),))):
            with self.subTest(world=world, forces=forces):
                with self.assertRaises(ValueError) as err:
                    classify_ordinary_capture(world, forces)
                self.assertNotIsInstance(err.exception, CaptureOutsideSlice)
