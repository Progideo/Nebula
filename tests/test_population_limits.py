from itertools import product
import unittest

from nebula.population import PopulationCapacity, PopulationLoss, opening_losses, plan_capacity


class PopulationLimitsTests(unittest.TestCase):
    def test_one_up_per_place(self):
        self.assertEqual(plan_capacity(12, 5), PopulationCapacity(17, 5))
        self.assertEqual(plan_capacity(12, 0), PopulationCapacity(12, 0))
        with self.assertRaisesRegex(ValueError, "quantite_population_invalide"):
            plan_capacity(12, True)

    def test_mixed_candidates_are_picked_without_replacement(self):
        rolls = iter((6, 0, 3, 0))
        keys = []

        def draw(kind, index, bound):
            keys.append((kind, index, bound))
            return next(rolls)

        self.assertEqual(opening_losses(4, 8, 10, draw), PopulationLoss(1, 1))
        self.assertEqual(keys, [("candidat", 0, 12), ("survie", 0, 2), ("candidat", 1, 11), ("survie", 1, 2)])

    def test_two_excess_independent_coin_outcomes(self):
        results = []
        for rolls in product(range(2), repeat=2):
            def draw(kind, index, bound):
                self.assertEqual((kind, bound), ("survie", 2))
                return rolls[index]

            results.append(opening_losses(12, 0, 10, draw).nonconverted)
        self.assertEqual(sorted(results), [0, 1, 1, 2])
        self.assertEqual(opening_losses(0, 3, 2, lambda *_: 0), PopulationLoss(0, 1))

    def test_no_draw_when_under_cap_and_reject_malformed_states(self):
        def unexpected(*_):
            raise AssertionError("tirage inutile")

        self.assertEqual(opening_losses(1, 2, 4, unexpected), PopulationLoss(0, 0))
        with self.assertRaisesRegex(ValueError, "surpopulation_hors_enveloppe_r02"):
            opening_losses(12, 0, 1, unexpected)
        with self.assertRaisesRegex(ValueError, "tirage_population_hors_borne"):
            opening_losses(2, 0, 1, lambda *_: 2)
        with self.assertRaisesRegex(ValueError, "tirage_population_hors_borne"):
            opening_losses(2, 0, 1, lambda *_: False)
