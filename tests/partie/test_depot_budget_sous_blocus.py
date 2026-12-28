"""Au dépôt, un ordre qui dépend du budget d'un monde peut-être bloqué est admis quand la résolution sait le traiter
(NBL-D250 à NBL-D261)."""

import gc
import unittest

from nebula.regles.orders import Action, Order
from nebula.regles.state import Fleet, World
from tests.aides.parties import avec


def tearDownModule():
    gc.collect()


def world(ident, links, owner=None, population=5, cap=8, industries=0, mp=5, vp=0, vi=0, mining=0):
    return World(ident, tuple(sorted(links)), (1, 2), owner, population, cap, industries, mp, mining, vp, vi)


class BlockadeBudgetDependentsTests(unittest.TestCase):
    """Dépense sous blocage ; l'ordre d'une autre flotte de l'orbite n'en dépend plus (NBL-D261)."""

    def test_order_of_another_orbit_fleet(self):
        from tests.partie import test_depot_ordres_admis as depot_admis
        from tests.regles import test_robotron_combat as robotron_combat
        state = depot_admis.BlockadeBudgetTests.STATE
        state = avec(state, fleets=tuple(sorted(state.fleets + (Fleet("GE", "E", "E0", 2, 0, 0, True),),
                                                   key=lambda f: f.id)))
        orders = (Order("e", "E", Action.BUILD_VP, "E0", None, 2), Order("w", "E", Action.SET_WAR, "GE"))
        self.assertEqual(robotron_combat.deposit(state, "E", *orders), set())
        self.assertIsNone(robotron_combat.chain(state, orders, 0, 3))
        # Un ordre sur le monde lui-même (conversion des VP construits) en dépend toujours.
        convert = Order("v", "E", Action.VP_TO_VI, "E0", None, 2)
        self.assertIn("budget_sous_blocage_hors_tranche", robotron_combat.deposit(state, "E", orders[0], convert))


if __name__ == "__main__":
    unittest.main()
