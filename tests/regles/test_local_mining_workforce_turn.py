"""L'émigration change la main-d'œuvre locale avant l'extraction (NBL-D13)."""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from tests.aides.parties import avec
from tests.regles.test_mining_conventions_turn import mine_at
from tests.regles.test_observation_research_turn import STATE as BASE
from tests.regles.test_research_turn import record
from tests.regles.test_route_turn import finish
from tests.regles.test_world_naming_turn import LAST as NAME, STATE as NAMING


STATE = replace(BASE, profile=COMPLETE_PROFILE)
STATE = mine_at(STATE, "A0", possession=4, population=5, cap=5, industries=1, mp=4, mining_capacity=8)
STATE = mine_at(STATE, "N", possession=2, owner="B", population=5, cap=6, industries=1, mp=3, mining_capacity=8)
MIGRATE = Order("migrant", "A", Action.EMIGRATE, "A0", "N", amount=1)
BUILD = Order("produire", "A", Action.BUILD_VI, "A0", amount=1)
GROWTH = (STATE.game, 4, "mise_au_point", "croissance", "A0", 0)


def run(*orders, state=STATE, draw=lambda key, bound: 9):
    return finish(state, orders, draw)


def next_state(result, source=STATE):
    return avec(source, turn=source.turn + 1, revision="suite", worlds=result.final.worlds,
                   fleets=result.final.fleets, players=result.players)


def actual(result, ident):
    return record(result.final.worlds, ident)


class LocalMiningWorkforceTests(unittest.TestCase):
    def test_naming_and_local_workforce_are_available_in_the_same_profile(self):
        state = replace(NAMING, profile=COMPLETE_PROFILE)
        state = mine_at(state, "T", possession=4, owner="A", population=5, cap=5,
                        industries=0, mp=0, mining_capacity=8)
        result = run(NAME, state=state)
        self.assertEqual(actual(result, "A0").name, NAME.name)
        self.assertEqual((actual(result, "T").population, actual(result, "T").mp), (5, 5))
