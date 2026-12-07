"""R02 V.3 p.24–25, VIII.1 : largage T_t M au poids 10, depuis l'orbite d'ouverture."""

from dataclasses import replace
import unittest

from nebula.coloniser import (
    Action, CATALOGUE, Event, Fleet, InvalidTurn, Order, TREASURE_UNLOAD_PROFILE,
    UnsupportedScenario, WORLD_GIFT_TREASURES_PROFILE, treasure_unload_available,
    treasure_unload_conflicts,
)
from nebula.treasure_inventory import (
    OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation, same_treasure_catalogue,
)
from nebula.treasure_scores import SpecialTreasure
from test_radar_projection import change
from test_research_turn import record
from test_treasure_world_capture_guards import PIECE, TRACKED
from test_world_gift_turn import CAPTURE, run


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
SUPPORT = Fleet("P", "B", "P", 1, 0, 1, peaceful=True)
RELIC = replace(PIECE, location=FLEET, holder=SUPPORT.id)
DROP = Order("a-largage", "B", Action.UNLOAD_TREASURE, RELIC.id)
DIAMOND = SpecialTreasurePiece("diamant", FLEET, SUPPORT.id, SpecialTreasure.SMALL_DIAMOND)
DROP_DIAMOND = Order("b-largage", "B", Action.UNLOAD_TREASURE, DIAMOND.id)
INITIAL = replace(TRACKED, profile=TREASURE_UNLOAD_PROFILE, fleets=(*TRACKED.fleets, SUPPORT), treasures=(RELIC,))


class TreasureUnloadTests(unittest.TestCase):
    def test_foreign_world_receives_two_pieces_without_moving_or_consuming_cargo(self):
        players = tuple(replace(player, role="empereur") if player.id == "A" else player for player in INITIAL.players)
        state = replace(INITIAL, players=players, final_turn=INITIAL.turn, treasures=(RELIC, DIAMOND))
        result = run(DROP_DIAMOND, DROP, state=state)
        self.assertEqual(result, run(DROP, DROP_DIAMOND, state=state))
        self.assertEqual(CATALOGUE[Action.UNLOAD_TREASURE].historical, "T_t M")
        self.assertFalse(CATALOGUE[Action.UNLOAD_TREASURE].exclusive)
        self.assertEqual(tuple(e for e in result.events if e.phase == "10"), (
            Event("10", "dechargement_tresor", RELIC.id, "B", "P"),
            Event("10", "dechargement_tresor", DIAMOND.id, "B", "P"),
        ))
        self.assertTrue(all(o.applied and o.phase == "10" for o in result.outcomes))
        self.assertEqual(record(result.phase("8").fleets, "P"), SUPPORT)
        self.assertEqual(record(result.phase("10").fleets, "P"), SUPPORT)
        self.assertEqual(record(result.final.fleets, "P"), SUPPORT)
        self.assertEqual(record(result.final.worlds, "P").owner, "A")
        self.assertEqual(result.treasures, (PIECE, replace(DIAMOND, location=WORLD)))
        self.assertTrue(same_treasure_catalogue(state.treasures, result.treasures))
        self.assertEqual(result.score("A").motives[-3:],
                         (("tresors_ordinaires", 15), ("tresors_speciaux", 10), ("bonus_final_collections", 1000)))
        self.assertEqual(result.score("B").motives, ())

    def test_unload_on_a_neutral_world_does_not_give_ownership_or_points(self):
        state = change(INITIAL, "P", owner=None, population=0)
        result = run(DROP, state=state)
        self.assertEqual(result.treasures, (PIECE,))
        self.assertIsNone(record(result.final.worlds, "P").owner)
        self.assertEqual(result.score("B").motives, ())

    def test_treasure_on_empty_but_stable_fleet_is_eligible(self):
        empty = replace(SUPPORT, vc=0, cargo_mp=0, peaceful=False)
        escort = Fleet("escorte", "B", "P", 1, 0, 0, peaceful=False)
        state = replace(INITIAL, fleets=(*TRACKED.fleets, empty, escort))
        self.assertTrue(treasure_unload_available(state, "B", RELIC.id))
        result = run(DROP, state=state)
        self.assertEqual(result.treasures, (PIECE,))
        self.assertEqual(record(result.phase("10").fleets, "P"), empty)
        self.assertEqual(record(result.final.fleets, "P"), empty)
        self.assertEqual(record(result.final.worlds, "P").owner, "B")
        self.assertEqual(result.score("B").motives, (("tresors_ordinaires", 15),))

    def test_authorization_refuses_unknown_foreign_and_ground_objects_with_same_code(self):
        self.assertTrue(treasure_unload_available(INITIAL, "B", RELIC.id))
        for state, order in (
            (INITIAL, replace(DROP, subject="inconnu")),
            (INITIAL, replace(DROP, player="A")),
            (replace(INITIAL, treasures=(PIECE,)), DROP),
        ):
            with self.subTest(order=order, inventory=state.treasures):
                self.assertFalse(treasure_unload_available(state, order.player, order.subject))
                with self.assertRaisesRegex(InvalidTurn, "^tresor_a_decharger_indisponible$"):
                    run(order, state=state)

    def test_duplicate_unload_or_forged_destination_is_rejected(self):
        repeat = replace(DROP, id="b")
        self.assertEqual(treasure_unload_conflicts((repeat, DROP)), ((DROP.id, repeat.id),))
        with self.assertRaisesRegex(InvalidTurn, "^dechargements_tresor_multiples$") as caught:
            run(repeat, DROP, state=INITIAL)
        self.assertEqual(caught.exception.conflicts, ((DROP.id, repeat.id),))
        for invalid in (replace(DROP, target="N"), replace(DROP, amount=1)):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(InvalidTurn, "^ordre_mal_forme$"):
                run(invalid, state=INITIAL)
        with self.assertRaisesRegex(UnsupportedScenario, "^ordre_hors_tranche$"):
            run(DROP, state=replace(INITIAL, profile=WORLD_GIFT_TREASURES_PROFILE))

    def test_unloaded_opening_fleet_cannot_move_or_be_given_later(self):
        move = Order("deplacer-support", "B", Action.MOVE, "P", "N")
        gift = Order("donner-support", "B", Action.GIFT_FLEET, "P", "A")
        control = replace(INITIAL, treasures=())
        for order in (move, gift):
            with self.subTest(order=order):
                self.assertTrue(record(run(order, state=control).outcomes, order.id).applied)
                with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
                    run(DROP, order, state=INITIAL)

    def test_destination_not_previously_carrying_treasures_joins_guard_at_10(self):
        state = change(change(INITIAL, "P", owner=None, population=0), "N", industries=1, mp=1)
        emigrate = Order("émigrer", "B", Action.EMIGRATE, "N", "P", amount=1)

        def draw(_address, bound):
            return bound - 1

        turn = run(DROP, emigrate, state=state, draw=draw)
        self.assertEqual(record(turn.phase("5").worlds, "P").owner, "B")
        self.assertEqual(turn.treasures, (PIECE,))
        self.assertEqual(turn.score("B").motives, (("tresors_ordinaires", 15),))
        already_ground = replace(DIAMOND, location=WORLD)
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(DROP, emigrate, state=replace(state, treasures=(RELIC, already_ground)), draw=draw)

    def test_a_capture_and_gift_of_the_receiving_world_use_final_holder_for_score(self):
        carrier = replace(SUPPORT, owner="C")
        statue = OrdinaryTreasure("statue-ancienne", FLEET, carrier.id, "statue", "ancien")
        drop = replace(DROP, player="C", subject=statue.id)
        state = replace(INITIAL, fleets=(*TRACKED.fleets, carrier), final_turn=INITIAL.turn, treasures=(statue,))
        result = run(drop, CAPTURE, state=state)
        self.assertEqual(record(result.phase("10").worlds, "P").owner, "A")
        self.assertEqual(record(result.phase("capture").worlds, "P").owner, "B")
        self.assertEqual(result.score("B").motives,
                         (("tresors_ordinaires", 90), ("bonus_final_collections", 3000)))
        self.assertEqual(result.score("C").motives, ())
        gift = Order("don-apres-capture", "B", Action.GIFT_WORLD, "P", "C")
        gifted = run(drop, CAPTURE, gift, state=state)
        self.assertEqual(record(gifted.phase("17").worlds, "P").owner, "C")
        self.assertEqual(gifted.treasures, (replace(statue, location=WORLD),))
        self.assertEqual(gifted.score("B").motives, ())
        self.assertEqual(gifted.score("C").motives, result.score("B").motives)

    def test_final_family_guard_takes_account_of_the_unloaded_piece(self):
        pieces = tuple(OrdinaryTreasure(f"partie-{i:02}", WORLD, "P", "serpe", f"qualificatif-{i:02}")
                       for i in range(14))
        last = OrdinaryTreasure("partie-15", FLEET, "P", "serpe", "qualificatif-15")
        state = change(replace(INITIAL, treasures=(*pieces, last)), "P", owner="B")
        self.assertIn(("tresors_familles", 190), run(state=state).score("B").motives)
        with self.assertRaisesRegex(UnsupportedScenario, "^famille_de_tresors_hors_tranche$"):
            run(replace(DROP, subject=last.id), state=state)

    def test_catalogue_equality_checks_more_than_ids(self):
        initial = (RELIC, DIAMOND)
        final = (PIECE, replace(DIAMOND, location=WORLD))
        self.assertTrue(same_treasure_catalogue(initial, final))
        for corrupt in (
            (replace(PIECE, noun="statue"), final[1]),
            (PIECE, replace(final[1], kind=SpecialTreasure.TOME)),
            (PIECE, OrdinaryTreasure(DIAMOND.id, WORLD, "P", "statue", "ancien")),
            (PIECE,),
            (PIECE, PIECE),
            tuple(reversed(final)),
            None,
        ):
            with self.subTest(corrupt=corrupt):
                self.assertFalse(same_treasure_catalogue(initial, corrupt))
