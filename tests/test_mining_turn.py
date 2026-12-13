import unittest
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory

from nebula.coloniser import (
    MINING_PROFILE, SHIPYARD_PROFILE, Action, CombatPlayer, Fleet, FrozenOrders,
    MiningWorld, Order, Snapshot, UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import Knowledge, MiningWorldDetails, OwnFleet, WorldIntel, project_report
from nebula.mining import MineResult, settle_ordinary_mine
from nebula.publication import PublishedReport
from nebula.turns import Mode
from nebula.world_phase import settle_ordinary_world
from test_turns import H, TICK
from parite_fuzz import before_p5


A0 = MiningWorld("A0", ("N",), (0, 0), "A", 20, 25, 0, 5, 2, 0, possession_turns=6)
N = World("N", ("A0", "B0"), (1, 0), None, 4, 4, 0, 9, 3, 0)
B0 = World("B0", ("N",), (2, 0), "B", 5, 5, 0, 0, 0, 0)
STATE = Snapshot(
    "mine", 9, "r02-mines", MINING_PROFILE, 25,
    (CombatPlayer("A", "empereur", 1, 1, 3, 1), CombatPlayer("B", "antiquaire", 0, 1, 3, 1)),
    (A0, N, B0), (Fleet("FA", "A", "A0", 2, 0, 0),),
)
A = Knowledge(STATE.game, "A", 8, 3, (WorldIntel("A0", 8, ("N",)), WorldIntel("N")),
              (OwnFleet("FA", "A0", 2, 0, 0),))
B = Knowledge(STATE.game, "B", 8, 3, (WorldIntel("B0", 8, ("N",)), WorldIntel("N")), ())


def no_draw(*_):
    raise AssertionError("pas de tirage attendu")


def resolve(world=A0, orders=(), *, state=STATE, draw=no_draw):
    initial = replace(state, worlds=tuple(world if w.id == world.id else w for w in state.worlds))
    return resolve_turn(initial, FrozenOrders(initial.game, initial.turn, initial.revision, orders), draw)


def final_world(result, ident="A0"):
    return next(w for w in result.final.worlds if w.id == ident)


class MiningRulesTests(unittest.TestCase):
    def test_r02_two_workers_eight_mines_and_eight_industrial_workers(self):
        self.assertEqual(settle_ordinary_mine(8, 4, 2), MineResult(8, 5, 2))
        self.assertEqual(settle_ordinary_mine(5, 3, 11 - 8), MineResult(5, 4, 3))

    def test_possession_hits_seven_and_fourteen_and_never_exceeds_ten(self):
        for before, capacity, after in ((5, 2, 2), (6, 2, 3), (7, 3, 3),
                                        (12, 3, 3), (13, 3, 4), (14, 4, 4), (20, 10, 10)):
            with self.subTest(before=before):
                self.assertEqual(settle_ordinary_mine(capacity, before, 30), MineResult(after, before + 1, after))

    def test_zero_and_neutral_mines_never_increase_or_extract(self):
        self.assertEqual(settle_ordinary_mine(0, None, 20), MineResult(0, None, 0))
        self.assertEqual(settle_ordinary_mine(6, None, 20, neutral=True), MineResult(6, None, 0))

    def test_gift_does_not_award_seventh_tour_keeps_capacity_and_grows_without_mining(self):
        for incoming_ticks, capacity in ((6, 2), (7, 3)):
            with self.subTest(incoming_ticks=incoming_ticks):
                expected = MineResult(capacity, 0, 0)
                self.assertEqual(settle_ordinary_mine(capacity, incoming_ticks, 20, gifted=True), expected)
                population = settle_ordinary_world(7, 12, owner="B", gifted=True,
                                                   draw=lambda bound: 6, extract=no_draw)
                self.assertEqual((population.growth, population.extraction), (1, 0))


class MiningTurnTests(unittest.TestCase):
    def test_same_tour_threshold_adds_one_capacity_and_applies_new_yield(self):
        result = resolve()
        self.assertEqual(final_world(result), replace(A0, population=22, mp=8, mining_capacity=3,
                                                     possession_turns=7, active=0))
        self.assertEqual(tuple((e.kind, e.amount) for e in result.events),
                         (("augmentation_capacite_miniere", 1), ("croissance", 2), ("extraction_mp", 3)))
        self.assertEqual(result, resolve())
        self.assertEqual((final_world(result, "N").mp, final_world(result, "N").mining_capacity), (9, 3))

    def test_emperor_score_29_and_no_retroactive_supply_of_construction(self):
        prosperous = replace(A0, mining_capacity=2, possession_turns=4, industries=10, population=100, cap=100)
        result = resolve(prosperous)
        self.assertEqual((final_world(result).mp, final_world(result).active), (7, 7))
        self.assertEqual(result.score("A").delta, 29)
        building = Order("batir", "A", Action.BUILD_VC, "A0", "FA", 1)
        built = resolve(prosperous, (building,))
        self.assertEqual((final_world(built).mp, built.final.fleets[0].vc), (6, 3))
        with self.assertRaisesRegex(ValueError, "budget_de_production_insuffisant"):
            resolve(prosperous, (replace(building, amount=6),))

    def test_construction_hires_one_worker_without_consuming_population(self):
        world = replace(A0, mining_capacity=8, possession_turns=4, industries=1, population=5, cap=5)
        no_work = resolve(replace(world, industries=0))
        self.assertEqual(final_world(no_work).mp, 10)
        # With saturated mining and industry competing for people the rule was not guessed before P5.
        build = Order("batir", "A", Action.BUILD_VC, "A0", "FA", 1)
        with before_p5(STATE.profile), self.assertRaisesRegex(UnsupportedScenario,
                                                              "industrie_et_main_d_oeuvre_miniere_hors_tranche"):
            resolve(world, (build,))
        # NBL-D106 (lot P5) : D13 (NBL-D89) : 1 ouvrier, 4 extracteurs, plus personne pour l'industrie.
        settled = final_world(resolve(world, (build,)))
        self.assertEqual((settled.population, settled.mp, settled.active), (5, 8, 0))
        enough = resolve(replace(world, mining_capacity=3), (build,))
        self.assertEqual((final_world(enough).population, final_world(enough).mp, final_world(enough).active), (5, 7, 1))

    def test_refuses_when_new_population_or_emigration_would_choose_yield(self):
        wants_workers = replace(A0, population=7, cap=8, mining_capacity=10, possession_turns=4)
        with before_p5(STATE.profile), self.assertRaisesRegex(UnsupportedScenario,
                                                              "croissance_et_main_d_oeuvre_miniere_hors_tranche"):
            resolve(wants_workers, draw=lambda key, bound: 6)
        # NBL-D106 (lot P5) : D13 compte la naissance : 8 habitants, 8 MP extraites.
        born = final_world(resolve(wants_workers, draw=lambda key, bound: 6))
        self.assertEqual((born.population, born.mp), (8, 13))
        self.assertEqual(final_world(resolve(wants_workers, draw=lambda key, bound: 7)).mp, 12)
        emigrates = Order("partir", "A", Action.EMIGRATE, "A0", "N", 1)
        state = replace(STATE, worlds=(A0, replace(N, mining_capacity=0, cap=5), B0))
        close = replace(A0, industries=1, population=6, cap=6, mining_capacity=5)
        with before_p5(STATE.profile), self.assertRaisesRegex(UnsupportedScenario, "emigration_et_mine_hors_tranche"):
            resolve(close, (emigrates,), state=state, draw=lambda key, bound: 9)
        # NBL-D106 (lot P5) : D13 : 5 habitants après le départ, 4 MP extraites, aucune industrie active.
        left = final_world(resolve(close, (emigrates,), state=state, draw=lambda key, bound: 9))
        self.assertEqual((left.population, left.mp, left.active), (5, 9, 0))
        enough = resolve(replace(A0, industries=1), (emigrates,), state=state, draw=lambda key, bound: 9)
        self.assertEqual((final_world(enough).mp, final_world(enough).mining_capacity), (7, 3))

    def test_capture_of_existing_mine_does_not_guess_a_counter(self):
        a_without_mine = World("A0", ("N",), (0, 0), "A", 20, 20, 1, 2, 0, 0)
        state = replace(STATE, worlds=(a_without_mine, replace(N, cap=5), B0))
        moves = (Order("partir", "A", Action.EMIGRATE, "A0", "N", 1),)
        with before_p5(STATE.profile), self.assertRaisesRegex(UnsupportedScenario,
                                                              "compteur_capture_miniere_hors_tranche"):
            resolve(a_without_mine, moves, state=state, draw=lambda key, bound: 9)
        # NBL-D106 (lot P5) : D09 : compteur du preneur à 1, ni croissance ni extraction au tour de la prise.
        taken = final_world(resolve(a_without_mine, moves, state=state, draw=lambda key, bound: 9), "N")
        self.assertEqual((taken.owner, taken.population, taken.mp, taken.possession_turns), ("A", 5, 9, 1))
        zero = replace(state, worlds=(a_without_mine, replace(N, mining_capacity=0, cap=5), B0))
        final = final_world(resolve(a_without_mine, moves, state=zero, draw=lambda key, bound: 9), "N")
        self.assertEqual((final.owner, final.population, final.mp), ("A", 5, 9))

    def test_only_the_world_seen_in_a_report_exposes_its_current_counter(self):
        result = resolve()
        a = project_report(result, A)
        b = project_report(result, B)
        details = next(w.details for w in a.knowledge.worlds if w.id == "A0")
        self.assertIsInstance(details, MiningWorldDetails)
        self.assertEqual((details.possession_turns, details.mp), (7, 8))
        self.assertNotIn("possession_turns", repr(asdict(b)))
        self.assertNotIn("A0", repr(asdict(b)))
        seen = replace(STATE, fleets=(*STATE.fleets, Fleet("FB", "B", "A0", 1, 0, 0)))
        foreign_details = next(w.details for w in project_report(resolve(state=seen), B).knowledge.worlds if w.id == "A0")
        self.assertEqual(foreign_details, details)

    def test_sqlite_reopens_and_legacy_profile_does_not_enable_mines(self):
        with self.assertRaises(UnsupportedScenario):
            resolve(state=replace(STATE, profile=SHIPYARD_PROFILE))
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "mine.sqlite3"
            with DurableGame.create(path, {"privA": "A", "privB": "B"},
                                    (PublishedReport(A), PublishedReport(B)), clock=clock, mode=Mode.AUTOMATED) as game:
                game.open(STATE, H)
                now = H
                batch = game.close(9)
                game.prepare_seed(9, "42" * 32)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(9), batch)
                game.resolve(9)
                game.publish(9)
            with DurableGame.reopen(path, clock=clock) as game:
                details = next(w.details for w in game.report("privA").knowledge.worlds if w.id == "A0")
                self.assertEqual((details.possession_turns, details.mp), (7, 8))


if __name__ == "__main__":
    unittest.main()
