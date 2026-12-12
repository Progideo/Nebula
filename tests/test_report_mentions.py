"""T09z-a : mondes mentionnés par le rapport, partagés avec le moteur (R02 § VI.6.1 p. 33)."""

from dataclasses import replace
import unittest

from nebula.coloniser import Event
from nebula.knowledge import BlackHoleIntel, WorldIntel, project_report
from nebula.report_mentions import ReportMentions, report_mentions

import test_black_hole_traversal as traversal
import test_radar_projection as radar
import test_sondage_vc as probes
from test_explorer_detection import fixture as explorer_fixture, synthetic_explorer_result


def scenarios():
    """Résultats réels, avec la connaissance précédente de chaque joueur."""
    yield "radar", radar.finish(), (radar.A, radar.B)
    yield "radar-sonde-trou-noir", radar.finish(radar.PROBE), (radar.A, radar.B)
    yield "sondage-monde-adverse", probes.resolve((probes.PROBE,)), (probes.A, probes.B)
    yield "sondage-trou-noir", probes.resolve((probes.HOLE,)), (probes.A, probes.B)
    yield "saut-ordinaire", probes.resolve((probes.MOVE,)), (probes.A, probes.B)
    yield "traversee-trou-noir", traversal.run(traversal.JUMP, plan=traversal.draws()), (traversal.A,)
    yield "traversee-sortie-vide", traversal.run(
        traversal.JUMP, plan=traversal.draws("RX", lost=5, indices=(0, 0, 0, 0, 0))), (traversal.A,)
    explorer = synthetic_explorer_result(radar.finish(state=explorer_fixture(3)))
    yield "explorateur-trous-noirs-voisins", explorer, (radar.A, radar.B)


class ReportMentionsTests(unittest.TestCase):
    def test_report_entries_are_prior_memories_plus_shared_mentions(self):
        for name, result, priors in scenarios():
            for prior in priors:
                with self.subTest(scenario=name, player=prior.player):
                    mentions = report_mentions(result, prior.player)
                    report = project_report(result, prior)
                    published = {item.id: item for item in report.knowledge.worlds}
                    self.assertEqual(published.keys(), {item.id for item in prior.worlds} | mentions.all)
                    for ident in mentions.described:
                        self.assertEqual(published[ident].seen_turn, result.turn)
                        self.assertIsNotNone(published[ident].details)
                    for ident in mentions.identified_holes:
                        self.assertIs(type(published[ident]), BlackHoleIntel)
                    # Un nouveau signalement n'apporte ni contenu ni liaison.
                    # Un ancien souvenir signalé de nouveau reste tel quel.
                    remembered = {item.id: item for item in prior.worlds}
                    for ident in mentions.signalled - remembered.keys():
                        self.assertIsNone(published[ident].details)
                        self.assertEqual(published[ident].links, ())
                    for ident in mentions.signalled & remembered.keys():
                        self.assertEqual(published[ident].details, remembered[ident].details)

    def test_categories_are_disjoint(self):
        for name, result, priors in scenarios():
            for prior in priors:
                with self.subTest(scenario=name, player=prior.player):
                    mentions = report_mentions(result, prior.player)
                    self.assertFalse(mentions.described & mentions.identified_holes)
                    self.assertFalse(mentions.signalled & (mentions.described | mentions.identified_holes))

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

    def test_black_hole_exits_are_signalled_with_explicit_expectations(self):
        crossed = traversal.run(traversal.JUMP, plan=traversal.draws())
        self.assertEqual(report_mentions(crossed, "A"),
                         ReportMentions(frozenset({"A0", "T"}), frozenset({"BH"}), frozenset({"B0", "H", "N"})))
        # La flotte vidée en sortie ne donne aucune présence : RX reste signalé.
        empty = traversal.run(traversal.JUMP, plan=traversal.draws("RX", lost=5, indices=(0, 0, 0, 0, 0)))
        self.assertEqual(report_mentions(empty, "A"),
                         ReportMentions(frozenset({"A0"}), frozenset({"BH"}), frozenset({"H", "N", "RX"})))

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
        hidden_state = replace(hidden_state, worlds=(*hidden_state.worlds, radar.world("Z", ("T",), (11, 9))))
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
