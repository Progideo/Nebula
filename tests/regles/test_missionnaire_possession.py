"""Le Missionnaire marque des points pour chaque monde possédé (NBL-D45).

R02 § VI.4 p. 29 (5 points par tour par monde possédé), § VIII.1 pp. 46–47 (capture avant la mise au point), §
IV.3.2–3 pp. 16–17 (ATT et DEF au plus 10) ; NBL-D45.
"""

from dataclasses import replace
import unittest

from nebula.creation.galaxy import GalaxySpec
from nebula.creation.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import WorldIntel
from nebula.partie.player_report import JihadIntel
from nebula.partie.projection import project_report
from nebula.partie.publication import PublishedReport
from nebula.regles.errors import InvalidTurn
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.result import following_snapshot
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.galaxie_simple import generate_galaxy
from tests.aides.parties import avec, etat, resoudre


def world(ident, links, owner=None, cap=10):
    population = 10 if owner else 0
    return World(ident, links, (1, 2), owner, population, cap, 3, 9, 0, 0)


# M et J sont Missionnaires, E est Empereur. N est neutre.
WORLDS = (
    world("M0", ("M1", "N"), "M"), world("M1", ("E0", "M0"), "M", cap=20),
    world("N", ("E0", "M0")), world("E0", ("M1", "N"), "E"),
)
PLAYERS = (ObservationResearchPlayer("M", "missionnaire", 0, 1, 3, 1, 40), ObservationResearchPlayer("J", "missionnaire", 0, 1, 3, 1),
           ObservationResearchPlayer("E", "empereur", 0, 1, 3, 1, 7))
STATE = etat(
    "missionnaires", 4, "m4", COMPLETE_PROFILE, 12, PLAYERS, WORLDS,
    (Fleet("FM", "M", "M0", 2, 0, 0), Fleet("FJ", "J", "N", 1, 0, 0), Fleet("FE", "E", "E0", 2, 0, 0)),
)
M_TO_N = Order("m-emigre", "M", Action.EMIGRATE, "M0", "N", 3)
E_TO_M1 = Order("e-chez-m", "E", Action.EMIGRATE, "E0", "M1", 2)


def fixed_draw(key, bound):
    return 0


def finish(*orders, state=STATE):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), fixed_draw)


def owner(result, ident):
    return next(w.owner for w in result.final.worlds if w.id == ident)


def motives(result, player):
    return dict(result.score(player).motives)


def following(state, result, revision):
    return following_snapshot(state, result, revision)


class MissionaryPossessionTurnTests(unittest.TestCase):

    def test_points_are_scored_again_every_turn(self):
        first = finish()
        second = finish(state=following(STATE, first, "m5"))
        third = finish(state=following(following(STATE, first, "m5"), second, "m6"))
        self.assertEqual([r.score("M").total for r in (first, second, third)], [50, 60, 70])

    def test_other_classes_are_scored_as_in_the_route_profile(self):
        base = finish(M_TO_N)
        emperors = avec(STATE, profile=COMPLETE_PROFILE, players=tuple(
            replace(p, role="empereur") if p.role == "missionnaire" else p for p in PLAYERS))
        route = finish(M_TO_N, state=emperors)
        self.assertEqual(base.score("E"), route.score("E"))
        self.assertEqual((base.final, base.events, base.draws), (route.final, route.events, route.draws))

    def test_missionary_combat_levels_follow_r02_maxima(self):
        # R02 § IV.3.2–3 pp. 16–17 : 10 en ATT et en DEF pour « les autres personnages ».
        for field in ("att", "defence"):
            with self.subTest(field=field):
                finish(state=avec(STATE, players=tuple(replace(p, **{field: 10}) if p.id == "M" else p
                                                          for p in PLAYERS)))
                with self.assertRaises(InvalidTurn):
                    finish(state=avec(STATE, players=tuple(replace(p, **{field: 11}) if p.id == "M" else p
                                                              for p in PLAYERS)))

    def test_private_report_labels_the_motive(self):
        from nebula.ecrans.report_html import _report
        view = Knowledge(STATE.game, "M", 3, 3, (WorldIntel("M0", 3, ("M1", "N")), WorldIntel("M1", 3, ("E0", "M0")),
                                                 WorldIntel("N")), (OwnFleet("FM", "M0", 2, 0, 0),))
        report = PublishedReport._from_candidate(project_report(finish(M_TO_N), view))
        self.assertIn("Mondes possédés · +15", _report(report, lambda ident: "#" + ident))

    def test_the_report_shows_the_jihad_and_the_corrupted_worlds(self):
        from nebula.ecrans.report_html import _report, world_marks
        view = Knowledge(STATE.game, "M", 3, 3, (WorldIntel("M0", 3, ("E0",)), WorldIntel("E0", 3, ("M0",))), ())
        report = PublishedReport(view, jihad=JihadIntel("E", 2, 7, ("E0",)))
        page = _report(report, "?monde={}".format)
        self.assertIn("Déclaré à E au tour 02 · changement possible à partir du tour 07", page)
        self.assertIn('Mondes corrompus par E, vus ce tour : <a href="?monde=E0">E0</a>.', page)
        self.assertIn("Monde corrompu par E", world_marks(report, view.worlds[1]))
        self.assertEqual(world_marks(report, view.worlds[0]), "")

    def test_replay_and_input_order_give_the_same_result(self):
        self.assertEqual(finish(M_TO_N, E_TO_M1), finish(E_TO_M1, M_TO_N))

    def test_five_points_per_owned_world_at_the_end_of_the_turn(self):
        result = finish()
        self.assertEqual(motives(result, "M"), {"mondes_possedes": 10, "mondes_convertis": 0, "convertis": 0})
        self.assertEqual(result.score("M").total, 50)
        # J ne possède aucun monde : le motif est publié à zéro.
        self.assertEqual(motives(result, "J")["mondes_possedes"], 0)


def dossier():
    draft = generate_galaxy(GalaxySpec(18, 10, 50, 3), 99)
    roles = {"A": "missionnaire", "B": "empereur", "C": "missionnaire"}
    entries = tuple(ChosenEntry("compte-" + name.lower(), (EntryChoice(roles[name], name, value),), 0)
                    for name, value in zip(roles, (11, 12, 13)))
    settings = StartSettings("missionnaires", Resources(20, 20, 3, 9, 0), Resources(0, 0, 0, 0, 0),
                             initial_rad=1, fleet_vc=1)
    return freeze_start(draft, settings, entries, tuple(zip(roles, draft.starts)))


def DurableGame_reopen(path, clock):
    from nebula.partie.durable import DurableGame
    return DurableGame.reopen(path, clock=clock)


if __name__ == "__main__":
    unittest.main()
