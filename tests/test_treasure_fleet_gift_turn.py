"""R02 VII.3.6, VIII.1 et D19 : les pièces restent à bord d'une flotte réellement donnée."""

from dataclasses import replace
import unittest

from nebula.coloniser import (
    Action, Event, Fleet, FLEET_GIFT_TREASURES_PROFILE, InvalidTurn, Order, TREASURE_DIRECT_MOVE_PROFILE,
    UnsupportedScenario,
)
from nebula.treasure_inventory import OrdinaryTreasure, TreasureLocation, same_treasure_catalogue
from test_radar_projection import change
from test_research_turn import record
from test_treasure_fleet_move_turn import MOVE
from test_treasure_transfer_turn import INITIAL as TRANSFER_INITIAL, LOAD
from test_treasure_unload_turn import DIAMOND, PIECE, RELIC, SUPPORT
from test_world_gift_turn import GIFT as GIFT_WORLD, published, run


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
GIVE = Order("cadeau-flotte-B", "B", Action.GIFT_FLEET, SUPPORT.id, "C")
INITIAL = replace(TRANSFER_INITIAL, profile=FLEET_GIFT_TREASURES_PROFILE)


class TreasureFleetGiftTurnTests(unittest.TestCase):
    def test_gift_keeps_all_treasures_and_hulls_while_putting_fleet_in_peace_and_losing_excess_mp(self):
        laden = replace(SUPPORT, vc=0, vt=1, cargo_mp=2, peaceful=False)
        coin = OrdinaryTreasure("monnaie-dorée", FLEET, laden.id, "monnaie", "doré")
        state = change(replace(
            INITIAL, final_turn=INITIAL.turn, treasures=(DIAMOND, coin),
            fleets=tuple(laden if fleet.id == laden.id else fleet for fleet in INITIAL.fleets),
            players=tuple(replace(player, car=1) if player.id == "C" else player for player in INITIAL.players),
        ), "P", owner="B")
        result = run(GIVE, state=state)
        self.assertEqual(record(result.phase("piratage").fleets, "P"), laden)
        self.assertEqual(record(result.phase("17").fleets, "P"), replace(laden, owner="C", peaceful=True, cargo_mp=1))
        self.assertEqual(record(result.final.worlds, "P").owner, "B")
        self.assertEqual(result.treasures, (DIAMOND, coin))
        self.assertTrue(same_treasure_catalogue(state.treasures, result.treasures))
        self.assertIn(Event("17", "cadeau_flotte", "P", "B", "C"), result.events)
        self.assertIn(Event("17", "perte_mp_changement_proprietaire", "P", "C", amount=1), result.events)
        self.assertEqual(result.score("C").motives,
                         (("tresors_ordinaires", 15), ("tresors_speciaux", 10), ("bonus_final_collections", 1000)))
        self.assertNotIn("tresors_ordinaires", dict(result.score("B").motives))
        self.assertNotIn("tresors_speciaux", dict(result.score("B").motives))
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(GIVE, state=replace(state, profile=TREASURE_DIRECT_MOVE_PROFILE))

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

    def test_fleet_can_receive_a_treasure_at_12_then_be_given_at_17(self):
        grounded = replace(DIAMOND, location=WORLD)
        load = replace(LOAD, subject=grounded.id)
        state = replace(INITIAL, treasures=(grounded,))
        result = run(GIVE, load, state=state)
        self.assertEqual(result.treasures, (DIAMOND,))
        self.assertEqual(record(result.phase("12").fleets, "P").owner, "B")
        self.assertEqual(record(result.phase("17").fleets, "P").owner, "C")
        self.assertEqual(tuple((e.phase, e.kind) for e in result.events if e.kind in ("chargement_tresor", "cadeau_flotte")),
                         (("12", "chargement_tresor"), ("17", "cadeau_flotte")))
        self.assertEqual(result.score("C").motives, (("tresors_speciaux", 10),))
        self.assertNotIn("tresors_speciaux", dict(result.score("B").motives))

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

    def test_gift_return_cannot_mask_prior_capture_or_piracy_of_carrier(self):
        gift_back = Order("retour", "A", Action.GIFT_FLEET, "P", "B")
        hostile = Fleet("pirate-A", "A", "P", 4, 0, 0, peaceful=False)
        for carrier, phase in ((replace(SUPPORT, vc=0, cargo_mp=0), "capture"), (SUPPORT, "piratage")):
            with self.subTest(phase=phase):
                fleets = tuple(carrier if fleet.id == "P" else fleet for fleet in INITIAL.fleets) + (hostile,)
                state = replace(INITIAL, fleets=fleets, treasures=(RELIC,))
                control = run(gift_back, state=replace(state, treasures=()))
                self.assertEqual(record(control.phase(phase).fleets, "P").owner, "A")
                self.assertEqual(record(control.phase("17").fleets, "P").owner, "B")
                with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
                    run(gift_back, state=state)
