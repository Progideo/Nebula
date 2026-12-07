"""D20 : priorité tirée au sort entre pillages légalement simultanés."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from nebula.arbitration_replay import ReplayError, _digest, capture_replay, replay
from nebula.coloniser import (
    Action, CARGO_OWNERSHIP_PROFILE, CONTESTED_PLUNDER_PROFILE, Draw, Event, FrozenOrdersWithNames, InvalidTurn,
    Order, PlunderedWorld, UnsupportedScenario, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.published_names import NamesFreeze
from nebula.turns import Mode
from test_plunder_declarations_turn import CAPTURE, MEMBERS, PI, PLUNDER, STATE, published
from test_radar_projection import change
from test_research_turn import record
from test_route_turn import no_draw
from test_turns import H, TICK


OWNER = replace(PLUNDER, id="0-nouveau", player="B")
INITIAL = change(replace(STATE, profile=CONTESTED_PLUNDER_PROFILE, players=tuple(
    replace(p, role="pirate") if p.id == "B" else p for p in STATE.players
)), "P", population=31, cap=31, mp=7)
ORDERS = (CAPTURE, PI, PLUNDER, OWNER)


def key(site="P"):
    return INITIAL.game, INITIAL.turn, "16", "priorite_pillage", site, 0


def run(*orders, state=INITIAL, draw=no_draw):
    names = tuple(report.known_names for report in published(state))
    proof = NamesFreeze.bind("a" * 64, names, tuple(MEMBERS.values()), game=state.game, turn=state.turn)
    batch = FrozenOrdersWithNames(state.game, state.turn, state.revision, orders, proof)
    return resolve_turn(state, batch, draw)


def successful_pillages(result):
    return tuple(event for event in result.events if event.kind == "pillage_monde")


class ContestedPlunderTurnTests(unittest.TestCase):
    def test_either_pirate_can_win_and_only_one_world_effect_and_score_are_applied(self):
        for index, winner, loser in ((0, PLUNDER, OWNER), (1, OWNER, PLUNDER)):
            with self.subTest(winner=winner.player):
                requests = []
                def choose(address, bound):
                    requests.append((address, bound))
                    return index

                result = run(*ORDERS, draw=choose)
                self.assertEqual(requests, [(key(), 2)])
                self.assertEqual(result.draws, (Draw(key(), 2, index),))
                after_capture = record(result.phase("capture").worlds, "P")
                self.assertEqual((after_capture.owner, after_capture.population), ("B", 31))
                after_plunder = record(result.final.worlds, "P")
                self.assertEqual((after_plunder.owner, after_plunder.population, after_plunder.mp,
                                  after_plunder.plunder_count, after_plunder.plunder_countdown), ("B", 21, 7, 1, 4))
                self.assertEqual(successful_pillages(result), (Event("16", "pillage_monde", "P", winner.player,
                                                                      amount=10),))
                self.assertTrue(record(result.outcomes, winner.id).applied)
                self.assertEqual(record(result.outcomes, loser.id).reason, "pillage_non_prioritaire")
                self.assertEqual(dict(result.score(winner.player).motives)["pillages"], 80)
                self.assertNotIn("pillages", dict(result.score(loser.player).motives))

    def test_permutations_and_relabelled_order_ids_do_not_reassign_an_injected_draw(self):
        for index, expected in ((0, "A"), (1, "B")):
            baseline = run(*ORDERS, draw=lambda _k, _bound: index)
            shuffled = run(*reversed(ORDERS), draw=lambda _k, _bound: index)
            self.assertEqual(baseline, shuffled)
            renamed = run(CAPTURE, PI, replace(PLUNDER, id="0-ancien"), replace(OWNER, id="z-nouveau"),
                          draw=lambda _k, _bound: index)
            self.assertEqual(successful_pillages(renamed), successful_pillages(baseline))
            self.assertEqual(successful_pillages(renamed)[0].player, expected)
            self.assertEqual((renamed.draws, renamed.final, renamed.scores),
                             (baseline.draws, baseline.final, baseline.scores))

    def test_ordinary_owner_can_win_and_pays_its_usual_penalty_instead_of_pirate_points(self):
        state = change(replace(INITIAL, players=STATE.players), "P", population=30, cap=30)
        site = record(state.worlds, "P")
        cooling = PlunderedWorld(**vars(site), plunder_count=1, plunder_countdown=1)
        state = replace(state, worlds=tuple(cooling if w.id == "P" else w for w in state.worlds))
        for index, winner, loser, amount in ((0, "A", "B", 50), (1, "B", "A", -40)):
            with self.subTest(winner=winner):
                result = run(*ORDERS, state=state, draw=lambda _key, _bound: index)
                self.assertEqual(dict(result.score(winner).motives)["pillages"], amount)
                self.assertNotIn("pillages", dict(result.score(loser).motives))
                self.assertEqual(successful_pillages(result), (Event("16", "pillage_monde", "P", winner, amount=10),))
                current = record(result.final.worlds, "P")
                self.assertEqual((current.population, current.plunder_count, current.plunder_countdown), (20, 2, 4))

    def test_each_world_has_its_own_stable_draw_and_only_one_pillage(self):
        second = replace(record(INITIAL.worlds, "P"), id="Q", coordinates=(8, 9))
        state = change(INITIAL, "N", links=("P", "H", "Q"))
        state = replace(state, worlds=(*state.worlds, second),
                        fleets=(*state.fleets, replace(record(state.fleets, "FB"), id="FB2")))
        other_capture = Order("z-capture-Q", "B", Action.MOVE, "FB2", "Q")
        other_old = replace(PLUNDER, id="0-ancien-Q", subject="Q")
        other_new = replace(OWNER, id="0-nouveau-Q", subject="Q")
        requests = []
        def choose(address, bound):
            requests.append((address, bound))
            return {"P": 1, "Q": 0}[address[4]]

        result = run(other_new, other_old, other_capture, *ORDERS, state=state, draw=choose)
        self.assertEqual(requests, [(key("P"), 2), (key("Q"), 2)])
        self.assertEqual({(event.subject, event.player) for event in successful_pillages(result)},
                         {("P", "B"), ("Q", "A")})
        for ident in ("P", "Q"):
            world = record(result.final.worlds, ident)
            self.assertEqual((world.population, world.plunder_count, world.plunder_countdown), (21, 1, 4))

    def test_no_draw_without_two_eligible_orders_and_invalid_duplicate_or_old_profile_still_refuse(self):
        # Le Pirate A n’est pas autorisé. Seul B pille, sans tirage.
        one = run(CAPTURE, PLUNDER, OWNER)
        self.assertEqual(one.draws, ())
        self.assertEqual(record(one.outcomes, PLUNDER.id).reason, "pillage_monde_non_possede")
        self.assertTrue(record(one.outcomes, OWNER.id).applied)
        site = record(INITIAL.worlds, "P")
        cooling = PlunderedWorld(**vars(site), plunder_count=1, plunder_countdown=2)
        state = replace(INITIAL, worlds=tuple(cooling if w.id == "P" else w for w in INITIAL.worlds))
        none = run(*ORDERS, state=state)
        self.assertEqual(none.draws, ())
        self.assertEqual(successful_pillages(none), ())
        self.assertEqual(record(none.outcomes, PLUNDER.id).reason, "pillage_monde_en_recuperation")
        self.assertEqual(record(none.outcomes, OWNER.id).reason, "pillage_monde_en_recuperation")
        with self.assertRaisesRegex(InvalidTurn, "pillages_multiples_meme_monde"):
            run(*ORDERS, replace(PLUNDER, id="doublon"))
        with self.assertRaisesRegex(InvalidTurn, "tirage_hors_borne"):
            run(*ORDERS, draw=lambda _key, bound: bound)
        with self.assertRaisesRegex(UnsupportedScenario, "pillages_concurrents_hors_tranche"):
            run(*ORDERS, state=replace(INITIAL, profile=CARGO_OWNERSHIP_PROFILE))

    def test_replay_keeps_the_explicit_draw_but_published_reports_only_show_own_outcomes(self):
        for value in (0, 1):
            with self.subTest(value=value), TemporaryDirectory() as folder:
                now = H - TICK
                clock = lambda: now
                path = Path(folder) / "priorite.sqlite3"
                with DurableGame.create(path, MEMBERS, published(INITIAL), clock=clock, mode=Mode.AUTOMATED,
                                        first_turn=(INITIAL, H)) as db:
                    self.assertTrue(db.submit("compte-A", 4, (PLUNDER,)).review.accepted)
                    self.assertTrue(db.submit("compte-B", 4, (CAPTURE, PI, OWNER)).review.accepted)
                    now = H
                    db.close(4)
                    db.prepare_draws(4, {key(): (2, value)})
                    db.resolve(4)
                with DurableGame.reopen(path, clock=clock) as db:
                    db.publish(4)
                    reports = tuple(db.report(f"compte-{who}", 4) for who in "ABC")
                    self.assertEqual(reports[2].orders, ())
                    self.assertEqual(reports[0].orders[0].applied, value == 0)
                    self.assertEqual(record(reports[1].orders, OWNER.id).applied, value == 1)
                    self.assertNotIn(OWNER.id, {o.id for o in reports[0].orders})
                    self.assertNotIn(PLUNDER.id, {o.id for o in reports[1].orders})
                    for report in reports:
                        self.assertNotIn("pillage_non_prioritaire", repr(report))
                        self.assertNotIn("priorite_pillage", repr(report))
                    self.assertEqual(dict(reports[value].score.motives)["pillages"], 80)
                    self.assertNotIn("pillages", dict(reports[1 - value].score.motives))
                    payload = capture_replay(db, 4)
                    result = db._read()[0]._publication._resolved[4].result
                path.unlink()
                self.assertEqual(replay(payload), result)
                envelope = json.loads(payload)
                trace = envelope["dossier"]["aleatoire"]["entries"]
                self.assertEqual(trace, [{"key": list(key()), "bound": 2, "value": value}])
                trace[0]["value"] = 1 - value
                envelope["sha256"] = _digest(envelope["dossier"])
                with self.assertRaisesRegex(ReplayError, "resultat_de_rejeu_different"):
                    replay(json.dumps(envelope))
