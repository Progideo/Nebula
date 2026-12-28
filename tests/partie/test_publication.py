"""Le rapport publié à chaque joueur ne montre que ce qu'il a le droit de voir."""

import unittest
from dataclasses import replace
from unittest.mock import Mock

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.partie.projection import project_report
from nebula.partie.publication import GamePublication, PlayerAccessDenied, PublicationError
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import avec, rapport, resoudre
from tests.regles.test_tour_de_colonisation import DRAWS, INITIAL, ORDERS, VIEW_A, VIEW_B


ACCOUNT_A, ACCOUNT_B, ACCOUNT_C = ("compte-prive-a", "compte-prive-b", "compte-prive-c")
MEMBERS = {ACCOUNT_A: "A", ACCOUNT_B: "B", ACCOUNT_C: "C"}
C_HOME = "MONDE_SECRET_C"
C_FLEET = "FLOTTE_SECRETE_C"
STATE = avec(
    INITIAL,
    players=(*INITIAL.players, ObservationResearchPlayer("C", "empereur", ali=1, rad=1, dep=3, car=1)),
    worlds=(
        *(replace(w, links=(*w.links, C_HOME)) if w.id == "X" else w for w in INITIAL.worlds),
        World(C_HOME, ("X",), (91, 92), "C", 5, 5, 0, 0, 0, 0),
    ),
    fleets=(*INITIAL.fleets, Fleet(C_FLEET, "C", C_HOME, 1, 1, 0)),
)
BATCH = FrozenOrders(STATE.game, STATE.turn, STATE.revision, ORDERS)
VIEW_C = Knowledge(
    STATE.game, "C", 3, 3,
    (WorldIntel(C_HOME, 3, ("X",), (91, 92), WorldDetails("C", 5, 5, 0, 0, 0, 0, 0)),
     WorldIntel("X")),
    (OwnFleet(C_FLEET, C_HOME, 1, 1, 0),),
)


class PublicationV09(unittest.TestCase):
    def setUp(self):
        self.initial_reports = tuple(rapport(view) for view in (VIEW_A, VIEW_B, VIEW_C))
        self.game = GamePublication(MEMBERS, self.initial_reports)
        self.draw = Mock(side_effect=lambda key, bound: DRAWS[key])

    def assert_denied(self, call, *args):
        with self.assertRaises(PlayerAccessDenied) as error:
            call(*args)
        self.assertEqual(error.exception.args, ("acces_indisponible",))

    def test_groupe_exige_une_rencontre_publiee_pour_chaque_paire(self):
        def from_encounters(encounters):
            reports = tuple(replace(r, knowledge=replace(r.knowledge, encounters=peers))
                            for r, peers in zip(self.initial_reports, encounters))
            return GamePublication(MEMBERS, reports)

        game = from_encounters((("B", "C"), ("A",), ("A",)))
        game.authorize_exchange(ACCOUNT_A, ("B",))
        game.authorize_exchange(ACCOUNT_A, ("C",))
        self.assert_denied(game.authorize_exchange, ACCOUNT_A, ("B", "C"))
        asymmetric = from_encounters((("B", "C"), ("A", "C"), ("A",)))
        self.assert_denied(asymmetric.authorize_exchange, ACCOUNT_A, ("B", "C"))
        complete = from_encounters((("B", "C"), ("A", "C"), ("A", "B")))
        self.assertIsNone(complete.authorize_exchange(ACCOUNT_A, ("B", "C")))

    def test_amorcage_refuse_projections_et_rapports_incomplets(self):
        candidate = project_report(resoudre(STATE, BATCH, self.draw), VIEW_A)
        with self.assertRaises(PublicationError):
            GamePublication(MEMBERS, self.initial_reports[:-1])
        with self.assertRaises(PublicationError):
            GamePublication(MEMBERS, (rapport(candidate.knowledge),
                                      *self.initial_reports[1:]))
