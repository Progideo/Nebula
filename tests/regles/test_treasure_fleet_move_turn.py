"""R02 V.3, V.5 et VIII.1 : déplacement direct d'une flotte porteuse au poids 14."""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.result import Event
from nebula.regles.state import Fleet
from tests.aides.parties import avec
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record
from tests.regles.test_treasure_transfer_turn import INITIAL as TRANSFER_INITIAL
from tests.regles.test_treasure_unload_turn import DIAMOND, DROP, PIECE, RELIC, SUPPORT
from tests.regles.test_world_gift_turn import run


INITIAL = replace(TRANSFER_INITIAL, profile=COMPLETE_PROFILE)
CARRIER = replace(INITIAL, treasures=(RELIC,))
MOVE = Order("saut-porteuse", "B", Action.MOVE, SUPPORT.id, "N")


class TreasureFleetMoveTurnTests(unittest.TestCase):


    def test_empty_carrier_has_an_unapplied_move_and_keeps_its_orbit(self):
        empty = replace(SUPPORT, vc=0, cargo_mp=0, peaceful=False)
        escort = Fleet("escorte", "B", "P", 1, 0, 0, peaceful=False)
        state = change(avec(CARRIER, fleets=tuple(empty if fleet.id == "P" else fleet for fleet in CARRIER.fleets)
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
