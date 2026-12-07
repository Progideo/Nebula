"""R02 III.4, V.3, VII.4 et D15 : capturer une enveloppe porteuse déjà vide."""

from dataclasses import replace
import unittest

from nebula.coloniser import (
    Action, DEPLETED_FLEET_TREASURES_PROFILE, EMPTY_FLEET_CAPTURE_TREASURES_PROFILE,
    Event, Fleet, Order, UnsupportedScenario,
)
from nebula.treasure_inventory import TreasureLocation, same_treasure_catalogue
from test_radar_projection import change
from test_research_turn import record
from test_treasure_fleet_depletion_turn import ESCORT, INITIAL as DEPLETION_INITIAL, SHOT, SMALL, armed_state
from test_treasure_fleet_move_turn import MOVE
from test_treasure_transfer_turn import LOAD
from test_treasure_unload_turn import DIAMOND, DROP_DIAMOND, SUPPORT
from test_world_gift_turn import run


WORLD = TreasureLocation.WORLD
INITIAL = replace(DEPLETION_INITIAL, profile=EMPTY_FLEET_CAPTURE_TREASURES_PROFILE)
EMPTY = replace(SUPPORT, vc=0, vt=0, cargo_mp=0)
NEUTRAL = replace(EMPTY, owner=None, peaceful=False)


def orbit(carrier=EMPTY, *extras, treasures=(DIAMOND,)):
    return replace(INITIAL, treasures=treasures,
                   fleets=tuple(carrier if fleet.id == carrier.id else fleet for fleet in INITIAL.fleets) + extras)


class TreasureEmptyFleetCaptureTurnTests(unittest.TestCase):
    def test_neutral_envelope_is_recovered_without_capturing_an_uninhabited_world(self):
        state = change(orbit(NEUTRAL, ESCORT), "P", owner=None, population=0)
        turn = run(state=state)
        self.assertEqual(record(turn.phase("14").fleets, "P"), NEUTRAL)
        self.assertEqual(record(turn.phase("capture").fleets, "P"), replace(NEUTRAL, owner="C"))
        self.assertIsNone(record(turn.final.worlds, "P").owner)
        self.assertIn(Event("capture", "capture_flotte_vide", "P", "C", "P"), turn.events)
        self.assertEqual(turn.treasures, (DIAMOND,))
        self.assertTrue(same_treasure_catalogue(state.treasures, turn.treasures))
        self.assertEqual(turn.score("C").motives, (("tresors_speciaux", 10),))
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(state=replace(state, profile=DEPLETED_FLEET_TREASURES_PROFILE))

    def test_initial_owner_becomes_neutral_without_an_armed_camp_or_with_two_camps(self):
        opposing = Fleet("escorte-A", "A", "P", 1, 0, 0, peaceful=False)
        for camps in ((), (opposing, ESCORT)):
            with self.subTest(camps=camps):
                turn = run(state=orbit(EMPTY, *camps))
                self.assertEqual(record(turn.phase("14").fleets, "P"), EMPTY)
                self.assertEqual(record(turn.final.fleets, "P"), NEUTRAL)
                self.assertIn(Event("capture", "neutralisation_flotte_vide", "P", "B", "P"), turn.events)
                self.assertEqual(turn.treasures, (DIAMOND,))
                self.assertTrue(all("tresors_speciaux" not in dict(score.motives) for score in turn.scores))

    def test_same_owner_and_peaceful_posture_remain_unchanged_when_no_attribution_needed(self):
        own_escort = replace(ESCORT, id="escorte-B", owner="B")
        result = run(MOVE, state=change(orbit(EMPTY, own_escort), "P", owner="B"))
        self.assertEqual(record(result.final.fleets, "P"), EMPTY)
        self.assertEqual(record(result.outcomes, MOVE.id).reason, "flotte_vide")
        self.assertNotIn("deplacement", {event.kind for event in result.events})
        self.assertFalse(any(event.phase == "capture" and event.subject == "P" for event in result.events))
        self.assertIn(("tresors_speciaux", 10), result.score("B").motives)

    def test_carrier_can_receive_treasure_at_12_and_be_captured_as_empty(self):
        ground = replace(DIAMOND, location=WORLD)
        load = replace(LOAD, subject=ground.id)
        state = orbit(EMPTY, ESCORT, treasures=(ground,))
        result = run(load, state=state)
        self.assertIn(Event("12", "chargement_tresor", ground.id, "A", "P"), result.events)
        self.assertEqual(record(result.phase("14").fleets, "P"), EMPTY)
        self.assertEqual(record(result.phase("capture").fleets, "P"), replace(EMPTY, owner="C", peaceful=False))
        self.assertEqual(result.treasures, (DIAMOND,))
        self.assertEqual(result.score("C").motives, (("tresors_speciaux", 10),))

    def test_support_11_or_partial_hits_do_not_enter_the_empty_envelope_exception(self):
        donor = Fleet("renfort", "B", "P", 2, 0, 0, peaceful=True)
        reinforce = Order("renfort", "B", Action.TRANSFER_VC, donor.id, "P", 1)
        state = orbit(EMPTY, donor)
        self.assertTrue(record(run(reinforce, state=replace(state, treasures=())).outcomes, reinforce.id).applied)
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(reinforce, state=state)
        partial = replace(armed_state(replace(SMALL, vc=4, vt=13, cargo_mp=12)), profile=INITIAL.profile)
        control = run(SHOT, MOVE, state=replace(partial, treasures=()))
        f = record(control.phase("14").fleets, "P")
        self.assertGreater(f.vc + f.vt, 0)
        self.assertLess(f.vc + f.vt, 17)
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(SHOT, MOVE, state=partial)

    def test_no_longer_carrying_a_treasure_only_keeps_the_older_stability_guard(self):
        state = orbit(EMPTY, ESCORT)
        self.assertEqual(record(run(state=state).phase("capture").fleets, "P").owner, "C")
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(DROP_DIAMOND, state=state)

    def test_pirate_cannot_acquire_a_treasure_envelope_after_d15_neutrality(self):
        pirate = Fleet("pirate-A", "A", "P", 4, 0, 0, peaceful=False)
        state = orbit(NEUTRAL, pirate, ESCORT)
        control = run(state=replace(state, treasures=()))
        self.assertIsNone(record(control.phase("capture").fleets, "P").owner)
        self.assertEqual(record(control.phase("piratage").fleets, "P").owner, "A")
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(state=state)
