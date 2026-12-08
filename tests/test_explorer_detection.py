"""R02 III.3 p. 9 et VI.6.3 p. 35 : identifier les trous noirs voisins."""

from dataclasses import replace
from unittest import TestCase

from nebula.coloniser import Action, Order, RouteOrder, UnsupportedScenario
from nebula.knowledge import BlackHoleIntel, WorldIntel, project_report
from test_radar_projection import A, B, STATE as RADAR_STATE, at_radar, change, finish, world


SECOND_HOLE = "trou-apres-S"
THROUGH_SECOND_HOLE = "secteur-au-dela"
SECOND_POSITION = (45, 46)
ROUTE = RouteOrder("voyage-prive", "A", Action.ROUTE, "FA", path=("S", "X"))
PROBE_S = Order("sonde-privee-sur-S", "A", Action.PROBE_VC, "FA", "S")


def fixture(rad):
    # H est aussi signalé à B, sans que B puisse identifier son type.
    state = change(change(RADAR_STATE, "H", links=("A0", "B0", "X")),
                   "B0", links=("N", "T", "H"))
    state = change(state, "S", links=("N", "X", SECOND_HOLE))
    state = replace(state, worlds=(*state.worlds,
                                  world(SECOND_HOLE, ("S", THROUGH_SECOND_HOLE), SECOND_POSITION, hole=True),
                                  world(THROUGH_SECOND_HOLE, (SECOND_HOLE,), (90, 91))))
    return at_radar(rad, state=state)


def world_map(report):
    return {item.id: item for item in report.knowledge.worlds}


def synthetic_explorer_result(result):
    # La tranche n'autorise pas encore la classe dans le moteur. On
    # résout un vrai tour sous classe autorisée, puis on varie seulement la
    # classe du DTO pour recetter la projection, jamais le score.
    return replace(result, players=tuple(replace(player, role="explorateur") if player.id == "A" else player
                                         for player in result.players))


class ExplorerDetection(TestCase):
    def test_neighbour_type_is_identified_without_expanding_visibility_or_radar(self):
        for rad in (0, 3):
            with self.subTest(rad=rad):
                result = finish(state=fixture(rad))
                explorer = synthetic_explorer_result(result)
                actor = project_report(explorer, A)
                unchanged_actor = project_report(result, A)
                detected, normal = world_map(actor), world_map(unchanged_actor)
                expected_coordinates = (3, 7) if rad == 3 else None
                self.assertEqual(normal["H"], WorldIntel("H", coordinates=expected_coordinates))
                self.assertIs(type(detected["H"]), BlackHoleIntel)
                self.assertEqual(detected["H"], BlackHoleIntel("H", 4, coordinates=expected_coordinates))
                self.assertEqual((detected["H"].links, detected["H"].details), ((), None))

                self.assertEqual(detected.keys(), normal.keys())
                self.assertEqual({ident: item.coordinates for ident, item in detected.items()},
                                 {ident: item.coordinates for ident, item in normal.items()})
                # S n'est que signalé : ni sa branche ni la branche à
                # travers H n'autorisent des renseignements supplémentaires.
                self.assertIsNone(detected["S"].seen_turn)
                self.assertTrue({"X", SECOND_HOLE, THROUGH_SECOND_HOLE}.isdisjoint(detected))
                self.assertEqual(actor.knowledge.encounters, unchanged_actor.knowledge.encounters)
                self.assertEqual(actor.foreign_fleets, unchanged_actor.foreign_fleets)
                self.assertEqual(actor.orders, unchanged_actor.orders)
                self.assertEqual(actor.score, unchanged_actor.score)

                witness = project_report(explorer, B)
                self.assertEqual(witness, project_report(result, B))
                self.assertEqual(world_map(witness)["H"], WorldIntel("H", coordinates=(3, 7)))

    def test_a_traversed_or_probed_ordinary_world_becomes_an_anchor_this_turn(self):
        for rad in (0, 3):
            for order in (ROUTE, PROBE_S):
                with self.subTest(rad=rad, order=order.action):
                    result = finish(order, state=fixture(rad))
                    self.assertTrue(result.outcomes[0].applied)
                    explorer = synthetic_explorer_result(result)
                    actor = project_report(explorer, A)
                    normal = world_map(project_report(result, A))
                    detected = world_map(actor)
                    # S est le premier saut (pas la destination X) ou la
                    # cible du sondage. Dans les deux cas, S a été observé.
                    self.assertEqual(detected["S"].seen_turn, 4)
                    self.assertIn(SECOND_HOLE, detected["S"].links)
                    expected_coordinates = SECOND_POSITION if rad == 3 else None
                    self.assertEqual(normal[SECOND_HOLE], WorldIntel(SECOND_HOLE, coordinates=expected_coordinates))
                    self.assertEqual(detected[SECOND_HOLE], BlackHoleIntel(SECOND_HOLE, 4, coordinates=expected_coordinates))
                    self.assertNotIn(THROUGH_SECOND_HOLE, detected)
                    self.assertEqual(detected.keys(), normal.keys())
                    self.assertEqual(actor.orders, project_report(result, A).orders)
                    self.assertEqual(project_report(explorer, B), project_report(result, B))

    def test_stale_connections_never_detect_a_new_hole_but_keep_a_known_marker(self):
        for rad in (0, 3):
            with self.subTest(rad=rad):
                result = synthetic_explorer_result(finish(state=fixture(rad)))
                remembered_site = WorldIntel("S", 3, ("N", "X", SECOND_HOLE), coordinates=(30, 31))
                memory = tuple(w for w in A.worlds if w.id != remembered_site.id) + (remembered_site,)
                for hole in (WorldIntel(SECOND_HOLE), BlackHoleIntel(SECOND_HOLE, 2, coordinates=(40, 41))):
                    report = project_report(result, replace(A, worlds=(*memory, hole)))
                    detected = world_map(report)
                    self.assertEqual(detected["S"].seen_turn, 3)
                    self.assertEqual(detected[SECOND_HOLE], hole if rad else replace(hole, coordinates=None))
                    self.assertNotIn(THROUGH_SECOND_HOLE, detected)

    def test_the_explorer_class_remains_outside_the_turn_engine_slice(self):
        state = fixture(0)
        state = replace(state, players=tuple(replace(player, role="explorateur") if player.id == "A" else player
                                             for player in state.players))
        with self.assertRaisesRegex(UnsupportedScenario, "^classe_hors_tranche$"):
            finish(state=state)
