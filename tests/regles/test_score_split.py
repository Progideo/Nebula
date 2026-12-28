"""Le partage d'un total de points entre plusieurs joueurs (NBL-D05)."""

from unittest import TestCase
from unittest.mock import Mock

from nebula.regles.result import Draw
from nebula.regles.score_split import ScoreSplitError, SplitContext, split_points


class Prorata(TestCase):
    context = SplitContext("partie", 7, "12", "meva", "monde-8")

    def test_exemple_120_fractionnaire_et_total_conserve(self):
        draw = Mock(side_effect=AssertionError("aucun aléa"))
        result = split_points(self.context, 120, {"A": 4, "B": 5}, draw)
        self.assertEqual(result.points, (("A", 53), ("B", 67)))
        self.assertEqual(result.draws, ())
        draw.assert_not_called()

    def test_egalite_sur_le_dernier_point_rejouable_et_independante_de_l_ordre(self):
        key = ("partie", 7, "12", "prorata-plus-forts-restes/1/meva", "monde-8", 0)
        a = split_points(self.context, 1, {"A": 1, "B": 1}, lambda k, n: 1)
        b = split_points(self.context, 1, {"B": 1, "A": 1}, lambda k, n: 1)
        self.assertEqual(a, b)
        self.assertEqual(a.points, (("A", 0), ("B", 1)))
        self.assertEqual(a.draws, (Draw(key, 2, 1),))

    def test_seuls_les_restes_a_egalite_pour_le_point_tirent(self):
        draw = Mock(side_effect=AssertionError("aucun aléa"))
        r = split_points(self.context, 8, {"Y": 2, "X": 2, "Z": 1, "Q": 0}, draw)
        # 3.2, 3.2, 1.6; seuls les plus grands restes admissibles comptent.
        self.assertEqual(r.points, (("Q", 0), ("X", 3), ("Y", 3), ("Z", 2)))
        draw.assert_not_called()
        r = split_points(self.context, 2, {"A": 1, "B": 1, "C": 2}, lambda k, n: 0)
        self.assertEqual(r.points, (("A", 1), ("B", 0), ("C", 1)))
        self.assertEqual(tuple(d.bound for d in r.draws), (2,))

    def test_egalite_entierement_couverte_ou_total_nul_ne_tire_pas(self):
        draw = Mock(side_effect=AssertionError("aucun aléa"))
        r = split_points(self.context, 200, {"A": 1, "B": 1}, draw)
        self.assertEqual(r.points, (("A", 100), ("B", 100)))
        self.assertEqual(split_points(self.context, 0, {"A": 0}, draw).points, (("A", 0),))
        draw.assert_not_called()

    def test_plusieurs_points_a_distribuer_sans_remise(self):
        r = split_points(self.context, 2, {"A": 1, "B": 1, "C": 1}, lambda k, n: n-1)
        self.assertEqual(r.points, (("A", 0), ("B", 1), ("C", 1)))
        self.assertEqual(tuple((d.key[-1], d.bound, d.value) for d in r.draws),
                         ((0, 3, 2), (1, 2, 1)))

    def test_rejette_partage_invalide_ou_tirage_absent_ou_hors_bornes(self):
        for total, weights in ((-1, {"A": 1}), (3, {"A": 0}), (3, {"A": True})):
            with self.assertRaises(ScoreSplitError):
                split_points(self.context, total, weights, lambda k, n: 0)
        with self.assertRaisesRegex(ScoreSplitError, "tirage_hors_borne"):
            split_points(self.context, 1, {"A": 1, "B": 1}, lambda k, n: 2)
        with self.assertRaisesRegex(ScoreSplitError, "tirage_manquant"):
            split_points(self.context, 1, {"A": 1, "B": 1}, lambda k, n: {}[k])
