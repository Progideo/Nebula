from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, BLOCKADE_PROFILE, CAPTURE_PROFILE, MINING_CONVENTIONS_PROFILE, Fleet, MiningWorld, Order, UnsupportedScenario
from nebula.durable import DurableGame
from nebula.knowledge import MiningWorldDetails, preview, project_report
from nebula.local_pilot import open_next
from nebula.publication import PlayerAccessDenied, PublishedReport, PublicationError
from nebula.turns import Mode
from test_concentrated_fire_turn import A_TO_B, C_TO_B, STATE as VOLLEY
from test_observation_research_turn import A_REPORT, B_REPORT, STATE as BASE, prior_view
from test_radar_projection import change
from test_research_turn import MEMBERS, record
from test_route_turn import finish, no_draw
from test_turns import H, TICK
from parite_fuzz import before_p3, before_p5


STATE = change(replace(BASE, profile=MINING_CONVENTIONS_PROFILE), "N", population=4, cap=8, mining_capacity=3, mp=9)
MIGRATE = Order("émigrer-vers-mine", "A", Action.EMIGRATE, "A0", "N", amount=1)
WAR = Order("en-guerre", "A", Action.SET_WAR, "FA")
MOVE = Order("arriver", "A", Action.MOVE, "FA", "B0")


def run(*orders, state=STATE, draw=no_draw):
    return finish(state, orders, draw)


def mine_at(state, ident, *, possession, **changes):
    w = record(state.worlds, ident)
    mine = MiningWorld(**{**asdict(w), **changes}, possession_turns=possession)
    return replace(state, worlds=tuple(mine if w.id == ident else w for w in state.worlds))


class MiningConventionsTurnTests(unittest.TestCase):

    def test_cumulative_profile_runs_growth_probe_and_concentrated_fire_together(self):
        state = replace(VOLLEY, profile=MINING_CONVENTIONS_PROFILE,
                        fleets=(*VOLLEY.fleets, Fleet("A-sonde", "A", "S", 2, 1, 3)))
        state = mine_at(state, "S", possession=1, owner="A", population=7, cap=8, mining_capacity=10)
        probe = Order("sonde", "A", Action.PROBE_VC, "A-sonde", "N")
        result = run(A_TO_B, C_TO_B, probe, state=state, draw=lambda _key, bound: bound - 4)
        self.assertEqual(record(result.phase("2").fleets, "A-sonde").cargo_mp, 2)
        self.assertEqual(record(result.phase("14").fleets, "FB").vc, 11)
        mine = record(result.final.worlds, "S")
        self.assertEqual((mine.population, mine.mp, mine.possession_turns), (8, 8, 2))

    def test_d08_birth_is_available_for_extraction_without_a_new_random_draw(self):
        state = mine_at(STATE, "A0", possession=4, population=7, cap=8, industries=0, mp=5, mining_capacity=10)
        with_birth = run(state=state, draw=lambda key, bound: 6)
        no_birth = run(state=state, draw=lambda key, bound: 7)
        after, before = (record(r.final.worlds, "A0") for r in (with_birth, no_birth))
        self.assertEqual((after.population, after.mp, after.possession_turns), (8, 13, 5))
        self.assertEqual((before.population, before.mp, before.possession_turns), (7, 12, 5))
        self.assertEqual(tuple((e.kind, e.amount) for e in with_birth.events if e.subject == "A0"),
                         (("croissance", 1), ("extraction_mp", 8)))
        self.assertEqual(tuple((d.key[3], d.key[4], d.bound) for d in with_birth.draws),
                         (("croissance", "A0", 10), ("croissance", "N", 10)))
        self.assertEqual(project_report(with_birth, B_REPORT), project_report(no_birth, B_REPORT))
        self.assertEqual(with_birth, run(state=state, draw=lambda key, bound: 6))
        # `blocage-industriel/1`, sans D08, refusait ce tour (`croissance_et_main_d_oeuvre_miniere_hors_tranche`) ;
        # depuis NBL-D89 (lot P4), D13 y compte aussi la naissance pour l'extraction.
        older = record(run(state=replace(state, profile=BLOCKADE_PROFILE), draw=lambda key, bound: 6).final.worlds, "A0")
        self.assertEqual((older.population, older.mp, older.possession_turns), (8, 13, 5))

    def test_d09_neutral_mine_is_captured_at_weight_five_without_growth_or_extraction(self):
        result = run(MIGRATE)
        starting = record(result.phase("4").worlds, "N")
        acquired = record(result.phase("5").worlds, "N")
        settled = record(result.final.worlds, "N")
        self.assertIsNone(starting.owner)
        self.assertNotIsInstance(starting, MiningWorld)
        self.assertIs(type(acquired), MiningWorld)
        self.assertEqual((acquired.owner, acquired.mining_capacity, acquired.possession_turns), ("A", 3, 1))
        self.assertEqual((settled.population, settled.mp, settled.possession_turns), (5, 9, 1))
        self.assertFalse(any(e.subject == "N" and e.kind in ("extraction_mp", "croissance") for e in result.events))
        report = project_report(result, prior_view(A_REPORT, STATE, "empereur"))
        known = record(report.knowledge.worlds, "N").details
        self.assertIsInstance(known, MiningWorldDetails)
        self.assertEqual(known.possession_turns, 1)
        self.assertEqual(report.captures, ("N",))
        blockade = replace(STATE, profile=BLOCKADE_PROFILE)
        with before_p5(BLOCKADE_PROFILE), self.assertRaisesRegex(UnsupportedScenario,
                                                                 "compteur_capture_miniere_hors_tranche"):
            run(MIGRATE, state=blockade)
        # NBL-D106 (lot P5) : sans D09 propre, la base, qui refusait, applique D09 : même mine prise.
        self.assertEqual(record(run(MIGRATE, state=blockade).final.worlds, "N"), settled)

    def test_protected_mine_uses_winning_immigration_and_never_awards_a_tie(self):
        state = change(STATE, "N", vi=1, vp=2, cap=7)
        b_order = replace(MIGRATE, id="émigrer-B", player="B", subject="B0")
        a_order = replace(MIGRATE, amount=2)
        won = run(a_order, b_order, state=state, draw=lambda key, bound: 9)
        self.assertEqual(won, run(b_order, a_order, state=state, draw=lambda key, bound: 9))
        mine = record(won.phase("5").worlds, "N")
        self.assertEqual((mine.owner, mine.population, mine.possession_turns, mine.vi, mine.vp), ("A", 7, 1, 1, 2))
        self.assertEqual(record(won.final.worlds, "N").mp, 9)
        tied = run(MIGRATE, b_order, state=change(state, "N", cap=6), draw=lambda key, bound: 9)
        neutral = record(tied.final.worlds, "N")
        self.assertIsNone(neutral.owner)
        self.assertNotIsInstance(neutral, MiningWorld)
        self.assertEqual((neutral.mp, neutral.mining_capacity, neutral.vi, neutral.vp), (9, 3, 1, 2))

    def test_d09_armed_capture_resets_separate_counter_and_preserves_capacity(self):
        state = mine_at(STATE, "B0", possession=6, population=20, cap=25, industries=0, mp=7, mining_capacity=2)
        state = change(state, "N", cap=4)
        result = run(MOVE, WAR, state=state)
        before = record(result.phase("14").worlds, "B0")
        captured = record(result.phase("capture").worlds, "B0")
        settled = record(result.final.worlds, "B0")
        self.assertEqual((before.owner, before.possession_turns), ("B", 6))
        self.assertEqual((captured.owner, captured.mining_capacity, captured.possession_turns), ("A", 2, 1))
        self.assertEqual((settled.population, settled.mp, settled.possession_turns), (20, 7, 1))
        a_report, b_report = (project_report(result, prior) for prior in (A_REPORT, B_REPORT))
        self.assertEqual(record(a_report.knowledge.worlds, "B0").details.possession_turns, 1)
        self.assertEqual(record(b_report.knowledge.worlds, "B0"), record(B_REPORT.worlds, "B0"))
        self.assertNotIn("B0", b_report.captures)
        self.assertFalse(any(e.subject == "B0" and e.kind in
                             ("extraction_mp", "croissance", "augmentation_capacite_miniere") for e in result.events))
        follow = replace(state, turn=state.turn+1, revision="suite",
                         worlds=result.final.worlds, fleets=result.final.fleets, players=result.players)
        next_result = run(state=follow)
        latest = record(next_result.final.worlds, "B0")
        self.assertEqual((latest.population, latest.mp, latest.mining_capacity, latest.possession_turns), (22, 9, 2, 2))
        blockade = replace(state, profile=BLOCKADE_PROFILE)
        with before_p5(BLOCKADE_PROFILE), self.assertRaisesRegex(UnsupportedScenario,
                                                                 "capture_ordinaire_de_mine_hors_tranche"):
            run(MOVE, WAR, state=blockade)
        # NBL-D106 (lot P5) : D09 appliquée là où la base refusait : même prise qu'ici.
        self.assertEqual(record(run(MOVE, WAR, state=blockade).final.worlds, "B0"), settled)

    def test_seventh_turn_since_capture_raises_yield_only_once(self):
        result = run(MIGRATE)
        follow = replace(STATE, worlds=result.final.worlds, fleets=result.final.fleets, players=result.players)
        for turn, count in enumerate(range(2, 8), start=5):
            follow = replace(follow, turn=turn, revision=f"suite-{turn}")
            result = run(state=follow, draw=lambda key, bound: 9)
            world = record(result.final.worlds, "N")
            self.assertEqual(world.possession_turns, count)
            self.assertEqual(world.mining_capacity, 3 if count < 7 else 4)
            self.assertEqual(world.mp, 9 + (count-1)*3 + (count == 7))
            follow = replace(follow, worlds=result.final.worlds, fleets=result.final.fleets, players=result.players)

    def test_migration_labour_and_mine_neutralisation_remain_guarded(self):
        source = mine_at(STATE, "A0", possession=4, population=6, cap=6, industries=1, mp=5, mining_capacity=5)
        # Avant NBL-D89, l'émigrant changeait l'extraction de la base (`emigration_et_mine_hors_tranche`).
        # Depuis le lot P4, D13 compte la population nette : 5 habitants, 1 au travail, 4 MP extraites,
        # aucune main-d'œuvre restante pour l'industrie.
        drained = record(run(MIGRATE, state=source, draw=lambda key, bound: 9).final.worlds, "A0")
        self.assertEqual((drained.population, drained.mp, drained.active), (5, 9, 0))
        assured = change(source, "A0", mining_capacity=3)
        result = run(MIGRATE, state=assured, draw=lambda key, bound: 9)
        self.assertEqual(record(result.final.worlds, "N").possession_turns, 1)
        self.assertEqual(record(result.final.worlds, "A0").mp, 7)

        preexisting = mine_at(STATE, "B0", possession=6, industries=0, mining_capacity=2)
        factions = replace(preexisting, fleets=tuple(replace(f, world="B0", peaceful=False) if f.id == "FB" else f
                                                     for f in preexisting.fleets))
        with before_p3(factions.profile), self.assertRaisesRegex(UnsupportedScenario,
                                                                 "neutralisation_miniere_hors_tranche"):
            run(MOVE, WAR, state=factions)
        # NBL-D105 (lot P3) : comme dans `neutralisation-mines/1`, la mine disputée devient neutre,
        # sans compteur, avec son stock et sa capacité, ni croissance ni extraction au tour.
        start = record(factions.worlds, "B0")
        neutral = record(run(MOVE, WAR, state=factions, draw=lambda key, bound: 9).final.worlds, "B0")
        self.assertNotIsInstance(neutral, MiningWorld)
        self.assertEqual((neutral.owner, neutral.population, neutral.mp, neutral.mining_capacity),
                         (None, start.population, start.mp, 2))

    def test_sqlite_failure_after_tentative_mine_capture_remains_atomic(self):
        # Depuis NBL-D89, `mines-conventions/1` résout l'émigration de la mine A0 (D13), et depuis NBL-D106
        # (lot P5) `capture-ordinaire/1` aussi : le refus après la prise provisoire de N est celui du moteur
        # antérieur à P5 (`before_p5`), qui refusait la prise sans D09.
        source = replace(mine_at(STATE, "A0", possession=4, population=6, cap=6, industries=1, mp=5,
                                 mining_capacity=5), profile=CAPTURE_PROFILE)
        prior = prior_view(A_REPORT, source, "empereur")
        self.assertTrue(preview(prior, CAPTURE_PROFILE, (MIGRATE,)).review.accepted)
        now = H - TICK
        clock = lambda: now
        reports = (PublishedReport(prior), PublishedReport(B_REPORT))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "garde-mine.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(source, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (MIGRATE,)).receipt)
                now = H
                frozen = db.close(4)
                db.prepare_draws(4, {(STATE.game, 4, "mise_au_point", "croissance", "A0", 0): (10, 9)})
                with before_p5(CAPTURE_PROFILE), self.assertRaisesRegex(UnsupportedScenario,
                                                                        "compteur_capture_miniere_hors_tranche"):
                    db.resolve(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.close(4), frozen)
                self.assertEqual(db.report("compte-A"), reports[0])
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
                with self.assertRaises(PublicationError):
                    db.publish(4)

    def test_capture_replay_and_next_counter_survive_sqlite_publication(self):
        now = H - TICK
        clock = lambda: now
        before = prior_view(A_REPORT, STATE, "empereur")
        reports = (PublishedReport(before), PublishedReport(B_REPORT))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "mine.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (MIGRATE,)).receipt)
                now = H
                db.close(4)
                db.prepare_seed(4, "89" * 32)
                db.resolve(4)
                self.assertEqual(db.report("compte-A"), reports[0])
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-A", 3), reports[0])
                detail = record(db.report("compte-A").knowledge.worlds, "N").details
                self.assertEqual((detail.possession_turns, detail.population, detail.mp), (1, 5, 9))
                end5 = H + timedelta(days=1)
                follow = open_next(db, 4, end5, "suite-mine")
                self.assertEqual(record(follow.worlds, "N").possession_turns, 1)
                now = end5
                db.close(5)
                db.prepare_draws(5, {(STATE.game, 5, "mise_au_point", "croissance", "N", 0): (10, 9)})
                db.resolve(5)
                db.publish(5)
                self.assertEqual(record(db.report("compte-A").knowledge.worlds, "N").details.possession_turns, 2)
                payload = capture_replay(db, 4)
                expected = db._read()[0]._publication._resolved[4].result
            path.unlink()
            self.assertEqual(replay(payload), expected)
