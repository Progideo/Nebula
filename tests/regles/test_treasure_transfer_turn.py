"""T09c.10 : transferts de trésors par R02 V.3, VIII.1 et choix interclasses."""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet
from nebula.regles.treasure_inventory import OrdinaryTreasure, TreasureLocation
from tests.aides.parties import avec
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record
from tests.regles.test_treasure_unload_turn import INITIAL as UNLOAD_INITIAL, PIECE, RELIC
from tests.regles.test_world_gift_turn import run


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
RECEIVER = Fleet("FC", "C", "P", 1, 0, 1, peaceful=True)
INITIAL = avec(
    UNLOAD_INITIAL, profile=COMPLETE_PROFILE, treasures=(PIECE,),
    fleets=(*UNLOAD_INITIAL.fleets, RECEIVER),
    players=tuple(replace(p, role={"B": "empereur", "C": "marchand"}[p.id])
                  if p.id in ("B", "C") else p for p in UNLOAD_INITIAL.players),
)
LOAD = Order("charger-A", "A", Action.LOAD_TREASURE, PIECE.id, "P")


class TreasureTransferTurnTests(unittest.TestCase):


    def test_absent_foreign_distant_neutral_or_same_fleet_get_one_outcome(self):
        neutral = Fleet("vide", None, "P", 0, 0, 0, peaceful=False)
        for order, treasures in (
            (replace(LOAD, subject="manquant"), (PIECE,)),
            (replace(LOAD, player="C"), (PIECE,)),
            (replace(LOAD, target="FB"), (PIECE,)),
            (replace(LOAD, target="vide"), (PIECE,)),
            (replace(LOAD, target="introuvable"), (PIECE,)),
            (replace(LOAD, player="B"), (RELIC,)),
        ):
            with self.subTest(order=order, treasures=treasures):
                state = avec(INITIAL, treasures=treasures, fleets=(*INITIAL.fleets, neutral))
                result = run(order, state=state)
                outcome = record(result.outcomes, order.id)
                self.assertEqual((outcome.applied, outcome.phase, outcome.reason),
                                 (False, "12", "tresor_a_charger_indisponible"))
                self.assertNotIn("chargement_tresor", {event.kind for event in result.events})
                self.assertEqual(result.treasures, treasures)


    def test_family_scoring_uses_objects_remaining_on_the_ground(self):
        family = tuple(OrdinaryTreasure(f"serpe-{i}", WORLD, "P", "serpe", f"qualificatif-{i}")
                       for i in range(5))
        state = change(avec(
            INITIAL, treasures=family,
            players=tuple(replace(p, role="antiquaire") if p.id == "B" else p for p in INITIAL.players),
        ), "P", owner="B")
        order = replace(LOAD, player="B", subject=family[0].id, target="FC")
        self.assertIn(("tresors_familles", 10), run(state=state).score("B").motives)
        self.assertNotIn("tresors_familles", dict(run(order, state=state).score("B").motives))
