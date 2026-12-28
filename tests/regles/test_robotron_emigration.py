"""Faire émigrer des robots (NBL-D90 à NBL-D95).

R02 § IV.2 pp. 14–15 (« Il est possible d'émigrer tous les types de populations, aussi bien des populations normales
que des convertis ou des robots. Il faut noter que l'émigration de robots est traitée comme une attaque de robots sur
le monde où ils arrivent » ; 1 UP par population émigrée), § VI.5.1 pp. 31–32 (1 robot tue 4 populations, 4
populations tuent 1 robot), § VII.4 p. 44 (« Un monde sans population est toujours neutre et ne peut être capturé
sans ajout de populations ou de robots » ; « Le monde ne peut être capturé que si les robots émigrés détruisent toute
la population et qu'au moins un robot survit. Et cela même si d'autres joueurs ont des vaisseaux en guerre sur ce
monde »), § VIII.1 p. 46 (poids 5 : « Les robots appartiennent au propriétaire du monde d'où il vient, pas forcément
au robotron qui les a créés »). NBL-D90 à NBL-D95.
"""

from dataclasses import replace
import unittest

from nebula.regles.orders import (
    COMPLETE_PROFILE, Action, Order,
)
from tests.regles import test_robotron_attaque as robotron_attaque, test_robotron_combat as robotron_combat, test_robotron_robots as robotron_robots
from tests.regles.test_missionnaire_conversion import seeded_draws, war


PROFILE = COMPLETE_PROFILE
EMIGRATE = Action.EMIGRATE_ROBOTS
MOTIVE = robotron_attaque.MOTIVE
# Carte de `test_robotron_robots` : M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; E0, J0, K0
# humains (10 habitants) ; N neutre (8 humains). Liaisons : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0. Ici, M0 et P0 ont 10
# industries et 20 MP (budget de 10).
STATE = robotron_robots.setup(state=replace(robotron_attaque.STATE, game="robotrons-emigration", profile=PROFILE),
                 M0={"industries": 10}, P0={"industries": 10})


def setup(*fleets, state=STATE, robots=(), **worlds):
    return robotron_robots.setup(*fleets, state=state, robots=robots, **worlds)


def finish(*orders, state=STATE, draws=None):
    return robotron_combat.finish(*orders, state=state, draws=draws)


def deposit(state, player, *orders):
    return robotron_combat.deposit(state, player, *orders)


def world(result, ident):
    return robotron_robots.world(result, ident)


def emigrate(ident, player, source, target, amount):
    return Order(ident, player, EMIGRATE, source, target, amount)


def points(result, ident):
    return dict(result.score(ident).motives)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


# Une flotte en paix de M en orbite de N : N est vu au tour (NBL-D93), sans capture ordinaire.
WATCH = war("FM", "M", "N", 1, peaceful=True)


# --- Tirage : émigrations de robots ajoutées aux générateurs de `test_robotron_combat` à `test_robotron_attaque`


class RulesTests(unittest.TestCase):
        # Lecture alternative écartée (émigration ordinaire, § IV.2 p. 14 : capture d'un monde neutre par le seul
        # émigrant) : 3 robots s'ajouteraient aux 8 humains de N et M le prendrait avec 11 populations.


    def test_reinforcing_an_own_robotized_world(self):
        # Comme l'attaque (§ VI.5.1 p. 32), les robots s'ajoutent, au-delà du plafond (NBL-D76, NBL-D92).
        state = setup(robots=("M0", "N", "P0"), N={"owner": "M", "population": 19, "cap": 20})
        o = emigrate("e", "M", "M0", "N", 7)
        self.assertEqual(deposit(state, "M", o), set())
        result = finish(o, state=state)
        self.assertEqual((world(result, "N").population, world(result, "M0").population), (26, 3))
        self.assertEqual(kinds(result, "renfort_robots"), [("N", "M", None, 7)])
        self.assertEqual(points(result, "M")[MOTIVE], 0)
        self.assertNotIn("croissance", {e.kind for e in result.events if e.subject == "N"})


    def test_replay_and_input_order(self):
        state = setup(WATCH, robots=("E0", "M0", "P0"), E0={"owner": "M", "industries": 5})
        orders = (emigrate("e", "M", "M0", "N", 1), emigrate("f", "M", "E0", "N", 2),
                  emigrate("g", "M", "M0", "E0", 3))
        first = finish(*orders, state=state)
        self.assertEqual(finish(*reversed(orders), state=state), first)
        self.assertEqual(finish(*orders, state=state, draws=seeded_draws(0)), first)


if __name__ == "__main__":
    unittest.main()
