"""Lot « Reprise croisée » : contrefaçons du point de reprise refusées (NBL-D186 et suivantes)."""

from dataclasses import replace
import json
import unittest

from nebula import _checkpoint
from nebula.coloniser import Event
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

    def test_own_fleet_figures_are_bound_to_the_result(self):
        def fleet(reports, player, ident):
            return next(f for f in reports[player]["knowledge"]["own_fleets"] if f["id"] == ident)

        def robots(reports):
            fleet(reports, "M", "FM")["robots"] += 1

        def vc(reports):
            fleet(reports, "M", "FM")["vc"] += 5

        def orbit(reports):
            fleet(reports, "E", "FE")["world"] = "J0"

        def stolen(reports):
            reports["M"]["knowledge"]["own_fleets"].append(dict(fleet(reports, "E", "FE")))

        for mutate in (robots, vc, orbit, stolen):
            with self.subTest(mutate.__name__):
                self.rejected(mutate)

    def test_foreign_fleet_figures_are_bound_to_the_result(self):
        def total(reports):
            reports["E"]["foreign_fleets"][0]["total"] = 40

        def owner(reports):
            reports["M"]["foreign_fleets"][0]["owner"] = "J"

        for mutate in (total, owner):
            with self.subTest(mutate.__name__):
                self.rejected(mutate)

    def test_seen_world_figures_are_bound_to_the_result(self):
        def m0(reports, player):
            return next(w for w in reports[player]["knowledge"]["worlds"]
                        if w["id"] == "M0" and w.get("seen_turn") == self.result.turn)

        def mp(reports):
            m0(reports, "M")["details"]["mp"] += 7

        def owner(reports):
            m0(reports, "E")["details"]["owner"] = "E"

        def industries(reports):
            m0(reports, "M")["details"]["industries"] += 1

        for mutate in (mp, owner, industries):
            with self.subTest(mutate.__name__):
                self.rejected(mutate)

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

        def forged(field, value):
            data = json.loads(payload)
            report = next(r for r in data["turns"][-1]["reports"] if r["knowledge"]["player"] == "E")
            world = next(w for w in report["knowledge"]["worlds"] if w["id"] == "E0" and w.get("seen_turn") == 4)
            self.assertEqual((world["details"]["converts"], world["details"]["faith"]), (7, "M"))
            world["details"][field] = value
            return json.dumps(data, sort_keys=True, separators=(",", ":"))

        for field, value in (("converts", 6), ("converts", 1)):
            with self.subTest(field=field, value=value):
                with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                    _checkpoint.restore(forged(field, value), lambda: H)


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

    def valid(self, *events, drop=()):
        kept = tuple(e for e in self.result.events if e.kind not in drop)
        return _checkpoint._valid_cargo_events_ordered(self.state, self.orders, replace(self.result,
                                                                                         events=kept + events))

    def test_legitimate_events_pass(self):
        self.assertIn("chargement_robots", {e.kind for e in self.result.events})
        self.assertTrue(self.valid())

    def test_invented_or_detached_events_are_refused(self):
        load = next(e for e in self.result.events if e.kind == "chargement_robots")
        cases = {
            # Déchargement inventé sur son propre monde, sans ordre.
            "dechargement_sans_ordre": (Event("5", "dechargement_populations", "FM", "M", "M0", 1),),
            "dechargement_robots_sans_ordre": (Event("5", "dechargement_robots", "FM", "M", "M0", 1),),
            # Chargement d'une flotte d'autrui attribué à son propriétaire, sans ordre.
            "chargement_sans_ordre": (Event("13", "chargement_populations", "FE", "E", "M0", 1),),
            # Chargement de l'ordre, mais attribué à un autre joueur.
            "autre_joueur": (replace(load, player="E"),),
            # Chargement de l'ordre au-delà de la quantité demandée.
            "quantite": (replace(load, amount=load.amount + 1),),
            # Chargement de l'ordre publié comme chargement de non-convertis.
            "autre_nature": (replace(load, kind="chargement_populations"),),
            "autre_phase": (replace(load, phase="5"),),
        }
        for name, events in cases.items():
            with self.subTest(name):
                drop = ("chargement_robots",) if name in ("autre_joueur", "quantite", "autre_nature",
                                                          "autre_phase") else ()
                self.assertFalse(self.valid(*events, drop=drop))

    def test_orbit_and_robotization_are_checked(self):
        # NBL-D189 : chargement hors du monde d'orbite au poids 13 ; non-convertis chargés sur un monde robotisé.
        from nebula.coloniser import Action, Order

        load = next(e for e in self.result.events if e.kind == "chargement_robots")
        self.assertFalse(self.valid(replace(load, target="J0"), drop=("chargement_robots",)))
        self.assertIn("M0", self.result.robots)
        humans = Event("13", "chargement_populations", "FM", "M", "M0", 1)
        self.orders = self.orders + (Order("x", "M", Action.LOAD_POPULATION, "FM", None, None),)
        self.assertFalse(self.valid(humans))
        self.state = replace(self.state, robots=())
        self.result = replace(self.result, robots=())
        self.assertTrue(self.valid(humans))


class CargoLossPlayerForgeryTests(unittest.TestCase):
    """NBL-D188 : la perte de cargaison au combat est imputée au propriétaire de la flotte."""

    def test_loss_player_is_the_fleet_owner(self):
        import test_cargaison_populations as c1
        from nebula.coloniser import Action, Order

        state = c1.gaskor()
        result = c1.finish(Order("t", "K", Action.FIRE, "FX", "FE"), state=state)
        loss = next(e for e in result.events if e.kind == "perte_n_combat")
        self.assertEqual(loss.player, "E")
        self.assertTrue(_checkpoint._valid_cargo_loss_players(state, result))
        for forged in (replace(loss, player="K"), replace(loss, player=None), replace(loss, subject="FX9"),
                       replace(loss, amount=0)):
            with self.subTest(forged):
                events = tuple(forged if e is loss else e for e in result.events)
                self.assertFalse(_checkpoint._valid_cargo_loss_players(state, replace(result, events=events)))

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
