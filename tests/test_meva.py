"""R02 § VI.6.2, pp. 34–35 : pertes, points et effets MEVA séparés."""

from unittest import TestCase
from unittest.mock import Mock

from nebula.meva import MevaSacrifice, settle_meva


CONCURRENT = (
    MevaSacrifice("E1", "F50", "CM", 4),
    MevaSacrifice("E2", "F45", "P", 2),
    MevaSacrifice("E2", "F75", "CM", 3),
)


class MevaTests(TestCase):
    def test_classic_example_uses_all_nine_sacrifices_but_only_six_effects(self):
        pick = Mock(side_effect=(7, 7))
        award = settle_meva("jeu", 8, "M", 6, CONCURRENT, pick)
        self.assertEqual(award.losses, (("F45", 2), ("F50", 4), ("F75", 3)))
        self.assertEqual(award.points, (("E1", 53), ("E2", 67)))
        self.assertEqual((award.population, award.mining), (2, 4))
        self.assertEqual(tuple(item.bound for item in award.draws), (9, 8))
        calls = [((("jeu", 8, "12", "effets-meva/1", "M", index), 9 - index), {}) for index in range(2)]
        self.assertEqual(pick.call_args_list, calls)
        recorded = {(item.key, item.bound): item.value for item in award.draws}
        self.assertEqual(award, settle_meva(
            "jeu", 8, "M", 6, tuple(reversed(CONCURRENT)), lambda key, bound: recorded[(key, bound)],
        ))
        all_mines = settle_meva("jeu", 8, "M", 6, CONCURRENT, lambda key, bound: 0)
        self.assertEqual((all_mines.population, all_mines.mining), (0, 6))
        self.assertEqual((all_mines.losses, all_mines.points), (award.losses, award.points))
        self.assertEqual(tuple(item.bound for item in all_mines.draws), (9, 8, 7, 6, 5, 4))

    def test_oversubscribed_single_type_needs_no_effect_draw(self):
        sacrifices = (MevaSacrifice("E1", "F50", "CM", 4), MevaSacrifice("E2", "F75", "CM", 5))
        pick = Mock(side_effect=AssertionError("le type est déterminé et D05 ne donne pas d’égalité"))
        result = settle_meva("jeu", 8, "M", 6, sacrifices, pick)
        self.assertEqual((result.population, result.mining, result.draws), (0, 6, ()))
        self.assertEqual(result.points, (("E1", 53), ("E2", 67)))
        self.assertEqual(result.losses, (("F50", 4), ("F75", 5)))
        pick.assert_not_called()

    def test_when_all_sacrifices_fit_each_gives_20_points_and_needs_no_draw(self):
        pick = Mock(side_effect=AssertionError("aucun tirage"))
        sacrifices = (MevaSacrifice("E", "F", "CM", 1), MevaSacrifice("E", "F", "P", 2))
        for free in (3, 4):
            with self.subTest(free=free):
                result = settle_meva("jeu", 8, "M", free, sacrifices, pick)
                self.assertEqual((result.losses, result.points, result.draws), ((("F", 3),), (("E", 60),), ()))
                self.assertEqual((result.population, result.mining), (2, 1))
        empty = settle_meva("jeu", 8, "M", 0, (), pick)
        self.assertEqual((empty.population, empty.mining, empty.points, empty.losses), (0, 0, (), ()))
        pick.assert_not_called()

    def test_d05_tie_and_effect_lottery_have_distinct_replay_keys(self):
        sacrifices = (MevaSacrifice("A", "F1", "CM", 1),
                      MevaSacrifice("B", "F2", "CM", 1), MevaSacrifice("C", "F3", "P", 1))
        replay = Mock(side_effect=(1, 0, 2))
        award = settle_meva("jeu", 8, "M", 1, sacrifices, replay)
        self.assertEqual((award.population, award.mining), (1, 0))
        self.assertEqual(award.points, (("A", 7), ("B", 7), ("C", 6)))
        self.assertEqual(tuple((item.key[3], item.bound, item.value) for item in award.draws), (
            ("prorata-plus-forts-restes/1/points-meva", 3, 1),
            ("prorata-plus-forts-restes/1/points-meva", 2, 0),
            ("effets-meva/1", 3, 2),
        ))

    def test_does_not_arbitrate_unattested_overflow_and_validates_before_draws(self):
        draw = Mock(side_effect=AssertionError("aucun tirage sur un état hors périmètre"))
        for available, sacrifices, error in (
            (0, CONCURRENT, "sursouscription_meva_hors_perimetre"),
            (1, (CONCURRENT[0],), "sursouscription_meva_hors_perimetre"),
            (True, CONCURRENT, "places_meva_invalides"),
            (9, CONCURRENT, "places_meva_invalides"),
            (6, (MevaSacrifice("E1", "F50", "inconnu", 4),), "sacrifices_meva_invalides"),
            (6, (MevaSacrifice("E1", "F50", "P", True),), "sacrifices_meva_invalides"),
            (6, (*CONCURRENT, MevaSacrifice("E3", "F50", "P", 1)), "flotte_meva_incoherente"),
        ):
            with self.subTest(available=available, sacrifices=sacrifices), self.assertRaisesRegex(ValueError, error):
                settle_meva("jeu", 8, "M", available, sacrifices, draw)
        draw.assert_not_called()

    def test_invalid_or_missing_effect_draw_is_rejected(self):
        for pick in (-1, 9, True):
            with self.subTest(pick=pick), self.assertRaisesRegex(ValueError, "tirage_effets_meva_hors_borne"):
                settle_meva("jeu", 8, "M", 6, CONCURRENT, lambda key, bound: pick)
        missing = Mock(side_effect=KeyError("absence"))
        with self.assertRaisesRegex(ValueError, "tirage_effets_meva_manquant"):
            settle_meva("jeu", 8, "M", 6, CONCURRENT, missing)
