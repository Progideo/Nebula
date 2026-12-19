"""R02 V.3, V.5, VIII.1 : itinéraire ordinaire avec un trésor embarqué."""

from dataclasses import replace
import unittest

from nebula.coloniser import (
    Action, Event, Fleet, InvalidTurn, Order, RouteOrder, TREASURE_ROUTE_PROFILE,
    TREASURE_WEB_PROFILE, UnsupportedScenario, World,
)
from nebula.treasure_inventory import SpecialTreasurePiece, TreasureLocation, same_treasure_catalogue
from nebula.treasure_scores import SpecialTreasure
from test_ali_intelligence_turn import STATE as ALI_STATE, resolve
from test_radar_projection import change
from test_research_turn import record
from parite_fuzz import before_d


GROUND = SpecialTreasurePiece("diamant-route-prive", TreasureLocation.WORLD, "N", SpecialTreasure.SMALL_DIAMOND)
ON_BOARD = replace(GROUND, location=TreasureLocation.FLEET, holder="FB")
STATE = change(replace(
    ALI_STATE, game="recette-tresor-route", profile=TREASURE_ROUTE_PROFILE, treasures=(ON_BOARD,),
    worlds=(*ALI_STATE.worlds, World("R", ("P",), (5, 2), "C", 10, 10, 0, 0, 0, 0)),
), "P", links=("N", "R"))
CARRIER = record(STATE.fleets, "FB")
ROUTE = RouteOrder("itineraire-diamant", "B", Action.ROUTE, "FB", path=("P", "R"))
LOAD = Order("charger-diamant", "B", Action.LOAD_TREASURE, GROUND.id, "FB")


def run(*orders, state=STATE):
    return resolve(state, orders)


class TreasureRouteTurn(unittest.TestCase):
    def test_own_carrier_keeps_one_piece_same_hulls_and_score_on_two_hops(self):
        result = run(ROUTE)
        self.assertEqual(record(result.phase("13").fleets, "FB"), CARRIER)
        expected = replace(CARRIER, world="R")
        self.assertEqual(record(result.phase("14").fleets, "FB"), expected)
        self.assertEqual(record(result.final.fleets, "FB"), expected)
        self.assertEqual(tuple(event for event in result.events if event.phase == "14"), (
            Event("14", "saut_trajet", "FB", "B", "P"),
            Event("14", "saut_trajet", "FB", "B", "R"),
        ))
        self.assertEqual(tuple((o.id, o.phase, o.applied) for o in result.outcomes), ((ROUTE.id, "14", True),))
        self.assertEqual(result.treasures, (ON_BOARD,))
        self.assertEqual(dict(result.score("B").motives), {"tresors_speciaux": 30})
        self.assertNotIn("tresors_speciaux", dict(result.score("C").motives))
        self.assertEqual(record(result.final.worlds, "R").owner, "C")
        self.assertEqual(result.draws, ())

    def test_fleet_loaded_at_12_then_route_at_14_preserves_catalogue_and_ordering(self):
        state = replace(STATE, treasures=(GROUND,))
        result = run(ROUTE, LOAD, state=state)
        self.assertEqual(result, run(LOAD, ROUTE, state=state))
        self.assertEqual(result.treasures, (ON_BOARD,))
        self.assertTrue(same_treasure_catalogue(state.treasures, result.treasures))
        self.assertEqual(record(result.phase("12").fleets, "FB"), CARRIER)
        self.assertEqual(record(result.phase("14").fleets, "FB"), replace(CARRIER, world="R"))
        self.assertEqual(tuple((e.phase, e.kind, e.target) for e in result.events), (
            ("12", "chargement_tresor", "FB"), ("14", "saut_trajet", "P"), ("14", "saut_trajet", "R"),
        ))
        for orders, initial in (((ROUTE,), STATE), ((LOAD, ROUTE), state)):
            with self.subTest(orders=orders), self.assertRaisesRegex(
                UnsupportedScenario, "^contenant_de_tresor_non_statique$",
            ):
                run(*orders, state=replace(initial, profile=TREASURE_WEB_PROFILE))

    def test_empty_carrier_does_not_leave_and_keeps_piece_in_stable_orbit(self):
        empty = replace(CARRIER, vc=0, vt=0, cargo_mp=0, peaceful=False)
        fleet = tuple(empty if f.id == empty.id else f for f in STATE.fleets)
        state = replace(STATE, fleets=(*fleet, Fleet("escorte", "B", "N", 1, 0, 0, False)))
        result = run(ROUTE, state=state)
        outcome = record(result.outcomes, ROUTE.id)
        self.assertEqual((outcome.phase, outcome.applied, outcome.reason), ("14", False, "flotte_vide"))
        self.assertEqual(record(result.final.fleets, empty.id), empty)
        self.assertEqual(result.treasures, (ON_BOARD,))
        self.assertNotIn("saut_trajet", {e.kind for e in result.events})

    def test_ordinary_return_route_has_an_event_per_hop_even_with_same_final_orbit(self):
        going_home = replace(ROUTE, path=("P", "N"))
        result = run(going_home)
        self.assertEqual(record(result.final.fleets, "FB"), CARRIER)
        self.assertEqual(result.treasures, (ON_BOARD,))
        self.assertEqual(tuple(e.target for e in result.events if e.kind == "saut_trajet"), ("P", "N"))

    def test_ambushed_carrier_still_outside_slice_but_plain_route_keeps_combat(self):
        ambusher = Fleet("FA", "A", "P", 1, 0, 0, False)
        fleets = tuple(ambusher if f.id == ambusher.id else f for f in STATE.fleets)
        state = replace(STATE, fleets=fleets)
        plain = run(ROUTE, state=replace(state, treasures=()))
        self.assertIn(Event("14", "embuscade", "FB", "B", "P"), plain.events)
        self.assertEqual(record(plain.final.fleets, "FB"), replace(CARRIER, vc=4, world="R"))
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(ROUTE, state=state)
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(LOAD, ROUTE, state=replace(state, treasures=(GROUND,)))
        # Lot Q, bloc D (Q26, NBL-D247) : le porteur subit l'embuscade comme sans trésor ; la pièce reste à bord.
        carried = run(ROUTE, state=state)
        self.assertEqual(record(carried.final.fleets, "FB"), record(plain.final.fleets, "FB"))
        self.assertEqual(carried.treasures, (ON_BOARD,))

    def test_dep_and_links_still_validated_and_black_hole_still_rejected(self):
        # N–P–R–P–N emprunte des liaisons réelles mais dépasse le DEP 3.
        long_route = replace(ROUTE, path=("P", "R", "P", "N"))
        with self.assertRaisesRegex(InvalidTurn, "^dep_insuffisant$"):
            run(long_route)
        research = Order("recherche-dep", "B", Action.RESEARCH_DEP, "N", amount=10)
        result = run(long_route, research)
        self.assertEqual(record(result.players, "B").dep, 4)
        self.assertEqual(tuple(e.target for e in result.events if e.kind == "saut_trajet"), long_route.path)
        self.assertEqual(result.treasures, (ON_BOARD,))
        for path in (("H", "R"), ("inconnu", "R"), ("P", "inconnu")):
            with self.subTest(path=path), self.assertRaisesRegex(InvalidTurn, "^trajet_liaison_invalide$"):
                run(replace(ROUTE, path=path))
        hole = change(STATE, "R", kind="trou_noir", owner=None, population=0, cap=0)
        for profile in (TREASURE_ROUTE_PROFILE, TREASURE_WEB_PROFILE):
            with self.subTest(profile=profile), self.assertRaisesRegex(
                UnsupportedScenario, "^contenant_de_tresor_non_statique$",
            ):
                run(ROUTE, state=replace(hole, profile=profile))
        with self.assertRaisesRegex(UnsupportedScenario, "^traversee_trou_noir_hors_tranche$"):
            run(ROUTE, state=replace(hole, treasures=()))

    def test_direct_entry_into_black_hole_still_refused_for_carrier(self):
        hole = change(STATE, "P", kind="trou_noir", owner=None, population=0, cap=0, industries=0, mp=0)
        direct = Order("trou-noir", "B", Action.MOVE, "FB", "P")
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(direct, state=hole)
