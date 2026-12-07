"""T09c.10 : transferts de trésors par R02 V.3, VIII.1 et choix interclasses."""

from dataclasses import replace
import unittest

from nebula.coloniser import (
    Action, CATALOGUE, Event, Fleet, InvalidTurn, Order, RouteOrder, TREASURE_TRANSFER_PROFILE,
    TREASURE_UNLOAD_PROFILE, UnsupportedScenario, plan_treasure_loads, treasure_load_conflicts,
)
from nebula.treasure_inventory import OrdinaryTreasure, TreasureLocation, same_treasure_catalogue
from test_radar_projection import change
from test_research_turn import record
from test_treasure_unload_turn import DIAMOND, DROP, INITIAL as UNLOAD_INITIAL, PIECE, RELIC, SUPPORT
from test_world_gift_turn import run


WORLD, FLEET = TreasureLocation.WORLD, TreasureLocation.FLEET
RECEIVER = Fleet("FC", "C", "P", 1, 0, 1, peaceful=True)
INITIAL = replace(
    UNLOAD_INITIAL, profile=TREASURE_TRANSFER_PROFILE, treasures=(PIECE,),
    fleets=(*UNLOAD_INITIAL.fleets, RECEIVER),
    players=tuple(replace(p, role={"B": "empereur", "C": "marchand"}[p.id])
                  if p.id in ("B", "C") else p for p in UNLOAD_INITIAL.players),
)
LOAD = Order("charger-A", "A", Action.LOAD_TREASURE, PIECE.id, "P")


class TreasureTransferTurnTests(unittest.TestCase):
    def test_world_to_full_fleet_across_non_antiquarian_players_and_homonyms(self):
        piece = replace(PIECE, id="P")
        order = replace(LOAD, subject="P")
        state = replace(INITIAL, final_turn=INITIAL.turn, treasures=(piece,))
        output = run(order, state=state)
        self.assertEqual(CATALOGUE[Action.LOAD_TREASURE].historical, "T_t F_f")
        self.assertFalse(CATALOGUE[Action.LOAD_TREASURE].exclusive)
        self.assertEqual(output.treasures, (replace(piece, location=FLEET),))
        self.assertTrue(same_treasure_catalogue(state.treasures, output.treasures))
        self.assertIn(Event("12", "chargement_tresor", "P", "A", "P"), output.events)
        self.assertEqual(record(output.phase("12").fleets, "P"), SUPPORT)
        self.assertEqual(record(output.final.worlds, "P").owner, "A")
        self.assertEqual(output.score("B").motives[-2:],
                         (("tresors_ordinaires", 15), ("bonus_final_collections", 1000)))
        self.assertNotIn("tresors_ordinaires", dict(output.score("A").motives))

    def test_fleet_to_fleet_ignores_class_without_same_phase_chain(self):
        former = replace(DIAMOND, id="pièce-spéciale")
        move = replace(LOAD, id="charger-B", player="B", subject=former.id, target="FC")
        outgoing = Order("a-relai-adverse", "C", Action.LOAD_TREASURE, former.id, "P")
        state = replace(INITIAL, treasures=(former,))
        output = run(outgoing, move, state=state)
        self.assertEqual(output, run(move, outgoing, state=state))
        self.assertTrue(record(output.outcomes, move.id).applied)
        self.assertEqual(record(output.outcomes, outgoing.id).reason, "tresor_a_charger_indisponible")
        self.assertEqual(output.treasures, (replace(former, holder="FC"),))
        self.assertEqual(record(output.final.fleets, "FC"), RECEIVER)
        self.assertEqual(output.score("C").motives, (("tresors_speciaux", 10),))
        self.assertNotIn("tresors_speciaux", dict(output.score("B").motives))

    def test_doubling_an_adverse_order_cannot_prevent_the_owner_transfer(self):
        hostile = replace(LOAD, id="a-intrus", player="B", target="FC")
        hostile_again = replace(hostile, id="b-intrus")
        self.assertEqual(treasure_load_conflicts((LOAD, hostile_again, hostile)), (("a-intrus", "b-intrus"),))
        output = run(LOAD, hostile_again, hostile, state=INITIAL)
        self.assertTrue(record(output.outcomes, LOAD.id).applied)
        self.assertEqual(tuple(record(output.outcomes, o.id).reason for o in (hostile, hostile_again)),
                         ("tresor_a_charger_indisponible", "tresor_a_charger_indisponible"))
        self.assertEqual(output.treasures, (replace(PIECE, location=FLEET),))
        legitimate_again = replace(LOAD, id="a-bis", target="FC")
        duplicate = run(LOAD, legitimate_again, hostile, state=INITIAL)
        self.assertTrue(all(not o.applied and o.reason == "tresor_a_charger_indisponible" for o in duplicate.outcomes))
        self.assertEqual(duplicate.treasures, (PIECE,))

    def test_plan_uses_world_owner_after_10_and_receiver_hulls_after_11(self):
        empty = replace(RECEIVER, vc=0, cargo_mp=0, peaceful=False)
        support = Fleet("renfort-C", "C", "P", 2, 0, 0, peaceful=True)
        receive_vc = Order("renforcer", "C", Action.TRANSFER_VC, support.id, empty.id, 1)
        state = replace(INITIAL, fleets=(*UNLOAD_INITIAL.fleets, empty, support), treasures=(RELIC,))
        load = replace(LOAD, target="FC")
        wrong_owner = replace(load, id="reprise", player="B")
        result = run(load, receive_vc, DROP, wrong_owner, state=state)
        self.assertIn(Event("10", "dechargement_tresor", PIECE.id, "B", "P"), result.events)
        after_11 = result.phase("11")
        self.assertEqual(record(after_11.fleets, empty.id).vc, 1)
        self.assertTrue(record(result.outcomes, load.id).applied)
        self.assertEqual(record(result.outcomes, wrong_owner.id).reason, "tresor_a_charger_indisponible")
        self.assertEqual(result.treasures, (replace(RELIC, holder="FC"),))
        self.assertEqual(result.treasures, (replace(PIECE, location=FLEET, holder="FC"),))
        self.assertEqual(record(result.final.fleets, empty.id).owner, "C")
        reconstructed = plan_treasure_loads(
            (PIECE,), {w.id: w for w in after_11.worlds}, {f.id: f for f in after_11.fleets}, (wrong_owner, load),
        )
        self.assertEqual(reconstructed, ((load, result.treasures[0]), (wrong_owner, None)))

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
                state = replace(INITIAL, treasures=treasures, fleets=(*INITIAL.fleets, neutral))
                result = run(order, state=state)
                outcome = record(result.outcomes, order.id)
                self.assertEqual((outcome.applied, outcome.phase, outcome.reason),
                                 (False, "12", "tresor_a_charger_indisponible"))
                self.assertNotIn("chargement_tresor", {event.kind for event in result.events})
                self.assertEqual(result.treasures, treasures)

    def test_owner_can_load_on_their_own_fleet_but_not_forge_amount_or_use_older_profile(self):
        own_fleet = Fleet("FA", "A", "P", 1, 0, 0, peaceful=True)
        state = replace(INITIAL, fleets=(*INITIAL.fleets, own_fleet))
        order = replace(LOAD, target="FA")
        self.assertEqual(run(order, state=state).treasures, (replace(PIECE, location=FLEET, holder="FA"),))
        for invalid in (replace(order, amount=1), replace(order, target=None)):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(InvalidTurn, "^ordre_mal_forme$"):
                run(invalid, state=state)
        with self.assertRaisesRegex(UnsupportedScenario, "^ordre_hors_tranche$"):
            run(order, state=replace(state, profile=TREASURE_UNLOAD_PROFILE))

    def test_only_actual_new_treasure_carrier_cannot_move_even_on_round_trip(self):
        route = RouteOrder("aller-retour", "B", Action.ROUTE, "P", path=("N", "P"))
        denied = replace(LOAD, player="C")
        control = run(route, denied, state=INITIAL)
        self.assertEqual(record(control.final.fleets, "P"), SUPPORT)
        self.assertTrue(record(control.outcomes, route.id).applied)
        self.assertFalse(record(control.outcomes, denied.id).applied)
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(route, LOAD, state=INITIAL)
        give = Order("don-B", "B", Action.GIFT_FLEET, "P", "C")
        with self.assertRaisesRegex(UnsupportedScenario, "^contenant_de_tresor_non_statique$"):
            run(give, LOAD, state=INITIAL)

    def test_family_scoring_uses_objects_remaining_on_the_ground(self):
        family = tuple(OrdinaryTreasure(f"serpe-{i}", WORLD, "P", "serpe", f"qualificatif-{i}")
                       for i in range(5))
        state = change(replace(
            INITIAL, treasures=family,
            players=tuple(replace(p, role="antiquaire") if p.id == "B" else p for p in INITIAL.players),
        ), "P", owner="B")
        order = replace(LOAD, player="B", subject=family[0].id, target="FC")
        self.assertIn(("tresors_familles", 10), run(state=state).score("B").motives)
        self.assertNotIn("tresors_familles", dict(run(order, state=state).score("B").motives))
