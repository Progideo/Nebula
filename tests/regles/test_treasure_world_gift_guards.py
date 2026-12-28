"""R02 VII.3.6, VIII.1 et NBL-D21 : un don réussi transmet les trésors posés, pas les flottes."""

from dataclasses import replace
import unittest

from nebula.regles.errors import UnsupportedScenario
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.result import Event
from nebula.regles.state import Fleet
from nebula.regles.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from nebula.regles.treasure_scores import SpecialTreasure
from tests.aides.parties import avec
from tests.regles.test_research_turn import record
from tests.regles.test_treasure_world_capture_guards import TRACKED
from tests.regles.test_world_gift_turn import CAPTURE, CAPTURE_GIFT, GIFT, published, run


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
INITIAL = replace(TRACKED, profile=COMPLETE_PROFILE)
RETURN = Order("retour", "B", Action.GIFT_WORLD, "P", "A")


class TreasureWorldGiftGuardTests(unittest.TestCase):
    def test_gift_credits_recipient_and_stable_homonymous_fleet_stays_with_donor(self):
        fleet = Fleet("P", "A", "P", 1, 0, 0, peaceful=True)
        diamond = SpecialTreasurePiece("diamant", FLEET, "P", SpecialTreasure.SMALL_DIAMOND)
        statue = OrdinaryTreasure("statue-ancienne", WORLD, "P", "statue", "ancien")
        state = avec(INITIAL, final_turn=INITIAL.turn, fleets=(*INITIAL.fleets, fleet), treasures=(diamond, statue))
        result = run(GIFT, state=state)
        self.assertIn(Event("17", "cadeau_monde", "P", "A", "B"), result.events)
        self.assertEqual(record(result.phase("16").worlds, "P").owner, "A")
        self.assertEqual(record(result.phase("17").worlds, "P").owner, "B")
        self.assertEqual(record(result.final.fleets, "P"), fleet)
        self.assertEqual(result.treasures, (diamond, statue))
        self.assertEqual(dict(result.score("A").motives)["tresors_speciaux"], 10)
        self.assertNotIn("tresors_ordinaires", dict(result.score("A").motives))
        self.assertEqual(result.score("B").motives,
                         (("tresors_ordinaires", 90), ("bonus_final_collections", 3000)))


    def test_missing_frozen_recipient_name_does_not_transfer_the_world_or_its_treasure(self):
        result = run(RETURN, CAPTURE, state=INITIAL, reports=published(INITIAL, b_names=("C",)))
        self.assertEqual(record(result.outcomes, RETURN.id).reason, "destinataire_non_autorise")
        self.assertEqual(record(result.phase("17").worlds, "P").owner, "B")
        self.assertEqual(result.score("B").motives, (("tresors_ordinaires", 15),))
        self.assertNotIn("tresors_ordinaires", dict(result.score("A").motives))

    def test_one_world_cannot_be_given_twice_in_the_phase(self):
        result = run(GIFT, CAPTURE_GIFT, state=INITIAL)
        self.assertEqual(result, run(CAPTURE_GIFT, GIFT, state=INITIAL))
        self.assertTrue(record(result.outcomes, GIFT.id).applied)
        self.assertEqual(record(result.outcomes, CAPTURE_GIFT.id).reason, "monde_non_possede")
        self.assertEqual(record(result.final.worlds, "P").owner, "B")
        self.assertEqual(result.score("B").motives, (("tresors_ordinaires", 15),))
        self.assertEqual(result.score("C").motives, ())


    def test_family_cap_uses_final_owner_not_intermediate_captor(self):
        pieces = tuple(OrdinaryTreasure(f"piece-{i:02}", WORLD, "P", "serpe", f"qualificatif-{i:02}")
                       for i in range(15))
        state = replace(INITIAL, treasures=pieces)
        with self.assertRaisesRegex(UnsupportedScenario, "^famille_de_tresors_hors_tranche$"):
            run(GIFT, state=state)
        back = run(RETURN, CAPTURE, state=state)
        self.assertEqual(record(back.final.worlds, "P").owner, "A")
        self.assertEqual(back.treasures, pieces)
        self.assertNotIn("tresors_familles", dict(back.score("B").motives))
