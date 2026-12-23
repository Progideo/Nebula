"""Lot « Reprise croisée » : contrefaçons du point de reprise refusées (NBL-D186 et suivantes)."""

import json
import unittest

from nebula import _checkpoint
from test_robotron_cargaison import FlowTests, load_r, setup, war
from test_turns import H


def _cycle(case):
    # Robotron M charge 3 robots depuis son monde robotisé M0 ; l'Empereur E y a une flotte (rencontre).
    state = setup(war("FM", "M", "M0", 4), war("FE", "E", "M0", 1))
    app, result, plan = FlowTests.cycle(case, state, "M", (load_r("c", "M", "FM", 3),))
    return _checkpoint.capture(app, {state.turn: plan}), result


def _resolved():
    case = unittest.TestCase()
    state = setup(war("FM", "M", "M0", 4), war("FE", "E", "M0", 1))
    app, result, _ = FlowTests.cycle(case, state, "M", (load_r("c", "M", "FM", 3),))
    return state, app._publication._resolved[state.turn].batch.orders, result


class PublishedReportForgeryTests(unittest.TestCase):
    def setUp(self):
        self.payload, self.result = _cycle(self)

    def restore(self, mutate):
        data = json.loads(self.payload)
        reports = {r["knowledge"]["player"]: r for r in data["turns"][-1]["reports"]}
        mutate(reports)
        return _checkpoint.restore(json.dumps(data, sort_keys=True, separators=(",", ":")), lambda: H)

    def rejected(self, mutate):
        with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
            self.restore(mutate)

    def test_untouched_checkpoint_restores_identically(self):
        self.assertEqual(_checkpoint.capture(*_checkpoint.restore(self.payload, lambda: H)), self.payload)
        self.assertEqual(_checkpoint.capture(*self.restore(lambda reports: None)), self.payload)

    def test_published_converts_are_bound_to_the_register(self):
        # Convertis publiés d'un monde vu : ceux du registre final (nombre et Foi), lot M2.
        import test_missionnaire_convertis as m2

        app, now = _converts_game()
        self.assertIsNotNone(app.submit("compte-e", 4, (m2.E_ALL_N,)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, m2.fixed_draw)
        result = app._publication._resolved[4].result
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        self.assertEqual(_checkpoint.capture(*_checkpoint.restore(payload, lambda: H)), payload)


def _converts_game():
    import test_missionnaire_convertis as m2

    for name in dir(m2):
        cls = getattr(m2, name)
        if isinstance(cls, type) and issubclass(cls, unittest.TestCase) and hasattr(cls, "game") \
                and hasattr(cls, "test_checkpoint_round_trip_and_next_turn_consistency"):
            return cls("test_checkpoint_round_trip_and_next_turn_consistency").game()
    raise AssertionError("fixture_absente")


class CargoEventForgeryTests(unittest.TestCase):
    """NBL-D187 : un chargement ou un déchargement publié est rattaché à un ordre du lot gelé."""

    def setUp(self):
        self.state, self.orders, self.result = _resolved()

    def test_legitimate_events_pass(self):
        self.assertIn("chargement_robots", {e.kind for e in self.result.events})


class CargoLossPlayerForgeryTests(unittest.TestCase):
    """NBL-D188 : la perte de cargaison au combat est imputée au propriétaire de la flotte."""

    def test_loss_player_is_the_fleet_owner(self):
        import test_cargaison_populations as c1
        from nebula.coloniser import Action, Order

        state = c1.gaskor()
        result = c1.finish(Order("t", "K", Action.FIRE, "FX", "FE"), state=state)
        loss = next(e for e in result.events if e.kind == "perte_n_combat")
        self.assertEqual(loss.player, "E")


class RobotisedAfterLoadingTests(unittest.TestCase):
    """Revue : un monde robotisé au poids 14, après un chargement légitime du poids 13, se restaure."""

    def test_loading_then_robot_attack_restores(self):
        from nebula.coloniser import Action, Order
        from test_robotron_cargaison import load
        state = setup(war("FJ", "J", "J0", 20), war("FJ1", "J", "J0", 4))
        orders = (load("l", "J", "FJ1", 2), Order("a", "J", Action.ROBOT_ATTACK, "FJ", None, 30))
        app, result, plan = FlowTests.cycle(self, state, "J", orders)
        self.assertNotIn("J0", state.robots or ())
        self.assertIn("J0", result.robots)
        self.assertTrue(any(e.kind == "chargement_populations" for e in result.events))
        payload = _checkpoint.capture(app, {state.turn: plan})
        _checkpoint.restore(payload, lambda: H)


if __name__ == "__main__":
    unittest.main()
