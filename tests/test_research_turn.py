from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import (
    Action, Order, ORDINARY_PILOT_PROFILE, RADAR_PROFILE, RESEARCH_PROFILE, ResearchPlayer,
    UnsupportedScenario, InvalidTurn,
)
from nebula.durable import DurableGame
from nebula.knowledge import Diagnostic, Knowledge, OwnFleet, WorldDetails, WorldIntel, preview, project_report
from galaxie_simple import generate_galaxy
from nebula.galaxy import GalaxySpec
from nebula.local_pilot import open_next, provision_pilot
from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.publication import PublishedReport
from nebula.runner import Progress, run_due
from nebula.turns import Mode
from test_route_turn import STATE as BASE, ROUTE, finish, replace_world
from test_turns import H, TICK


STATE = replace_world(BASE, "A0", population=30, cap=30, industries=30, mp=30)
STATE = replace_world(STATE, "B0", population=12, cap=12, industries=12, mp=12)
STATE = replace(STATE, profile=RESEARCH_PROFILE,
                players=tuple(ResearchPlayer(**asdict(p)) for p in BASE.players),
                fleets=(*BASE.fleets, replace(BASE.fleets[0], id="FT", vc=0, vt=2)))
DEP = Order("z-recherche-trajet", "A", Action.RESEARCH_DEP, "A0", amount=10)
CAR = Order("b-recherche-cargaison", "A", Action.RESEARCH_CAR, "A0", amount=10)
LOAD = Order("c-charger", "A", Action.LOAD_MP, "FT")
TRIP = replace(ROUTE, path=(*ROUTE.path, "W4"))
MEMBERS = {"compte-A": "A", "compte-B": "B"}


def known(world):
    details = WorldDetails(world.owner, world.population, world.cap, world.industries, world.mp,
                           world.mining_capacity, world.vp, world.vi)
    return WorldIntel(world.id, 3, world.links, world.coordinates, details)


A = Knowledge(STATE.game, "A", 3, 3, tuple(known(w) for w in STATE.worlds if w.id != "B0"),
              tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in STATE.fleets if f.owner == "A"))
B = Knowledge(STATE.game, "B", 3, 3, tuple(known(w) for w in STATE.worlds if w.id == "B0"),
              (OwnFleet("FB", "B0", 2, 0, 0),))


def record(records, ident):
    return next(r for r in records if r.id == ident)


def run(*orders, state=STATE):
    return finish(state, orders)


class ResearchTurnTests(unittest.TestCase):
    def test_expanded_pilot_can_publish_a_terminal_turn_with_logistics_and_research(self):
        terminal = replace(STATE, final_turn=STATE.turn)
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            run(DEP, LOAD, TRIP, CAR, state=terminal)
        terminal = replace(terminal, profile=ORDINARY_PILOT_PROFILE)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "profil-cumulatif.sqlite"
            now = H - TICK
            clock = lambda: now
            with DurableGame.create(path, MEMBERS, (PublishedReport(A), PublishedReport(B)), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(terminal, H)) as game:
                receipt = game.submit("compte-A", terminal.turn, (DEP, LOAD, TRIP, CAR)).receipt
                self.assertEqual(receipt.order_count, 4)
                self.assertIsNone(game.own_archive("compte-A"))
                now = H
                self.assertEqual(run_due(game, terminal.turn, {}), Progress.PUBLISHED)
            with DurableGame.reopen(path, clock=clock) as game:
                report = game.report("compte-A")
                self.assertEqual(report.knowledge.dep, 4)
                self.assertEqual(record(report.knowledge.own_fleets, "FA").world, "W4")
                self.assertEqual(record(report.knowledge.own_fleets, "FT").cargo_mp, 4)
                self.assertEqual(game.own_archive("compte-A").turn, terminal.turn)
                self.assertFalse(game.report("compte-B").orders)
                self.assertIsNone(game.player_turn("compte-A"))

    def test_weight_three_changes_cargo_at_thirteen_and_movement_at_fourteen(self):
        orders = (LOAD, TRIP, CAR, DEP)
        result = run(*orders)
        self.assertEqual(result, run(*reversed(orders)))
        a = record(result.players, "A")
        self.assertEqual((a.dep, a.car, a.dep_credit, a.car_credit), (4, 2, 0, 0))
        self.assertEqual((a.rad, a.ali, a.att, a.defence), (1, 1, 1, 1))
        weight3 = record(result.phase("3").worlds, "A0")
        self.assertEqual((weight3.mp, weight3.population, weight3.industries), (10, 30, 30))
        self.assertEqual(record(result.phase("13").fleets, "FT").cargo_mp, 4)
        self.assertEqual(record(result.phase("13").worlds, "A0").mp, 7)
        self.assertEqual(record(result.phase("14").fleets, "FA").world, "W4")
        self.assertEqual(record(run(LOAD).phase("13").fleets, "FT").cargo_mp, 2)
        self.assertEqual({r.id: r.phase for r in result.outcomes}[DEP.id], "3")
        self.assertEqual({(e.kind, e.subject, e.amount) for e in result.events if e.phase == "3"},
                         {("recherche_dep", "A0", 10), ("recherche_car", "A0", 10)})
        with self.assertRaisesRegex(InvalidTurn, "dep_insuffisant"):
            run(TRIP, replace(DEP, amount=9))
        with self.assertRaisesRegex(InvalidTurn, "dep_insuffisant"):
            run(TRIP, CAR)

    def test_up_shared_with_construction_and_emigration_cannot_use_weight_eight(self):
        research = replace(DEP, amount=7)
        build = Order("construire", "A", Action.BUILD_VC, "A0", "FA", 2)
        leave = Order("emigrer", "A", Action.EMIGRATE, "A0", "W1", 2)
        unload = Order("decharger", "A", Action.UNLOAD_MP, "FT")
        for resource in ("mp", "population", "industries"):
            state = replace_world(STATE, "A0", **{resource: 10})
            view = replace(A, worlds=tuple(known(w) for w in state.worlds))
            with self.subTest(resource=resource):
                with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
                    run(research, build, leave, unload, state=state)
                diagnostics = preview(view, RESEARCH_PROFILE, (research, build, leave, unload)).review.diagnostics
                self.assertIn(Diagnostic("erreur", "budget_connu_insuffisant", (build.id, leave.id, research.id)),
                              diagnostics)

    def test_credits_aggregate_across_own_worlds_and_keep_role_and_category(self):
        colony = replace_world(STATE, "EXCLUSIF_A", owner="A", industries=10, mp=10)
        pair = (replace(DEP, amount=7), replace(DEP, id="x-autre-monde", subject="EXCLUSIF_A", amount=6),
                replace(CAR, amount=3), replace(CAR, id="b-car", player="B", subject="B0", amount=9))
        result = run(*pair, state=colony)
        a, b = (record(result.players, x) for x in ("A", "B"))
        self.assertEqual((a.dep, a.dep_credit, a.car, a.car_credit), (4, 3, 1, 3))
        self.assertEqual((b.dep, b.dep_credit, b.car, b.car_credit), (3, 0, 2, 1))
        self.assertEqual(record(result.phase("3").worlds, "EXCLUSIF_A").mp, 4)
        self.assertEqual(result, run(*reversed(pair), state=colony))

    def test_ceiling_foreign_worlds_shape_and_legacy_are_guarded(self):
        near = replace(STATE, players=(replace(STATE.players[0], dep=6, dep_credit=8), STATE.players[1]))
        at_max = record(run(replace(DEP, amount=2), state=near).players, "A")
        self.assertEqual((at_max.dep, at_max.dep_credit), (7, 0))
        with self.assertRaisesRegex(UnsupportedScenario, "up_au_dela_du_plafond"):
            run(replace(DEP, amount=3), state=near)
        capped_view = replace(A, dep=7)
        self.assertIn(Diagnostic("erreur", "up_au_dela_du_plafond", (DEP.id,)),
                      preview(capped_view, RESEARCH_PROFILE, (DEP,)).review.diagnostics)
        for player in (replace(at_max, dep_credit=1), replace(at_max, dep=8),
                       replace(at_max, dep=0), replace(at_max, car_credit=10)):
            with self.assertRaisesRegex(InvalidTurn, "technologie_de_recherche_invalide"):
                run(state=replace(STATE, players=(player, STATE.players[1])))
        for invalid in (replace(DEP, amount=None), replace(DEP, amount=0), replace(DEP, amount=True),
                        replace(DEP, target="W1")):
            with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                run(invalid)
        with self.assertRaisesRegex(InvalidTurn, "recherche_monde_non_possede"):
            run(replace(DEP, subject="B0"))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(DEP, state=replace(BASE, profile=RADAR_PROFILE))
        self.assertFalse(preview(A, RADAR_PROFILE, (DEP,)).review.accepted)

    def test_v07_public_preview_does_not_use_private_research_or_stocks(self):
        variant = replace_world(STATE, "B0", mp=91008)
        variant = replace(variant, players=(STATE.players[0],
                                           replace(STATE.players[1], dep=6, dep_credit=7, car_credit=5)))
        hidden = replace(CAR, player="B", id="recherche-secrete", subject="B0", amount=12)
        left = run()
        right = run(hidden, state=variant)
        self.assertNotEqual(left.players, right.players)
        reports = tuple(PublishedReport._from_candidate(project_report(r, A)) for r in (left, right))
        self.assertEqual(reports[0], reports[1])
        fresh = tuple(preview(p.knowledge, RESEARCH_PROFILE, (replace(DEP, amount=1), TRIP, CAR, LOAD))
                      for p in reports)
        self.assertEqual(*fresh)
        self.assertTrue(fresh[0].review.accepted)
        self.assertEqual(fresh[0].certain, ())
        self.assertIn(Diagnostic("condition", "dep_a_verifier_apres_recherche", (TRIP.id,)),
                      fresh[0].review.diagnostics)
        self.assertNotIn("credit", repr(asdict(reports[0])))
        self.assertNotIn("recherche-secrete", repr(asdict(reports[0])))
        self.assertFalse(preview(A, RESEARCH_PROFILE, (TRIP, CAR)).review.accepted)
        self.assertFalse(preview(A, RESEARCH_PROFILE, (replace(TRIP, path=(*TRIP.path, "W3")),
                                                       replace(DEP, amount=1))).review.accepted)
        self.assertFalse(preview(A, RESEARCH_PROFILE, (TRIP, replace(DEP, subject="B0"))).review.accepted)
        final_own = project_report(run(DEP), A)
        final_other = project_report(run(DEP), B)
        self.assertEqual((final_own.knowledge.dep, final_other.knowledge.dep), (4, 3))
        self.assertEqual(tuple(o.id for o in final_own.orders), (DEP.id,))
        self.assertEqual(final_other.orders, ())

    def test_sqlite_conserves_credit_and_applies_remaining_cost_next_turn(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(PublishedReport(view) for view in (A, B))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "recherche.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED) as db:
                db.open(STATE, H)
                self.assertIsNotNone(db.submit("compte-A", 4, (replace(DEP, amount=7), replace(CAR, amount=9))).receipt)
                now = H
                db.close(4)
                db.prepare_seed(4, "4c" * 32)
            end5 = H + timedelta(days=1)
            with DurableGame.reopen(path, clock=clock) as db:
                db.resolve(4)
                db.publish(4)
                initial5 = open_next(db, 4, end5, "recherche-5")
                a = record(initial5.players, "A")
                self.assertEqual((a.dep, a.dep_credit, a.car, a.car_credit), (3, 7, 1, 9))
                self.assertIsNotNone(db.submit("compte-A", 5, (replace(DEP, amount=3), replace(CAR, amount=1), LOAD, TRIP)).receipt)
                now = end5
                db.close(5)
                db.prepare_seed(5, "4d" * 32)
            with DurableGame.reopen(path, clock=clock) as db:
                db.resolve(5)
                db.publish(5)
                self.assertEqual(db.report("compte-A", 4).knowledge.dep, 3)
                view = db.report("compte-A").knowledge
                self.assertEqual(view.dep, 4)
                self.assertEqual(record(view.own_fleets, "FT").cargo_mp, 4)
                self.assertEqual(record(view.own_fleets, "FA").world, "W4")
                self.assertEqual(db.report("compte-B").knowledge.dep, 3)


    def test_provisioning_starts_research_at_zero_credit_without_changing_turn_zero(self):
        now = H - TICK
        clock = lambda: now
        draft = generate_galaxy(GalaxySpec(10, 1, 10, 1, density=0), 1229)
        config = StartSettings("laboratoire-zero", Resources(15, 15, 12, 12, 0), Resources(0, 0, 0, 0, 0),
                               initial_rad=2, fleet_vc=1, duration_min=3, duration_max=3, mode=Mode.AUTOMATED)
        entry = ChosenEntry("compte-A", (EntryChoice("empereur", "A", 3),), 0)
        start = freeze_start(draft, config, (entry,), (("A", draft.starts[0]),))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "depart.sqlite3"
            with provision_pilot(path, start, RESEARCH_PROFILE, H, "r1", clock=clock) as db:
                self.assertEqual(db.report("compte-A"), start.report("compte-A"))
                first_investment = replace(DEP, subject=draft.starts[0], amount=9)
                self.assertIsNotNone(db.submit("compte-A", 1, (first_investment,)).receipt)
                now = H
                db.close(1)
                db.prepare_seed(1, "91" * 32)
                db.resolve(1)
                db.publish(1)
                initial2 = open_next(db, 1, H + timedelta(days=1), "r2")
                a = record(initial2.players, "A")
                self.assertEqual((a.dep, a.car, a.dep_credit, a.car_credit), (3, 1, 9, 0))
                self.assertEqual(db.report("compte-A", 0), start.report("compte-A"))
