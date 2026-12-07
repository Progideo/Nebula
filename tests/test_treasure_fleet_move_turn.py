"""R02 V.3, V.5 et VIII.1 : déplacement direct d'une flotte porteuse au poids 14."""

from dataclasses import replace
import unittest

from nebula.coloniser import (
    Action, Event, Fleet, Order, RouteOrder, TREASURE_DIRECT_MOVE_PROFILE, TREASURE_TRANSFER_PROFILE,
    UnsupportedScenario, World,
)
from nebula.treasure_inventory import same_treasure_catalogue
from test_radar_projection import change
from test_research_turn import record
from test_treasure_transfer_turn import INITIAL as TRANSFER_INITIAL, LOAD
from test_treasure_unload_turn import DIAMOND, DROP, PIECE, RELIC, SUPPORT
from test_world_gift_turn import run


INITIAL = replace(TRANSFER_INITIAL, profile=TREASURE_DIRECT_MOVE_PROFILE)
CARRIER = replace(INITIAL, treasures=(RELIC,))
MOVE = Order("saut-porteuse", "B", Action.MOVE, SUPPORT.id, "N")


class TreasureFleetMoveTurnTests(unittest.TestCase):
    def test_initial_carrier_keeps_its_treasure_and_hulls_after_one_direct_jump(self):
        state = replace(CARRIER, final_turn=CARRIER.turn)
        result = run(MOVE, state=state)
        self.assertTrue(record(result.outcomes, MOVE.id).applied)
        self.assertIn(Event("14", "deplacement", "P", "B", "N"), result.events)
        self.assertEqual(record(result.phase("13").fleets, "P"), SUPPORT)
        self.assertEqual(record(result.final.fleets, "P"), replace(SUPPORT, world="N"))
        self.assertEqual(record(result.final.worlds, "P").owner, "A")
        self.assertEqual(result.treasures, (RELIC,))
        self.assertEqual(result.score("B").motives[-2:],
                         (("tresors_ordinaires", 15), ("bonus_final_collections", 1000)))
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(MOVE, state=replace(state, profile=TREASURE_TRANSFER_PROFILE))

    def test_carrier_can_be_equipped_at_11_and_loaded_at_12_before_moving(self):
        empty = replace(SUPPORT, vc=0, cargo_mp=0)
        reserve = Fleet("renfort", "B", "P", 2, 0, 0, peaceful=True)
        state = replace(INITIAL, fleets=tuple(empty if fleet.id == "P" else fleet for fleet in INITIAL.fleets)
                        + (reserve,))
        reinforce = Order("renforcer", "B", Action.TRANSFER_VC, reserve.id, empty.id, 1)
        result = run(MOVE, LOAD, reinforce, state=state)
        self.assertEqual(result, run(reinforce, MOVE, LOAD, state=state))
        equipped = replace(empty, vc=1)
        self.assertEqual(record(result.phase("11").fleets, "P"), equipped)
        self.assertEqual(record(result.phase("12").fleets, "P"), equipped)
        self.assertEqual(record(result.final.fleets, "P"), replace(equipped, world="N"))
        self.assertEqual(result.treasures, (RELIC,))
        self.assertTrue(same_treasure_catalogue(state.treasures, result.treasures))
        expected_events = ("transfert_vc", "chargement_tresor", "deplacement")
        self.assertEqual(tuple(event.kind for event in result.events if event.kind in expected_events),
                         expected_events)
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(MOVE, LOAD, reinforce, state=replace(state, profile=TREASURE_TRANSFER_PROFILE))

    def test_empty_carrier_has_an_unapplied_move_and_keeps_its_orbit(self):
        empty = replace(SUPPORT, vc=0, cargo_mp=0, peaceful=False)
        escort = Fleet("escorte", "B", "P", 1, 0, 0, peaceful=False)
        state = change(replace(CARRIER, fleets=tuple(empty if fleet.id == "P" else fleet for fleet in CARRIER.fleets)
                               + (escort,)), "P", owner="B")
        result = run(MOVE, state=state)
        outcome = record(result.outcomes, MOVE.id)
        self.assertEqual((outcome.applied, outcome.reason), (False, "flotte_vide"))
        self.assertNotIn("deplacement", {event.kind for event in result.events})
        self.assertEqual(record(result.final.fleets, "P"), empty)
        self.assertEqual(result.treasures, (RELIC,))

    def test_unloaded_piece_stays_on_opening_world_while_other_piece_follows_fleet(self):
        state = replace(CARRIER, treasures=(RELIC, DIAMOND))
        result = run(DROP, MOVE, state=state)
        self.assertEqual(result.treasures, (PIECE, DIAMOND))
        self.assertIn(Event("10", "dechargement_tresor", PIECE.id, "B", "P"), result.events)
        self.assertIn(Event("14", "deplacement", "P", "B", "N"), result.events)
        self.assertEqual(record(result.final.fleets, "P"), replace(SUPPORT, world="N"))

    def test_opening_and_new_carriers_still_cannot_take_routes_or_black_holes(self):
        route = RouteOrder("aller-retour", "B", Action.ROUTE, "P", path=("N", "P"))
        hole = World("BH", ("P",), (4, 5), None, 0, 0, 0, 0, 0, 0, kind="trou_noir")
        for initial, previous in ((CARRIER, ()), (INITIAL, (LOAD,))):
            with self.subTest(initial=initial.treasures):
                with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
                    run(*previous, route, state=initial)
                with_hole = change(replace(initial, worlds=(*initial.worlds, hole)), "P", links=("N", "BH"))
                with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
                    run(*previous, replace(MOVE, target="BH"), state=with_hole)

    def test_partial_combat_losses_or_destruction_cannot_be_hidden_by_the_jump(self):
        attacker = Fleet("FA", "A", "P", 18, 0, 0, peaceful=True)
        shot = Order("tir", "A", Action.FIRE, attacker.id, "P")
        players = tuple(replace(p, role="empereur", att=4, defence=2, car=1) if p.id == "A"
                        else replace(p, att=2, defence=1) if p.id == "B" else p for p in CARRIER.players)
        for vc, vt, cargo, applied in ((4, 13, 12, True), (1, 1, 3, False)):
            with self.subTest(applied=applied):
                carrier = replace(SUPPORT, vc=vc, vt=vt, cargo_mp=cargo)
                fleets = tuple(carrier if f.id == "P" else f for f in CARRIER.fleets) + (attacker,)
                state = replace(CARRIER, fleets=fleets, players=players)
                control = run(shot, MOVE, state=replace(state, treasures=()))
                self.assertEqual(record(control.outcomes, MOVE.id).applied, applied)
                self.assertLess(record(control.phase("14").fleets, "P").vc, vc)
                with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
                    run(shot, MOVE, state=state)

    def test_piracy_on_arrival_does_not_take_the_carrier_in_this_profile(self):
        pirate = Fleet("pirate", "A", "N", 50, 0, 0, peaceful=False)
        state = replace(CARRIER, fleets=(*CARRIER.fleets, pirate))
        control = run(MOVE, state=replace(state, treasures=()))
        self.assertEqual(record(control.phase("14").fleets, "P").owner, "B")
        self.assertEqual(record(control.phase("piratage").fleets, "P").owner, "A")
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(MOVE, state=state)
