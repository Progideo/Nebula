"""Les mondes robotisés : croissance, limite, pillage, capture et points (NBL-D72 à NBL-D76).

R02 § III.1.5 pp. 7–8 (trois types de population, robots et humains ne coexistent pas, `[P=25R(167)]`, robots au-delà
de la limite), § IV.4 p. 18 (les robots ne comptent pas dans le total des populations), § IV.6 p. 21 (surpopulation),
§ VI.2.1 p. 27 (le pillage épargne les robots), § VI.5 p. 31 (20 points par tour par monde robotisé possédé), § VII.4
pp. 44–45 (capture d'un monde robotisé), § VIII.1 pp. 46–47, légende p. 52 (`P=50R(26)`, `{-7R}`). NBL-D72 à NBL-D76.
"""

from dataclasses import replace
import unittest

from nebula.partie.projection import project_report
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from tests.regles import test_robotron_combat as robotron_combat
from tests.regles.test_missionnaire_conversion import war


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
# Carte de `test_robotron_combat` (celle de `test_missionnaire_conversion`) : E0 (E), J0 (J), K0 (K), M0 (M), N (neutre,
# 8 habitants), P0 (P). J, K et M sont des Robotrons ; E et P des Empereurs. M0 (Robotron M) et P0 (Empereur P) sont
# robotisés.
STATE = replace(robotron_combat.STATE, game="robotrons-robots", profile=PROFILE, robots=("M0", "P0"))


def setup(*fleets, state=STATE, robots=(), **worlds):
    state = robotron_combat.setup(*fleets, state=state, **worlds)
    return state if robots is None else replace(state, robots=robots)


def finish(*orders, state=STATE, draws=None):
    return robotron_combat.finish(*orders, state=state, draws=draws)


def refusal(state, *orders):
    return robotron_combat.refusal(state, *orders)


def world(result, ident):
    return next(w for w in result.final.worlds if w.id == ident)


def motives(result, ident):
    return dict(result.score(ident).motives)


def order(ident, player, action, subject, target=None, amount=None):
    return Order(ident, player, action, subject, target, amount)


def deposit(state, player, *orders):
    return robotron_combat.deposit(state, player, *orders)


def report_of(state, result, ident):
    return project_report(result, robotron_combat.view(ident, state).knowledge)


def seen_worlds(state, result, ident):
    return {w.id: w for w in report_of(state, result, ident).knowledge.worlds}


def humans(state):
    """Le même instantané sans robots, dans la base : les mondes robotisés y sont humains."""
    return replace(state, profile=BASE, robots=())


# --- Tirage : mondes robotisés ajoutés au générateur de `test_robotron_combat`


class RulesTests(unittest.TestCase):
    def test_guard_keeps_the_published_robots_beyond_the_limit(self):
        # Robots au-delà du plafond : pas de perte d'ouverture, le budget publié est garanti (NBL-D76).
        state = setup(war("FM", "M", "M0", 1), robots=("M0",),
                      M0={"population": 30, "cap": 10, "industries": 30, "mp": 30})
        build = order("m", "M", Action.BUILD_VI, "M0", None, 20)
        self.assertEqual(deposit(state, "M", build), set())
        self.assertEqual(world(finish(build, state=state), "M0").vi, 20)

    def test_robots_do_not_grow(self):
        # 10 robots restent 10 ; 10 humains deviennent 11 (§ III.1.5 p. 7, NBL-D72).
        result = finish()
        self.assertEqual(world(result, "M0").population, 10)
        self.assertEqual(world(result, "E0").population, 11)
        self.assertFalse([e for e in result.events if e.kind == "croissance" and e.subject in ("M0", "P0")])
        self.assertEqual(world(finish(state=humans(STATE)), "M0").population, 11)

    def test_robots_work_industries_and_mines(self):
        # `[I=2]=3 [P=25R(167)]=1 MP=7(+1)` (§ III.1.5 p. 8) : les robots font produire (NBL-D73).
        state = setup(war("FM", "M", "M0", 2), M0={"industries": 5})
        result = finish(order("m", "M", Action.BUILD_VC, "M0", "FM", 5), state=state)
        self.assertEqual(next(f for f in result.final.fleets if f.id == "FM").vc, 7)
        self.assertEqual(world(result, "M0").active, 5)
        mine = robotron_combat.as_mine(setup(M0={"industries": 3, "population": 13}), "M0", capacity=2)
        result = finish(state=mine)
        self.assertEqual(world(result, "M0").mp, 22)  # 2 MP extraites par les robots.
        self.assertEqual(world(result, "M0").active, 3)

    def test_guard_on_the_envelopes_of_a_robotized_world(self):
        # Mi-partie, graine 11 : sur un monde robotisé industriel et protégé, une flotte qui entre en guerre rend neutre
        # l'enveloppe du propriétaire (NBL-D15, deux camps), et le relevé du blocage change.
        state = setup(war("FM", "M", "M0", 0), war("FE", "E", "M0", 5, peaceful=True),
                      M0={"industries": 3, "vi": 1})
        to_war = order("e", "E", Action.SET_WAR, "FE")
        # La mise en guerre est admise : le blocage est relevé (NBL-D55), et une enveloppe qui change de camp se tranche
        # à la capture (NBL-D15, NBL-D105).
        self.assertIsNone(refusal(state, to_war))
        self.assertEqual(deposit(state, "E", to_war), set())
        self.assertEqual({robotron_combat.chain(state, (to_war,), seed, 3) for seed in range(10)}, {None})
        self.assertIsNone(refusal(state))

    def test_replay_and_input_order(self):
        state = setup(war("FE", "E", "M0", 4), M0={"industries": 5})
        orders = (order("m", "M", Action.BUILD_VI, "M0", None, 3), order("e", "E", Action.SET_PEACE, "FE"))
        first = finish(*orders, state=state)
        self.assertEqual(finish(*reversed(orders), state=state), first)
        self.assertEqual(finish(*orders, state=state), first)


if __name__ == "__main__":
    unittest.main()
