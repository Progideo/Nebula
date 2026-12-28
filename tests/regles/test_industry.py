"""Construire des industries et produire, sans tour complet."""

import unittest

from nebula.regles.industry import IndustrialPlan, industrial_plan


class IndustrialPlanTests(unittest.TestCase):
    def test_exact_current_reference_table_for_each_class(self):
        for role, up, vi in (
            ("empereur", 4, 4), ("pirate", 5, 6), ("antiquaire", 5, 6),
            ("robotron", 5, 6), ("missionnaire", 5, 5), ("explorateur", 5, 6), ("marchand", 5, 6),
        ):
            with self.subTest(role=role):
                self.assertEqual(industrial_plan(role, built=2, converted=3), IndustrialPlan(2, 3, 2 * up, 3 * vi))

    def test_not_exchangeable_and_never_fractional(self):
        self.assertEqual(industrial_plan("pirate", built=1), IndustrialPlan(1, 0, 5, 0))
        self.assertEqual(industrial_plan("pirate", converted=1), IndustrialPlan(0, 1, 0, 6))
        self.assertEqual(industrial_plan("pirate"), IndustrialPlan(0, 0, 0, 0))
        for built, converted in ((True, 0), (1.5, 0), (0, -1), (0, "3")):
            with self.assertRaisesRegex(ValueError, "plan_d_industries_invalide"):
                industrial_plan("pirate", built=built, converted=converted)
        with self.assertRaisesRegex(ValueError, "plan_d_industries_invalide"):
            industrial_plan("observateur", built=2)
