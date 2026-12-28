"""Les recherches dans un tour entier."""

from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.durable import DurableGame
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.partie.next_turn import open_next
from nebula.partie.turn_records import Mode
from nebula.regles.errors import InvalidTurn
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import ObservationResearchPlayer
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_route_turn import ROUTE, STATE as BASE, finish, replace_world


STATE = replace_world(BASE, "A0", population=30, cap=30, industries=30, mp=30)
STATE = replace_world(STATE, "B0", population=12, cap=12, industries=12, mp=12)
STATE = avec(STATE, profile=COMPLETE_PROFILE,
                players=tuple(ObservationResearchPlayer(**asdict(p)) for p in BASE.players),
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


    def test_sqlite_conserves_credit_and_applies_remaining_cost_next_turn(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(rapport(view) for view in (A, B))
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
