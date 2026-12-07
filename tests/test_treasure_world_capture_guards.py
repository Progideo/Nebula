"""R02 III.6, VII.4 et VIII.1 : seules les captures de mondes transmettent les trésors posés."""

from dataclasses import replace
import unittest

from nebula.coloniser import (
    Action, Event, Fleet, Order, UnsupportedScenario, WORLD_CAPTURE_TREASURES_PROFILE, _check_snapshot,
)
from nebula.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from nebula.treasure_scores import SpecialTreasure
from test_radar_projection import change
from test_research_turn import record
from test_world_gift_turn import BASE, CAPTURE, run


PIECE = OrdinaryTreasure("couronne-royale", TreasureLocation.WORLD, "P", "couronne", "royal")
TRACKED = replace(BASE, profile=WORLD_CAPTURE_TREASURES_PROFILE, mp_loading_grants=(), treasures=(PIECE,))


class TreasureWorldCaptureGuardTests(unittest.TestCase):
    def test_capture_then_gift_back_does_not_restore_the_original_fingerprint(self):
        gift = Order("retour", "B", Action.GIFT_WORLD, "P", "A")
        control = run(gift, CAPTURE, state=replace(TRACKED, treasures=()))
        self.assertEqual(
            tuple(record(control.phase(phase).worlds, "P").owner for phase in ("initialisation", "capture", "17")),
            ("A", "B", "A"),
        )
        self.assertEqual(record(run(CAPTURE, state=TRACKED).final.worlds, "P").owner, "B")
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(gift, CAPTURE, state=TRACKED)

    def test_emigration_cannot_take_a_world_carrying_treasures(self):
        state = change(change(TRACKED, "P", owner=None, population=0), "N", industries=1, mp=1)
        emigrate = Order("émigrer", "B", Action.EMIGRATE, "N", "P", amount=1)

        def draw(_address, bound):
            return bound - 1

        control = run(emigrate, state=replace(state, treasures=()), draw=draw)
        self.assertIn(Event("5", "capture_emigration", "P", "B"), control.events)
        self.assertEqual(record(control.phase("5").worlds, "P").owner, "B")
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(emigrate, state=state, draw=draw)

    def test_contestation_or_armed_neutrals_cannot_take_a_treasure_world(self):
        contested = replace(TRACKED, fleets=(*TRACKED.fleets, Fleet("FA", "A", "P", 1, 0, 0, peaceful=False)))
        neutral_winner = replace(TRACKED, fleets=(Fleet("FN", None, "P", 1, 0, 0, peaceful=False),))
        for state, orders, event in (
            (contested, (CAPTURE,), Event("capture", "neutralisation_monde_dispute", "P", "A")),
            (neutral_winner, (), Event("capture", "capture_ordinaire", "P", None, "A")),
        ):
            with self.subTest(event=event):
                control = run(*orders, state=replace(state, treasures=()))
                self.assertIn(event, control.events)
                self.assertIsNone(record(control.phase("capture").worlds, "P").owner)
                with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
                    run(*orders, state=state)

    def test_capture_of_a_homonymous_treasure_fleet_is_not_a_world_capture(self):
        fleet = Fleet("P", "A", "P", 0, 0, 0, peaceful=True)
        tome = SpecialTreasurePiece("tome-1", TreasureLocation.FLEET, "P", SpecialTreasure.TOME)
        state = replace(TRACKED, fleets=(*TRACKED.fleets, fleet))
        only_world_tracked = run(CAPTURE, state=state)
        self.assertIn(Event("capture", "capture_flotte_vide", "P", "B", "P"), only_world_tracked.events)
        self.assertEqual(record(only_world_tracked.phase("capture").worlds, "P").owner, "B")
        self.assertEqual(record(only_world_tracked.phase("capture").fleets, "P").owner, "B")
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(CAPTURE, state=replace(state, treasures=(PIECE, tome)))

    def test_ordinary_capture_requires_population_but_not_an_existing_player_owner(self):
        for population, owner, points in ((30, "B", 15), (0, None, 0)):
            with self.subTest(population=population):
                state = change(TRACKED, "P", owner=None, population=population)
                result = run(CAPTURE, state=state)
                self.assertEqual(record(result.phase("capture").worlds, "P").owner, owner)
                self.assertEqual(dict(result.score("B").motives).get("tresors_ordinaires", 0), points)
                self.assertEqual(result.treasures, (PIECE,))

    def test_opening_family_already_over_cap_remains_outside_slice(self):
        oversized = tuple(OrdinaryTreasure(f"piece-{i:02}", TreasureLocation.WORLD, "P",
                                           "serpe", f"qualificatif-{i:02}") for i in range(15))
        state = change(replace(TRACKED, treasures=oversized), "P", owner="B")
        with self.assertRaisesRegex(UnsupportedScenario, "^famille_de_tresors_hors_tranche$"):
            _check_snapshot(state)
