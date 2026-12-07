"""R02 VII.3.6 / VIII.1 et A5 : cadeau d’un monde au poids 17."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, CONTESTED_PLUNDER_PROFILE, Draw, Event, Fleet, FrozenOrdersWithNames, InvalidTurn, Order,
    UnsupportedScenario, WORLD_GIFT_PROFILE, WorldNameOrder, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import preview
from nebula.local_pilot import open_next
from nebula.publication import PlayerAccessDenied
from nebula.published_names import NamesFreeze
from nebula.turns import GameTurns, Mode
from test_mining_conventions_turn import mine_at
from test_plunder_declarations_turn import CAPTURE, MEMBERS, PLUNDER, STATE, published as seed_base
from test_radar_projection import change
from test_research_turn import record
from test_route_turn import no_draw
from test_turns import H, TICK
from test_world_plunder_turn import next_state


BASE = replace(STATE, profile=WORLD_GIFT_PROFILE)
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
    return resolve_turn(state, batch, draw)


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

    def test_gifted_mine_preserves_contents_and_grows_but_restarts_count_without_extraction(self):
        state = mine_at(BASE, "P", possession=6, mining_capacity=3, population=7, cap=10, mp=7,
                        vi=1, vp=2, industries=2)
        state = replace(state, players=tuple(replace(p, role="empereur") if p.id == "B" else p
                                            for p in state.players))
        key = (state.game, state.turn, "mise_au_point", "croissance", "P", 0)
        value = {key: 0}
        turn = run(GIFT, state=state, draw=lambda address, _bound: value[address])
        self.assertEqual(turn.draws, (Draw(key, 10, 0),))
        phase17 = record(turn.phase("17").worlds, "P")
        self.assertEqual((phase17.owner, phase17.population, phase17.possession_turns), ("B", 7, 0))
        final = record(turn.final.worlds, "P")
        self.assertEqual((final.population, final.cap, final.mp, final.mining_capacity, final.possession_turns,
                          final.industries, final.vi, final.vp), (8, 10, 7, 3, 0, 2, 1, 2))
        self.assertNotIn("extraction_mp", {e.kind for e in turn.events if e.subject == "P"})
        self.assertNotIn("augmentation_capacite_miniere", {e.kind for e in turn.events if e.subject == "P"})
        self.assertEqual(dict(turn.score("B").motives)["capacite_miniere"], 3)
        next_turn = run(state=next_state(state, turn), draw=lambda _, bound: bound - 1)
        after = record(next_turn.final.worlds, "P")
        self.assertEqual((after.mining_capacity, after.possession_turns, after.mp), (3, 1, 10))

    def test_capture_then_gift_of_a_mine_resets_the_intermediate_counter_without_growth(self):
        state = mine_at(BASE, "P", possession=6, mining_capacity=3, population=7, cap=10, mp=7)
        result = run(CAPTURE_GIFT, CAPTURE, state=state)
        after_capture = record(result.phase("capture").worlds, "P")
        after_gift = record(result.phase("17").worlds, "P")
        self.assertEqual((after_capture.owner, after_capture.possession_turns), ("B", 1))
        self.assertEqual((after_gift.owner, after_gift.possession_turns), ("C", 0))
        final = record(result.final.worlds, "P")
        self.assertEqual((final.owner, final.population, final.mining_capacity, final.possession_turns, final.mp),
                         ("C", 7, 3, 0, 7))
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
        self.assertTrue(preview(published()[1].knowledge, BASE.profile, (CAPTURE_GIFT,)).review.accepted)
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
        state = replace(BASE, fleets=(*BASE.fleets, Fleet("FC", "C", "P", 1, 0, 0, peaceful=True)))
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

    def test_multiple_cadeaux_cannot_chain_and_old_profiles_do_not_gain_the_order(self):
        for sender, recipient in ((GIFT, CAPTURE_GIFT),
                                  (replace(GIFT, id="z-A"), replace(CAPTURE_GIFT, id="0-B"))):
            for order_list in ((sender, recipient), (recipient, sender)):
                result = run(*order_list)
                self.assertTrue(record(result.outcomes, sender.id).applied)
                self.assertEqual(record(result.outcomes, recipient.id).reason, "monde_non_possede")
                self.assertEqual(record(result.final.worlds, "P").owner, "B")
                self.assertEqual([e for e in result.events if e.kind == "cadeau_monde"],
                                 [Event("17", "cadeau_monde", "P", "A", "B")])
        with self.assertRaisesRegex(InvalidTurn, "cadeaux_monde_multiples"):
            run(GIFT, replace(GIFT, id="double"))
        state = replace(BASE, profile=CONTESTED_PLUNDER_PROFILE)
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(GIFT, state=state)
        simple = run(CAPTURE, CAPTURE_GIFT, GIFT)
        self.assertFalse(record(simple.outcomes, GIFT.id).applied)
        self.assertTrue(record(simple.outcomes, CAPTURE_GIFT.id).applied)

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
        state = replace(BASE, fleets=(*BASE.fleets, Fleet("P", "A", "P", 1, 0, 0)))
        other = Order("don-flotte-A", "A", Action.GIFT_FLEET, "P", "C")
        names = published(state)
        names = (replace(names[0], known_names=replace(names[0].known_names, names=("B", "C"))), *names[1:])
        result = run(GIFT, other, state=state, reports=names)
        self.assertTrue(record(result.outcomes, GIFT.id).applied)
        self.assertTrue(record(result.outcomes, other.id).applied)
        self.assertEqual(record(result.phase("17").worlds, "P").owner, "B")
        self.assertEqual(record(result.phase("17").fleets, "P").owner, "C")

    def test_private_report_after_reopen_and_replay_use_the_same_new_owner(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "don-monde.sqlite3"
            state = mine_at(BASE, "P", possession=6, mining_capacity=3, population=10, cap=10, mp=7)
            with DurableGame.create(path, MEMBERS, published(state), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(state, H)) as game:
                self.assertIsNotNone(game.submit("compte-A", state.turn, (GIFT,)).receipt)
                now = H
                game.close(state.turn)
                game.prepare_draws(state.turn, {})
                game.resolve(state.turn)
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-B", state.turn)
            with DurableGame.reopen(path, clock=clock) as game:
                game.publish(state.turn)
                own, receiving = (game.report(f"compte-{name}", state.turn) for name in "AB")
                observer = game.report("compte-C", state.turn)
                self.assertTrue(record(own.orders, GIFT.id).applied)
                self.assertEqual(receiving.orders, ())
                self.assertEqual(observer.orders, ())
                world = record(receiving.knowledge.worlds, "P")
                self.assertEqual((world.details.owner, world.details.possession_turns, world.details.mp), ("B", 0, 7))
                self.assertTrue(all(w.id != "P" or w.details is None for w in observer.knowledge.worlds))
                with self.assertRaises(PlayerAccessDenied):
                    game.authorize_exchange("compte-B", ("A",))
                next_turn = open_next(game, state.turn, H + timedelta(hours=1), "suite")
                self.assertEqual((record(next_turn.worlds, "P").owner, record(next_turn.worlds, "P").possession_turns),
                                 ("B", 0))
                proof = capture_replay(game, state.turn)
                expected = game._read()[0]._publication._resolved[state.turn].result
            path.unlink()
        self.assertEqual(replay(proof), expected)
