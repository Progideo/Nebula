"""Le compteur d'avant les observations est commun au lot du tour (NBL-D30)."""

from itertools import permutations
from types import MappingProxyType
from unittest import TestCase

from nebula.regles.exploration import ExplorationMemory, ObservationAward, award_simultaneous_observations, discover


class SimultaneousExplorationTests(TestCase):
    def test_deux_premieres_observations_se_referent_au_meme_compteur(self):
        here = frozenset({"M"})
        award = award_simultaneous_observations({"M": 0}, {"B": here, "A": here})
        self.assertEqual(award, ObservationAward((("A", 40), ("B", 40)), (("M", 2),)))

    def test_compteurs_independants_et_augmentation_meme_quand_le_score_est_nul(self):
        counts = {"Zénith": 4, "M2": 2, "M1": 1, "inobservé": 42}
        observers = {
            "C": frozenset({"Zénith", "M2"}),
            "B": frozenset({"M1"}),
            "E": frozenset(),
            "D": frozenset({"Zénith"}),
            "A": frozenset({"M1", "M2", "Zénith"}),
        }
        before = (tuple(counts.items()), tuple(observers.items()))
        result = award_simultaneous_observations(counts, observers)
        self.assertEqual(result, ObservationAward(
            (("A", 50), ("B", 30), ("C", 20), ("D", 0), ("E", 0)),
            (("M1", 2), ("M2", 2), ("Zénith", 3)),
        ))
        self.assertEqual((tuple(counts.items()), tuple(observers.items())), before)

        # Tous les arrivants reçoivent la valeur de départ, même si la somme
        # des incréments emporte le compteur au-delà du seuil de zéro point.
        for count, points in ((3, 10), (4, 0), (12, 0)):
            with self.subTest(count=count):
                identifiers = tuple("ABCDEFGH")
                many = {name: frozenset({"M"}) for name in reversed(identifiers)}
                expected = ObservationAward(tuple((name, points) for name in identifiers), (("M", 8),))
                self.assertEqual(award_simultaneous_observations({"M": count}, many), expected)

    def test_permutations_stables_et_mappings_en_lecture_seule(self):
        worlds = (("M1", 0), ("M2", 1), ("M3", 4))
        observers = (("B", frozenset({"M2", "M1"})), ("A", frozenset({"M3", "M1"})), ("C", frozenset()))
        expected = ObservationAward((("A", 40), ("B", 70), ("C", 0)), (("M1", 2), ("M2", 1), ("M3", 1)))
        for world_order in permutations(worlds):
            for observer_order in permutations(observers):
                self.assertEqual(award_simultaneous_observations(
                    MappingProxyType(dict(world_order)), MappingProxyType(dict(observer_order)),
                ), expected)
        self.assertEqual(award_simultaneous_observations({}, {"A": frozenset()}), ObservationAward((("A", 0),), ()))
        self.assertEqual(award_simultaneous_observations({"M": 7}, {}), ObservationAward((), ()))

    def test_le_prochain_tour_se_fonde_sur_le_nouveau_compteur_et_ignorera_les_repetitions(self):
        here = frozenset({"M"})
        earlier_location = ExplorationMemory(localized=here)
        first = {
            "A": discover(earlier_location, here, here),
            "B": discover(ExplorationMemory(), here, here),
        }
        self.assertEqual(first["A"].localized, frozenset())
        self.assertEqual(first["A"].observed, here)
        simultaneous = award_simultaneous_observations({"M": 0}, {p: d.observed for p, d in first.items()})
        self.assertEqual(simultaneous, ObservationAward((("A", 40), ("B", 40)), (("M", 2),)))

        second = {p: discover(d.memory, here, here).observed for p, d in first.items()}
        second["C"] = discover(ExplorationMemory(), here, here).observed
        self.assertEqual(second, {"A": frozenset(), "B": frozenset(), "C": here})
        self.assertEqual(
            award_simultaneous_observations(dict(simultaneous.increments), second),
            ObservationAward((("A", 0), ("B", 0), ("C", 20)), (("M", 1),)),
        )

    def test_monde_observe_oblige_a_fournir_le_compteur_meme_s_il_vaut_zero(self):
        observations = {"A": frozenset({"M"})}
        for counts in ({}, {"autre": 0}):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                award_simultaneous_observations(counts, observations)
        self.assertEqual(
            award_simultaneous_observations({"M": 0}, observations),
            ObservationAward((("A", 40),), (("M", 1),)),
        )

    def test_refuse_les_donnees_incoherentes_meme_sans_observation_du_monde(self):
        for invalid in (None, (), [("M", 0)], {"M": -1}, {"M": True}, {"M": 2.0}, {"M": "2"},
                        {"M": None}, {"": 0}, {" ": 0}, {1: 0}):
            with self.subTest(counts=invalid), self.assertRaises(ValueError):
                award_simultaneous_observations(invalid, {})
        for invalid in (None, [("A", frozenset())], {"": frozenset()}, {" ": frozenset()}, {1: frozenset()},
                        {"A": {"M"}}, {"A": ("M",)}, {"A": None}, {"A": frozenset({1})}, {"A": frozenset({" "})}):
            with self.subTest(observations=invalid), self.assertRaises(ValueError):
                award_simultaneous_observations({"M": 0}, invalid)
