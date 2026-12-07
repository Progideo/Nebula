"""T07, oracles de conversion et conflits entre forces robotisées."""

from fractions import Fraction
from unittest import TestCase
from unittest.mock import Mock

from nebula.coloniser import Draw
from nebula.conversion import (
    FaithResult, RobotResult, clash_robots, faith_probabilities, resolve_faith, round_converts,
)


class T07(TestCase):
    def test_15_unites_tirage_de_part_et_d_autre_de_75_pourcent(self):
        key = ("jeu", 9, "conversion", "arrondi_conversion", "N", 0)
        self.assertEqual(round_converts(15, key, lambda k, n: 2), (4, (Draw(key, 4, 2),)))
        self.assertEqual(round_converts(15, key, lambda k, n: 3), (3, (Draw(key, 4, 3),)))
        free = Mock(side_effect=AssertionError("aucun tirage"))
        self.assertEqual(round_converts(16, key, free), (4, ()))

    def test_prorata_conflictuel_a3_et_rejeu_ordre_independant(self):
        key = ("jeu", 9, "conversion", "conflit_foi", "N", 0)
        self.assertEqual(faith_probabilities({"C": 2, "B": 10, "A": 12}),
                         (("A", Fraction(4, 7)), ("B", Fraction(3, 7)), ("C", Fraction(0))))
        a = resolve_faith({"A": 12, "B": 10, "C": 2}, 8, key, lambda k, n: 3)
        self.assertEqual(a, FaithResult("A", 8, (Draw(key, 7, 3),)))
        self.assertEqual(a, resolve_faith({"C": 2, "B": 10, "A": 12}, 8, key, lambda k, n: 3))
        self.assertEqual(resolve_faith({"A": 12, "B": 10, "C": 2}, 99, key, lambda k, n: 4),
                         FaithResult("B", 10, (Draw(key, 7, 4),)))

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
