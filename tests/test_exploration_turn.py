"""R02 VI.6–VI.6.1, VIII.1 et D30 : bilan privé de fin de tour."""

from types import MappingProxyType
from unittest import TestCase

from nebula.exploration import ExplorationFacts, ExplorationMemory, settle_exploration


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
