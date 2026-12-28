"""R02 V.3, V.5, VIII.1 : itinéraire ordinaire avec un trésor embarqué."""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, RouteOrder
from nebula.regles.result import Event
from nebula.regles.state import Fleet, World
from nebula.regles.treasure_inventory import SpecialTreasurePiece, TreasureLocation
from nebula.regles.treasure_scores import SpecialTreasure
from tests.aides.parties import avec
from tests.regles.test_ali_intelligence_turn import STATE as ALI_STATE, resolve
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record


GROUND = SpecialTreasurePiece("diamant-route-prive", TreasureLocation.WORLD, "N", SpecialTreasure.SMALL_DIAMOND)
ON_BOARD = replace(GROUND, location=TreasureLocation.FLEET, holder="FB")
STATE = change(avec(
    ALI_STATE, game="recette-tresor-route", profile=COMPLETE_PROFILE, treasures=(ON_BOARD,),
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


    def test_empty_carrier_does_not_leave_and_keeps_piece_in_stable_orbit(self):
        empty = replace(CARRIER, vc=0, vt=0, cargo_mp=0, peaceful=False)
        fleet = tuple(empty if f.id == empty.id else f for f in STATE.fleets)
        state = avec(STATE, fleets=(*fleet, Fleet("escorte", "B", "N", 1, 0, 0, False)))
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
        state = avec(STATE, fleets=fleets)
        plain = run(ROUTE, state=replace(state, treasures=()))
        self.assertIn(Event("14", "embuscade", "FB", "B", "P"), plain.events)
        self.assertEqual(record(plain.final.fleets, "FB"), replace(CARRIER, vc=4, world="R"))
        # Lot Q, bloc D (Q26, NBL-D247) : le porteur subit l'embuscade comme sans trésor ; la pièce reste à bord.
        carried = run(ROUTE, state=state)
        self.assertEqual(record(carried.final.fleets, "FB"), record(plain.final.fleets, "FB"))
        self.assertEqual(carried.treasures, (ON_BOARD,))
