"""Lot « Reprise croisée » : contrefaçons du point de reprise refusées (NBL-D186 et suivantes)."""

import unittest

from nebula.partie import checkpoint
from tests.partie.test_turns import H
from tests.regles.test_robotron_cargaison import FlowTests, load_r, setup, war


def _resolved():
    case = unittest.TestCase()
    state = setup(war("FM", "M", "M0", 4), war("FE", "E", "M0", 1))
    app, result, _ = FlowTests.cycle(case, state, "M", (load_r("c", "M", "FM", 3),))
    return state, app._publication._resolved[state.turn].batch.orders, result


class CargoLossPlayerForgeryTests(unittest.TestCase):
    """NBL-D188 : la perte de cargaison au combat est imputée au propriétaire de la flotte."""

    def test_loss_player_is_the_fleet_owner(self):
        from tests.regles import test_cargaison_populations as c1
        from nebula.regles.orders import Action, Order

        state = c1.gaskor()
        result = c1.finish(Order("t", "K", Action.FIRE, "FX", "FE"), state=state)
        loss = next(e for e in result.events if e.kind == "perte_n_combat")
        self.assertEqual(loss.player, "E")


class RobotisedAfterLoadingTests(unittest.TestCase):
    """Revue : un monde robotisé au poids 14, après un chargement légitime du poids 13, se restaure."""

    def test_loading_then_robot_attack_restores(self):
        from nebula.regles.orders import Action, Order
        from tests.regles.test_robotron_cargaison import load
        state = setup(war("FJ", "J", "J0", 20), war("FJ1", "J", "J0", 4))
        orders = (load("l", "J", "FJ1", 2), Order("a", "J", Action.ROBOT_ATTACK, "FJ", None, 30))
        app, result, plan = FlowTests.cycle(self, state, "J", orders)
        self.assertNotIn("J0", state.robots or ())
        self.assertIn("J0", result.robots)
        self.assertTrue(any(e.kind == "chargement_populations" for e in result.events))
        payload = checkpoint.capture(app, {state.turn: plan})
        checkpoint.restore(payload, lambda: H)


if __name__ == "__main__":
    unittest.main()
