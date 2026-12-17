"""Lot I (NBL-D201, NBL-D202) : attaques de robots de plusieurs joueurs sur un même monde au même tour.

Carte de R3 (`test_robotron_attaque`) : M et J Robotrons ; E0 monde humain de l'Empereur E (10 habitants) ; P0 monde
robotisé de P (10 robots) ; M0 monde robotisé de M (10 robots). Chaque lot est accepté et se résout seul (NBL-D70) ;
le tour combiné, qui levait `attaques_robots_concurrentes_hors_tranche` (NBL-D86), suit le conflit A4.
"""

from dataclasses import replace
import unittest

from nebula import _checkpoint
from nebula.coloniser import robot_attack_clash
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
