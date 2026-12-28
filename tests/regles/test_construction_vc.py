"""Construire des VC, partir et capturer, sur plusieurs tours (R02 § III.4, IV.2, V.5, VII.2, VII.4 et VIII.1)."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.durable import DurableGame
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.partie.order_review.review import validate
from nebula.partie.turn_records import Mode
from nebula.regles.errors import InvalidTurn
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, rapport, resoudre
from tests.partie.test_turns import H, TICK


STATE = etat(
    "construction", 4, "t02-1", COMPLETE_PROFILE, 10,
    (ObservationResearchPlayer("A", "empereur", 1, 1, 1, 1), ObservationResearchPlayer("B", "antiquaire", 0, 1, 1, 1)),
    (
        World("A0", ("N",), (1, 1), "A", 3, 3, 3, 3, 0, 0),
        World("N", ("A0", "B0"), (2, 1), None, 0, 10, 0, 0, 0, 0),
        World("B0", ("N",), (71, 72), "B", 1, 1, 0, 113, 0, 0),
    ),
    (Fleet("FA", "A", "A0", 0, 0, 0), Fleet("FB", "B", "N", 0, 1, 1)),
)
VIEW_A = Knowledge(
    "construction", "A", 3, 1,
    (WorldIntel("A0", 3, ("N",), (1, 1), WorldDetails("A", 3, 3, 3, 3, 0, 0, 0)),
     WorldIntel("N")), (OwnFleet("FA", "A0", 0, 0, 0),),
)
VIEW_B = Knowledge(
    "construction", "B", 3, 1,
    (WorldIntel("B0", 3, ("N",), (71, 72), WorldDetails("B", 1, 1, 0, 113, 0, 0, 0)),
     WorldIntel("N", 3, ("A0", "B0"), None, WorldDetails(None, 0, 10, 0, 0, 0, 0, 0)),
     WorldIntel("A0")), (OwnFleet("FB", "N", 0, 1, 1),),
)

BUILD = Order("z-construire", "A", Action.BUILD_VC, "A0", "FA", 3)
MOVE = Order("a-deplacer", "A", Action.MOVE, "FA", "N")
EMIGRATE = Order("m-emigrer", "A", Action.EMIGRATE, "A0", "N", 2)


def resolve(orders, state=STATE, draw=None):
    if draw is None:
        def draw(key, bound):
            raise AssertionError("tirage non prévu par l'oracle")
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


def fleet(frame, name="FA"):
    return next(f for f in frame.fleets if f.id == name)


def world(frame, name="A0"):
    return next(w for w in frame.worlds if w.id == name)


class ConstructionTests(unittest.TestCase):
    def test_t02_trois_vc_batiments_mp_et_population_au_bon_poids(self):
        self.assertEqual((CATALOGUE[Action.BUILD_VC].phase, CATALOGUE[Action.BUILD_VC].historical),
                         ("3", "M_m C x VC F_f"))
        resolved = resolve((MOVE, BUILD))
        born = resolved.phase("3")
        self.assertEqual((fleet(born).world, fleet(born).vc, fleet(born).cargo_mp), ("A0", 3, 0))
        self.assertEqual((world(born).industries, world(born).mp, world(born).population), (3, 0, 3))
        self.assertEqual((fleet(resolved.phase("14")).world, fleet(resolved.final).vc), ("N", 3))
        self.assertIsNone(world(resolved.final, "N").owner)
        self.assertEqual(resolved.score("A").total, 3)
        self.assertEqual([(outcome.id, outcome.phase, outcome.applied) for outcome in resolved.outcomes],
                         [(BUILD.id, "3", True), (MOVE.id, "14", True)])
        self.assertEqual([e.phase for e in resolved.events], ["3", "14"])
        self.assertEqual(resolved.draws, ())
        self.assertEqual(resolved, resolve((BUILD, MOVE)))
        self.assertEqual(fleet(STATE).vc, 0)


    def test_capture_de_flotte_vide_sur_monde_protege_suit_d15(self):
        protected = avec(STATE, worlds=tuple(replace(w, vi=1) if w.id == "A0" else w
                                                for w in STATE.worlds))
        # NBL-D15 (NBL-D107). Le VI d'A est le seul camp en guerre : l'enveloppe FA reste à A, en paix.
        kept = fleet(resolve((MOVE,), protected).final)
        self.assertEqual((kept.owner, kept.world, kept.peaceful), ("A", "A0", True))
        self.assertEqual(fleet(resolve((BUILD, MOVE), protected).final).world, "N")

    def test_rejet_si_monde_flotte_ou_orbite_ne_correspondent_pas(self):
        for bad in (replace(BUILD, subject="B0"), replace(BUILD, target="FB"),
                    replace(BUILD, target="secret"), replace(BUILD, subject="N")):
            diagnostic = validate(VIEW_A, COMPLETE_PROFILE, (bad,)).diagnostics[0]
            self.assertEqual((diagnostic.code, diagnostic.orders),
                             ("construction_source_ou_flotte_non_autorisee", (BUILD.id,)))
            with self.assertRaisesRegex(InvalidTurn, "construction_source_ou_flotte_invalide"):
                resolve((bad,))
        for amount in (0, -1, True):
            with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                resolve((replace(BUILD, amount=amount),))


    def test_checkpoint_vieux_et_nouveau_format_compatible_sans_migration(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "t02.sqlite"
            now = H - TICK
            clock = lambda: now
            initial = (rapport(VIEW_A), rapport(VIEW_B))
            with DurableGame.create(path, {"a": "A", "b": "B"}, initial, clock=clock,
                                    mode=Mode.AUTOMATED) as game:
                game.open(STATE, H)
                # Une soumission vide explicite laisse FA vide à l'étape capture.
                self.assertEqual(game.submit("a", STATE.turn, ()).receipt.order_count, 0)
                now = H
                game.close(STATE.turn)
                game.prepare_draws(STATE.turn, {})
                game.resolve(STATE.turn)
                game.publish(STATE.turn)
                expected = game.report("a")
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.report("a"), expected)
                self.assertEqual(expected.foreign_fleets, (DetailedFleet("FA", None, "A0", 0, 0),))


if __name__ == "__main__":
    unittest.main()
