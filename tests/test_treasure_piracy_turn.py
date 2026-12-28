"""R02 VI.2.2 p. 28 et VIII.1 p. 47, D18 et D19 : prise avec trésors embarqués."""

from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from nebula.coloniser import (
    Action, Event, Order, TREASURE_PIRACY_PROFILE, TREASURE_ROUTE_PROFILE, TREASURE_WEB_PROFILE,
    UnsupportedScenario,
)
from nebula.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation, same_treasure_catalogue
from nebula.treasure_scores import SpecialTreasure
from test_ali_intelligence_turn import resolve
from test_piracy_turn import PLAYERS, VICTIM, situation
from test_research_turn import record
from test_treasure_route_turn import CARRIER, ON_BOARD, ROUTE, STATE as ROUTE_STATE


A, B, C = "compte-A", "compte-B", "compte-C"
FLEET, WORLD = TreasureLocation.FLEET, TreasureLocation.WORLD
# La flotte et le monde N sont homonymes mais indépendants. Les deux VI
# étrangers maintiennent B au sol et comptent, avec 10 coques, dans D18.
CARRIER_N = replace(VICTIM, id="N")
SWORD = OrdinaryTreasure("epee-captee-privee", FLEET, "N", "épée", "brillant")
DIAMOND = SpecialTreasurePiece("diamant-capte-prive", FLEET, "N", SpecialTreasure.SMALL_DIAMOND)
GROUND = OrdinaryTreasure("arche-au-sol-privee", WORLD, "N", "arche", "perdu")
STOCK = (GROUND, DIAMOND, SWORD)
STATE = replace(
    situation(36, victim=CARRIER_N, protections=(2, 0), players=(replace(PLAYERS[0], car=1), *PLAYERS[1:])),
    profile=TREASURE_PIRACY_PROFILE, treasures=STOCK, plunder_grants=(), mp_loading_grants=(),
)
CAPTURED_N = replace(CARRIER_N, owner="A", peaceful=False, cargo_mp=10)


class TreasurePiracyTurn(TestCase):
    def test_piracy_takes_the_entire_carrier_not_the_homonymous_world(self):
        result = resolve(STATE)
        self.assertEqual(record(result.phase("16").fleets, "N"), CARRIER_N)
        self.assertEqual(record(result.phase("piratage").fleets, "N"), CAPTURED_N)
        self.assertEqual(record(result.final.fleets, "N"), CAPTURED_N)
        prior = record(result.phase("16").worlds, "N")
        after = record(result.phase("piratage").worlds, "N")
        self.assertEqual(after, prior)
        self.assertEqual((after.owner, after.mp), ("B", 0))
        self.assertEqual(result.events, (
            Event("piratage", "piratage_flotte", "N", "A", "B"),
            Event("piratage", "perte_mp_changement_proprietaire", "N", "A", amount=2),
        ))
        self.assertEqual(result.draws, ())
        self.assertEqual(result.treasures, STOCK)
        self.assertTrue(same_treasure_catalogue(STATE.treasures, result.treasures))
        # Deux flottes à 5, l'épée brillante favorite à 15, le petit diamant à 10.
        self.assertEqual((result.score("A").total, result.score("A").motives), (35, (
            ("flottes_possedees", 10), ("tresors_ordinaires", 15), ("tresors_speciaux", 10),
        )))
        self.assertEqual(result.score("B").motives, (("tresors_ordinaires", 15),))

    def test_d18_keeps_both_treasures_and_mp_if_no_piracy_and_old_profiles_still_refuse(self):
        pirate = STATE.fleets[0]
        for weaker in (replace(pirate, vc=35), replace(pirate, peaceful=True)):
            with self.subTest(pirate=weaker):
                result = resolve(replace(STATE, fleets=(weaker, CARRIER_N)))
                self.assertEqual(record(result.final.fleets, "N"), CARRIER_N)
                self.assertEqual(result.treasures, STOCK)
                self.assertFalse(any(event.phase == "piratage" for event in result.events))
                self.assertEqual((result.score("A").total, result.score("B").total), (5, 60))
        for profile in (TREASURE_WEB_PROFILE, TREASURE_ROUTE_PROFILE):
            with self.subTest(profile=profile), self.assertRaisesRegex(
                    UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
                resolve(replace(STATE, profile=profile))

    def test_piracy_preserves_an_in_capacity_cargo_and_puts_a_peaceful_victim_in_war(self):
        peaceful = replace(CARRIER_N, peaceful=True, cargo_mp=6)
        smaller_pirate = replace(STATE.fleets[0], vc=6)
        result = resolve(replace(STATE, fleets=(smaller_pirate, peaceful)))
        self.assertEqual(record(result.phase("16").fleets, "N"), peaceful)
        self.assertEqual(record(result.final.fleets, "N"), replace(peaceful, owner="A", peaceful=False))
        self.assertEqual(result.events, (Event("piratage", "piratage_flotte", "N", "A", "B"),))
        self.assertEqual(result.treasures, STOCK)

    def test_prior_unloading_keeps_pieces_with_world_owner_after_piracy(self):
        unloads = tuple(Order(f"larguer-{piece.id}", "B", Action.UNLOAD_TREASURE, piece.id)
                        for piece in (DIAMOND, SWORD))
        result = resolve(STATE, unloads)
        self.assertEqual(record(result.final.fleets, "N"), CAPTURED_N)
        self.assertEqual(record(result.final.worlds, "N").owner, "B")
        self.assertEqual(result.treasures, tuple(replace(piece, location=WORLD) for piece in STOCK))
        self.assertEqual((result.score("A").total, result.score("B").total), (10, 60))
        self.assertEqual(tuple(event.phase for event in result.events), ("10", "10", "piratage", "piratage"))

    def test_capture_can_follow_weight_12_loading_and_profile_preserves_ordinary_routes(self):
        at_start = replace(DIAMOND, location=WORLD)
        pieces = (GROUND, at_start)
        state = replace(STATE, treasures=pieces)
        order = Order("charger-avant-prise", "B", Action.LOAD_TREASURE, DIAMOND.id, "N")
        result = resolve(state, (order,))
        self.assertEqual(record(result.phase("12").fleets, "N"), CARRIER_N)
        self.assertIn(Event("12", "chargement_tresor", DIAMOND.id, "B", "N"), result.events)
        self.assertEqual(result.treasures, (GROUND, DIAMOND))
        self.assertEqual(record(result.final.fleets, "N"), CAPTURED_N)
        self.assertEqual(result.score("A").total, 20)

        moved = resolve(replace(ROUTE_STATE, profile=TREASURE_PIRACY_PROFILE), (ROUTE,))
        self.assertEqual(record(moved.final.fleets, CARRIER.id), replace(CARRIER, world="R"))
        self.assertEqual(moved.treasures, (ON_BOARD,))

    def test_piracy_cannot_rebase_an_unattested_hull_or_cargo_delta(self):
        for changes in ({"vc": 3}, {"world": "P"}, {"peaceful": True}, {"cargo_mp": 9}, {"owner": "C"}):
            def wrong_capture(_worlds, fleets, _players, _events, *, lose_excess, on_capture):
                self.assertTrue(lose_excess)
                on_capture(fleets["N"], replace(CAPTURED_N, **changes))

            with self.subTest(changes=changes), patch("nebula.coloniser._apply_piracy", wrong_capture):
                with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
                    resolve(STATE)

