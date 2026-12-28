"""Le calcul d'une mise en valeur : pertes, points et effets (R02 § VI.6.2 pp. 34–35)."""

from unittest import TestCase
from unittest.mock import Mock

from nebula.regles.exploration import ExplorationFacts, ExplorationMemory, settle_exploration
from nebula.regles.meva import MevaSacrifice, settle_meva, settle_meva_from_exploration_count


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

    def test_d35_single_player_overflow_loses_every_engaged_vc(self):
        # E = 6 : deux places. Un seul Explorateur engage 3 VC CM.
        pick = Mock(side_effect=AssertionError("un seul type, aucun tirage"))
        award = settle_meva("jeu", 8, "M", 2, (MevaSacrifice("E", "F", "CM", 3),), pick)
        self.assertEqual((award.losses, award.points, award.population, award.mining),
                         ((("F", 3),), (("E", 40),), 0, 2))
        mixed = settle_meva("jeu", 8, "M", 1, (MevaSacrifice("E", "F", "CM", 1), MevaSacrifice("E", "F", "P", 1)),
                            lambda key, bound: 1)
        self.assertEqual((mixed.losses, mixed.points, mixed.population, mixed.mining),
                         ((("F", 2),), (("E", 20),), 1, 0))
        self.assertEqual(tuple((d.key[3], d.bound, d.value) for d in mixed.draws), (("effets-meva/1", 2, 1),))

    def test_d35_without_places_everything_engaged_is_lost_for_nothing(self):
        pick = Mock(side_effect=AssertionError("aucune place, aucun tirage"))
        award = settle_meva("jeu", 8, "M", 0, CONCURRENT, pick)
        self.assertEqual(award.losses, (("F45", 2), ("F50", 4), ("F75", 3)))
        self.assertEqual((award.points, award.population, award.mining, award.draws),
                         ((("E1", 0), ("E2", 0)), 0, 0, ()))

    def test_validates_before_draws(self):
        draw = Mock(side_effect=AssertionError("aucun tirage sur une entrée invalide"))
        for available, sacrifices, error in (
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


class SharedExplorationCountTests(TestCase):
    def test_d31_quota_counts_old_observations_but_applies_new_ones_after_meva(self):
        sacrifices = (MevaSacrifice("A", "F1", "CM", 1), MevaSacrifice("B", "F2", "P", 1))
        pick = Mock(return_value=1)
        # Cinq MEVA réelles et deux premières observations ont déjà alimenté E.
        result = settle_meva_from_exploration_count("jeu", 8, "M", 5 + 2, sacrifices, pick)
        award = result.award
        self.assertEqual(award.losses, (("F1", 1), ("F2", 1)))
        self.assertEqual(award.points, (("A", 10), ("B", 10)))
        self.assertEqual((award.population, award.mining, result.count_after_meva), (1, 0, 8))
        pick.assert_called_once_with(("jeu", 8, "12", "effets-meva/1", "M", 0), 2)

        here = frozenset({"M"})
        observations = settle_exploration(
            {"M": result.count_after_meva},
            {player: ExplorationFacts(ExplorationMemory(here), here, here) for player in ("A", "B")},
        )
        self.assertEqual(tuple((entry.player, entry.observation_points) for entry in observations.players),
                         (("A", 0), ("B", 0)))
        self.assertEqual(observations.next_counts, (("M", 10),))
        previous = dict(observations.next_counts)["M"]
        no_draw = Mock(side_effect=AssertionError("aucune place, aucun tirage"))
        full = settle_meva_from_exploration_count("jeu", 9, "M", previous, sacrifices, no_draw)
        self.assertEqual((full.award.losses, full.award.points, full.count_after_meva),
                         ((("F1", 1), ("F2", 1)), (("A", 0), ("B", 0)), 10))
        next_meva = settle_meva_from_exploration_count("jeu", 9, "M", previous, (), no_draw)
        self.assertEqual(next_meva.count_after_meva, 10)
        self.assertEqual(next_meva.award.losses, ())
        no_draw.assert_not_called()

    def test_d31_counts_only_effective_meva_and_never_clamps_the_raw_counter(self):
        no_draw = Mock(side_effect=AssertionError("aucun effet aléatoire"))
        one = (MevaSacrifice("A", "F1", "P", 1),)
        result = settle_meva_from_exploration_count("jeu", 8, "M", 2, one, no_draw)
        self.assertEqual((result.count_after_meva, result.award.population, result.award.points),
                         (3, 1, (("A", 20),)))
        here = frozenset({"M"})
        observed = settle_exploration({"M": result.count_after_meva}, {
            "B": ExplorationFacts(ExplorationMemory(here), here, here),
        })
        # NBL-D30 lit le compteur après la MEVA : 10 points, pas les 20 qu'aurait donnés E=2.
        self.assertEqual(observed.players[0].observation_points, 10)
        self.assertEqual(observed.next_counts, (("M", 4),))
        for previous in (0, 8, 10):
            with self.subTest(previous=previous):
                untouched = settle_meva_from_exploration_count("jeu", 8, "M", previous, (), no_draw)
                self.assertEqual(untouched.count_after_meva, previous)
                self.assertEqual((untouched.award.population, untouched.award.mining), (0, 0))
        for invalid in (-1, True, 1.0, "7", None):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "compteur_exploration_invalide"):
                settle_meva_from_exploration_count("jeu", 8, "M", invalid, (), no_draw)
        no_draw.assert_not_called()
