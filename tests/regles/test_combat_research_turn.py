"""Une recherche en attaque ou en défense compte dès le combat du même tour."""

from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.durable import DurableGame
from nebula.partie.next_turn import open_next
from nebula.partie.turn_records import Mode
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, ObservationResearchPlayer
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_combat_tour import FIRE_A, FIRE_B
from tests.regles.test_industry_turn import revise_view
from tests.regles.test_research_turn import A, B, DEP, MEMBERS, STATE as OLD, record
from tests.regles.test_route_turn import finish, replace_world


STATE = avec(OLD, profile=COMPLETE_PROFILE,
                players=tuple(ObservationResearchPlayer(**asdict(p)) for p in OLD.players),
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
        base = avec(STATE, fleets=(Fleet("FA", "A", "A0", 0, 20, 0), STATE.fleets[1]))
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


    def test_sqlite_keeps_partial_credits_across_tours_and_validates_player_shape(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "recherche.sqlite3"
            with DurableGame.create(path, MEMBERS, tuple(rapport(v) for v in (A_REPORT, B_REPORT)),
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
                self.assertIs(type(a), ObservationResearchPlayer)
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
                self.assertIs(type(a), ObservationResearchPlayer)
                self.assertEqual((a.att, a.att_credit, a.defence, a.def_credit), (2, 0, 2, 0))
                self.assertEqual(result, run(*official.batch.orders, state=next_state))
