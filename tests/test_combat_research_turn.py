from dataclasses import asdict, replace
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.coloniser import (
    Action, COMBAT_RESEARCH_PROFILE, CombatResearchPlayer, Fleet, InvalidTurn,
    Order, POPULATION_PROFILE, ResearchPlayer, UnsupportedScenario,
)
from nebula.drafts import choices
from nebula.durable import DurableGame
from nebula.galaxy import GalaxySpec, generate_galaxy
from nebula.knowledge import Diagnostic, preview, project_report
from nebula.local_pilot import open_next, provision_pilot
from nebula.publication import PublishedReport
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.turns import GameTurns, Mode
from test_combat_tour import FIRE_A, FIRE_B
from test_industry_turn import BUILD, revise_view
from test_research_turn import A, B, CAR, DEP, MEMBERS, STATE as OLD, record
from test_route_turn import finish, replace_world
from test_turns import H, TICK


STATE = replace(OLD, profile=COMBAT_RESEARCH_PROFILE,
                players=tuple(CombatResearchPlayer(**asdict(p)) for p in OLD.players),
                fleets=(Fleet("FA", "A", "A0", 20, 0, 0), Fleet("FB", "B", "A0", 20, 0, 0)))
ATT = Order("a-recherche-att", "A", Action.RESEARCH_ATT, "A0", amount=5)
DEF = Order("z-recherche-def", "A", Action.RESEARCH_DEF, "A0", amount=10)
B_ATT = replace(ATT, id="b-att", player="B", subject="B0", amount=10)
B_DEF = replace(DEF, id="b-def", player="B", subject="B0", amount=5)
A_REPORT, B_REPORT = (revise_view(v, STATE) for v in (A, B))


def run(*orders, state=STATE):
    return finish(state, orders)


def hulls(result, phase="14"):
    return tuple((f.vc, f.vt) for f in result.phase(phase).fleets)


class CombatResearchTurnTests(unittest.TestCase):
    def test_same_turn_attack_and_defence_against_reference_combat(self):
        orders = (FIRE_B, DEF, ATT, FIRE_A)
        result = run(*orders)
        self.assertEqual(result, run(*reversed(orders)))
        self.assertEqual(hulls(run(FIRE_A, FIRE_B)), ((10, 0), (10, 0)))
        self.assertEqual(hulls(run(FIRE_A, FIRE_B, ATT)), ((10, 0), (9, 0)))
        self.assertEqual(hulls(run(FIRE_A, FIRE_B, DEF)), ((11, 0), (10, 0)))
        self.assertEqual(hulls(result, "3"), ((20, 0), (20, 0)))
        self.assertEqual(hulls(result), ((11, 0), (9, 0)))
        self.assertEqual(hulls(run(ATT, B_DEF, FIRE_A, FIRE_B)), ((10, 0), (10, 0)))
        a = record(result.players, "A")
        self.assertEqual((a.att, a.defence, a.att_credit, a.def_credit), (2, 2, 0, 0))
        self.assertEqual((a.dep, a.car, a.rad, a.ali), (3, 1, 1, 1))
        self.assertEqual(record(result.phase("3").worlds, "A0").mp, 15)
        self.assertCountEqual([(e.kind, e.amount) for e in result.events if e.phase == "3"],
                              [("recherche_att", 5), ("recherche_def", 10)])
        self.assertEqual(result.draws, ())

    def test_no_new_attack_or_defence_coefficients_for_transport_ships(self):
        base = replace(STATE, fleets=(Fleet("FA", "A", "A0", 0, 20, 0), STATE.fleets[1]))
        basic = run(FIRE_A, FIRE_B, state=base)
        researched = run(FIRE_A, FIRE_B, ATT, DEF, state=base)
        self.assertEqual(hulls(basic), ((0, 13), (14, 0)))
        self.assertEqual(hulls(researched), hulls(basic))

    def test_class_costs_and_credits_are_separate_by_world_player_and_technology(self):
        state = replace_world(STATE, "B0", industries=15, population=15, cap=15, mp=15)
        state = replace_world(state, "EXCLUSIF_A", owner="A", industries=10, mp=10)
        orders = (replace(ATT, amount=3), replace(ATT, id="sur-autre-monde", subject="EXCLUSIF_A", amount=3),
                  replace(DEF, amount=9), B_ATT, B_DEF, replace(DEP, amount=2))
        result = run(*orders, state=state)
        a, b = (record(result.players, p) for p in ("A", "B"))
        self.assertEqual((a.att, a.att_credit, a.defence, a.def_credit, a.dep_credit, a.car_credit), (2, 1, 1, 9, 2, 0))
        self.assertEqual((b.att, b.att_credit, b.defence, b.def_credit, b.dep_credit), (2, 0, 2, 0, 0))
        self.assertEqual(record(result.phase("3").worlds, "EXCLUSIF_A").mp, 7)
        self.assertEqual(record(result.phase("3").worlds, "B0").mp, 0)
        self.assertEqual(run(*reversed(orders), state=state), result)

    def test_shared_budget_and_cap_guards_no_phase_invention(self):
        state = replace_world(STATE, "A0", mp=12)
        orders = (ATT, replace(DEP, amount=2), BUILD, Order("place", "A", Action.RAISE_POPULATION_CAP, "A0", amount=2))
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(*orders, state=state)
        report = revise_view(A, state, "empereur")
        invalid = preview(report, COMBAT_RESEARCH_PROFILE, orders).review
        self.assertIn(Diagnostic("erreur", "budget_connu_insuffisant", tuple(sorted(o.id for o in orders))),
                      invalid.diagnostics)
        last = replace(STATE, players=(replace(STATE.players[0], att=11, att_credit=4), STATE.players[1]))
        at_cap = record(run(replace(ATT, amount=1), state=last).players, "A")
        self.assertEqual((at_cap.att, at_cap.att_credit), (12, 0))
        with self.assertRaisesRegex(UnsupportedScenario, "up_au_dela_du_plafond"):
            run(replace(ATT, amount=2), state=last)
        with self.assertRaisesRegex(InvalidTurn, "technologie_de_recherche_invalide"):
            run(state=replace(STATE, players=(replace(at_cap, att_credit=1), STATE.players[1])))
        with self.assertRaisesRegex(InvalidTurn, "recherche_monde_non_possede"):
            run(replace(DEF, subject="B0"))
        for malformed in (replace(DEF, amount=None), replace(DEF, amount=True), replace(DEF, target="W1")):
            with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                run(malformed)
        for old in (OLD, replace(OLD, profile=POPULATION_PROFILE)):
            with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
                run(ATT, state=old)
        self.assertFalse(preview(A_REPORT, POPULATION_PROFILE, (DEF,)).review.accepted)
        with self.assertRaisesRegex(InvalidTurn, "technologie_de_combat_invalide"):
            run(state=replace(OLD, profile=COMBAT_RESEARCH_PROFILE))
        with self.assertRaisesRegex(InvalidTurn, "technologie_de_combat_invalide"):
            run(state=replace(STATE, profile=POPULATION_PROFILE))


    def test_v07_never_projects_hidden_combat_tech_or_adds_a_web_form(self):
        alternative = replace(STATE, players=(STATE.players[0],
                                               replace(STATE.players[1], att=5, defence=6, att_credit=9, def_credit=4)))
        left = run(ATT)
        right = run(ATT, replace(B_DEF, id="ordre-combat-secret"), state=alternative)
        a_reports = tuple(PublishedReport._from_candidate(project_report(r, A_REPORT)) for r in (left, right))
        b_reports = tuple(PublishedReport._from_candidate(project_report(r, B_REPORT)) for r in (left, right))
        self.assertEqual(*a_reports)
        self.assertNotEqual(*b_reports)
        views = tuple(preview(r.knowledge, COMBAT_RESEARCH_PROFILE, (ATT, DEF)) for r in a_reports)
        self.assertEqual(*views)
        self.assertTrue(views[0].review.accepted)
        self.assertEqual(views[0].certain, ())
        self.assertIn(Diagnostic("condition", "credit_de_recherche_non_publie", (ATT.id,)),
                      views[0].review.diagnostics)
        self.assertNotIn("ordre-combat-secret", repr(a_reports[1]))
        self.assertNotIn("att_credit", repr(a_reports[1]))
        offered = {choice.action for choice in choices(a_reports[1].knowledge, "A0", COMBAT_RESEARCH_PROFILE)}
        self.assertIn(Action.RESEARCH_DEP, offered)
        self.assertTrue({Action.RESEARCH_ATT, Action.RESEARCH_DEF}.isdisjoint(offered))

    def test_sqlite_keeps_partial_credits_across_tours_and_validates_player_shape(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "recherche.sqlite3"
            with DurableGame.create(path, MEMBERS, tuple(PublishedReport(v) for v in (A_REPORT, B_REPORT)),
                                    clock=clock, mode=Mode.AUTOMATED, first_turn=(STATE, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (replace(ATT, amount=3), replace(DEF, amount=7))).receipt)
                now = H
                db.close(4)
                db.prepare_seed(4, "b3" * 32)
                db.resolve(4)
                db.publish(4)
                number5 = H + timedelta(days=1)
                next_state = open_next(db, 4, number5, "att-def-5")
                a = record(next_state.players, "A")
                self.assertIs(type(a), CombatResearchPlayer)
                self.assertEqual((a.att, a.att_credit, a.defence, a.def_credit), (1, 3, 1, 7))
                self.assertIsNotNone(db.submit("compte-A", 5, (replace(ATT, amount=2), replace(DEF, amount=3))).receipt)
                now = number5
                db.close(5)
                db.prepare_seed(5, "99" * 32)
            with DurableGame.reopen(path, clock=clock) as db:
                db.resolve(5)
                db.publish(5)
            with DurableGame.reopen(path, clock=clock) as db:
                app, _, _ = db._read()
                official = app._publication._resolved[5]
                result = official.result
                a = record(result.players, "A")
                self.assertIs(type(a), CombatResearchPlayer)
                self.assertEqual((a.att, a.att_credit, a.defence, a.def_credit), (2, 0, 2, 0))
                self.assertEqual(result, run(*official.batch.orders, state=next_state))

    def test_old_dep_car_checkpoint_is_identical_with_nonzero_credits(self):
        now = H - TICK
        app = GameTurns(MEMBERS, tuple(PublishedReport(v) for v in (A, B)), clock=lambda: now, mode=Mode.AUTOMATED)
        state = replace(OLD, players=(replace(OLD.players[0], dep_credit=7, car_credit=2), OLD.players[1]))
        app.open(state, H)
        self.assertIsNotNone(app.submit("compte-A", 4, (DEP, CAR)).receipt)
        now = H
        batch = app.close(4)
        old = _checkpoint.capture(app, {})
        self.assertEqual(batch.reference.digest, "ab02f471934492044635c3af157c352aa0a092d548c739257fadfb66c83607b4")
        self.assertEqual(sha256(old.encode()).hexdigest(), "7e81bf35c614eeebfa0bfaec3e31486adb71b3ead47031e9c86e7504921f11ed")
        restored, plans = _checkpoint.restore(old, lambda: now)
        self.assertEqual(restored.close(4), batch)
        self.assertEqual(_checkpoint.capture(restored, plans), old)
        self.assertIs(type(restored._turn(4).initial.players[0]), ResearchPlayer)

    def test_provisioning_uses_zero_combat_credits_and_keeps_turn_zero_private(self):
        now = H - TICK
        clock = lambda: now
        draft = generate_galaxy(GalaxySpec(10, 1, 10, 1, density=0), 1229)
        config = StartSettings("combat-recherche-zero", Resources(15, 15, 12, 12, 0), Resources(0, 0, 0, 0, 0),
                               initial_rad=2, fleet_vc=1, duration_min=3, duration_max=3, mode=Mode.AUTOMATED)
        entry = ChosenEntry("compte-A", (EntryChoice("empereur", "A", 3),), 0)
        start = freeze_start(draft, config, (entry,), (("A", draft.starts[0]),))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "depart.sqlite3"
            with provision_pilot(path, start, COMBAT_RESEARCH_PROFILE, H, "r1", clock=clock) as db:
                self.assertEqual(db.report("compte-A"), start.report("compte-A"))
                app, _, _ = db._read()
                a = record(app._turn(1).initial.players, "A")
                self.assertIs(type(a), CombatResearchPlayer)
                self.assertEqual((a.att, a.defence, a.att_credit, a.def_credit), (1, 1, 0, 0))
