"""R02 VI.6–VI.6.1 pp. 32–33 et révision de septembre 1999 pour le plancher."""

from dataclasses import FrozenInstanceError, replace
from unittest import TestCase

from nebula.coloniser import Fleet, NamedWorld, World
from nebula.exploration import Discovery, ExplorationMemory, discover, exploration_presence, observation_points


P = "Explorateur A"
OTHER = "Joueur B"


def site(ident, *, owner=None, vi=0, vp=0, kind="ordinaire"):
    return World(ident, (), (0, 0), owner, 1, 1, 0, 0, 0, vp, vi, kind=kind)


class ExplorationDiscoveryTests(TestCase):
    def test_seuls_les_vaisseaux_propres_ou_les_protections_d_un_monde_propre_comptent(self):
        worlds = (
            site("vc", owner=OTHER), site("vt"), site("vi", owner=P, vi=1),
            NamedWorld("vp", (), (0, 0), P, 1, 1, 0, 0, 0, 1, name="Monde nommé"),
            site("possession", owner=P), site("vide", owner=P),
            site("protections-adverses", owner=OTHER, vi=2, vp=1),
            site("adverse"), site("neutre"), site("trou", kind="trou_noir"),
        )
        fleets = (
            Fleet("commerçant", P, "vc", 1, 0, 0, peaceful=True),
            Fleet("transport", P, "vt", 0, 1, 0, peaceful=False),
            Fleet("second-transport", P, "vt", 0, 1, 0),
            Fleet("enveloppe", P, "vide", 0, 0, 0),
            Fleet("enveloppe-adverse", P, "protections-adverses", 0, 0, 0),
            Fleet("flotte-adverse", OTHER, "adverse", 1, 0, 0),
            Fleet("flotte-neutre", None, "neutre", 1, 0, 0),
            # Même si une source mentionnait une flotte sur un trou, celui-ci
            # est exclu de la présence exploratoire.
            Fleet("sonde-hors-monde", P, "trou", 1, 0, 0),
        )
        expected = frozenset({"vc", "vt", "vi", "vp"})
        self.assertEqual(exploration_presence(P, worlds, fleets), expected)
        self.assertEqual(exploration_presence(P, reversed(worlds), reversed(fleets)), expected)
        self.assertEqual(exploration_presence(OTHER, worlds, fleets), frozenset({"protections-adverses", "adverse"}))
        self.assertEqual(exploration_presence(P, (), ()), frozenset())
        for invalid in (None, "", " ", 0):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "joueur_exploration_invalide"):
                exploration_presence(invalid, worlds, fleets)

    def test_sondage_transit_et_trou_localisent_sans_presence_finale(self):
        worlds = tuple(site(ident) for ident in ("départ", "transit", "arrivée", "sonde")) + (
            site("trou", kind="trou_noir"),
        )
        departure = Fleet("flotte-mobile", P, "départ", 1, 0, 0)
        transit = replace(departure, world="transit")
        arrival = replace(departure, world="arrivée")
        prior = ExplorationMemory(localized=frozenset({"départ"}), observed=frozenset({"départ"}))
        mentioned = frozenset({"départ", transit.world, arrival.world, "sonde", "trou"})
        here = exploration_presence(P, worlds, (arrival,))
        self.assertEqual(here, frozenset({"arrivée"}))

        result = discover(prior, mentioned, here)
        self.assertEqual(result, Discovery(
            ExplorationMemory(mentioned, frozenset({"départ", "arrivée"})),
            frozenset({"transit", "arrivée", "sonde", "trou"}),
            frozenset({"arrivée"}),
        ))
        self.assertEqual(result.localization_points, 80)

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
