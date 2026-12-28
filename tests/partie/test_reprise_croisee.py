"""Un fichier de partie modifié à la main est refusé à la relecture (NBL-D186 et suivantes)."""

import unittest

from nebula.partie.checkpoint import capture, restore
from tests.partie.test_turns import H
from tests.regles.test_robotron_cargaison import FlowTests, load_r, setup, war


def _resolved():
    case = unittest.TestCase()
    state = setup(war("FM", "M", "M0", 4), war("FE", "E", "M0", 1))
    app, result, _ = FlowTests.cycle(case, state, "M", (load_r("c", "M", "FM", 3),))
    return state, app._publication._resolved[state.turn].batch.orders, result


class CargoLossPlayerForgeryTests(unittest.TestCase):
    """La perte de cargaison au combat est imputée au propriétaire de la flotte (NBL-D188)."""

    def test_loss_player_is_the_fleet_owner(self):
        from tests.regles import test_cargaison_populations as cargaison_populations
        from nebula.regles.orders import Action, Order

        state = cargaison_populations.gaskor()
        result = cargaison_populations.finish(Order("t", "K", Action.FIRE, "FX", "FE"), state=state)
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
        payload = capture(app, {state.turn: plan})
        restore(payload, lambda: H)


if __name__ == "__main__":
    unittest.main()
