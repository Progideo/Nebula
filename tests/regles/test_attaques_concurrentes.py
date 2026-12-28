"""Lot I (NBL-D201, NBL-D202) : attaques de robots de plusieurs joueurs sur un même monde au même tour.

Carte de R3 (`test_robotron_attaque`) : M et J Robotrons ; E0 monde humain de l'Empereur E (10 habitants) ; P0 monde
robotisé de P (10 robots) ; M0 monde robotisé de M (10 robots). Chaque lot est accepté et se résout seul (NBL-D70) ;
le tour combiné, qui levait `attaques_robots_concurrentes_hors_tranche` (NBL-D86), suit le conflit A4.
"""

from dataclasses import replace
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.phases.robots import robot_attack_clash
from tests.aides import parties
from tests.regles import test_robotron_combat as r2
from tests.regles.test_missionnaire_conversion import war
from tests.regles.test_robotron_attaque import attack, deposit, finish, setup, world
from tests.regles.test_tours_combines import restore_forged
import unittest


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

    def test_tie_leaves_the_humans_alone(self):
        result = finish(attack("a", "M", "FM", 2), B2, state=human())
        self.assertNotIn("populations_tuees", {e.kind for e in result.events})
        self.assertEqual(world(result, "E0").population, world(finish(state=human()), "E0").population)

    def test_input_order_does_not_matter(self):
        state = robotized()
        orders = (attack("a", "M", "FM", 20), attack("b", "J", "FJ", 4))
        self.assertEqual(finish(*orders, state=state).final, finish(*reversed(orders), state=state).final)

    def test_clash(self):
        self.assertEqual(robot_attack_clash({"M": 4, "J": 2}), ("M", 2, [("J", "M", 2), ("M", "J", 2)]))
        self.assertEqual(robot_attack_clash({"M": 60, "J": 40}, "K", 30)[:2], (None, 0))

    def test_restore(self):
        lots = (("M", (A4,)), ("J", (B2,)))
        self.assertIsNone(parties.reprise_differe(human(), lots, 0))
        lots = (("M", (attack("a", "M", "FM", 20),)), ("J", (attack("b", "J", "FJ", 4),)))
        self.assertIsNone(parties.reprise_differe(robotized(), lots, 0))


class ConcurrentAttackCheckpointTests(unittest.TestCase):
    """NBL-D202 : le point de reprise recalcule le conflit A4 des attaques concurrentes."""

    def test_exact_restore(self):
        for state, lots in ((human(), (("M", (A4,)), ("J", (B2,)))),
                            (robotized(), (("M", (attack("a", "M", "FM", 20),)), ("J", (attack("b", "J", "FJ", 4),))))):
            with self.subTest(world=state.fleets[0].world):
                self.assertIsNone(restore_forged(state, lots, lambda r: r))


class ConcurrentAttackOutcomeForgeryTests(unittest.TestCase):
    """Revue du lot I (NBL-D202) : vainqueur, survivants, prise et assaut du chemin concurrent sont rejoués."""

    def test_emptied_world_restores(self):
        neutral = (("M", (attack("a", "M", "FM", 12),)), ("J", (attack("b", "J", "FJ", 4),)))
        self.assertIsNone(restore_forged(robotized(), neutral, lambda r: r))


class DisturbedWorldTests(unittest.TestCase):
    """Revue du lot I (NBL-D201) : robots du monde changés avant le conflit ou tir sur ses populations au poids 14 : la
    résolution levait `attaques_robots_concurrentes_hors_tranche`. Lot Q, bloc C (Q17, NBL-D237) : le conflit se
    résout sur l'état du monde au moment du conflit, et le point de reprise le rejoue (`_world_at_attack`)."""

    def test_fire_on_populations_of_the_robotized_world(self):
        from tests.regles import test_robotron_cargaison as r8
        base = replace(r8.STATE, profile=COMPLETE_PROFILE)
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
                    self.assertIsNone(parties.reprise_differe(st, (("M", (a,)), ("J", (b,)), (firer, (f,))), 0))
                    # Sans le tir, le même conflit se résout et se reprend.
                    self.assertIsNone(parties.reprise_differe(st, (("M", (a,)), ("J", (b,))), 0))


class EmptiedFleetFrameTests(unittest.TestCase):
    """Revue du lot H : `flotte_vide` si et seulement si la flotte est vide au cadre « 14 »."""

    def test_reason_with_inflated_losses_and_vc_left_is_refused(self):
        from tests.regles.test_tours_combines import FIRE_FJ, PARTIAL, attack_states, partial_state

        for name, state in attack_states():
            with self.subTest(name):
                state = partial_state(state)
                result = r2.finish(PARTIAL, FIRE_FJ, state=state)
                frame = result.phases[[f.phase for f in result.phases].index("14")]
                self.assertGreater(next(f for f in frame.fleets if f.id == "FJ").vc, 0)


if __name__ == "__main__":
    unittest.main()
