"""R02 VII.3.6 / VIII.1 et A5 : cadeau d’un monde au poids 17."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.durable import DurableGame
from nebula.partie.next_turn import open_next
from nebula.partie.order_review.review import validate
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, WorldNameOrder
from nebula.regles.published_names import NamesFreeze
from nebula.regles.result import Event
from nebula.regles.state import Fleet, FrozenOrdersWithNames
from tests.aides.parties import avec, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles.test_mining_conventions_turn import mine_at
from tests.regles.test_plunder_declarations_turn import CAPTURE, MEMBERS, PLUNDER, STATE, published as seed_base
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import record
from tests.regles.test_route_turn import no_draw


BASE = replace(STATE, profile=COMPLETE_PROFILE)
GIFT = Order("don-A", "A", Action.GIFT_WORLD, "P", "B")
CAPTURE_GIFT = Order("don-B", "B", Action.GIFT_WORLD, "P", "C")
NAME = WorldNameOrder("nom-B", "B", Action.NAME_WORLD, "P", name="Boréal")


def published(state=BASE, *, b_names=("A", "C")):
    reports = seed_base(state)
    return (reports[0], replace(reports[1], known_names=replace(reports[1].known_names, names=b_names)), reports[2])


def run(*orders, state=BASE, draw=no_draw, reports=None):
    reports = published(state) if reports is None else reports
    proof = NamesFreeze.bind("a" * 64, tuple(report.known_names for report in reports),
                             tuple(MEMBERS.values()), game=state.game, turn=state.turn)
    batch = FrozenOrdersWithNames(state.game, state.turn, state.revision, orders, proof)
    return resoudre(state, batch, draw)


class WorldGiftTurnTests(unittest.TestCase):
    def test_capture_rename_and_gift_follow_the_phases_and_do_not_transfer_a_fleet(self):
        state = change(BASE, "P", population=7, cap=10, mp=7)
        orders = (NAME, CAPTURE_GIFT, CAPTURE)
        result = run(*orders, state=state)
        self.assertEqual(run(*reversed(orders), state=state), result)
        self.assertEqual(record(result.phase("capture").worlds, "P").owner, "B")
        self.assertEqual(record(result.phase("16").worlds, "P").owner, "B")
        self.assertEqual(record(result.phase("16").worlds, "P").name, "Boréal")
        phase17 = record(result.phase("17").worlds, "P")
        final = record(result.final.worlds, "P")
        self.assertEqual((phase17.owner, final.owner, final.population, final.cap, final.mp, final.name),
                         ("C", "C", 7, 10, 7, "Boréal"))
        self.assertEqual(record(result.final.fleets, "FB").owner, "B")
        self.assertTrue(record(result.outcomes, CAPTURE_GIFT.id).applied)
        self.assertIn(Event("17", "cadeau_monde", "P", "B", "C"), result.events)
        self.assertEqual(result.draws, ())


    def test_pillaged_then_gifted_world_keeps_its_pillage_and_the_donor_gets_the_points(self):
        state = mine_at(BASE, "P", possession=6, mining_capacity=3, population=31, cap=35, mp=7)
        result = run(GIFT, PLUNDER, state=state)
        final = record(result.final.worlds, "P")
        self.assertEqual((final.owner, final.population, final.mp, final.plunder_count, final.plunder_countdown,
                          final.mining_capacity, final.possession_turns), ("B", 21, 7, 1, 4, 3, 0))
        self.assertEqual(dict(result.score("A").motives)["pillages"], 80)
        self.assertNotIn("pillages", dict(result.score("B").motives))
        self.assertEqual(result.draws, ())

    def test_known_destination_and_world_only_are_checked_at_deposit_not_future_possession(self):
        now = H - TICK
        clock = lambda: now
        game = GameTurns(MEMBERS, published(), clock=clock, mode=Mode.AUTOMATED)
        game.open(BASE, H)
        self.assertTrue(validate(published()[1].knowledge, BASE.profile, (CAPTURE_GIFT,)).accepted)
        unknowns = [game.submit("compte-A", BASE.turn, (replace(GIFT, target=target),))
                    for target in ("inconnu", "C", "A")]
        self.assertTrue(all(response == unknowns[0] for response in unknowns) and unknowns[0].receipt is None)
        illegal = game.submit("compte-A", BASE.turn, (replace(GIFT, subject="inconnu"),))
        self.assertEqual({d.code for d in illegal.review.diagnostics}, {"monde_a_offrir_indisponible"})
        duplicates = game.submit("compte-A", BASE.turn, (GIFT, replace(GIFT, id="double")))
        self.assertEqual({d.code for d in duplicates.review.diagnostics}, {"cadeaux_monde_multiples"})
        self.assertIsNotNone(game.submit("compte-B", BASE.turn, (CAPTURE_GIFT,)).receipt)
        now = H
        game.close(BASE.turn)
        game.resolve(BASE.turn, no_draw)
        game.publish(BASE.turn)
        self.assertFalse(record(game.report("compte-B", BASE.turn).orders, CAPTURE_GIFT.id).applied)
        self.assertEqual(record(game.report("compte-A", BASE.turn).knowledge.worlds, "P").details.owner, "A")

    def test_contact_during_capture_cannot_supply_the_name_until_the_following_turn(self):
        state = avec(BASE, fleets=(*BASE.fleets, Fleet("FC", "C", "P", 1, 0, 0, peaceful=True)))
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "cadeau-trop-tot.sqlite3"
            with DurableGame.create(path, MEMBERS, published(state, b_names=("A",)), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(state, H)) as game:
                offered = game.submit("compte-B", 4, (CAPTURE, CAPTURE_GIFT))
                self.assertIsNone(offered.receipt)
                self.assertEqual({d.code for d in offered.review.diagnostics}, {"destinataire_non_autorise"})
                self.assertIsNotNone(game.submit("compte-B", 4, (CAPTURE,)).receipt)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                self.assertNotIn("C", game.report("compte-B").known_names.names)
                game.publish(4)
                self.assertIn("C", game.report("compte-B").known_names.names)
                deadline = H + timedelta(hours=1)
                open_next(game, 4, deadline, "tour5")
                self.assertIsNotNone(game.submit("compte-B", 5, (CAPTURE_GIFT,)).receipt)
                now = deadline
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                game.publish(5)
                self.assertTrue(record(game.report("compte-B", 5).orders, CAPTURE_GIFT.id).applied)
                self.assertEqual(record(game.report("compte-C", 5).knowledge.worlds, "P").details.owner, "C")


    def test_recipient_must_redeposit_the_gift_next_turn_no_chain_or_public_result(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "don-d21.sqlite3"
            with DurableGame.create(path, MEMBERS, published(), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(BASE, H)) as game:
                self.assertIsNotNone(game.submit("compte-B", 4, (CAPTURE_GIFT,)).receipt)
                self.assertIsNotNone(game.submit("compte-A", 4, (GIFT,)).receipt)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                game.publish(4)
                a, b, third = (game.report(f"compte-{name}", 4) for name in "ABC")
                self.assertTrue(record(a.orders, GIFT.id).applied)
                self.assertFalse(record(b.orders, CAPTURE_GIFT.id).applied)
                self.assertEqual(record(b.knowledge.worlds, "P").details.owner, "B")
                self.assertEqual(third.orders, ())
                deadline = H + timedelta(hours=1)
                opened = open_next(game, 4, deadline, "redépôt-d21")
                self.assertIsNone(game.receipt("compte-B", 5))
                self.assertIsNotNone(game.submit("compte-B", 5, (CAPTURE_GIFT,)).receipt)
                now = deadline
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                game.publish(5)
                self.assertEqual(opened.turn, 5)
                self.assertTrue(record(game.report("compte-B", 5).orders, CAPTURE_GIFT.id).applied)
                new_owner = game.report("compte-C", 5)
                self.assertEqual(record(new_owner.knowledge.worlds, "P").details.owner, "C")
                self.assertEqual(new_owner.orders, ())
                self.assertEqual(game.report("compte-A", 5).orders, ())

    def test_addresses_with_the_same_name_do_not_make_world_and_fleet_gifts_exclusive(self):
        state = avec(BASE, fleets=(*BASE.fleets, Fleet("P", "A", "P", 1, 0, 0)))
        other = Order("don-flotte-A", "A", Action.GIFT_FLEET, "P", "C")
        names = published(state)
        names = (replace(names[0], known_names=replace(names[0].known_names, names=("B", "C"))), *names[1:])
        result = run(GIFT, other, state=state, reports=names)
        self.assertTrue(record(result.outcomes, GIFT.id).applied)
        self.assertTrue(record(result.outcomes, other.id).applied)
        self.assertEqual(record(result.phase("17").worlds, "P").owner, "B")
        self.assertEqual(record(result.phase("17").fleets, "P").owner, "C")
