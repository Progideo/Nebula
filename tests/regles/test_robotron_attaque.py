"""Lancer des robots depuis une flotte (NBL-D82 à NBL-D88).

R02 § VI.5 p. 31 (propriété spéciale « la robotisation, l'attaque de robots » ; 2 points par population détruite), §
VI.5.1 pp. 31–32 (« 1 robot tue 4 populations et réciproquement 4 populations tuent 1 robot » ; « la Flotte f
Transforme x/2 VC en Robots » ; s'il reste des robots, le Robotron capture le monde ; contre un monde robotisé, le
plus grand nombre l'emporte et garde la différence, 60 contre 40 : 20 ; les VC destinés aux robots sont détruits en
premier sous le feu), § VII.1.3 p. 39 (agression pour le tir conditionnel), § VII.4 pp. 44–45 (capture avec les
protections, même sous des vaisseaux en guerre ; un monde sans population est neutre et ne se prend qu'avec des
populations ou des robots), § VIII.1 p. 47 (attaques au poids 14, conflits résolus après les déplacements). NBL-D82 à
NBL-D88.
"""

from dataclasses import replace
import unittest

from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet
from tests.aides import situation_robots_a_construire as robotron_construction
from tests.regles import test_robotron_combat as robotron_combat, test_robotron_robots as robotron_robots
from tests.regles.test_missionnaire_conversion import war


PROFILE = COMPLETE_PROFILE
ATTACK = Action.ROBOT_ATTACK
MOTIVE = "populations_detruites"
# Carte de `test_robotron_robots` : M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; J0 et K0 sont
# les mondes humains des Robotrons J et K ; E0 celui de l'Empereur E (10 humains) ; N neutre (8 humains).
STATE = replace(robotron_construction.STATE, game="robotrons-attaque", profile=PROFILE)


def setup(*fleets, state=STATE, robots=(), **worlds):
    return robotron_robots.setup(*fleets, state=state, robots=robots, **worlds)


def finish(*orders, state=STATE, draws=None):
    return robotron_combat.finish(*orders, state=state, draws=draws)


def refusal(state, *orders):
    return robotron_combat.refusal(state, *orders)


def deposit(state, player, *orders):
    return robotron_combat.deposit(state, player, *orders)


def world(result, ident):
    return robotron_robots.world(result, ident)


def fleet(result, ident):
    return next(f for f in result.final.fleets if f.id == ident)


def attack(ident, player, subject, amount):
    return Order(ident, player, ATTACK, subject, None, amount)


def points(result, ident):
    return dict(result.score(ident).motives)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


# --- Tirage : attaques de robots ajoutées aux générateurs de `test_robotron_combat` à `situation_robots_a_construire`


class RulesTests(unittest.TestCase):
        # Lecture alternative écartée (4 populations tuent un robot à l'arrondi supérieur) : 37 populations
        # tueraient 10 robots, E0 deviendrait vide et neutre au lieu d'être pris avec 1 robot.


    def test_empty_neutral_world_is_taken_by_the_robots(self):
        # § VII.4 p. 44 : un monde sans population « ne peut être capturé sans ajout de populations ou de
        # robots » : les robots lancés suffisent (NBL-D83). Lecture alternative : aucune capture.
        state = setup(war("FM", "M", "N", 3), N={"population": 0, "vi": 1})
        result = finish(attack("a", "M", "FM", 4), state=state)
        self.assertEqual((world(result, "N").owner, world(result, "N").population, world(result, "N").vi),
                         ("M", 4, 1))
        self.assertEqual(points(result, "M")[MOTIVE], 0)
        self.assertIn("N", result.robots)


    def test_own_human_world_that_holds_stays_human(self):
        # « Si ce sont les populations qui restent, il ne se passe rien » (§ VI.5.1 p. 32). 4 robots contre 30 humains
        # de J0 : 16 humains tués, 4 robots détruits ; 14 humains restent, et croissent comme des humains à la mise au
        # point (+2).
        state = setup(war("FJ", "J", "J0", 6), J0={"industries": 3, "population": 30, "cap": 30})
        result = finish(attack("a", "J", "FJ", 4), state=state)
        j0 = world(result, "J0")
        self.assertEqual((j0.owner, j0.population), ("J", 16))
        self.assertEqual([e.amount for e in result.events if e.kind == "croissance" and e.subject == "J0"], [2])
        self.assertNotIn("J0", result.robots)
        self.assertEqual(points(result, "J")[MOTIVE], 32)
        self.assertEqual(points(result, "J").get("mondes_robotises", 0), 0)


    def test_fire_destroys_the_robot_vc_first(self):
        # § VI.5.1 p. 32 : les VC qui devaient se transformer sont détruits en premier. FE (Empereur, en
        # guerre) tire sur FM qui attaque E0 avec 10 robots (5 VC sur 8).
        state = setup(war("FM", "M", "E0", 8), war("FE", "E", "E0", 6))
        fire = Order("f", "E", Action.FIRE, "FE", "FM")
        alone = finish(attack("a", "M", "FM", 10), state=state)
        hit = finish(attack("a", "M", "FM", 10), fire, state=state)
        lost = robotron_combat.lost(hit, "FM").get("perte_vc_combat", 0)
        self.assertGreater(lost, 0)
        launched = kinds(hit, "attaque_robots")[0][3]
        self.assertEqual(launched, 2 * max(0, 5 - lost))
        self.assertEqual(fleet(hit, "FM").vc, 8 - max(5, lost))
        self.assertEqual(kinds(alone, "attaque_robots")[0][3], 10)

    def test_attack_triggers_conditional_fire(self):
        # § VII.1.3 p. 39 : l'attaque de robots est une agression. Sans elle, FE ne tire pas.
        state = setup(war("FM", "M", "E0", 8), war("FE", "E", "E0", 6))
        guard = Order("c", "E", Action.CONDITIONAL_FIRE, "FE", "FM")
        quiet = finish(guard, state=state)
        self.assertEqual(robotron_combat.lost(quiet, "FM"), {})
        fired = finish(guard, attack("a", "M", "FM", 4), state=state)
        self.assertIn("perte_vc_combat", robotron_combat.lost(fired, "FM"))


    def test_replay_and_input_order(self):
        state = setup(war("FM", "M", "E0", 6), war("GM", "M", "E0", 2), war("FK", "K", "P0", 9))
        orders = (attack("a", "M", "FM", 4), attack("b", "M", "GM", 2), attack("c", "K", "FK", 12))
        first = finish(*orders, state=state)
        self.assertEqual(finish(*reversed(orders), state=state), first)
        self.assertEqual(finish(*orders, state=state), first)


class GuardTests(unittest.TestCase):
    def test_setting_an_escort_to_peace_is_accepted_and_resolved(self):
        # Sur J0, monde industriel d'E : F3 (10 VC) et F7, enveloppe en paix, toutes deux à E, et F1 (6 VC de J).
        # E peut mettre F3 en paix, que J soit en paix ou en guerre (NBL-D105).
        for j_peace in (True, False):
            with self.subTest(j_peace=j_peace):
                state = setup(Fleet("F3", "E", "J0", 10, 1, 0, False), Fleet("F7", "E", "J0", 0, 0, 0, True),
                              Fleet("F1", "J", "J0", 6, 0, 0, j_peace),
                              J0={"owner": "E", "population": 2, "cap": 3, "industries": 3})
                lot = (Order("e0", "E", Action.SET_PEACE, "F3"),)
                self.assertEqual(robotron_combat.deposit(state, "E", *lot), set())
                self.assertEqual({robotron_combat.chain(state, lot, seed, 3) for seed in range(5)}, {None})

    def test_blockade(self):
        # Sur un monde industriel exposé au blocage IV.7 (flotte étrangère publiée, ou flotte propre en guerre sur le
        # monde d'un autre), la population change au poids 14 : l'attaque est
        # quand même acceptée (NBL-D103).
        industrial = setup(war("FM", "M", "E0", 6), E0={"industries": 5})
        o = attack("a", "M", "FM", 4)
        self.assertIsNone(refusal(industrial, o))
        self.assertEqual(deposit(industrial, "M", o), set())
        # En paix, la flotte ne bloque pas : l'attaque passe.
        calm = setup(war("FM", "M", "E0", 6, peaceful=True), E0={"industries": 5})
        self.assertIsNone(refusal(calm, o))
        self.assertEqual(deposit(calm, "M", o), set())
        # Une flotte étrangère publiée, même en paix, peut bloquer après la prise : relevé repris.
        watched = setup(war("FM", "M", "E0", 6, peaceful=True), war("FJ", "J", "E0", 1, peaceful=True),
                        E0={"industries": 5})
        self.assertEqual(deposit(watched, "M", o), set())

    def test_envelopes(self):
        state = setup(war("FM", "M", "E0", 6), Fleet("FE", "E", "E0", 0, 0, 0, False))
        o = attack("a", "M", "FM", 4)
        # Quelle que soit l'issue (monde robotisé, humains restants, monde vidé), la base attribue l'enveloppe FE selon
        # NBL-D15 ; la garde accepte, le lot et les tours suivants se résolvent (NBL-D105).
        self.assertEqual(deposit(state, "M", o), set())
        self.assertEqual({robotron_combat.chain(state, (o,), seed, 3) for seed in range(20)}, {None})


if __name__ == "__main__":
    unittest.main()
