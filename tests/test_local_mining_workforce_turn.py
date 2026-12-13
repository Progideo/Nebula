"""D13 : l'émigration change la main-d'œuvre locale avant l'extraction."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, COMBAT_PILOT_PROFILE, InvalidTurn, MINING_CONVENTIONS_PROFILE, MINING_WORKFORCE_PROFILE,
    MIXED_PROTECTIONS_PROFILE, Order,
)
from nebula.durable import DurableGame
from nebula.knowledge import ActiveIndustryMineDetails, MiningWorldDetails, preview, project_report
from nebula.local_pilot import open_next
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_mining_conventions_turn import mine_at
from test_observation_research_turn import A_REPORT, B_REPORT, STATE as BASE, prior_view
from test_pilot_end_to_end import get_form, request
from test_radar_projection import change
from test_research_turn import MEMBERS, record
from test_route_turn import finish
from test_turns import H, TICK
from test_world_naming_turn import LAST as NAME, STATE as NAMING


STATE = replace(BASE, profile=MINING_WORKFORCE_PROFILE)
STATE = mine_at(STATE, "A0", possession=4, population=5, cap=5, industries=1, mp=4, mining_capacity=8)
STATE = mine_at(STATE, "N", possession=2, owner="B", population=5, cap=6, industries=1, mp=3, mining_capacity=8)
MIGRATE = Order("migrant", "A", Action.EMIGRATE, "A0", "N", amount=1)
BUILD = Order("produire", "A", Action.BUILD_VI, "A0", amount=1)
GROWTH = (STATE.game, 4, "mise_au_point", "croissance", "A0", 0)


def run(*orders, state=STATE, draw=lambda key, bound: 9):
    return finish(state, orders, draw)


def next_state(result, source=STATE):
    return replace(source, turn=source.turn + 1, revision="suite", worlds=result.final.worlds,
                   fleets=result.final.fleets, players=result.players)


def actual(result, ident):
    return record(result.final.worlds, ident)


class LocalMiningWorkforceTests(unittest.TestCase):
    def test_naming_and_local_workforce_are_available_in_the_same_profile(self):
        state = replace(NAMING, profile=MINING_WORKFORCE_PROFILE)
        state = mine_at(state, "T", possession=4, owner="A", population=5, cap=5,
                        industries=0, mp=0, mining_capacity=8)
        result = run(NAME, state=state)
        self.assertEqual(actual(result, "A0").name, NAME.name)
        self.assertEqual((actual(result, "T").population, actual(result, "T").mp), (5, 5))

    def test_d13_migration_deducts_the_departure_only_once_and_uses_the_arrival(self):
        reference = run()
        self.assertEqual(tuple(e.amount for e in reference.events if e.kind == "extraction_mp"), (5, 5))
        result = run(MIGRATE)
        departing = record(result.phase("4").worlds, "A0")
        source, target = (record(result.phase("5").worlds, ident) for ident in ("A0", "N"))
        self.assertEqual((departing.population, source.population, target.population), (5, 4, 6))
        self.assertEqual((source.mp, target.mp), (3, 3))
        self.assertEqual(tuple((e.subject, e.amount) for e in result.events if e.kind == "extraction_mp"),
                         (("A0", 4), ("N", 6)))
        self.assertEqual((actual(result, "A0").mp, actual(result, "N").mp), (7, 9))
        self.assertEqual((actual(result, "A0").active, actual(result, "N").active), (0, 0))
        self.assertEqual(tuple((d.key, d.value) for d in result.draws), ((GROWTH, 9),))
        self.assertEqual((source.owner, target.owner), ("A", "B"))

    def test_local_newborns_still_work_and_other_production_workers_do_not_mine(self):
        birth = run(MIGRATE, draw=lambda key, bound: 3)
        self.assertEqual((actual(birth, "A0").population, actual(birth, "A0").mp), (5, 8))
        state = change(STATE, "A0", industries=2)
        with_build = run(MIGRATE, BUILD, state=state)
        origin = actual(with_build, "A0")
        self.assertEqual((origin.population, origin.mp, origin.vi, origin.active), (4, 5, 1, 0))
        self.assertEqual(next(e.amount for e in with_build.events if e.subject == "A0" and
                              e.kind == "extraction_mp"), 3)
        self.assertEqual(with_build, run(BUILD, MIGRATE, state=state))

    def test_extracted_stock_does_not_fund_current_orders_or_raise_next_active_budget(self):
        short = change(STATE, "A0", industries=2, mp=1)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(MIGRATE, BUILD, state=short)
        result = run(MIGRATE, state=short)
        self.assertEqual((actual(result, "A0").mp, actual(result, "A0").active), (4, 0))
        later = next_state(result, short)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(BUILD, state=later)
        following = run(state=later)
        self.assertEqual((actual(following, "A0").population, actual(following, "A0").mp,
                          actual(following, "A0").active, actual(following, "A0").possession_turns), (4, 8, 0, 6))

    def test_nonzero_active_ceiling_applies_to_the_next_turn_only(self):
        state = change(STATE, "A0", industries=4, mining_capacity=2)
        before = run(state=state)
        self.assertEqual((actual(before, "A0").active, actual(before, "A0").mp), (3, 6))
        later = next_state(before, state)
        with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
            run(replace(BUILD, amount=4), state=later)
        spent = run(replace(BUILD, amount=3), state=later)
        origin = actual(spent, "A0")
        self.assertEqual((origin.vi, origin.mp, origin.active), (3, 5, 0))

    def test_newly_captured_mine_keeps_d09_and_older_profiles_now_apply_d13(self):
        neutral = change(replace(BASE, profile=MINING_WORKFORCE_PROFILE), "N",
                         population=4, cap=8, mining_capacity=3, mp=9)
        result = run(MIGRATE, state=neutral)
        captured = actual(result, "N")
        self.assertEqual((captured.owner, captured.population, captured.possession_turns, captured.mp), ("A", 5, 1, 9))
        # Avant NBL-D89, ces profils sans D13 refusaient le tour (`emigration_et_mine_hors_tranche`).
        # Depuis le lot P4, leur mise au point applique D13 et donne les mêmes mines que ce profil.
        expected = run(MIGRATE)
        for profile in (MINING_CONVENTIONS_PROFILE, MIXED_PROTECTIONS_PROFILE, COMBAT_PILOT_PROFILE):
            with self.subTest(profile=profile.slice):
                older = run(MIGRATE, state=replace(STATE, profile=profile))
                for ident in ("A0", "N"):
                    self.assertEqual(actual(older, ident), actual(expected, ident))

    def test_projection_publishes_only_own_active_ceiling_without_predicting_extraction(self):
        a, b = (prior_view(view, STATE, role) for view, role in ((A_REPORT, "empereur"), (B_REPORT, "antiquaire")))
        preview_before = preview(a, STATE.profile, (MIGRATE,))
        self.assertTrue(preview_before.review.accepted)
        self.assertEqual(preview_before.certain, ())
        self.assertNotIn("extraction_mp", repr(preview_before))
        result = run(MIGRATE)
        own, foreign = (project_report(result, view).knowledge for view in (a, b))
        source = record(own.worlds, "A0").details
        target = record(foreign.worlds, "N").details
        self.assertIs(type(source), ActiveIndustryMineDetails)
        self.assertIs(type(target), ActiveIndustryMineDetails)
        self.assertEqual((source.active, target.active), (0, 0))
        shared = record(own.worlds, "N").details
        self.assertIs(type(shared), MiningWorldDetails)
        self.assertFalse(hasattr(shared, "active"))

    def test_sqlite_publication_and_next_turn_budget_resume_then_replay_without_db(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(PublishedReport(prior_view(view, STATE, role)) for view, role in (
            (A_REPORT, "empereur"), (B_REPORT, "antiquaire"),
        ))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "d13.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                app = create_app(db, clock=clock, enable_submissions=True)
                form, _ = get_form(request(app, "/ordres?monde=A0", "compte-A")[2],
                                   operation="ajouter", action=Action.EMIGRATE.value)
                self.assertEqual(request(app, "/ordres", "compte-A", dict(form, cible="N", quantite=1))[0],
                                 "303 See Other")
                self.assertIn("Le nombre d’industries actives de cette mine n’est pas publié.",
                              request(app, "/ordres?monde=A0", "compte-A")[2])
                self.assertIsNone(db.receipt("compte-A", 4))
                self.assertEqual(db.submit("compte-A", 4, (MIGRATE,)).receipt.order_count, 1)
                now = H
                db.close(4)
                db.prepare_draws(4, {GROWTH: (10, 9)})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
                self.assertEqual(db.report("compte-A"), reports[0])
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-A", 3), reports[0])
                current = db.report("compte-A")
                self.assertEqual(record(current.knowledge.worlds, "A0").details.active, 0)
                app = create_app(db, clock=clock)
                label = "<dt>Industries actives au prochain tour</dt>"
                self.assertIn(f"{label}<dd>0</dd>", request(app, "/rapport?monde=A0", "compte-A")[2])
                self.assertNotIn(label, request(app, "/rapport?monde=N", "compte-A")[2])
                self.assertIn(f"{label}<dd>0</dd>", request(app, "/rapport?monde=N", "compte-B")[2])
                deadline = H + timedelta(days=1)
                opened = open_next(db, 4, deadline, "suite")
                self.assertEqual(record(opened.worlds, "A0").active, 0)
                denied = db.submit("compte-A", 5, (BUILD,))
                self.assertIsNone(denied.receipt)
                self.assertIn("budget_connu_insuffisant", tuple(d.code for d in denied.review.diagnostics))
                now = deadline
                db.close(5)
                db.prepare_draws(5, {(STATE.game, 5, *GROWTH[2:]): (10, 9)})
                db.resolve(5)
                db.publish(5)
                package = capture_replay(db, 4)
                expected = db._read()[0]._publication._resolved[4].result
            path.unlink()
            self.assertEqual(replay(package), expected)
