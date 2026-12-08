"""T09 : exemples calculables de scores partagés sur données déjà éligibles."""

from types import MappingProxyType
from unittest import TestCase
from unittest.mock import Mock

from nebula.coloniser import Fleet, World
from nebula.score_split import SplitContext
from nebula.shared_scores import (
    StartingWorldPotential, explorer_points, merchant_points, settle_starting_world_potential,
)


class SharedScores(TestCase):
    def setUp(self):
        self.m = SplitContext("jeu", 8, "mise_au_point", "livraisons", "M")
        self.e = SplitContext("jeu", 8, "mise_au_point", "exploration", "E")
        self.draw = Mock(side_effect=AssertionError("tirage inutile"))

    def test_marchands_60_30_sur_30_industries(self):
        result = merchant_points(self.m, 30, {"B": 30, "A": 60}, self.draw)
        self.assertEqual(result.points, (("A", 280), ("B", 140)))
        self.assertEqual(result.draws, ())
        self.assertEqual(merchant_points(self.m, 0, {"A": 40}, self.draw).points, (("A", 0),))
        self.draw.assert_not_called()

    def test_explorateurs_400_200_chacun_et_limite_300(self):
        even = explorer_points(self.e, 300, ("B", "A"), self.draw)
        self.assertEqual((even.points.points, even.remaining), ((("A", 200), ("B", 200)), 0))
        limited = explorer_points(self.e, 700, ("A", "B"), self.draw)
        self.assertEqual((limited.points.points, limited.remaining), ((("A", 300), ("B", 300)), 200))
        unvisited = explorer_points(self.e, 300, (), self.draw)
        self.assertEqual((unvisited.points.points, unvisited.remaining), ((), 400))
        self.draw.assert_not_called()

    def test_egalite_fractionnaire_nbl_d05_dans_un_barreme(self):
        odd = explorer_points(self.e, 301, ("A", "B"), lambda key, bound: 0)
        self.assertEqual(odd.points.points, (("A", 201), ("B", 200)))
        self.assertEqual(odd.remaining, 0)
        self.assertEqual(tuple((d.bound, d.value) for d in odd.points.draws), ((2, 0),))
        with self.assertRaisesRegex(ValueError, "explorateurs"):
            explorer_points(self.e, 10, ("A", "A"), self.draw)


def site(ident, owner, *, kind="ordinaire"):
    return World(ident, (), (0, 0), owner, 1, 1, 0, 0, 0, vp=1, kind=kind)


class StartingWorldPotentialTests(TestCase):
    def test_final_orbits_credit_each_start_and_never_reward_its_owner_or_a_third_party(self):
        worlds = (site("Y", "A"), site("X", "Z"), site("W", "Q"), site("autre", "Q"))
        fleets = (
            Fleet("A1", "A", "X", 0, 1, 0), Fleet("A2", "A", "X", 1, 0, 0),
            Fleet("B1", "B", "X", 1, 0, 0), Fleet("C1", "C", "X", 0, 0, 0),
            Fleet("A3", "A", "Y", 1, 0, 0), Fleet("B2", "B", "Y", 1, 0, 0),
            Fleet("C2", "C", "Y", 0, 1, 0), Fleet("C3", "C", "autre", 1, 0, 0),
            Fleet("tiers", "T", "X", 1, 0, 0), Fleet("neutre", None, "X", 1, 0, 0),
        )
        starts = MappingProxyType({
            "Y": StartingWorldPotential("A", 700),
            "X": StartingWorldPotential("Z", 300),
            "W": StartingWorldPotential("Q", 0),
        })
        explorers = frozenset({"A", "B", "C", "Q"})
        draw = Mock(side_effect=AssertionError("aucun reste à départager"))
        awards = settle_starting_world_potential(
            "jeu", 8, starts, explorers, worlds=iter(worlds), fleets=iter(fleets), draw=draw,
        )
        self.assertEqual([(key, award.points.points, award.remaining) for key, award in awards], [
            ("W", (), 100), ("X", (("A", 200), ("B", 200)), 0),
            ("Y", (("B", 300), ("C", 300)), 200),
        ])
        opening = {
            key: StartingWorldPotential(starts[key].initial_owner, award.remaining) for key, award in awards
        }
        next_awards = settle_starting_world_potential(
            "jeu", 9, opening, explorers, worlds=worlds, fleets=(fleets[0], fleets[5]), draw=draw,
        )
        self.assertEqual([(key, award.points.points, award.remaining) for key, award in next_awards], [
            ("W", (), 200), ("X", (("A", 100),), 0), ("Y", (("B", 300),), 0),
        ])
        self.assertEqual((starts["Y"].previous_pe, starts["X"].previous_pe), (700, 300))
        draw.assert_not_called()

    def test_d05_replays_the_indivisible_point_on_the_same_world_regardless_of_input_order(self):
        starts = {"Z": StartingWorldPotential("C", 0), "M": StartingWorldPotential("C", 301)}
        worlds = (site("M", "C"), site("Z", "C"))
        fleets = (Fleet("second", "B", "M", 0, 1, 0), Fleet("premier", "A", "M", 1, 0, 0))
        explorers = frozenset({"B", "A"})
        draw = Mock(return_value=1)
        awards = settle_starting_world_potential("jeu", 8, starts, explorers, worlds=worlds, fleets=fleets, draw=draw)
        points = awards[0][1]
        self.assertEqual((points.points.points, points.remaining), ((("A", 200), ("B", 201)), 0))
        key = ("jeu", 8, "mise_au_point", "prorata-plus-forts-restes/1/potentiel_exploration", "M", 0)
        draw.assert_called_once_with(key, 2)
        recorded = {(record.key, record.bound): record.value for record in points.points.draws}
        self.assertEqual(recorded, {(key, 2): 1})
        replayed = settle_starting_world_potential(
            "jeu", 8, dict(reversed(tuple(starts.items()))), explorers,
            worlds=reversed(worlds), fleets=reversed(fleets), draw=lambda key, bound: recorded[(key, bound)],
        )
        self.assertEqual(replayed, awards)

    def test_invalid_or_transferred_departures_fail_before_consuming_a_draw(self):
        potential = StartingWorldPotential("C", 301)
        draw = Mock(side_effect=AssertionError("ne pas produire un bilan partiel"))
        starts = {"M": potential, "Y": potential}
        fleets = (Fleet("A", "A", "M", 1, 0, 0), Fleet("B", "B", "M", 1, 0, 0))
        for world, error in (
            (site("Y", "A"), "proprietaire_depart_pe_hors_perimetre"),
            (site("Y", None), "proprietaire_depart_pe_hors_perimetre"),
            (site("Y", "C", kind="trou_noir"), "monde_depart_pe_invalide"),
            (site("M", "C"), "monde_depart_pe_invalide"),
            (site("autre", "C"), "monde_depart_pe_absent"),
        ):
            with self.subTest(world=world), self.assertRaisesRegex(ValueError, error):
                settle_starting_world_potential(
                    "jeu", 8, starts, frozenset({"A", "B"}), worlds=(site("M", "C"), world),
                    fleets=fleets, draw=draw,
                )
        draw.assert_not_called()
