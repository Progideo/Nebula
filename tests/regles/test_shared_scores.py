"""Les points partagés entre plusieurs joueurs : Marchands et Explorateurs (NBL-D05, NBL-D32, NBL-D34)."""

from types import MappingProxyType
from unittest import TestCase
from unittest.mock import Mock

from nebula.regles.score_split import SplitContext
from nebula.regles.shared_scores import (
    StartingWorldPotential, explorer_points, merchant_points, settle_starting_world_potential,
)
from nebula.regles.state import Fleet, World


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
        even = explorer_points(self.e, 300, ("B", "A"))
        self.assertEqual((even.points.points, even.remaining), ((("A", 200), ("B", 200)), 0))
        limited = explorer_points(self.e, 700, ("A", "B"))
        self.assertEqual((limited.points.points, limited.remaining), ((("A", 300), ("B", 300)), 200))
        unvisited = explorer_points(self.e, 300, ())
        self.assertEqual((unvisited.points.points, unvisited.remaining), ((), 400))
        self.draw.assert_not_called()

    def test_d32_parts_egales_sans_tirage_et_reste_au_monde(self):
        odd = explorer_points(self.e, 301, ("A", "B"))
        self.assertEqual((odd.points.points, odd.remaining, odd.points.draws), ((("A", 200), ("B", 200)), 1, ()))
        three = explorer_points(self.e, 300, ("C", "A", "B"))
        self.assertEqual((three.points.points, three.remaining), ((("A", 133), ("B", 133), ("C", 133)), 1))
        capped = explorer_points(self.e, 1000, ("C", "A", "B"))
        self.assertEqual((capped.points.points, capped.remaining), ((("A", 300), ("B", 300), ("C", 300)), 200))
        with self.assertRaisesRegex(ValueError, "explorateurs"):
            explorer_points(self.e, 10, ("A", "A"))
        with self.assertRaisesRegex(ValueError, "contexte_pe_invalide"):
            explorer_points(SplitContext("jeu", 8, "mise_au_point", "exploration", " "), 10, ("A",))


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
        awards = settle_starting_world_potential(
            "jeu", 8, starts, explorers, worlds=iter(worlds), fleets=iter(fleets),
        )
        self.assertEqual([(key, award.points.points, award.remaining) for key, award in awards], [
            ("W", (), 100), ("X", (("A", 200), ("B", 200)), 0),
            ("Y", (("B", 300), ("C", 300)), 200),
        ])
        opening = {
            key: StartingWorldPotential(starts[key].initial_owner, award.remaining) for key, award in awards
        }
        next_awards = settle_starting_world_potential(
            "jeu", 9, opening, explorers, worlds=worlds, fleets=(fleets[0], fleets[5]),
        )
        self.assertEqual([(key, award.points.points, award.remaining) for key, award in next_awards], [
            ("W", (), 200), ("X", (("A", 100),), 0), ("Y", (("B", 300),), 0),
        ])
        self.assertEqual((starts["Y"].previous_pe, starts["X"].previous_pe), (700, 300))

    def test_d32_equal_shares_do_not_depend_on_input_order(self):
        starts = {"Z": StartingWorldPotential("C", 0), "M": StartingWorldPotential("C", 301)}
        worlds = (site("M", "C"), site("Z", "C"))
        fleets = (Fleet("second", "B", "M", 0, 1, 0), Fleet("premier", "A", "M", 1, 0, 0))
        explorers = frozenset({"B", "A"})
        awards = settle_starting_world_potential("jeu", 8, starts, explorers, worlds=worlds, fleets=fleets)
        points = awards[0][1]
        self.assertEqual((points.points.points, points.remaining, points.points.draws),
                         ((("A", 200), ("B", 200)), 1, ()))
        replayed = settle_starting_world_potential(
            "jeu", 8, dict(reversed(tuple(starts.items()))), explorers,
            worlds=reversed(worlds), fleets=reversed(fleets),
        )
        self.assertEqual(replayed, awards)

    def test_d34_transferred_start_keeps_its_potential_and_excludes_only_the_initial_holder(self):
        # Le départ de A, capturé par B, garde son PE. B et C se partagent 300.
        starts = {"D": StartingWorldPotential("A", 200)}
        fleets = (Fleet("FA", "A", "D", 1, 0, 0), Fleet("FB", "B", "D", 1, 0, 0), Fleet("FC", "C", "D", 0, 1, 0))
        for owner in ("B", None, "A"):
            with self.subTest(owner=owner):
                awards = settle_starting_world_potential(
                    "jeu", 6, starts, frozenset({"A", "B", "C"}), worlds=(site("D", owner),), fleets=fleets,
                )
                self.assertEqual([(key, a.points.points, a.remaining) for key, a in awards],
                                 [("D", (("B", 150), ("C", 150)), 0)])

    def test_invalid_departures_are_refused(self):
        potential = StartingWorldPotential("C", 301)
        starts = {"M": potential, "Y": potential}
        fleets = (Fleet("A", "A", "M", 1, 0, 0), Fleet("B", "B", "M", 1, 0, 0))
        for world, error in (
            (site("Y", "C", kind="trou_noir"), "monde_depart_pe_invalide"),
            (site("M", "C"), "monde_depart_pe_invalide"),
            (site("autre", "C"), "monde_depart_pe_absent"),
        ):
            with self.subTest(world=world), self.assertRaisesRegex(ValueError, error):
                settle_starting_world_potential(
                    "jeu", 8, starts, frozenset({"A", "B"}), worlds=(site("M", "C"), world),
                    fleets=fleets,
                )
