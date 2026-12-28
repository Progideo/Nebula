"""Les points de découverte d'un monde et leur plancher (R02 § VI.6 et VI.6.1 pp. 32–33)."""

from dataclasses import FrozenInstanceError
from unittest import TestCase

from nebula.regles.exploration import Discovery, ExplorationMemory, discover, observation_points
from nebula.regles.state import World


P = "Explorateur A"
OTHER = "Joueur B"


def site(ident, *, owner=None, vi=0, vp=0, kind="ordinaire"):
    return World(ident, (), (0, 0), owner, 1, 1, 0, 0, 0, vp, vi, kind=kind)


class ExplorationDiscoveryTests(TestCase):


    def test_memoire_persistante_une_localisation_et_une_observation_par_monde(self):
        initial = ExplorationMemory()
        first = discover(initial, frozenset({"loin", "orbite"}), frozenset({"orbite"}))
        self.assertEqual(first.localized, frozenset({"loin", "orbite"}))
        self.assertEqual(first.observed, frozenset({"orbite"}))
        self.assertEqual(first.localization_points, 40)
        self.assertEqual(initial, ExplorationMemory(frozenset(), frozenset()))
        with self.assertRaises(FrozenInstanceError):
            initial.localized = first.localized

        second = discover(first.memory, frozenset({"loin"}), frozenset({"loin"}))
        self.assertEqual(second.localized, frozenset())
        self.assertEqual(second.observed, frozenset({"loin"}))
        self.assertEqual(second.localization_points, 0)
        self.assertEqual(second.memory, ExplorationMemory(frozenset({"loin", "orbite"}), frozenset({"loin", "orbite"})))
        self.assertEqual(first.memory.observed, frozenset({"orbite"}))

        absent = discover(second.memory, frozenset(), frozenset())
        self.assertEqual(absent, Discovery(second.memory, frozenset(), frozenset()))
        repeated = discover(absent.memory, frozenset({"loin", "orbite"}), frozenset({"orbite"}))
        self.assertEqual(repeated, Discovery(second.memory, frozenset(), frozenset()))
        self.assertEqual(repeated.localization_points, 0)

    def test_refuse_une_presence_qui_n_est_pas_mentionnee_a_ce_tour(self):
        prior = ExplorationMemory(frozenset({"ancien"}))
        for absent in ("ancien", "jamais-vu"):
            with self.subTest(absent=absent), self.assertRaises(ValueError):
                discover(prior, frozenset({"autre"}), frozenset({absent}))

    def test_refuse_une_memoire_ou_des_identifiants_invalides(self):
        with self.assertRaises(ValueError):
            ExplorationMemory(localized=frozenset({"M1"}), observed=frozenset({"M2"}))
        for invalid in ({"M1"}, ("M1",), frozenset({2}), frozenset({""}), frozenset({" "}), None):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    ExplorationMemory(localized=invalid)
                with self.assertRaises(ValueError):
                    ExplorationMemory(localized=frozenset({"M1"}), observed=invalid)
                with self.assertRaises(ValueError):
                    discover(ExplorationMemory(), invalid, frozenset())
                with self.assertRaises(ValueError):
                    discover(ExplorationMemory(), frozenset(), invalid)
        with self.assertRaises(ValueError):
            discover(None, frozenset(), frozenset())

    def test_points_d_observation_selon_le_compteur_anterieur_avec_plancher(self):
        for count, points in ((0, 40), (1, 30), (2, 20), (3, 10), (4, 0), (5, 0), (8, 0), (100, 0)):
            with self.subTest(count=count):
                self.assertEqual(observation_points(count), points)
        for invalid in (-1, True, False, 2.0, "2", None):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                observation_points(invalid)
