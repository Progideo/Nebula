"""T09 : exemples calculables de scores partagés sur données déjà éligibles."""

from unittest import TestCase
from unittest.mock import Mock

from nebula.score_split import SplitContext
from nebula.shared_scores import explorer_points, merchant_points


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
