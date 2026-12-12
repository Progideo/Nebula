"""Une émigration qui viderait un monde possédé est refusée dès le dépôt.

Le moteur refuse un monde possédé sans population après le poids 5
(`monde_vide_apres_emigration`, R02 § IV.2 ne traite pas ce cas). Le dépôt
doit le refuser aussi, sinon un lot accepté ferait échouer le tour gelé.
"""

import unittest

from nebula.coloniser import (
    EXPLORER_DISCOVERY_PROFILE, POPULATION_PROFILE, Action, CombatPlayer, FrozenOrders, Order, Snapshot, UnsupportedScenario, World,
    resolve_turn,
)
from nebula.exploration import ExplorationLedger, ExplorerLedgerEntry, StartPotential
from nebula.knowledge import Knowledge, WorldDetails, WorldIntel, validate


WORLDS = (
    World("A0", ("W1",), (1, 2), "A", 2, 10, 2, 2, 0, 0),
    World("W1", ("A0",), (1, 3), None, 3, 10, 0, 0, 0, 0),
)
STATE = Snapshot(
    "vide", 4, "r1", EXPLORER_DISCOVERY_PROFILE, 12, (CombatPlayer("A", "explorateur", 1, 1, 3, 1),), WORLDS, (),
    exploration=ExplorationLedger((ExplorerLedgerEntry("A", ("A0", "W1"), ("A0", "W1")),),
                                  (("A0", 0), ("W1", 0)), (StartPotential("A0", "A", 0),)),
)
VIEW = Knowledge("vide", "A", 3, 3, (
    WorldIntel("A0", 3, ("W1",), details=WorldDetails("A", 2, 10, 2, 2, 0, 0, 0)), WorldIntel("W1"),
), ())


def emigrate(ident, amount):
    return Order(ident, "A", Action.EMIGRATE, "A0", "W1", amount)


class EmptyingEmigrationTests(unittest.TestCase):
    def test_engine_refuses_an_emptied_owned_world(self):
        with self.assertRaisesRegex(UnsupportedScenario, "monde_vide_apres_emigration"):
            resolve_turn(STATE, FrozenOrders("vide", 4, "r1", (emigrate("e", 2),)), lambda key, bound: 0)

    def test_deposit_refuses_it_and_keeps_partial_emigration(self):
        refused = validate(VIEW, EXPLORER_DISCOVERY_PROFILE, (emigrate("e", 2),))
        self.assertFalse(refused.accepted)
        self.assertIn("emigration_videant_le_monde_hors_tranche", {d.code for d in refused.diagnostics})
        self.assertTrue(validate(VIEW, EXPLORER_DISCOVERY_PROFILE, (emigrate("e", 1),)).accepted)

    def test_population_profiles_count_only_guaranteed_survivors(self):
        # 12 habitants pour un maximum de 10 : la surpopulation peut tuer les 2 en trop avant le poids 5.
        view = Knowledge("vide", "A", 3, 3, (
            WorldIntel("A0", 3, ("W1",), details=WorldDetails("A", 12, 10, 20, 20, 0, 0, 0)), WorldIntel("W1"),
        ), ())
        refused = validate(view, POPULATION_PROFILE, (emigrate("e", 10),))
        self.assertIn("emigration_videant_le_monde_hors_tranche", {d.code for d in refused.diagnostics})
        self.assertNotIn("emigration_videant_le_monde_hors_tranche",
                         {d.code for d in validate(view, POPULATION_PROFILE, (emigrate("e", 9),)).diagnostics})


if __name__ == "__main__":
    unittest.main()
