"""Lot I (NBL-D201, NBL-D202) : attaques de robots de plusieurs joueurs sur un même monde au même tour.

Carte de R3 (`test_robotron_attaque`) : M et J Robotrons ; E0 monde humain de l'Empereur E (10 habitants) ; P0 monde
robotisé de P (10 robots) ; M0 monde robotisé de M (10 robots). Chaque lot est accepté et se résout seul (NBL-D70) ;
le tour combiné, qui levait `attaques_robots_concurrentes_hors_tranche` (NBL-D86), suit le conflit A4.
"""

from dataclasses import replace
import unittest

from nebula import _checkpoint
from nebula.coloniser import Action, Event, Order, UnsupportedScenario, WORLD_FIRE_PROFILE, robot_attack_clash, robot_clash_disturbed
import test_robotron_combat as r2
from test_robotron_attaque import attack, deposit, finish, setup, world
from test_missionnaire_conversion import war
import tours_combines_mesure as mesure
from test_tours_combines import restore_forged


def fourteen(result):
    return [(e.kind, e.subject, e.player, e.target, e.amount) for e in result.events if e.phase == "14"]


def human():
    return setup(war("FM", "M", "E0", 6), war("FJ", "J", "E0", 6))


def robotized(ident="P0"):
    return setup(war("FM", "M", ident, 12), war("FJ", "J", ident, 6))


A4, B2 = attack("a", "M", "FM", 4), attack("b", "J", "FJ", 2)


class ConcurrentAttackTests(unittest.TestCase):

    def test_each_lot_is_accepted_and_resolves_alone(self):
        state = human()
        self.assertEqual(deposit(state, "M", A4), set())
        self.assertEqual(deposit(state, "J", B2), set())
        self.assertIsNone(r2.chain(state, (A4,), 0, 3))
        self.assertIsNone(r2.chain(state, (B2,), 0, 3))

    def test_human_world_robots_clash_first(self):
        # M 4 robots, J 2 : M garde 2 robots (A4), qui tuent 8 des 10 humains et meurent (10 // 4 = 2).
        result = finish(A4, B2, state=human())
        self.assertEqual(fourteen(result)[2:], [
            ("robots_detruits", "E0", "J", "M", 2), ("robots_detruits", "E0", "M", "J", 2),
            ("populations_tuees", "E0", "M", "E", 8), ("robots_detruits", "E0", "M", "E", 2)])
        self.assertEqual(world(result, "E0").population, 2)
        self.assertNotIn("E0", result.robots)

    def test_tie_leaves_the_humans_alone(self):
        result = finish(attack("a", "M", "FM", 2), B2, state=human())
        self.assertNotIn("populations_tuees", {e.kind for e in result.events})
        self.assertEqual(world(result, "E0").population, world(finish(state=human()), "E0").population)

    def test_robotized_world_of_a_third_player(self):
        # P0 (P, 10 robots) : M 20 et J 4 contre 10 → M garde 20 − 14 = 6 et prend P0.
        result = finish(attack("a", "M", "FM", 20), attack("b", "J", "FJ", 4), state=robotized())
        self.assertEqual((world(result, "P0").owner, world(result, "P0").population), ("M", 6))
        self.assertIn("P0", result.robots)
        # M 12 et J 4 contre 10 : 24 − 26 < 0, monde neutre et vide (A4).
        result = finish(attack("a", "M", "FM", 12), attack("b", "J", "FJ", 4), state=robotized())
        self.assertEqual((world(result, "P0").owner, world(result, "P0").population), (None, 0))
        self.assertNotIn("P0", result.robots)

    def test_owner_reinforces_against_an_attacker(self):
        # M0 (M, 10 robots) : M en ajoute 4, J en lance 8 → M garde 14 − 8 = 6.
        result = finish(attack("a", "M", "FM", 4), attack("b", "J", "FJ", 8), state=robotized("M0"))
        self.assertEqual((world(result, "M0").owner, world(result, "M0").population), ("M", 6))

    def test_input_order_does_not_matter(self):
        state = robotized()
        orders = (attack("a", "M", "FM", 20), attack("b", "J", "FJ", 4))
        self.assertEqual(finish(*orders, state=state).final, finish(*reversed(orders), state=state).final)

    def test_clash(self):
        self.assertEqual(robot_attack_clash({"M": 4, "J": 2}), ("M", 2, [("J", "M", 2), ("M", "J", 2)]))
        self.assertEqual(robot_attack_clash({"M": 60, "J": 40}, "K", 30)[:2], (None, 0))

    def test_restore(self):
        lots = (("M", (A4,)), ("J", (B2,)))
        self.assertIsNone(mesure.cycle_restore(human(), lots, 0))
        lots = (("M", (attack("a", "M", "FM", 20),)), ("J", (attack("b", "J", "FJ", 4),)))
        self.assertIsNone(mesure.cycle_restore(robotized(), lots, 0))


def bump_clash(r):
    first = next(i for i, e in enumerate(r.events) if e.kind == "robots_detruits")
    return replace(r, events=tuple(replace(e, amount=e.amount + 2) if i == first else e
                                   for i, e in enumerate(r.events)))


def drop_clash(r):
    return replace(r, events=tuple(e for e in r.events if not (e.kind == "robots_detruits"
                                                               and {e.player, e.target} == {"M", "J"})))


class ConcurrentAttackCheckpointTests(unittest.TestCase):
    """NBL-D202 : le point de reprise recalcule le conflit A4 des attaques concurrentes."""

    def test_exact_restore_and_forgeries(self):
        for state, lots in ((human(), (("M", (A4,)), ("J", (B2,)))),
                            (robotized(), (("M", (attack("a", "M", "FM", 20),)), ("J", (attack("b", "J", "FJ", 4),))))):
            with self.subTest(world=state.fleets[0].world):
                self.assertIsNone(restore_forged(state, lots, lambda r: r))
                self.assertEqual(restore_forged(state, lots, bump_clash), "point_de_reprise_incoherent")
                self.assertEqual(restore_forged(state, lots, drop_clash), "point_de_reprise_incoherent")


def edit_events(f):
    return lambda r: replace(r, events=tuple(x for x in (f(e) for e in r.events) if x is not None))


def set_world(r, ident, **kw):
    """Contrefaçon du monde au cadre « 14 » et au dernier cadre."""
    labels = [p.phase for p in r.phases]
    frames = list(r.phases)
    for i in {labels.index("14"), len(frames) - 1}:
        frames[i] = replace(frames[i], worlds=tuple(replace(w, **kw) if w.id == ident else w for w in frames[i].worlds))
    return replace(r, phases=tuple(frames))


class ConcurrentAttackOutcomeForgeryTests(unittest.TestCase):
    """Revue du lot I (NBL-D202) : vainqueur, survivants, prise et assaut du chemin concurrent sont rejoués."""

    def test_capture_forgeries(self):
        lots = (("M", (attack("a", "M", "FM", 20),)), ("J", (attack("b", "J", "FJ", 4),)))
        to_j = edit_events(lambda e: replace(e, player="J") if e.kind == "capture_robots" else e)
        dropped = edit_events(lambda e: None if e.kind == "capture_robots" else e)
        forges = {
            "capture_retiree": dropped,
            "capture_vers_J": to_j,
            "capture_vers_J_et_monde": lambda r: set_world(to_j(r), "P0", owner="J"),
            "capture_vers_J_monde_et_survivants": lambda r: set_world(to_j(r), "P0", owner="J", population=9),
            "proprietaire_inchange": lambda r: set_world(dropped(r), "P0", owner="P"),
            "survivants": lambda r: set_world(r, "P0", population=7),
            "monde_retire_des_robots": lambda r: replace(r, robots=tuple(x for x in r.robots if x != "P0")),
        }
        for name, forge in forges.items():
            with self.subTest(name):
                self.assertEqual(restore_forged(robotized(), lots, forge), "point_de_reprise_incoherent")

    def test_empty_and_assault_forgeries(self):
        neutral = (("M", (attack("a", "M", "FM", 12),)), ("J", (attack("b", "J", "FJ", 4),)))
        self.assertIsNone(restore_forged(robotized(), neutral, lambda r: r))
        self.assertEqual(restore_forged(robotized(), neutral, edit_events(
            lambda e: None if e.kind == "monde_vide_apres_attaque" else e)), "point_de_reprise_incoherent")
        self.assertEqual(restore_forged(human(), (("M", (A4,)), ("J", (B2,))), edit_events(
            lambda e: None if e.kind == "populations_tuees" else e)), "point_de_reprise_incoherent")


class DisturbedWorldTests(unittest.TestCase):
    """Revue du lot I (NBL-D201) : robots du monde changés avant le conflit ou tir sur ses populations au poids 14 : la
    résolution levait `attaques_robots_concurrentes_hors_tranche`. Lot Q, bloc C (Q17, NBL-D237) : le conflit se
    résout sur l'état du monde au moment du conflit, et le point de reprise le rejoue (`_world_at_attack`)."""

    def test_fire_on_populations_of_the_robotized_world(self):
        import test_robotron_cargaison as r8
        base = replace(r8.STATE, profile=WORLD_FIRE_PROFILE)
        for target in ("P0", "M0"):
            for firer in ("E", "K"):
                with self.subTest(target=target, firer=firer):
                    st = r2.setup(war("FM", "M", target, 12), war("FJ", "J", target, 6), war("FX", firer, target, 5),
                                  state=base)
                    a = Order("a", "M", Action.ROBOT_ATTACK, "FM", None, 20)
                    b = Order("b", "J", Action.ROBOT_ATTACK, "FJ", None, 4)
                    f = Order("f", firer, Action.FIRE_POPULATIONS, "FX")
                    for player, order in (("M", a), ("J", b), (firer, f)):
                        self.assertEqual(r2.deposit(st, player, order), set())
                    result = r2.finish(a, b, f, state=st)
                    self.assertIn("tir_populations", {e.kind for e in result.events})
                    self.assertIn("robots_detruits", {e.kind for e in result.events if e.phase == "14"})
                    self.assertIsNone(mesure.cycle_restore(st, (("M", (a,)), ("J", (b,)), (firer, (f,))), 0))
                    # Sans le tir, le même conflit se résout et se reprend.
                    self.assertIsNone(mesure.cycle_restore(st, (("M", (a,)), ("J", (b,))), 0))

    def test_world_robotized_by_unloading_the_same_turn(self):
        import test_robotron_cargaison as r8
        for base in (r8.STATE, replace(r8.STATE, profile=WORLD_FIRE_PROFILE)):
            with self.subTest(profile=base.profile.slice):
                fj = replace(war("FJ", "J", "J0", 4), peaceful=True)
                st = r8.setup(fj, war("FM", "M", "J0", 12), war("FK", "K", "J0", 6), robots=(("FJ", 3),), state=base)
                u = r8.unload_r("d", "J", "FJ")
                a = Order("a", "M", Action.ROBOT_ATTACK, "FM", None, 8)
                b = Order("b", "K", Action.ROBOT_ATTACK, "FK", None, 4)
                for player, order in (("J", u), ("M", a), ("K", b)):
                    self.assertEqual(r2.deposit(st, player, order), set())
                result = r2.finish(u, a, b, state=st)
                # J0 robotisé par J au poids 5 (3 robots déchargés sur ses humains) : M 8, K 4 contre ses robots.
                self.assertIn("robotisation_par_dechargement", {e.kind for e in result.events})
                self.assertIsNone(mesure.cycle_restore(st, (("J", (u,)), ("M", (a,)), ("K", (b,))), 0))
                self.assertIsNone(mesure.cycle_restore(st, (("M", (a,)), ("K", (b,))), 0))

    def test_condition(self):
        self.assertFalse(robot_clash_disturbed("P0", ()))
        self.assertTrue(robot_clash_disturbed("P0", (Event("5", "dechargement_robots", "FJ", "J", "P0", 3),)))
        self.assertTrue(robot_clash_disturbed("P0", (Event("5", "emigration_robots", "P0", "P", "Q0", 2),)))
        self.assertTrue(robot_clash_disturbed("P0", (Event("14", "tir_populations", "FX", "E", "P0"),)))
        self.assertFalse(robot_clash_disturbed("P0", (Event("14", "tir_populations", "FX", "E", "E0"),)))
        self.assertFalse(robot_clash_disturbed("P0", (Event("14", "deplacement", "FX", "E", "P0"),)))


class EmptiedFleetFrameTests(unittest.TestCase):
    """Revue du lot H : `flotte_vide` si et seulement si la flotte est vide au cadre « 14 »."""

    def test_reason_with_inflated_losses_and_vc_left_is_refused(self):
        from test_tours_combines import FIRE_FJ, PARTIAL, attack_states, forge_attack, partial_state

        def forge(r):
            r = forge_attack(applied=False, reason="flotte_vide")(r)
            return replace(r, events=tuple(
                replace(e, amount=4) if e.kind == "perte_vc_combat" and e.subject == "FJ" else e
                for e in r.events if e.kind != "attaque_robots"))
        for name, state in attack_states():
            with self.subTest(name):
                state = partial_state(state)
                lots = (("J", (PARTIAL,)), ("E", (FIRE_FJ,)))
                result = r2.finish(PARTIAL, FIRE_FJ, state=state)
                frame = result.phases[[f.phase for f in result.phases].index("14")]
                self.assertGreater(next(f for f in frame.fleets if f.id == "FJ").vc, 0)
                forged = replace(forge(result), outcomes=tuple(
                    replace(o, applied=False, reason="flotte_vide") if o.id == PARTIAL.id else o
                    for o in result.outcomes))
                self.assertFalse(_checkpoint._valid_result_robot_attacks(state, (PARTIAL, FIRE_FJ), forged))
                self.assertEqual(restore_forged(state, lots, forge), "point_de_reprise_incoherent")


if __name__ == "__main__":
    unittest.main()
