"""R02 VII.2/VII.4 et D15 : un monde neutre protégé compte comme camp en guerre."""

from dataclasses import replace
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Event, Fleet, NEUTRAL_MINES_PROFILE, NEUTRAL_PROTECTED_ENVELOPES_PROFILE, UnsupportedScenario
from nebula.durable import DurableGame
from nebula.ordinary_capture import CaptureOutsideSlice, CaptureSite, OrbitFleet, classify_ordinary_capture
from nebula.publication import PlayerAccessDenied
from nebula.turns import Mode
from test_plunder_declarations_turn import MEMBERS, STATE, published, resolve
from test_radar_projection import change
from test_research_turn import record
from test_turns import H, TICK
from parite_fuzz import before_p3


PROFILE = NEUTRAL_PROTECTED_ENVELOPES_PROFILE
EMPTY = Fleet("enveloppe-B", "B", "N", 0, 0, 0, peaceful=True)
NEUTRAL = Fleet("enveloppe-neutre", None, "N", 0, 0, 0, peaceful=False)
B = Fleet("flotte-B", "B", "N", 0, 1, 0, peaceful=False)


def situation(*fleets, population=0, vi=1, vp=0):
    state = change(STATE, "N", owner=None, population=population, cap=5, vi=vi, vp=vp)
    return replace(state, profile=PROFILE, fleets=(*fleets, EMPTY, NEUTRAL))


class NeutralProtectedEnvelopesTests(unittest.TestCase):
    def test_neutral_protections_are_a_camp_with_or_without_another_war_camp(self):
        for population, (vi, vp), fleet in product((0, 5), ((1, 0), (0, 1)), (None, B, replace(B, peaceful=True))):
            with self.subTest(population=population, vi=vi, vp=vp, fleet=fleet):
                initial = situation(*(() if fleet is None else (fleet,)), population=population, vi=vi, vp=vp)
                at_capture = resolve(initial=initial).phase("capture")
                self.assertEqual(record(at_capture.worlds, "N"), record(initial.worlds, "N"))
                self.assertEqual(record(at_capture.fleets, EMPTY.id), replace(EMPTY, owner=None, peaceful=False))
                self.assertEqual(record(at_capture.fleets, NEUTRAL.id), NEUTRAL)
                if fleet is not None:
                    self.assertEqual(record(at_capture.fleets, fleet.id), fleet)
                if population == 0 and vi == 1:
                    older = replace(initial, profile=NEUTRAL_MINES_PROFILE)
                    with before_p3(NEUTRAL_MINES_PROFILE), self.assertRaisesRegex(
                            UnsupportedScenario, "enveloppe_protection_neutre_hors_tranche"):
                        resolve(initial=older)
                    # NBL-D105 (lot P3) : là où `neutralisation-mines/1` refusait, même capture que ce profil.
                    fallback = resolve(initial=older).phase("capture")
                    self.assertEqual((fallback.worlds, fallback.fleets), (at_capture.worlds, at_capture.fleets))

    def test_with_no_neutral_protections_left_the_single_war_camp_takes_only_the_fleets(self):
        foreign = replace(EMPTY, owner="C")
        initial = replace(situation(B), fleets=(B, foreign, NEUTRAL))
        protected = resolve(initial=initial)
        self.assertIsNone(record(protected.phase("capture").fleets, foreign.id).owner)
        after_losses = change(initial, "N", vi=0)
        result = resolve(initial=after_losses)
        capture = result.phase("capture")
        self.assertEqual(record(capture.worlds, "N"), record(after_losses.worlds, "N"))
        for envelope in (foreign, NEUTRAL):
            self.assertEqual(record(capture.fleets, envelope.id), replace(envelope, owner="B", peaceful=False))
        self.assertNotIn("piratage_flotte", {e.kind for e in result.events})

    def test_piracy_can_take_a_neutral_envelope_later_at_the_inclusive_threshold(self):
        for vc, peaceful, outcome in ((2, False, None), (3, False, "A"), (3, True, None)):
            with self.subTest(vc=vc, peaceful=peaceful):
                pirate = Fleet("flotte-A", "A", "N", vc, 0, 0, peaceful=peaceful)
                initial = situation(pirate, population=5)
                result = resolve(initial=initial)
                self.assertEqual(result, resolve(initial=replace(initial, fleets=initial.fleets[::-1])))
                self.assertEqual(result.draws, ())
                for envelope in (EMPTY, NEUTRAL):
                    for phase, owner in (("capture", None), ("16", None), ("piratage", outcome)):
                        frame = result.phase(phase)
                        self.assertEqual(record(frame.fleets, envelope.id), replace(envelope, owner=owner, peaceful=False))
                        self.assertEqual(record(frame.worlds, "N"), record(initial.worlds, "N"))
                events = {(e.phase, e.kind, e.subject) for e in result.events}
                self.assertIn(("capture", "neutralisation_flotte_vide", EMPTY.id), events)
                self.assertNotIn(("capture", "capture_flotte_vide", EMPTY.id), events)
                self.assertEqual(("piratage", "piratage_flotte", EMPTY.id) in events, outcome == "A")

    def test_armed_neutrals_and_alliances_are_still_outside_the_slice(self):
        site = CaptureSite(None, 0, 1, 0)
        with self.assertRaisesRegex(CaptureOutsideSlice, "flotte_neutre_armee_hors_tranche"):
            classify_ordinary_capture(site, (OrbitFleet("FN", None, 1, 0, False),),
                                      complete_envelopes=True, neutral_protected_envelopes=True)
        with self.assertRaisesRegex(CaptureOutsideSlice, "alliances_de_capture_hors_tranche"):
            classify_ordinary_capture(site, (), local_alliances=(("A", "B"),),
                                      complete_envelopes=True, neutral_protected_envelopes=True)

    def test_publish_after_reopen_and_replay_keep_the_events_private(self):
        initial = situation(B)
        control = replace(initial, fleets=(B, replace(EMPTY, owner=None, peaceful=False), NEUTRAL))
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as directory:
            path = Path(directory) / "arbitrage.sqlite3"
            publications = []
            for state in (initial, control):
                now = H - TICK
                with DurableGame.create(path, MEMBERS, published(state), clock=clock, mode=Mode.AUTOMATED,
                                        first_turn=(state, H)) as db:
                    now = H
                    db.close(4)
                    db.prepare_draws(4, {})
                    db.resolve(4)
                    with self.assertRaises(PlayerAccessDenied):
                        db.report("compte-B", 4)
                with DurableGame.reopen(path, clock=clock) as db:
                    db.publish(4)
                    publication = tuple(db.report(f"compte-{name}", 4) for name in "ABC")
                    self.assertNotIn(EMPTY.id, {f.id for f in publication[1].knowledge.own_fleets})
                    result = db._read()[0]._publication._resolved[4].result
                    dossier = capture_replay(db, 4)
                path.unlink()
                self.assertEqual(replay(dossier), result)
                if state == initial:
                    self.assertIn(Event("capture", "neutralisation_flotte_vide", EMPTY.id, "B", "N"), result.events)
                publications.append(publication)
            self.assertEqual(publications[0], publications[1])
