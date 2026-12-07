"""R02 VII.3.6, VIII.1 et D21 : un don réussi transmet les trésors posés, pas les flottes."""

from dataclasses import replace
import unittest

from nebula.coloniser import (
    Action, Event, Fleet, Order, UnsupportedScenario, WORLD_CAPTURE_TREASURES_PROFILE,
    WORLD_GIFT_TREASURES_PROFILE,
)
from nebula.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from nebula.treasure_scores import SpecialTreasure
from test_radar_projection import change
from test_research_turn import record
from test_treasure_world_capture_guards import PIECE, TRACKED
from test_world_gift_turn import CAPTURE, CAPTURE_GIFT, GIFT, published, run


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
INITIAL = replace(TRACKED, profile=WORLD_GIFT_TREASURES_PROFILE)
RETURN = Order("retour", "B", Action.GIFT_WORLD, "P", "A")


class TreasureWorldGiftGuardTests(unittest.TestCase):
    def test_gift_credits_recipient_and_stable_homonymous_fleet_stays_with_donor(self):
        fleet = Fleet("P", "A", "P", 1, 0, 0, peaceful=True)
        diamond = SpecialTreasurePiece("diamant", FLEET, "P", SpecialTreasure.SMALL_DIAMOND)
        statue = OrdinaryTreasure("statue-ancienne", WORLD, "P", "statue", "ancien")
        state = replace(INITIAL, final_turn=INITIAL.turn, fleets=(*INITIAL.fleets, fleet), treasures=(diamond, statue))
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

    def test_capture_then_gift_back_credits_final_owner_only(self):
        players = tuple(replace(player, role="empereur") if player.id == "A" else player for player in INITIAL.players)
        state = replace(INITIAL, players=players, final_turn=INITIAL.turn)
        result = run(RETURN, CAPTURE, state=state)
        self.assertEqual(tuple(record(result.phase(phase).worlds, "P").owner
                               for phase in ("initialisation", "capture", "17", "mise_au_point")), ("A", "B", "A", "A"))
        self.assertEqual(result, run(CAPTURE, RETURN, state=state))
        self.assertEqual(result.treasures, (PIECE,))
        self.assertEqual(result.score("A").motives[-2:],
                         (("tresors_ordinaires", 15), ("bonus_final_collections", 1000)))
        self.assertEqual(result.score("B").motives, ())
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(RETURN, CAPTURE, state=replace(state, profile=WORLD_CAPTURE_TREASURES_PROFILE))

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

    def test_gifting_a_treasure_fleet_stays_unsupported_even_with_a_world_gift(self):
        fleet = Fleet("P", "A", "P", 1, 0, 0, peaceful=True)
        fleet_gift = Order("flotte-A", "A", Action.GIFT_FLEET, "P", "B")
        diamond = SpecialTreasurePiece("diamant", FLEET, "P", SpecialTreasure.SMALL_DIAMOND)
        state = replace(INITIAL, fleets=(*INITIAL.fleets, fleet))
        control = run(GIFT, fleet_gift, state=state)
        self.assertTrue(record(control.outcomes, fleet_gift.id).applied)
        self.assertEqual(record(control.final.fleets, "P").owner, "B")
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(GIFT, fleet_gift, state=replace(state, treasures=(PIECE, diamond)))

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

    def test_gift_cannot_make_an_earlier_emigration_capture_supported(self):
        state = change(change(INITIAL, "P", owner=None, population=0), "N", industries=1, mp=1)
        emigrate = Order("émigrer", "B", Action.EMIGRATE, "N", "P", amount=1)

        def draw(_address, bound):
            return bound - 1

        control = run(emigrate, RETURN, state=replace(state, treasures=()), draw=draw)
        self.assertIn(Event("5", "capture_emigration", "P", "B"), control.events)
        self.assertTrue(record(control.outcomes, RETURN.id).applied)
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(emigrate, RETURN, state=state, draw=draw)
