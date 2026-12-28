"""R02 III.4, V.3, VII.4 et NBL-D15 : capturer une enveloppe porteuse déjà vide."""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.result import Event
from nebula.regles.state import Fleet
from nebula.regles.treasure_inventory import TreasureLocation
from tests.aides.parties import avec
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record
from tests.regles.test_treasure_fleet_depletion_turn import ESCORT, INITIAL as DEPLETION_INITIAL
from tests.regles.test_treasure_fleet_move_turn import MOVE
from tests.regles.test_treasure_unload_turn import DIAMOND, SUPPORT
from tests.regles.test_world_gift_turn import run


WORLD = TreasureLocation.WORLD
INITIAL = replace(DEPLETION_INITIAL, profile=COMPLETE_PROFILE)
EMPTY = replace(SUPPORT, vc=0, vt=0, cargo_mp=0)
NEUTRAL = replace(EMPTY, owner=None, peaceful=False)


def orbit(carrier=EMPTY, *extras, treasures=(DIAMOND,)):
    return avec(INITIAL, treasures=treasures,
                   fleets=tuple(carrier if fleet.id == carrier.id else fleet for fleet in INITIAL.fleets) + extras)


class TreasureEmptyFleetCaptureTurnTests(unittest.TestCase):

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
