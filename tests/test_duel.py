"""Vérification numérique R02 VII.1.2–3, T06 et A7."""

from fractions import Fraction
from unittest import TestCase

from nebula.duel import Attempt, Fire, NavalForce, resolve_duel, triggered_counterfires


class CombatDuel(TestCase):
    def test_exemple_exact_r02_et_simultaneite(self):
        a = NavalForce(18, 0, 0, 67, 90, 1)
        b = NavalForce(4, 13, 12, 55, 100, 2)
        duel = resolve_duel(a, b)
        self.assertEqual((duel.at_a.hit, duel.at_a.vc_lost, duel.a.vc), (7, 7, 11))
        self.assertEqual((duel.at_b.hit, duel.at_b.vc_lost, duel.at_b.vt_lost, duel.b.vt, duel.b.cargo),
                         (13, 4, 11, 2, 4))
        self.assertEqual(duel.at_b.defence, Fraction(917, 850))
        swapped = resolve_duel(b, a)
        self.assertEqual((swapped.a, swapped.b), (duel.b, duel.a))

    def test_limite_plafond_et_flotte_vide(self):
        full = NavalForce(4, 4, 3, 50, 100, 1)
        empty = NavalForce(0, 0, 0, 50, 100, 1)
        self.assertEqual(resolve_duel(empty, full).b, full)
        self.assertEqual(resolve_duel(empty, full).a, empty)
        huge = NavalForce(100, 0, 0, 50, 100, 1)
        gone = resolve_duel(huge, full).at_b
        self.assertEqual((gone.vc_lost, gone.vt_lost, gone.cargo_lost), (4, 4, 3))

    def test_riposte_aucune_cascade_et_largage_ne_declenche_pas(self):
        replies = (
            Attempt("A attend B", "A", "B", Fire.CONDITIONAL),
            Attempt("B attend A", "B", "A", Fire.CONDITIONAL),
            Attempt("C attend A", "C", "A", Fire.CONDITIONAL),
        )
        self.assertEqual(triggered_counterfires(replies, {"C": ("B",)}), ())
        with_bomb = (*replies, Attempt("B largue", "B", "A", Fire.BOMB))
        self.assertEqual(triggered_counterfires(with_bomb, {"C": ("B",)}), ())
        with_robots = (*replies, Attempt("B robots", "B", "D", Fire.ROBOTS))
        self.assertEqual(triggered_counterfires(with_robots, {"A": ("D",), "C": ("A",)}), ("A attend B",))
        with_fire = (*replies, Attempt("B tire", "B", "A", Fire.DIRECT))
        self.assertEqual(triggered_counterfires(tuple(reversed(with_fire)), {}), ("A attend B",))
