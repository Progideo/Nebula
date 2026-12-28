"""Les points des trésors qui ne bougent pas (R02 § III.6 pp. 11–13, § VI.3.1 p. 29 et § VIII.1 p. 48)."""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.state import Fleet, World
from nebula.regles.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from nebula.regles.treasure_scores import SpecialTreasure
from tests.aides.parties import avec
from tests.regles.test_ali_intelligence_turn import STATE as ALI_STATE, resolve


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
CURSED = OrdinaryTreasure("c-maudite", WORLD, "P", "couronne", "maudit")
ROYAL = OrdinaryTreasure("c-royale", WORLD, "P", "couronne", "royal")
DIAMOND = SpecialTreasurePiece("diamant-petit", WORLD, "P", SpecialTreasure.SMALL_DIAMOND)
NEUTRAL = SpecialTreasurePiece("neutre", WORLD, "Z", SpecialTreasure.GIANT_DIAMOND)
STATUE = OrdinaryTreasure("statue-ancienne", FLEET, "P", "statue", "ancien")
TOME = SpecialTreasurePiece("tome-no1", WORLD, "N", SpecialTreasure.TOME)
PIECES = (CURSED, ROYAL, DIAMOND, NEUTRAL, STATUE, TOME)
STATE = avec(
    ALI_STATE, profile=COMPLETE_PROFILE, treasures=PIECES,
    worlds=(*ALI_STATE.worlds[:2], replace(ALI_STATE.worlds[2], links=("N", "Z")),
            World("Z", ("H",), (4, 5), None, 0, 0, 0, 0, 0, 0)),
    fleets=(ALI_STATE.fleets[0], replace(ALI_STATE.fleets[1], id="P"),
            ALI_STATE.fleets[2], Fleet("reserve", "B", "N", 3, 0, 0, peaceful=True)),
)


def plain(state):
    return replace(state, profile=COMPLETE_PROFILE, treasures=())


class StaticTreasureTests(unittest.TestCase):
    def test_scores_per_role_with_shared_world_and_fleet_id_and_neutral_piece(self):
        outcome = resolve(STATE)
        self.assertEqual(outcome.treasures, PIECES)
        # A: 3 population + 35 industries + 35 actives, plus (+15−5)+10.
        self.assertEqual(outcome.score("A").total, 93)
        self.assertEqual(outcome.score("A").motives[-2:], (("tresors_ordinaires", 10), ("tresors_speciaux", 10)))
        # B: la flotte P n'est pas sur le monde P et n'a pas son propriétaire.
        self.assertEqual(outcome.score("B").total, 120)
        self.assertEqual(outcome.score("B").motives, (("tresors_ordinaires", 90), ("tresors_speciaux", 30)))
        self.assertEqual(outcome.score("C"), resolve(plain(STATE)).score("C"))
        self.assertEqual(outcome.draws, ())

    def test_negative_motives_do_not_disappear(self):
        eater = SpecialTreasurePiece("mangeur", WORLD, "P", SpecialTreasure.SMALL_EATER)
        output = resolve(replace(STATE, treasures=(CURSED, eater)))
        self.assertEqual(output.score("A").total, 53)
        self.assertEqual(output.score("A").motives[-2:], (("tresors_ordinaires", -5), ("tresors_speciaux", -15)))
