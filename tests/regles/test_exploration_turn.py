"""Le bilan d'exploration de fin de tour (R02 § VI.6, VI.6.1 et VIII.1 ; NBL-D30)."""

from types import MappingProxyType
from unittest import TestCase

from nebula.regles.exploration import (
    ExplorationFacts, ExplorationInput, ExplorationMemory, settle_exploration, settle_exploration_from_final_state,
)
from nebula.regles.state import Fleet, World


def ids(*identifiers):
    return frozenset(identifiers)


class ExplorationTurnTests(TestCase):
    def test_joint_discovery_reads_one_counter_and_keeps_distinct_score_components(self):
        counts = MappingProxyType({"M": 0, "inchangé": 7})
        facts = MappingProxyType({
            "B": ExplorationFacts(ExplorationMemory(), ids("M", "lointain"), ids("M")),
            "A": ExplorationFacts(ExplorationMemory(localized=ids("M")), ids("M"), ids("M")),
        })
        report = settle_exploration(counts, facts)
        a, b = report.players
        self.assertEqual((a.player, a.discovery.localization_points, a.observation_points), ("A", 0, 40))
        self.assertEqual((b.player, b.discovery.localization_points, b.observation_points), ("B", 40, 40))
        self.assertEqual(report.next_counts, (("M", 2), ("inchangé", 7)))
        self.assertEqual(dict(counts), {"M": 0, "inchangé": 7})
        self.assertEqual(facts["A"].memory.observed, ids())
        self.assertEqual(facts["B"].memory.localized, ids())
        self.assertEqual(report, settle_exploration(dict(reversed(tuple(counts.items()))),
                                                   dict(reversed(tuple(facts.items())))))

    def test_next_turn_never_recounts_old_discoveries_and_zero_points_still_increment(self):
        earlier = settle_exploration({"M": 3}, {
            "A": ExplorationFacts(ExplorationMemory(), ids("M"), ids("M")),
        })
        later = settle_exploration(dict(earlier.next_counts), {
            "A": ExplorationFacts(earlier.players[0].discovery.memory, ids("M"), ids("M")),
            "B": ExplorationFacts(ExplorationMemory(), ids("M"), ids("M")),
        })
        self.assertEqual(earlier.players[0].observation_points, 10)
        self.assertEqual(later.players[0].discovery.observed, ids())
        self.assertEqual(later.players[0].discovery.localization_points, 0)
        self.assertEqual(later.players[1].observation_points, 0)
        self.assertEqual(later.players[1].discovery.memory.observed, ids("M"))
        self.assertEqual(later.next_counts, (("M", 5),))

    def test_localization_without_presence_does_not_require_a_counter(self):
        result = settle_exploration({}, {
            "A": ExplorationFacts(ExplorationMemory(), ids("mention"), ids()),
        })
        self.assertEqual(result.players[0].discovery.localization_points, 20)
        self.assertEqual(result.players[0].observation_points, 0)
        self.assertEqual(result.next_counts, ())
        self.assertEqual(settle_exploration({"M": 6}, {}).next_counts, (("M", 6),))

    def test_rejects_inconsistent_or_unfiltered_facts_before_returning_a_bilan(self):
        empty = ExplorationMemory()
        for counts, facts, error in (
            ({}, None, "faits_exploration_invalides"),
            ({}, {"A": (empty, ids(), ids())}, "faits_exploration_invalides"),
            ({}, {" ": ExplorationFacts(empty, ids(), ids())}, "identifiants_exploration_invalides"),
            ({}, {"A": ExplorationFacts(empty, ids(), ids("M"))}, "presence_sans_localisation_publiable"),
            ({}, {"A": ExplorationFacts(empty, ids("M"), ids("M"))}, "compteur_exploration_absent"),
            ({"M": False}, {}, "compteur_exploration_invalide"),
        ):
            with self.subTest(counts=counts, facts=facts), self.assertRaisesRegex(ValueError, error):
                settle_exploration(counts, facts)


class ExplorationFinalStateTests(TestCase):
    @staticmethod
    def world(ident, owner=None, *, vi=0, vp=0, kind="ordinaire"):
        return World(ident, (), (0, 0), owner, 1, 1, 0, 0, 0, vp, vi, kind=kind)

    def test_same_final_world_awards_two_explorers_without_other_players_facts(self):
        worlds = (
            self.world("M", "A", vi=1),
            self.world("vide", "A"),
            self.world("transit"),
            self.world("BH", kind="trou_noir"),
            self.world("masqué", "C", vp=2),
        )
        fleets = (
            Fleet("B1", "B", "M", 0, 1, 0), Fleet("B2", "B", "M", 1, 0, 0),
            Fleet("enveloppe", "A", "vide", 0, 0, 0),
            Fleet("hors-monde", "B", "BH", 1, 0, 0),
            Fleet("tiers", "C", "transit", 1, 0, 0),
        )
        counts = MappingProxyType({"M": 0})
        inputs = MappingProxyType({
            "B": ExplorationInput(ExplorationMemory(), ids("M", "transit", "BH")),
            "A": ExplorationInput(ExplorationMemory(localized=ids("M")), ids("M", "vide")),
        })
        result = settle_exploration_from_final_state(counts, inputs, worlds=iter(worlds), fleets=iter(fleets))
        a, b = result.players
        self.assertEqual((a.player, a.discovery.localized, a.discovery.observed, a.observation_points),
                         ("A", ids("vide"), ids("M"), 40))
        self.assertEqual((b.player, b.discovery.localized, b.discovery.observed, b.observation_points),
                         ("B", ids("M", "transit", "BH"), ids("M"), 40))
        self.assertEqual(result.next_counts, (("M", 2),))
        self.assertEqual(inputs["A"].memory.observed, ids())
        self.assertEqual(dict(counts), {"M": 0})
        self.assertEqual(result, settle_exploration_from_final_state(
            counts, dict(reversed(tuple(inputs.items()))), worlds=reversed(worlds), fleets=reversed(fleets),
        ))

    def test_never_adds_a_presence_to_the_authorized_mentions(self):
        inputs = {"A": ExplorationInput(ExplorationMemory(localized=ids("secret")), ids("mention"))}
        with self.assertRaisesRegex(ValueError, "^presence_sans_localisation_publiable$"):
            settle_exploration_from_final_state(
                {"secret": 0}, inputs, worlds=(self.world("secret", "A", vp=1),), fleets=(),
            )

    def test_caller_cannot_supply_fabricated_presence_or_a_blank_player(self):
        with self.assertRaisesRegex(ValueError, "entrees_exploration_invalides"):
            settle_exploration_from_final_state({}, {
                "A": ExplorationFacts(ExplorationMemory(), ids("M"), ids("M")),
            }, worlds=(), fleets=())
        with self.assertRaisesRegex(ValueError, "identifiants_exploration_invalides"):
            settle_exploration_from_final_state({}, {
                " ": ExplorationInput(ExplorationMemory(), ids()),
            }, worlds=(), fleets=())
