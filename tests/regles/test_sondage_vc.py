"""Sonder un monde voisin avec un VC (R02 § III.3, IV.3.4, V.1 et VIII.1)."""

from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from nebula.partie.durable import DurableGame
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnFleet
from nebula.partie.known_worlds import BlackHoleIntel, WorldDetails, WorldIntel
from nebula.partie.order_review.review import validate
from nebula.partie.projection import project_report
from nebula.partie.turn_records import Mode
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import etat, rapport, resoudre
from tests.partie.test_turns import H, TICK


STATE = etat(
    "sondages", 4, "t03-a", COMPLETE_PROFILE, 12,
    (ObservationResearchPlayer("A", "empereur", 1, 1, 1, 1), ObservationResearchPlayer("B", "antiquaire", 0, 1, 1, 1)),
    (
        World("A0", ("B0", "H", "N"), (0, 0), "A", 3, 3, 3, 3, 0, 0),
        World("B0", ("A0", "H"), (7, 9), "B", 10, 10, 2, 2, 0, 0),
        World("H", ("A0", "B0"), (8, 9), None, 0, 0, 0, 0, 0, 0, kind="trou_noir"),
        World("N", ("A0",), (1, 0), None, 0, 10, 0, 0, 0, 0),
    ),
    (Fleet("FA", "A", "A0", 1, 0, 0), Fleet("FB", "B", "B0", 1, 0, 0)),
)
A = Knowledge(
    "sondages", "A", 3, 1,
    (WorldIntel("A0", 3, ("B0", "H", "N"), (0, 0), WorldDetails("A", 3, 3, 3, 3, 0, 0, 0)),
     WorldIntel("B0"), WorldIntel("H"), WorldIntel("N")), (OwnFleet("FA", "A0", 1, 0, 0),),
)
B = Knowledge(
    "sondages", "B", 3, 1,
    (WorldIntel("B0", 3, ("A0", "H"), (7, 9), WorldDetails("B", 10, 10, 2, 2, 0, 0, 0)),
     WorldIntel("A0"), WorldIntel("H")), (OwnFleet("FB", "B0", 1, 0, 0),),
)

PROBE = Order("z-sonde", "A", Action.PROBE_VC, "FA", "B0")
HOLE = replace(PROBE, id="trou", target="H")
MOVE = Order("a-saute", "A", Action.MOVE, "FA", "N")
BUILD = Order("a-construit", "A", Action.BUILD_VC, "A0", "FA", 1)
FOREIGN_CONSTRUCTION = Order("b-construit", "B", Action.BUILD_VC, "B0", "FB", 1)


def resolve(orders, state=STATE):
    draw = Mock(side_effect=AssertionError("le sondage ne requiert aucun tirage"))
    result = resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)
    draw.assert_not_called()
    return result


def fleet(frame, ident="FA"):
    return next(f for f in frame.fleets if f.id == ident)


def world(frame, ident):
    return next(w for w in frame.worlds if w.id == ident)


class SondageVC(unittest.TestCase):
    def test_debit_phase_2_et_perception_finale_sans_trace_chez_la_cible(self):
        self.assertEqual((CATALOGUE[Action.PROBE_VC].phase, CATALOGUE[Action.PROBE_VC].historical),
                         ("2", "F_f S M_m"))
        result = resolve((FOREIGN_CONSTRUCTION, PROBE))
        self.assertEqual((fleet(result.phase("2")).vc, fleet(result.phase("2")).world), (0, "A0"))
        self.assertEqual(fleet(result.phase("11")).vc, 0)
        self.assertEqual(world(result.phase("2"), "B0").mp, 2)
        self.assertIsNone(fleet(result.final).owner)
        self.assertEqual([(e.phase, e.kind) for e in result.events if e.player == "A"],
                         [("2", "sondage_vc"), ("capture", "neutralisation_flotte_vide")])
        self.assertEqual(result.draws, ())
        self.assertEqual(result, resolve((PROBE, FOREIGN_CONSTRUCTION)))

        author = project_report(result, A)
        target = project_report(result, B)
        learned = next(item for item in author.knowledge.worlds if item.id == "B0")
        self.assertEqual((learned.seen_turn, learned.coordinates, learned.details.mp), (4, None, 1))
        self.assertIn(DetailedFleet("FB", "B", "B0", 2, 0), author.foreign_fleets)
        self.assertFalse(author.knowledge.encounters)
        self.assertFalse(target.knowledge.encounters)
        self.assertEqual(target, project_report(resolve((FOREIGN_CONSTRUCTION,)), B))
        self.assertNotIn("z-sonde", str(asdict(target)))

    def test_epuiser_le_dernier_vc_bloque_le_saut_sauf_rearmement_au_poids_3(self):
        self.assertFalse(validate(A, COMPLETE_PROFILE, (PROBE, MOVE)).accepted)
        failed = resolve((MOVE, PROBE))
        self.assertEqual((fleet(failed.phase("14")).vc, fleet(failed.final).world), (0, "A0"))
        self.assertEqual(next(o.reason for o in failed.outcomes if o.id == MOVE.id), "flotte_vide")
        good = resolve((BUILD, MOVE, PROBE))
        self.assertEqual((fleet(good.phase("2")).vc, fleet(good.phase("3")).vc,
                          fleet(good.final).world), (0, 1, "N"))
        self.assertTrue(validate(A, COMPLETE_PROFILE, (MOVE, BUILD, PROBE)).accepted)
        self.assertEqual(good, resolve((MOVE, PROBE, BUILD)))


    def test_rejeu_sqlite_conserve_l_action_et_le_savoir_tn_prive(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "t03.sqlite"
            now = H - TICK
            clock = lambda: now
            with DurableGame.create(path, {"a": "A", "b": "B"}, (rapport(A), rapport(B)),
                                    clock=clock, mode=Mode.AUTOMATED) as game:
                game.open(STATE, H)
                self.assertEqual(game.submit("a", STATE.turn, (HOLE,)).receipt.order_count, 1)
                now = H
                game.close(STATE.turn)
                game.prepare_draws(STATE.turn, {})
            with DurableGame.reopen(path, clock=clock) as game:
                game.resolve(STATE.turn)
                game.publish(STATE.turn)
                reports = game.report("a"), game.report("b")
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual((game.report("a"), game.report("b")), reports)
                self.assertIn(BlackHoleIntel("H", 4), game.report("a").knowledge.worlds)
                self.assertIn(WorldIntel("H"), game.report("b").knowledge.worlds)


if __name__ == "__main__":
    unittest.main()
