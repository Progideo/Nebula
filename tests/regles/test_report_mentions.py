"""T09z-a : mondes mentionnés par le rapport, partagés avec le moteur (R02 § VI.6.1 p. 33)."""

from dataclasses import replace
import unittest

from nebula.partie.known_worlds import BlackHoleIntel, WorldIntel
from nebula.partie.projection import project_report
from nebula.regles.report_mentions import ReportMentions, report_mentions
from nebula.regles.result import Event
from tests.aides.parties import avec
from tests.regles import test_radar_projection as radar, test_sondage_vc as probes
from tests.regles.test_explorer_detection import fixture as explorer_fixture, synthetic_explorer_result


class ReportMentionsTests(unittest.TestCase):

    def test_neighbour_black_hole_stays_signalled_for_the_explorer(self):
        result = radar.finish(state=explorer_fixture(3))
        explorer = synthetic_explorer_result(result)
        # A voit A0 et N. Leurs voisins, dont le trou noir H, sont signalés.
        expected = ReportMentions(frozenset({"A0", "N"}), frozenset(), frozenset({"B0", "H", "S"}))
        self.assertEqual(report_mentions(result, "A"), expected)
        self.assertEqual(report_mentions(explorer, "A"), expected)
        self.assertIs(type({w.id: w for w in project_report(explorer, radar.A).knowledge.worlds}["H"]),
                      BlackHoleIntel)

    def test_probe_identifies_hole_and_describes_target(self):
        self.assertEqual(report_mentions(probes.resolve((probes.HOLE,)), "A"),
                         ReportMentions(frozenset({"A0"}), frozenset({"H"}), frozenset({"B0", "N"})))
        self.assertEqual(report_mentions(probes.resolve((probes.PROBE,)), "A"),
                         ReportMentions(frozenset({"A0", "B0"}), frozenset(), frozenset({"H", "N"})))

    def test_visible_black_hole_without_identification_is_only_signalled(self):
        # Résultat synthétique : un saut vers H rend le trou noir visible
        # sans sondage ni traversée. Sa nature n'est pas publiée.
        result = radar.finish()
        jumped = replace(result, events=(*result.events, Event("14", "saut_trajet", "FA", "A", "H")))
        mentions = report_mentions(jumped, "A")
        self.assertNotIn("H", mentions.described | mentions.identified_holes)
        self.assertIn("H", mentions.signalled)
        self.assertEqual({w.id: w for w in project_report(jumped, radar.A).knowledge.worlds}["H"],
                         WorldIntel("H"))

    def test_hidden_world_change_does_not_change_mentions(self):
        # T n'est que signalé à B et inconnu de A. Ni son stock ni une
        # liaison vers un monde Z jamais vu ne modifient les mentions.
        base = radar.finish()
        hidden_state = radar.change(radar.STATE, "T", mp=9, links=("B0", "Z"))
        hidden_state = avec(hidden_state, worlds=(*hidden_state.worlds, radar.world("Z", ("T",), (11, 9))))
        hidden = radar.finish(state=hidden_state)
        for player in ("A", "B"):
            with self.subTest(player=player):
                self.assertEqual(report_mentions(base, player), report_mentions(hidden, player))
                self.assertNotIn("Z", report_mentions(hidden, player).all)

    def test_other_player_is_unaffected_by_role(self):
        result = radar.finish(state=explorer_fixture(3))
        explorer = synthetic_explorer_result(result)
        self.assertEqual(report_mentions(result, "B"), report_mentions(explorer, "B"))


if __name__ == "__main__":
    unittest.main()
