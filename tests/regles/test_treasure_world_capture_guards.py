"""R02 III.6, VII.4 et VIII.1 : seules les captures de mondes transmettent les trésors posés."""

from dataclasses import replace
import unittest

from nebula.regles.errors import UnsupportedScenario
from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.state_checks import _check_snapshot
from nebula.regles.treasure_inventory import OrdinaryTreasure, TreasureLocation
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record
from tests.regles.test_world_gift_turn import BASE, CAPTURE, run


PIECE = OrdinaryTreasure("couronne-royale", TreasureLocation.WORLD, "P", "couronne", "royal")
TRACKED = replace(BASE, profile=COMPLETE_PROFILE, mp_loading_grants=(), treasures=(PIECE,))


class TreasureWorldCaptureGuardTests(unittest.TestCase):


    def test_ordinary_capture_requires_population_but_not_an_existing_player_owner(self):
        for population, owner, points in ((30, "B", 15), (0, None, 0)):
            with self.subTest(population=population):
                state = change(TRACKED, "P", owner=None, population=population)
                result = run(CAPTURE, state=state)
                self.assertEqual(record(result.phase("capture").worlds, "P").owner, owner)
                self.assertEqual(dict(result.score("B").motives).get("tresors_ordinaires", 0), points)
                self.assertEqual(result.treasures, (PIECE,))

    def test_opening_family_already_over_cap_remains_outside_slice(self):
        oversized = tuple(OrdinaryTreasure(f"piece-{i:02}", TreasureLocation.WORLD, "P",
                                           "serpe", f"qualificatif-{i:02}") for i in range(15))
        state = change(replace(TRACKED, treasures=oversized), "P", owner="B")
        with self.assertRaisesRegex(UnsupportedScenario, "^famille_de_tresors_hors_tranche$"):
            _check_snapshot(state)
