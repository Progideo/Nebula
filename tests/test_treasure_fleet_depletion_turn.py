"""D27 : garder les trésors sur l'enveloppe vidée par les tirs orbitaux."""

from dataclasses import replace
import unittest

from nebula.coloniser import (
    Action, DEPLETED_FLEET_TREASURES_PROFILE, Event, Fleet, FLEET_GIFT_TREASURES_PROFILE, Order,
    UnsupportedScenario,
)
from nebula.treasure_inventory import TreasureLocation, same_treasure_catalogue
from test_research_turn import record
from test_treasure_fleet_move_turn import MOVE
from test_treasure_transfer_turn import INITIAL as TRANSFER_INITIAL, LOAD
from test_treasure_unload_turn import DIAMOND, DROP_DIAMOND, SUPPORT
from test_world_gift_turn import run


WORLD = TreasureLocation.WORLD
ATTACKER = Fleet("canonniere", "A", "P", 18, 0, 0, peaceful=True)
SMALL = replace(SUPPORT, vc=1, vt=1, cargo_mp=3)
SHOT = Order("tir-A", "A", Action.FIRE, ATTACKER.id, SMALL.id)
ESCORT = Fleet("escorte-C", "C", "P", 1, 0, 0, peaceful=False)
INITIAL = replace(
    TRANSFER_INITIAL, profile=DEPLETED_FLEET_TREASURES_PROFILE, treasures=(DIAMOND,),
    players=tuple(replace(p, att=4, defence=2, car=1) if p.id == "A" else p
                  for p in TRANSFER_INITIAL.players),
)


def armed_state(carrier=SMALL, *others):
    return replace(INITIAL, fleets=tuple(carrier if f.id == SUPPORT.id else f for f in INITIAL.fleets)
                   + (ATTACKER, *others))


class TreasureFleetDepletionTurnTests(unittest.TestCase):
    def test_destroyed_fugitives_keep_objects_and_go_to_the_sole_armed_camp_not_shooter(self):
        state = armed_state(SMALL, ESCORT)
        output = run(SHOT, MOVE, state=state)
        self.assertEqual(output, run(MOVE, SHOT, state=state))
        self.assertEqual(record(output.phase("14").fleets, "P"), replace(SMALL, vc=0, vt=0, cargo_mp=0))
        self.assertEqual(record(output.phase("capture").fleets, "P"),
                         replace(SMALL, owner="C", vc=0, vt=0, cargo_mp=0, peaceful=False))
        self.assertEqual(record(output.final.fleets, "P").world, "P")
        self.assertEqual(output.treasures, (DIAMOND,))
        self.assertTrue(same_treasure_catalogue(state.treasures, output.treasures))
        self.assertIn(Event("capture", "capture_flotte_vide", "P", "C", "P"), output.events)
        self.assertEqual((record(output.outcomes, MOVE.id).applied, record(output.outcomes, MOVE.id).reason),
                         (False, "flotte_vide"))
        self.assertNotIn("deplacement", {event.kind for event in output.events})
        self.assertEqual(output.score("C").motives, (("tresors_speciaux", 10),))
        for former in ("A", "B"):
            self.assertNotIn("tresors_speciaux", dict(output.score(former).motives))
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(SHOT, MOVE, state=replace(state, profile=FLEET_GIFT_TREASURES_PROFILE))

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
        state = replace(INITIAL, players=players, fleets=fleets)
        extra_shot = Order("tir-C", "C", Action.FIRE, shooters[1].id, carrier.id)
        result = run(extra_shot, SHOT, state=state)
        self.assertEqual(result, run(SHOT, extra_shot, state=state))
        self.assertIn(Event("14", "tir_concentre", "P", "B", amount=2), result.events)
        self.assertEqual(tuple(e for e in result.events if e.kind == "perte_vc_combat"),
                         (Event("14", "perte_vc_combat", "P", "B", amount=1),))
        self.assertEqual(result.treasures, (DIAMOND,))
        self.assertIsNone(record(result.final.fleets, "P").owner)

    def test_treasure_loaded_at_12_is_still_on_envelope_after_combat_and_capture(self):
        ground = replace(DIAMOND, location=WORLD)
        load = replace(LOAD, subject=ground.id)
        state = replace(armed_state(SMALL, ESCORT), treasures=(ground,))
        result = run(SHOT, load, state=state)
        self.assertIn(Event("12", "chargement_tresor", ground.id, "A", "P"), result.events)
        self.assertEqual(record(result.phase("12").fleets, "P").owner, "B")
        self.assertEqual(record(result.final.fleets, "P").owner, "C")
        self.assertEqual(result.treasures, (DIAMOND,))
        self.assertTrue(same_treasure_catalogue(state.treasures, result.treasures))
        self.assertIn(("tresors_speciaux", 10), result.score("C").motives)

    def test_partial_combat_losses_stay_unsupported(self):
        state = armed_state(replace(SMALL, vc=4, vt=13, cargo_mp=12))
        control = run(SHOT, MOVE, state=replace(state, treasures=()))
        after = record(control.phase("14").fleets, "P")
        self.assertLess(after.vc, 4)
        self.assertGreater(after.vc + after.vt, 0)
        self.assertTrue(record(control.outcomes, MOVE.id).applied)
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(SHOT, MOVE, state=state)

    def test_already_empty_or_completely_unloaded_carrier_does_not_gain_new_exceptions(self):
        empty = replace(SMALL, vc=0, vt=0, cargo_mp=0)
        initially_empty = armed_state(empty, ESCORT)
        control = run(state=replace(initially_empty, treasures=()))
        self.assertEqual(record(control.final.fleets, "P").owner, "C")
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(state=initially_empty)
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(SHOT, DROP_DIAMOND, state=armed_state())
