"""Barèmes R02 §§ III.6 et VI.3, sans effet sur des profils existants."""

import unittest

from nebula.treasure_scores import (
    CollectionPoints, SpecialTreasure, family_points, museum_points,
    ordinary_treasure_points, special_treasure_points, tome_end_bonus,
    wanted_category_end_bonus,
)


class TreasureScoresTests(unittest.TestCase):
    def test_favourites_and_partial_matches(self):
        for role, noun, adjective in (
            ("empereur", "couronne", "royal"), ("pirate", "épée", "brillant"),
            ("missionnaire", "croix", "sacré"), ("antiquaire", "statue", "ancien"),
            ("robotron", "machine", "noir"), ("explorateur", "arche", "perdu"),
            ("marchand", "monnaie", "doré"),
        ):
            with self.subTest(role=role):
                actual = tuple(ordinary_treasure_points(role, name, desc) for name, desc in (
                    (noun, adjective), (noun, "bleu"), ("serpe", adjective), ("serpe", "bleu"),
                ))
                self.assertEqual(actual, (90, 30, 30, 15) if role == "antiquaire" else (15, 5, 5, 0))
        self.assertEqual(ordinary_treasure_points("empereur", "couronne", "maudit"), -5)
        self.assertEqual(ordinary_treasure_points("empereur", "statue", "maudit"), -10)
        self.assertEqual(ordinary_treasure_points("antiquaire", "statue", "maudit"), 30)
        self.assertEqual(ordinary_treasure_points("antiquaire", "couronne", "maudit"), 15)

    def test_signed_special_table_uses_class(self):
        expected = ((10, 30), (20, 30), (30, 40), (40, 40), (-15, 30),
                    (-30, 30), (-35, 40), (-40, 40), (0, 30))
        for item, points in zip(SpecialTreasure, expected):
            self.assertEqual((special_treasure_points("pirate", item),
                              special_treasure_points("antiquaire", item)), points)
        self.assertEqual(len(SpecialTreasure), len(expected))
        with self.assertRaisesRegex(ValueError, "tresor_special_hors_bareme"):
            special_treasure_points("antiquaire", "la_chose")

    def test_end_bonus_is_one_tier_and_applies_to_all_classes(self):
        self.assertEqual(tuple(map(tome_end_bonus, range(10))),
                         (0, 0, 0, 500, 1000, 1500, 2000, 2500, 3000, 3500))
        self.assertEqual((wanted_category_end_bonus("antiquaire"),
                          wanted_category_end_bonus("missionnaire")), (1500, 500))

    def test_family_size_and_location(self):
        table = (0, 0, 0, 0, 0, 100, 150, 250, 400, 600, 850, 1150, 1500, 1900, 2350)
        for count, end in enumerate(table):
            self.assertEqual(family_points(count, same_adjective=True, on_world=True),
                             CollectionPoints(end // 10, end))
            self.assertEqual(family_points(count, same_adjective=True, on_world=False),
                             CollectionPoints(0, 0))
        self.assertEqual(family_points(13, same_adjective=False, on_world=True), CollectionPoints(190, 1900))
        with self.assertRaisesRegex(ValueError, "famille_invalide"):
            family_points(14, same_adjective=False, on_world=True)

    def test_museum_threshold_and_no_undocumented_multiple_museum_policy(self):
        self.assertEqual(museum_points(11), CollectionPoints(0, 0))
        self.assertEqual(museum_points(12), CollectionPoints(100, 1000))
        self.assertEqual(museum_points(23), CollectionPoints(100, 1000))
        with self.assertRaisesRegex(ValueError, "cumul_de_musees_hors_tranche"):
            museum_points(24)

    def test_refuses_malformed_parameters(self):
        for count in (False, -1, 10, 2.5):
            with self.assertRaisesRegex(ValueError, "nombre_de_tomes_invalide"):
                tome_end_bonus(count)
        with self.assertRaisesRegex(ValueError, "classe_inconnue"):
            wanted_category_end_bonus("Arbitre")
        with self.assertRaisesRegex(ValueError, "cle_de_tresor_invalide"):
            ordinary_treasure_points("empereur", " ", "ROYAL")
