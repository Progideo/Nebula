"""Des robots construits n'arrivent qu'au poids 5 : ils ne se transforment pas et n'émigrent pas ce tour-là (NBL-D443)."""

from dataclasses import replace
import unittest

from nebula.regles.orders import Action as A, Order
from nebula.regles.state import Fleet
from tests.aides import partie_complete_mesure as mesure
from tests.aides.parties import resoudre
from tests.regles import test_regles_moteur_original as moteur_original


class BuiltRobotsTests(moteur_original.OriginalCase):
    def test_des_robots_construits_ce_tour_ne_servent_pas_encore(self):
        beyond = self.worlds[self.factory].links[0]
        plant = dict(population=10, cap=60, industries=10, mp=40, mining=True, possession_turns=3, mining_capacity=9)
        state = self.build({self.factory: plant, beyond: dict(self.open, population=0)},
                           Fleet(self.army, self.robotron, self.factory, 1, 0, 0, True))
        build = Order("a", self.robotron, A.BUILD_ROBOTS, self.factory, None, 6)
        for action, target, kind in ((A.ROBOTS_TO_VC, self.army, "transformer_robots_en_vc"),
                                     (A.ROBOTS_TO_VI, None, "transformer_robots_en_vi"),
                                     (A.ROBOTS_TO_VP, None, "transformer_robots_en_vp")):
            with self.subTest(action=action):
                worlds, _, result = self.play(state, build, Order("b", self.robotron, action, self.factory, target, 16))
                self.assertEqual(self.made(result, kind), 10)
                self.assertEqual((worlds[self.factory].owner, worlds[self.factory].population), (self.robotron, 6))
        result = self.play(state, replace(build, amount=4), Order("b", self.robotron, A.ROBOTS_TO_VC, self.factory, self.army, 8),
                           Order("c", self.robotron, A.EMIGRATE_ROBOTS, self.factory, beyond, 6))[2]
        self.assertEqual(self.made(result, "emigration_robots"), 2)  # Huit des dix robots présents sont déjà des VC.

    def test_le_monde_reste_vide_si_aucun_robot_n_a_pu_etre_construit(self):
        state = self.build({self.factory: dict(population=20, cap=60, industries=0, mp=0)},
                           Fleet(self.army, self.robotron, self.factory, 1, 0, 0, True))
        orders = (Order("a", self.robotron, A.BUILD_ROBOTS, self.factory, None, 3),
                  Order("b", self.robotron, A.ROBOTS_TO_VC, self.factory, self.army, 20),
                  Order("c", self.robotron, A.RAISE_POPULATION_CAP, self.factory, None, 1))
        result = resoudre(state, mesure.frozen(state, orders), mesure.robots_mi_partie.seeded_draws(5))
        self.assertEqual({o.id: o.reason for o in result.outcomes}["c"], "possession_requise")

    def made(self, result, kind):
        return sum(event.amount for event in result.events if event.kind == kind)


if __name__ == "__main__":
    unittest.main()
