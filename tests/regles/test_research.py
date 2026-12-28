"""Le coût et le plafond des recherches, sans tour complet."""

import unittest

from nebula.regles.research import (
    ResearchCredit, ResearchOutsideSlice, ResearchTerms, Technology, allocate_research, standard_terms,
)


class ResearchTests(unittest.TestCase):
    def test_imprinted_table_for_all_classes_and_six_categories(self):
        initials = (3, 1, 1, 0, 1, 0)
        rows = {
            "empereur": ((10, 5, 10, 5, 10, 5), (7, 12, 10, 3, None, None)),
            "pirate": ((9, 10, 11, 5, 10, 5), (7, 10, 10, 3, None, None)),
            "antiquaire": ((10, 10, 5, 5, 8, 4), (7, 10, 12, 3, None, None)),
            "missionnaire": ((10, 10, 10, 5, 10, 5), (7, 10, 10, 3, None, None)),
            "robotron": ((10, 10, 10, 5, 10, 5), (7, 10, 10, 3, None, None)),
            "explorateur": ((6, 12, 12, 4, 10, 3), (7, 9, 9, 3, None, None)),
            "marchand": ((8, 12, 12, 5, 5, 5), (7, 9, 8, 3, None, None)),
        }
        for role, (costs, caps) in rows.items():
            expected = tuple(ResearchTerms(start, cap, cost) for start, cap, cost in zip(initials, caps, costs))
            self.assertEqual(tuple(standard_terms(role, category) for category in Technology), expected)

    def test_dep_credits_survive_and_categories_do_not_mix(self):
        dep = standard_terms("empereur", Technology.DEP)
        original = ResearchCredit(4, 4)
        midway = allocate_research(dep, original, 2)
        self.assertEqual(midway, ResearchCredit(4, 6))
        self.assertEqual(allocate_research(dep, midway, 4), ResearchCredit(5, 0))
        self.assertEqual(allocate_research(dep, original, 6), ResearchCredit(5, 0))
        self.assertEqual(original, ResearchCredit(4, 4))
        ali = standard_terms("empereur", Technology.ALI)
        self.assertEqual(allocate_research(ali, ResearchCredit(0, 2), 3), ResearchCredit(1, 0))

    def test_exact_cap_and_unlimited_terms(self):
        dep = standard_terms("explorateur", Technology.DEP)
        self.assertEqual(allocate_research(dep, ResearchCredit(5, 3), 9), ResearchCredit(7, 0))
        self.assertEqual(allocate_research(dep, ResearchCredit(7), 0), ResearchCredit(7, 0))
        with self.assertRaisesRegex(ResearchOutsideSlice, "up_au_dela_du_plafond"):
            allocate_research(dep, ResearchCredit(6, 3), 4)
        car = standard_terms("marchand", Technology.CAR)
        self.assertEqual(allocate_research(car, ResearchCredit(200, 3), 123), ResearchCredit(225, 1))

    def test_validated_inputs_and_optional_game_specific_terms(self):
        custom = ResearchTerms(0, 6, 3)
        self.assertEqual(allocate_research(custom, ResearchCredit(2), 4), ResearchCredit(3, 1))
        for terms, credit, ups in (
            (ResearchTerms(0, 3, 0), ResearchCredit(1), 4),
            (ResearchTerms(-1, 3, 5), ResearchCredit(1), 4),
            (custom, ResearchCredit(6, 1), 0), (custom, ResearchCredit(7), 0),
            (custom, ResearchCredit(2, 3), 0), (custom, ResearchCredit(4), True),
        ):
            with self.assertRaisesRegex(ValueError, "etat_de_recherche_invalide"):
                allocate_research(terms, credit, ups)
        with self.assertRaisesRegex(ValueError, "recherche_invalide"):
            standard_terms("arbitre", Technology.DEP)
