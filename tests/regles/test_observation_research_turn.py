"""Une recherche en radar ou en ALI change ce que chacun voit dès le même tour."""

from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.durable import DurableGame
from nebula.partie.known_fleets import DetailedFleet, OwnFleet, TotalFleet
from nebula.partie.known_worlds import WorldIntel
from nebula.partie.next_turn import open_next
from nebula.partie.projection import project_report
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.turn_records import Mode
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import ObservationResearchPlayer
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_industry_turn import revise_view
from tests.regles.test_radar_projection import A, B, STATE as RADAR_STATE, change, finish
from tests.regles.test_research_turn import MEMBERS, record


STATE = change(RADAR_STATE, "A0", population=30, cap=30, industries=30, mp=30)
STATE = change(STATE, "B0", population=20, cap=20, industries=20, mp=20)
STATE = avec(STATE, profile=COMPLETE_PROFILE,
                players=tuple(ObservationResearchPlayer(**{**asdict(p), "rad": 0, "ali": 0})
                              for p in STATE.players),
                fleets=tuple(replace(f, world="N") if f.id == "FB" else f for f in STATE.fleets))
RAD = Order("r-radar", "A", Action.RESEARCH_RAD, "A0", amount=15)
ALI = Order("a-ali", "A", Action.RESEARCH_ALI, "A0", amount=5)
B_ALI = replace(ALI, id="b-ali", player="B", subject="B0", amount=4)

def prior_view(view, state, role):
    owned = {w.id for w in state.worlds if w.owner == view.player}
    data = {w.id: w for w in revise_view(view, state, role).worlds}
    return avec(view, worlds=tuple(replace(data[w.id], coordinates=None) if w.id in owned else w
                                      for w in view.worlds))


A_REPORT = prior_view(A, STATE, "empereur")
B_REPORT = replace(prior_view(B, STATE, "antiquaire"), own_fleets=(OwnFleet("FB", "N", 2, 1, 2),))


def run(*orders, state=STATE):
    return finish(*orders, state=state)


def positions(report):
    return {w.id for w in report.knowledge.worlds if w.coordinates is not None}


class ObservationResearchTurnTests(unittest.TestCase):
    def test_weight_three_levels_change_only_the_qualified_players_published_projection(self):
        orders = (RAD, ALI)
        result = run(*orders)
        self.assertEqual(result, run(*reversed(orders)))
        player = record(result.players, "A")
        self.assertEqual((player.rad, player.ali, player.rad_credit, player.ali_credit), (3, 1, 0, 0))
        self.assertEqual(record(result.phase("3").worlds, "A0").mp, 10)
        self.assertEqual(record(result.phase("3").worlds, "A0").population, 30)
        self.assertEqual({(o.id, o.phase, o.applied) for o in result.outcomes},
                         {(RAD.id, "3", True), (ALI.id, "3", True)})
        a_report, b_report = (project_report(result, p) for p in (A_REPORT, B_REPORT))
        baseline = run()
        self.assertEqual(project_report(baseline, A_REPORT).foreign_fleets, (TotalFleet("FB", "B", "N", 3),))
        self.assertEqual(a_report.foreign_fleets, (DetailedFleet("FB", "B", "N", 2, 1),))
        self.assertEqual(b_report.foreign_fleets, (TotalFleet("FA", "A", "N", 2),))
        self.assertEqual(b_report, project_report(baseline, B_REPORT))
        self.assertEqual(positions(a_report), {"A0", "N", "B0", "S", "H"})
        self.assertEqual(positions(b_report), set())
        self.assertEqual(record(a_report.knowledge.worlds, "B0"), WorldIntel("B0", coordinates=(9, 9)))
        self.assertEqual(record(a_report.knowledge.worlds, "H"), WorldIntel("H", coordinates=(3, 7)))
        self.assertEqual(a_report.knowledge.encounters, project_report(baseline, A_REPORT).knowledge.encounters)
        self.assertNotIn("X", {w.id for w in a_report.knowledge.worlds})
        self.assertNotIn("cargo_mp", asdict(a_report)["foreign_fleets"][0])

    def test_ali_regulatory_example_and_neighbor_location_do_not_extend_fleet_observation(self):
        fleets = tuple(replace(f, vc=6, vt=18, cargo_mp=3) if f.id == "FB" else f for f in STATE.fleets)
        state = avec(STATE, fleets=fleets)
        without_research = project_report(run(state=state), A_REPORT)
        with_research = project_report(run(ALI, state=state), A_REPORT)
        self.assertEqual(without_research.foreign_fleets, (TotalFleet("FB", "B", "N", 24),))
        self.assertEqual(with_research.foreign_fleets, (DetailedFleet("FB", "B", "N", 6, 18),))
        self.assertNotIn("cargo_mp", asdict(with_research)["foreign_fleets"][0])

        away = avec(state, fleets=tuple(replace(f, world="A0") if f.id == "FA" else f for f in fleets))
        isolated = project_report(run(RAD, ALI, state=away), A_REPORT)
        self.assertEqual(record(isolated.knowledge.worlds, "N"), WorldIntel("N", coordinates=(1, 2),
                                                                            seen_turn=3, links=("A0", "B0", "S")))
        self.assertEqual(isolated.foreign_fleets, ())
        self.assertEqual(isolated.knowledge.encounters, ())

    def test_each_radar_threshold_keeps_facts_separate_and_ali_cost_differs_by_class(self):
        for amount, level, remainder, expected in (
            (4, 0, 4, set()), (5, 1, 0, {"A0"}), (12, 2, 2, {"A0", "N"}),
            (15, 3, 0, {"A0", "N", "B0", "S", "H"}),
        ):
            with self.subTest(amount=amount):
                result = run(replace(RAD, amount=amount), B_ALI)
                a, b = (record(result.players, p) for p in ("A", "B"))
                self.assertEqual((a.rad, a.rad_credit, a.ali, b.rad, b.ali, b.ali_credit),
                                 (level, remainder, 0, 0, 1, 0))
                self.assertEqual(positions(project_report(result, A_REPORT)), expected)
                self.assertEqual(project_report(result, B_REPORT).foreign_fleets,
                                 (DetailedFleet("FA", "A", "N", 2, 0),))
        not_enough = run(replace(ALI, amount=4))
        a = record(not_enough.players, "A")
        self.assertEqual((a.ali, a.ali_credit), (0, 4))


    def test_publication_archive_and_sqlite_replay_preserve_credits(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "recherche.sqlite3"
            reports = tuple(rapport(v) for v in (A_REPORT, B_REPORT))
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (replace(RAD, amount=5), replace(ALI, amount=3))).receipt)
                now = H
                db.close(4)
                db.prepare_seed(4, "54" * 32)
                db.resolve(4)
                self.assertEqual(db.report("compte-A"), reports[0])
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
                db.publish(4)
                report4 = db.report("compte-A")
                self.assertEqual(positions(report4), {"A0"})
                self.assertEqual(report4.foreign_fleets, (TotalFleet("FB", "B", "N", 3),))
                end5 = H + timedelta(days=1)
                next_state = open_next(db, 4, end5, "rad-ali-5")
                a = record(next_state.players, "A")
                self.assertIs(type(a), ObservationResearchPlayer)
                self.assertEqual((a.rad, a.rad_credit, a.ali, a.ali_credit), (1, 0, 0, 3))
                self.assertIsNotNone(db.submit("compte-A", 5, (replace(RAD, amount=10), replace(ALI, amount=2))).receipt)
                now = end5
                db.close(5)
                db.prepare_seed(5, "61" * 32)
            with DurableGame.reopen(path, clock=clock) as db:
                db.resolve(5)
                self.assertEqual(db.report("compte-A"), report4)
                db.publish(5)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-A", 4), report4)
                report5 = db.report("compte-A")
                self.assertEqual(positions(report5), {"A0", "N", "B0", "S", "H"})
                self.assertEqual(report5.foreign_fleets, (DetailedFleet("FB", "B", "N", 2, 1),))
                app, _, _ = db._read()
                result = app._publication._resolved[5]
                self.assertEqual(result.result, run(*result.batch.orders, state=next_state))
