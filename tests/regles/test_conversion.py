"""Le tirage des conversions et les combats entre robots."""

from unittest import TestCase
from unittest.mock import Mock

from nebula.regles.conversion import FaithResult, RobotResult, clash_robots, resolve_faith, round_converts
from nebula.regles.result import Draw


class ConversionTests(TestCase):
    def test_15_unites_tirage_de_part_et_d_autre_de_75_pourcent(self):
        key = ("jeu", 9, "conversion", "arrondi_conversion", "N", 0)
        self.assertEqual(round_converts(15, key, lambda k, n: 2), (4, (Draw(key, 4, 2),)))
        self.assertEqual(round_converts(15, key, lambda k, n: 3), (3, (Draw(key, 4, 3),)))
        free = Mock(side_effect=AssertionError("aucun tirage"))
        self.assertEqual(round_converts(16, key, free), (4, ()))


    def test_certain_ou_inexistant_pas_d_aleas(self):
        key = ("jeu", 9, "conversion", "conflit_foi", "N", 0)
        draw = Mock(side_effect=AssertionError("aucun tirage"))
        self.assertEqual(resolve_faith({"A": 30, "B": 10}, 40, key, draw), FaithResult("A", 30, ()))
        self.assertEqual(resolve_faith({"A": 0}, 40, key, draw), FaithResult(None, 0, ()))
        self.assertEqual(resolve_faith({"A": 30, "B": 10}, 0, key, draw), FaithResult(None, 0, ()))

    def test_robot_duel_multilateral_et_egalite_en_tete(self):
        self.assertEqual(clash_robots({"A": 60, "B": 40}), RobotResult("A", 20))
        self.assertEqual(clash_robots({"A": 60, "B": 40, "C": 30}), RobotResult(None, 0))
        self.assertEqual(clash_robots({"B": 60, "A": 60, "C": 30}), RobotResult(None, 0))
        self.assertEqual(clash_robots({"A": 60, "B": 40, "C": 10}), RobotResult("A", 10))
