import unittest
from dataclasses import replace

from nebula.coloniser import (
    DUEL_PROFILE, Action, Event, Fleet, FrozenOrders, InvalidTurn, Order, Outcome,
    UnsupportedScenario, action_supported,
)
from nebula.fleet_gifts import PublishedNames, resolve_fleet_gifts_v1
from nebula.publication import GamePublication, PlayerAccessDenied, PublishedReport
from test_coloniser_n import DRAWS, VIEW_A, VIEW_B
from test_publication import ACCOUNT_A, ACCOUNT_B, BATCH, MEMBERS, STATE, VIEW_C


FA = Fleet("FA", "A", "A0", 3, 2, 2, peaceful=False)
FB = Fleet("FB", "B", "B0", 1, 1, 0)
GIFT = Order("cadeau", "A", Action.GIFT_FLEET, "FA", "B")


def names(turn, a=(), b=(), c=()):
    return tuple(PublishedNames(STATE.game, turn, player, known)
                 for player, known in zip(("A", "B", "C"), (a, b, c)))


def resolve(orders, opening_names, *, turn=4, fleets=(FA, FB), players=STATE.players):
    return resolve_fleet_gifts_v1(
        FrozenOrders(STATE.game, turn, STATE.revision, orders), fleets, players, opening_names,
    )


class FleetGiftTests(unittest.TestCase):
    def test_t10_cannot_anticipate_coming_meeting(self):
        initial = tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B, VIEW_C))
        game = GamePublication(MEMBERS, initial)
        game._resolve(STATE, BATCH, lambda key, bound: DRAWS[key])
        with self.assertRaises(PlayerAccessDenied):
            game.authorize_exchange(ACCOUNT_A, ("B",))

        ineligible = resolve((GIFT,), names(3))
        self.assertEqual(ineligible.outcomes, (Outcome("cadeau", "A", "17", False, "destinataire_non_autorise"),))
        self.assertEqual(ineligible.fleets, (FA, FB))
        self.assertEqual(ineligible.events, ())
        with self.assertRaisesRegex(InvalidTurn, "noms_publies_non_rattaches"):
            resolve((GIFT,), names(4, a=("B",)))

        game.publish(4)
        self.assertIsNone(game.authorize_exchange(ACCOUNT_A, ("B",)))
        # Garde distincte : ces noms sont fournis par la future rubrique publiée.
        eligible = resolve((GIFT,), names(4, a=("B",)), turn=5)
        self.assertEqual(eligible.fleets, (replace(FA, owner="B", peaceful=True), FB))
        self.assertEqual(eligible.outcomes, (Outcome("cadeau", "A", "17", True),))
        self.assertEqual(eligible.events, (Event("17", "cadeau_flotte", "FA", "A", "B"),))

    def test_published_name_alone_does_not_open_messages(self):
        no_rendezvous = replace(BATCH, orders=tuple(o for o in BATCH.orders if o.id != "b-mouvement"))
        game = GamePublication(MEMBERS, tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B, VIEW_C)))
        game._resolve(STATE, no_rendezvous, lambda key, bound: DRAWS[key])
        game.publish(4)
        self.assertEqual(game.report(ACCOUNT_B).knowledge.encounters, ())
        ledger = names(4, b=("A",))
        reverse = Order("retour", "B", Action.GIFT_FLEET, "FB", "A")
        result = resolve((GIFT, reverse), ledger, turn=5)
        self.assertEqual(result.fleets, (FA, replace(FB, owner="A", peaceful=True)))
        self.assertEqual(tuple(o.applied for o in result.outcomes), (False, True))
        for account, targets in ((ACCOUNT_A, ("B",)), (ACCOUNT_B, ("A",)), (ACCOUNT_B, ("A", "C"))):
            with self.assertRaisesRegex(PlayerAccessDenied, "acces_indisponible"):
                game.authorize_exchange(account, targets)
        self.assertNotIn("names", vars(game.report(ACCOUNT_A).knowledge))
        self.assertNotIn("names", vars(game.report(ACCOUNT_B).knowledge))

    def test_unknown_hidden_self_and_neutral_are_denied_without_different_outcomes(self):
        results = [resolve((replace(GIFT, target=target),), names(3, a=("B",)))
                   for target in ("C", "introuvable", "A", "neutre")]
        self.assertTrue(all(result == results[0] for result in results))
        self.assertFalse(results[0].outcomes[0].applied)

    def test_exclusive_orders_on_the_same_fleet_block_any_gift(self):
        for other in (Order("autre", "A", Action.MOVE, "FA", "N"),
                      Order("autre", "A", Action.FIRE, "FA", "FB"),
                      Order("autre", "A", Action.CONDITIONAL_FIRE, "FA", "FB"),
                      replace(GIFT, id="autre")):
            with self.subTest(action=other.action):
                for orders in ((GIFT, other), (other, GIFT)):
                    with self.assertRaisesRegex(InvalidTurn, "ordres_exclusifs") as error:
                        resolve(orders, names(3, a=("B",)))
                    self.assertEqual(error.exception.conflicts, (("autre", "cadeau"),))

    def test_current_ownership_required_and_no_chain_in_phase_17(self):
        unknown_fleet = resolve((replace(GIFT, subject="ZZ"),), names(3, a=("B",)))
        foreign_fleet = resolve((replace(GIFT, subject="FB"),), names(3, a=("B",)))
        self.assertEqual(unknown_fleet, foreign_fleet)
        self.assertFalse(foreign_fleet.outcomes[0].applied)
        forward = Order("relais", "B", Action.GIFT_FLEET, "FA", "C")
        with self.assertRaisesRegex(InvalidTurn, "ordres_exclusifs"):
            resolve((GIFT, forward), names(3, a=("B",), b=("C",)))

    def test_same_fleet_content_and_low_recipient_capacity_not_silently_changed(self):
        # A transport permits the amount with a higher CAR, but B has CAR 1.
        freight = replace(FA, vc=1, vt=1, cargo_mp=3)
        players = tuple(replace(p, car=2) if p.id == "A" else p for p in STATE.players)
        with self.assertRaisesRegex(UnsupportedScenario, "cargaison_cadeau_hors_tranche"):
            resolve((GIFT,), names(3, a=("B",)), fleets=(freight, FB), players=players)
        self.assertEqual(freight.cargo_mp, 3)

    def test_wrong_game_report_or_archived_report_not_accepted(self):
        correct = names(3, a=("B",))
        for prior in (names(2, a=("B",)), (replace(correct[0], game="autre"), *correct[1:])):
            with self.assertRaisesRegex(InvalidTurn, "noms_publies_non_rattaches"):
                resolve((GIFT,), prior)

    def test_phase_result_replays_without_adding_action_to_existing_profiles(self):
        reverse = Order("retour", "B", Action.GIFT_FLEET, "FB", "A")
        ledger = names(3, a=("B",), b=("A",))
        self.assertEqual(resolve((GIFT, reverse), ledger),
                         resolve((reverse, GIFT), tuple(reversed(ledger)), fleets=(FB, FA)))
        self.assertFalse(action_supported(DUEL_PROFILE, Action.GIFT_FLEET))


if __name__ == "__main__":
    unittest.main()
