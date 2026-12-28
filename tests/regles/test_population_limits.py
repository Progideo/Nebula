"""Augmenter la limite de population d'un monde (R02 § IV.6)."""

import unittest

from nebula.regles.population import PopulationCapacity, plan_capacity


class PopulationLimitsTests(unittest.TestCase):
    def test_one_up_per_place(self):
        self.assertEqual(plan_capacity(12, 5), PopulationCapacity(17, 5))
        self.assertEqual(plan_capacity(12, 0), PopulationCapacity(12, 0))
        with self.assertRaisesRegex(ValueError, "quantite_population_invalide"):
            plan_capacity(12, True)
