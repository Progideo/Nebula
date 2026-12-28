"""R02 V.3 p.24–25, VIII.1 : largage T_t M au poids 10, depuis l'orbite d'ouverture."""

from dataclasses import replace
import unittest

from nebula.regles.errors import UnsupportedScenario
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from nebula.regles.result import Event
from nebula.regles.state import Fleet
from nebula.regles.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from nebula.regles.treasure_scores import SpecialTreasure
from tests.aides.parties import avec
from tests.aides.tresors_conserves import same_treasure_catalogue
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record
from tests.regles.test_treasure_world_capture_guards import PIECE, TRACKED
from tests.regles.test_world_gift_turn import CAPTURE, run


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
SUPPORT = Fleet("P", "B", "P", 1, 0, 1, peaceful=True)
RELIC = replace(PIECE, location=FLEET, holder=SUPPORT.id)
DROP = Order("a-largage", "B", Action.UNLOAD_TREASURE, RELIC.id)
DIAMOND = SpecialTreasurePiece("diamant", FLEET, SUPPORT.id, SpecialTreasure.SMALL_DIAMOND)
DROP_DIAMOND = Order("b-largage", "B", Action.UNLOAD_TREASURE, DIAMOND.id)
INITIAL = avec(TRACKED, profile=COMPLETE_PROFILE, fleets=(*TRACKED.fleets, SUPPORT), treasures=(RELIC,))


class TreasureUnloadTests(unittest.TestCase):
    def test_foreign_world_receives_two_pieces_without_moving_or_consuming_cargo(self):
        players = tuple(replace(player, role="empereur") if player.id == "A" else player for player in INITIAL.players)
        state = avec(INITIAL, players=players, final_turn=INITIAL.turn, treasures=(RELIC, DIAMOND))
        result = run(DROP_DIAMOND, DROP, state=state)
        self.assertEqual(result, run(DROP, DROP_DIAMOND, state=state))
        self.assertEqual(CATALOGUE[Action.UNLOAD_TREASURE].historical, "T_t M")
        self.assertFalse(CATALOGUE[Action.UNLOAD_TREASURE].exclusive)
        self.assertEqual(tuple(e for e in result.events if e.phase == "10"), (
            Event("10", "dechargement_tresor", RELIC.id, "B", "P"),
            Event("10", "dechargement_tresor", DIAMOND.id, "B", "P"),
        ))
        self.assertTrue(all(o.applied and o.phase == "10" for o in result.outcomes))
        self.assertEqual(record(result.phase("8").fleets, "P"), SUPPORT)
        self.assertEqual(record(result.phase("10").fleets, "P"), SUPPORT)
        self.assertEqual(record(result.final.fleets, "P"), SUPPORT)
        self.assertEqual(record(result.final.worlds, "P").owner, "A")
        self.assertEqual(result.treasures, (PIECE, replace(DIAMOND, location=WORLD)))
        self.assertTrue(same_treasure_catalogue(state.treasures, result.treasures))
        self.assertEqual(result.score("A").motives[-3:],
                         (("tresors_ordinaires", 15), ("tresors_speciaux", 10), ("bonus_final_collections", 1000)))
        self.assertEqual(result.score("B").motives, ())

    def test_unload_on_a_neutral_world_does_not_give_ownership_or_points(self):
        state = change(INITIAL, "P", owner=None, population=0)
        result = run(DROP, state=state)
        self.assertEqual(result.treasures, (PIECE,))
        self.assertIsNone(record(result.final.worlds, "P").owner)
        self.assertEqual(result.score("B").motives, ())


    def test_a_capture_and_gift_of_the_receiving_world_use_final_holder_for_score(self):
        carrier = replace(SUPPORT, owner="C")
        statue = OrdinaryTreasure("statue-ancienne", FLEET, carrier.id, "statue", "ancien")
        drop = replace(DROP, player="C", subject=statue.id)
        state = avec(INITIAL, fleets=(*TRACKED.fleets, carrier), final_turn=INITIAL.turn, treasures=(statue,))
        result = run(drop, CAPTURE, state=state)
        self.assertEqual(record(result.phase("10").worlds, "P").owner, "A")
        self.assertEqual(record(result.phase("capture").worlds, "P").owner, "B")
        self.assertEqual(result.score("B").motives,
                         (("tresors_ordinaires", 90), ("bonus_final_collections", 3000)))
        self.assertEqual(result.score("C").motives, ())
        gift = Order("don-apres-capture", "B", Action.GIFT_WORLD, "P", "C")
        gifted = run(drop, CAPTURE, gift, state=state)
        self.assertEqual(record(gifted.phase("17").worlds, "P").owner, "C")
        self.assertEqual(gifted.treasures, (replace(statue, location=WORLD),))
        self.assertEqual(gifted.score("B").motives, ())
        self.assertEqual(gifted.score("C").motives, result.score("B").motives)

    def test_final_family_guard_takes_account_of_the_unloaded_piece(self):
        pieces = tuple(OrdinaryTreasure(f"partie-{i:02}", WORLD, "P", "serpe", f"qualificatif-{i:02}")
                       for i in range(14))
        last = OrdinaryTreasure("partie-15", FLEET, "P", "serpe", "qualificatif-15")
        state = change(replace(INITIAL, treasures=(*pieces, last)), "P", owner="B")
        self.assertIn(("tresors_familles", 190), run(state=state).score("B").motives)
        with self.assertRaisesRegex(UnsupportedScenario, "^famille_de_tresors_hors_tranche$"):
            run(replace(DROP, subject=last.id), state=state)

    def test_catalogue_equality_checks_more_than_ids(self):
        initial = (RELIC, DIAMOND)
        final = (PIECE, replace(DIAMOND, location=WORLD))
        self.assertTrue(same_treasure_catalogue(initial, final))
        for corrupt in (
            (replace(PIECE, noun="statue"), final[1]),
            (PIECE, replace(final[1], kind=SpecialTreasure.TOME)),
            (PIECE, OrdinaryTreasure(DIAMOND.id, WORLD, "P", "statue", "ancien")),
            (PIECE,),
            (PIECE, PIECE),
            tuple(reversed(final)),
        ):
            with self.subTest(corrupt=corrupt):
                self.assertFalse(same_treasure_catalogue(initial, corrupt))
