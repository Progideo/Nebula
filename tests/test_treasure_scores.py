"""Barèmes R02 §§ III.6 et VI.3, sans effet sur des profils existants."""

import unittest

from nebula.treasure_scores import (
    CollectionPoints, SpecialTreasure, family_points, museum_points,
    ordinary_treasure_points, special_treasure_points, tome_end_bonus,
    wanted_categories_end_bonus, wanted_category_end_bonus,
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

    def test_end_bonus_adds_complete_noun_and_adjective_categories(self):
        for role, unit in (("antiquaire", 1500), ("missionnaire", 500)):
            for noun, adjective, expected in (
                (False, False, 0), (True, False, unit),
                (False, True, unit), (True, True, 2 * unit),
            ):
                with self.subTest(role=role, noun=noun, adjective=adjective):
                    self.assertEqual(wanted_categories_end_bonus(
                        role, noun_complete=noun, adjective_complete=adjective,
                    ), expected)

    def test_end_bonus_requires_boolean_completion_flags(self):
        for flags in ((1, False), (False, "oui")):
            with self.subTest(flags=flags):
                with self.assertRaisesRegex(ValueError, "etat_de_collection_invalide"):
                    wanted_categories_end_bonus(
                        "antiquaire", noun_complete=flags[0], adjective_complete=flags[1],
                    )
        with self.assertRaisesRegex(ValueError, "classe_inconnue"):
            wanted_categories_end_bonus("inconnue", noun_complete=False, adjective_complete=False)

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

    def test_museum_threshold_and_at_most_one_per_world(self):
        self.assertEqual(museum_points(11), CollectionPoints(0, 0))
        for count in (12, 23, 24, 25, 36):
            with self.subTest(count=count):
                self.assertEqual(museum_points(count), CollectionPoints(100, 1000))

    def test_museum_rejects_invalid_counts(self):
        for count in (False, -1, 12.0):
            with self.subTest(count=count):
                with self.assertRaisesRegex(ValueError, "taille_de_musee_invalide"):
                    museum_points(count)

    def test_refuses_malformed_parameters(self):
        for count in (False, -1, 10, 2.5):
            with self.assertRaisesRegex(ValueError, "nombre_de_tomes_invalide"):
                tome_end_bonus(count)
        with self.assertRaisesRegex(ValueError, "classe_inconnue"):
            wanted_category_end_bonus("Arbitre")
        with self.assertRaisesRegex(ValueError, "cle_de_tresor_invalide"):
            ordinary_treasure_points("empereur", " ", "ROYAL")
