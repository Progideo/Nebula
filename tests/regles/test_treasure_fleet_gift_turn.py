"""R02 VII.3.6, VIII.1 et NBL-D19 : les pièces restent à bord d'une flotte réellement donnée."""

from dataclasses import replace
import unittest

from nebula.regles.errors import InvalidTurn
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.treasure_inventory import TreasureLocation
from tests.regles.test_research_turn import record
from tests.regles.test_treasure_fleet_move_turn import MOVE
from tests.regles.test_treasure_transfer_turn import INITIAL as TRANSFER_INITIAL
from tests.regles.test_treasure_unload_turn import DIAMOND, PIECE, RELIC, SUPPORT
from tests.regles.test_world_gift_turn import GIFT as GIFT_WORLD, published, run


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
GIVE = Order("cadeau-flotte-B", "B", Action.GIFT_FLEET, SUPPORT.id, "C")
INITIAL = replace(TRANSFER_INITIAL, profile=COMPLETE_PROFILE)


class TreasureFleetGiftTurnTests(unittest.TestCase):

    def test_world_and_fleet_gifts_with_same_identifier_remain_independent(self):
        state = replace(INITIAL, final_turn=INITIAL.turn, treasures=(PIECE, DIAMOND))
        result = run(GIVE, GIFT_WORLD, state=state)
        self.assertEqual(result, run(GIFT_WORLD, GIVE, state=state))
        self.assertEqual(record(result.final.worlds, "P").owner, "B")
        self.assertEqual(record(result.final.fleets, "P").owner, "C")
        self.assertEqual(result.treasures, (PIECE, DIAMOND))
        self.assertEqual(result.score("B").motives[-2:],
                         (("tresors_ordinaires", 15), ("bonus_final_collections", 1000)))
        self.assertEqual(result.score("C").motives, (("tresors_speciaux", 10),))


    def test_unknown_destination_does_not_rebase_current_fleet_owner(self):
        state = replace(INITIAL, treasures=(DIAMOND,))
        result = run(GIVE, state=state, reports=published(state, b_names=("A",)))
        self.assertEqual(record(result.outcomes, GIVE.id).reason, "destinataire_non_autorise")
        self.assertNotIn("cadeau_flotte", {event.kind for event in result.events})
        self.assertEqual(record(result.final.fleets, "P"), SUPPORT)
        self.assertEqual(result.treasures, (DIAMOND,))
        self.assertIn(("tresors_speciaux", 10), result.score("B").motives)
        self.assertEqual(result.score("C").motives, ())

    def test_fleet_gift_stays_exclusive_with_move_and_combat(self):
        shot = Order("tir-porteuse", "B", Action.FIRE, "P", "FC")
        for competing in (MOVE, shot):
            with self.subTest(competing=competing), self.assertRaisesRegex(InvalidTurn, "^ordres_exclusifs$"):
                run(GIVE, competing, state=replace(INITIAL, treasures=(RELIC,)))
