"""La croissance, l'émigration et la surpopulation dans un tour entier."""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from tests.regles.test_industry_turn import STATE as BASE
from tests.regles.test_research_turn import record
from tests.regles.test_route_turn import finish, no_draw, replace_world


STATE = replace_world(BASE, "A0", population=10, cap=10, industries=10, mp=11)
STATE = replace_world(STATE, "W1", population=8, cap=8, owner="A")
STATE = replace(STATE, profile=COMPLETE_PROFILE)
RAISE = Order("x-agrandir", "A", Action.RAISE_POPULATION_CAP, "A0", amount=2)
ARRIVE = Order("a-immigrer", "A", Action.EMIGRATE, "W1", "A0", 1)
LEAVE = Order("b-émigrer", "A", Action.EMIGRATE, "A0", "W1", 2)
FLEET = Order("v-construire", "A", Action.BUILD_VC, "A0", "FA", 1)


def run(*orders, state=STATE, source=no_draw):
    return finish(state, orders, source)


class PopulationTurnTests(unittest.TestCase):
    def test_phase_four_cost_before_migration_and_same_weight_batch_permutation(self):
        state = replace_world(STATE, "A0", cap=10, population=10)
        state = replace_world(state, "W1", industries=2, mp=2)
        another = replace(RAISE, id="agrandir-aussi", amount=1)
        orders = (RAISE, FLEET, ARRIVE, another)
        result = run(*orders, state=state, source=lambda *args: 9)
        self.assertEqual(result, run(*reversed(orders), state=state, source=lambda *args: 9))
        world3, world4, world5 = (record(result.phase(p).worlds, "A0") for p in ("3", "4", "5"))
        self.assertEqual((world3.population, world3.cap, world3.mp), (10, 10, 10))
        self.assertEqual((world4.population, world4.cap, world4.mp), (10, 13, 7))
        self.assertEqual((world5.population, world5.cap, world5.mp), (11, 13, 7))
        self.assertEqual(tuple(o.phase for o in result.outcomes), ("3", "4", "4", "5"))
        self.assertFalse(any(d.key[2] == "initialisation" for d in result.draws))


    def test_mortality_changes_population_score_but_has_no_extra_malus(self):
        state = replace_world(STATE, "A0", population=12)
        result = run(state=state, source=lambda *args: 0)
        self.assertEqual(record(result.final.worlds, "A0").population, 10)
        score = result.score("A")
        self.assertEqual(dict(score.motives)["populations"], 1)
        self.assertEqual(score.delta, 21)  # 1 population + 10 industries + 10 actives.
        self.assertEqual(tuple(e.kind for e in result.events), ("mortalite_surpopulation",))
