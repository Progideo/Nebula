"""Garder les trésors sur l'enveloppe vidée par les tirs orbitaux (NBL-D27)."""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.result import Event
from nebula.regles.state import Fleet
from nebula.regles.treasure_inventory import TreasureLocation
from tests.aides.parties import avec
from tests.regles.test_research_turn import record
from tests.regles.test_treasure_transfer_turn import INITIAL as TRANSFER_INITIAL
from tests.regles.test_treasure_unload_turn import DIAMOND, SUPPORT
from tests.regles.test_world_gift_turn import run


WORLD = TreasureLocation.WORLD
ATTACKER = Fleet("canonniere", "A", "P", 18, 0, 0, peaceful=True)
SMALL = replace(SUPPORT, vc=1, vt=1, cargo_mp=3)
SHOT = Order("tir-A", "A", Action.FIRE, ATTACKER.id, SMALL.id)
ESCORT = Fleet("escorte-C", "C", "P", 1, 0, 0, peaceful=False)
INITIAL = avec(
    TRANSFER_INITIAL, profile=COMPLETE_PROFILE, treasures=(DIAMOND,),
    players=tuple(replace(p, att=4, defence=2, car=1) if p.id == "A" else p
                  for p in TRANSFER_INITIAL.players),
)


def armed_state(carrier=SMALL, *others):
    return avec(INITIAL, fleets=tuple(carrier if f.id == SUPPORT.id else f for f in INITIAL.fleets)
                   + (ATTACKER, *others))


class TreasureFleetDepletionTurnTests(unittest.TestCase):

    def test_no_armed_camp_or_two_armed_camps_leave_neutral_treasure_unscored(self):
        possible_camps = (Fleet("garde-A", "A", "P", 1, 0, 0, peaceful=False), ESCORT)
        for camps in ((), possible_camps):
            with self.subTest(camps=camps):
                state = armed_state(SMALL, *camps)
                result = run(SHOT, state=state)
                self.assertEqual(record(result.phase("14").fleets, "P"), replace(SMALL, vc=0, vt=0, cargo_mp=0))
                self.assertEqual(record(result.final.fleets, "P"),
                                 replace(SMALL, owner=None, vc=0, vt=0, cargo_mp=0, peaceful=False))
                self.assertEqual(record(result.final.worlds, "P").owner, None if camps else "A")
                self.assertIn(Event("capture", "neutralisation_flotte_vide", "P", "B", "P"), result.events)
                self.assertEqual(result.treasures, (DIAMOND,))
                self.assertTrue(all("tresors_speciaux" not in dict(score.motives) for score in result.scores))

    def test_concentrated_fire_can_empty_a_carrier_with_single_attested_loss(self):
        carrier = replace(SMALL, vt=0, cargo_mp=1)
        shooters = (replace(ATTACKER, vc=1), Fleet("salve-C", "C", "P", 1, 0, 0, peaceful=True))
        players = tuple(replace(p, att=1) if p.id == "A" else p for p in INITIAL.players)
        fleets = tuple(carrier if f.id == carrier.id else f for f in INITIAL.fleets) + shooters
        state = avec(INITIAL, players=players, fleets=fleets)
        extra_shot = Order("tir-C", "C", Action.FIRE, shooters[1].id, carrier.id)
        result = run(extra_shot, SHOT, state=state)
        self.assertEqual(result, run(SHOT, extra_shot, state=state))
        self.assertIn(Event("14", "tir_concentre", "P", "B", amount=2), result.events)
        self.assertEqual(tuple(e for e in result.events if e.kind == "perte_vc_combat"),
                         (Event("14", "perte_vc_combat", "P", "B", amount=1),))
        self.assertEqual(result.treasures, (DIAMOND,))
        self.assertIsNone(record(result.final.fleets, "P").owner)
