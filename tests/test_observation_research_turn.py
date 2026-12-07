from dataclasses import asdict, replace
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.coloniser import (
    Action, COMBAT_RESEARCH_PROFILE, OBSERVATION_RESEARCH_PROFILE, CombatResearchPlayer,
    InvalidTurn, ObservationResearchPlayer, Order, UnsupportedScenario,
)
from nebula.drafts import choices
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet, Diagnostic, OwnFleet, TotalFleet, WorldIntel, preview, project_report
from nebula.local_pilot import open_next
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.research import ResearchCredit, Technology, allocate_research, standard_terms
from nebula.turns import GameTurns, Mode
from test_combat_research_turn import A_REPORT as OLD_A, B_REPORT as OLD_B, ATT, DEF, STATE as OLD
from test_industry_turn import BUILD, revise_view
from test_radar_projection import A, B, STATE as RADAR_STATE, change, finish
from test_research_turn import MEMBERS, record
from test_turns import H, TICK


STATE = change(RADAR_STATE, "A0", population=30, cap=30, industries=30, mp=30)
STATE = change(STATE, "B0", population=20, cap=20, industries=20, mp=20)
STATE = replace(STATE, profile=OBSERVATION_RESEARCH_PROFILE,
                players=tuple(ObservationResearchPlayer(**{**asdict(p), "rad": 0, "ali": 0})
                              for p in STATE.players),
                fleets=tuple(replace(f, world="N") if f.id == "FB" else f for f in STATE.fleets))
RAD = Order("r-radar", "A", Action.RESEARCH_RAD, "A0", amount=15)
ALI = Order("a-ali", "A", Action.RESEARCH_ALI, "A0", amount=5)
B_ALI = replace(ALI, id="b-ali", player="B", subject="B0", amount=4)

def prior_view(view, state, role):
    owned = {w.id for w in state.worlds if w.owner == view.player}
    data = {w.id: w for w in revise_view(view, state, role).worlds}
    return replace(view, worlds=tuple(replace(data[w.id], coordinates=None) if w.id in owned else w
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
        state = replace(STATE, fleets=fleets)
        without_research = project_report(run(state=state), A_REPORT)
        with_research = project_report(run(ALI, state=state), A_REPORT)
        self.assertEqual(without_research.foreign_fleets, (TotalFleet("FB", "B", "N", 24),))
        self.assertEqual(with_research.foreign_fleets, (DetailedFleet("FB", "B", "N", 6, 18),))
        self.assertNotIn("cargo_mp", asdict(with_research)["foreign_fleets"][0])

        away = replace(state, fleets=tuple(replace(f, world="A0") if f.id == "FA" else f for f in fleets))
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

    def test_ali_two_is_historical_but_outside_this_projection_no_discard_or_partial_result(self):
        terms = standard_terms("empereur", Technology.ALI)
        self.assertIsNone(terms.maximum)
        self.assertEqual(allocate_research(terms, ResearchCredit(1, 3), 2), ResearchCredit(2, 0))
        started = replace(STATE, players=(replace(STATE.players[0], ali=1), STATE.players[1]))
        partial = run(replace(ALI, amount=3), state=started)
        a = record(partial.players, "A")
        self.assertEqual((a.ali, a.ali_credit), (1, 3))
        next_state = replace(started, players=partial.players)
        with self.assertRaisesRegex(UnsupportedScenario, "niveau_ali_hors_tranche"):
            run(RAD, replace(ALI, amount=2), state=next_state)
        with self.assertRaisesRegex(UnsupportedScenario, "niveau_ali_hors_tranche"):
            run(replace(ALI, amount=10))
        with self.assertRaisesRegex(UnsupportedScenario, "up_au_dela_du_plafond"):
            run(replace(RAD, amount=16))
        for player in (replace(STATE.players[0], rad=3, rad_credit=1), replace(STATE.players[0], ali_credit=5)):
            with self.assertRaisesRegex(InvalidTurn, "technologie_de_recherche_invalide"):
                run(state=replace(STATE, players=(player, STATE.players[1])))
        with self.assertRaisesRegex(UnsupportedScenario, "niveau_rad_ou_ali_hors_tranche"):
            run(state=replace(STATE, players=(replace(STATE.players[0], ali=2), STATE.players[1])))

    def test_shared_budget_competes_with_other_research_industry_and_emigration(self):
        tight = change(STATE, "A0", mp=15)
        depart = Order("emigrer", "A", Action.EMIGRATE, "A0", "N", amount=1)
        orders = (replace(RAD, amount=5), replace(ALI, amount=3), ATT, BUILD, depart)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(*orders, state=tight)
        view = prior_view(A, tight, "empereur")
        reported = preview(view, OBSERVATION_RESEARCH_PROFILE, orders)
        self.assertIn(Diagnostic("erreur", "budget_connu_insuffisant", tuple(sorted(o.id for o in orders))),
                      reported.review.diagnostics)
        for invalid in (replace(RAD, amount=0), replace(ALI, amount=None), replace(RAD, target="N")):
            with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                run(invalid)
        with self.assertRaisesRegex(InvalidTurn, "recherche_monde_non_possede"):
            run(replace(RAD, subject="B0"))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(RAD, state=OLD)

    def test_v07_hidden_stock_research_and_ali_composition_do_not_leak(self):
        altered = change(change(STATE, "B0", mp=79038), "X", coordinates=(902, 503))
        altered = replace(altered, fleets=tuple(replace(f, cargo_mp=0) if f.id == "FB" else f for f in STATE.fleets),
                          players=(STATE.players[0], replace(STATE.players[1], rad=2, rad_credit=3, ali_credit=3)))
        reports = tuple(PublishedReport._from_candidate(project_report(r, A_REPORT))
                        for r in (run(RAD, ALI), run(RAD, ALI, B_ALI, state=altered)))
        self.assertEqual(*reports)
        previews = tuple(preview(p.knowledge, OBSERVATION_RESEARCH_PROFILE,
                                 (replace(RAD, amount=1), replace(ALI, amount=1))) for p in reports)
        self.assertEqual(*previews)
        self.assertTrue(previews[0].review.accepted)
        self.assertEqual(previews[0].certain, ())
        self.assertNotIn("b-ali", repr(reports[1]))
        self.assertNotIn("79038", repr(reports[1]))
        self.assertNotIn("rad_credit", repr(reports[1]))
        composition = replace(STATE, fleets=tuple(replace(f, vc=1, vt=2) if f.id == "FB" else f
                                                  for f in STATE.fleets))
        self.assertEqual(project_report(run(RAD), A_REPORT), project_report(run(RAD, state=composition), A_REPORT))
        self.assertEqual(project_report(run(RAD, ALI, state=composition), A_REPORT).foreign_fleets,
                         (DetailedFleet("FB", "B", "N", 1, 2),))
        offered = {option.action for option in choices(reports[1].knowledge, "A0", OBSERVATION_RESEARCH_PROFILE)}
        self.assertTrue({Action.RESEARCH_RAD, Action.RESEARCH_ALI}.isdisjoint(offered))

    def test_publication_archive_and_sqlite_replay_preserve_credits(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "recherche.sqlite3"
            reports = tuple(PublishedReport(v) for v in (A_REPORT, B_REPORT))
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

    def test_prior_att_def_checkpoint_is_byte_identical_with_nonzero_credits(self):
        now = H - TICK
        app = GameTurns(MEMBERS, tuple(PublishedReport(v) for v in (OLD_A, OLD_B)),
                        clock=lambda: now, mode=Mode.AUTOMATED)
        state = replace(OLD, players=(replace(OLD.players[0], att_credit=4, def_credit=8), OLD.players[1]))
        self.assertEqual(state.profile, COMBAT_RESEARCH_PROFILE)
        app.open(state, H)
        self.assertIsNotNone(app.submit("compte-A", 4, (ATT, DEF)).receipt)
        now = H
        batch = app.close(4)
        old = _checkpoint.capture(app, {})
        self.assertEqual(batch.reference.digest, "7e391a93517b06a538703f347317b6558bd66fa67fb4ea575f98f27067d25154")
        self.assertEqual(sha256(old.encode()).hexdigest(), "1826391195784711be3cfa651096cc6397ed332ba396acb2d388b4c6978d81d7")
        restored, plans = _checkpoint.restore(old, lambda: now)
        self.assertEqual(restored.close(4), batch)
        self.assertEqual(_checkpoint.capture(restored, plans), old)
        self.assertIs(type(restored._turn(4).initial.players[0]), CombatResearchPlayer)
