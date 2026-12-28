"""Des tours complets de colonisation, avec des résultats comptés à la main depuis les règles."""
import unittest
from dataclasses import replace
from itertools import permutations

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.partie.projection import project_report
from nebula.regles.errors import InvalidTurn
from nebula.regles.orders import Action, Order, Profile
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import etat, resoudre


PROFILE = Profile()
INITIAL = etat(
    game="coloniser-n", turn=4, revision="pilote-v1", profile=PROFILE, final_turn=27,
    players=(ObservationResearchPlayer("A", "empereur", ali=1, rad=1, dep=3, car=1),
             ObservationResearchPlayer("B", "antiquaire", ali=0, rad=1, dep=3, car=1)),
    worlds=(
        World("A0", ("N", "X"), (0, 0), "A", 23, 23, 5, 12, 0, 0),
        World("B0", ("N",), (1, 1), "B", 23, 23, 5, 12, 0, 0),
        World("N", ("A0", "B0"), (1, 0), None, 2, 12, 0, 7, 2, 1),
        World("X", ("A0",), (0, 1), None, 0, 10, 0, 0, 0, 0),
    ),
    fleets=(Fleet("FA", "A", "A0", 2, 1, 1), Fleet("FB", "B", "B0", 1, 2, 2)),
)
A_EMIG = Order("a-emig", "A", Action.EMIGRATE, "A0", "N", 5)
B_EMIG = Order("b-emig", "B", Action.EMIGRATE, "B0", "N", 3)
TRANSFER = Order("a-transfert", "A", Action.VP_TO_VI, "N", amount=1)
MOVE_A = Order("a-mouvement", "A", Action.MOVE, "FA", "N")
MOVE_B = Order("b-mouvement", "B", Action.MOVE, "FB", "N")
ORDERS = (A_EMIG, B_EMIG, TRANSFER, MOVE_A, MOVE_B)
TIE = (A_EMIG, replace(B_EMIG, amount=5), TRANSFER, MOVE_A, MOVE_B)
# Clés (partie, tour, phase, règle, monde, indice). Seuls les appels attendus existent.
DRAW_A = ("coloniser-n", 4, "mise_au_point", "croissance", "A0", 0)
DRAW_B = ("coloniser-n", 4, "mise_au_point", "croissance", "B0", 0)
DRAWS = {DRAW_A: 2}
# Dans V05, B0 descend à 18 et requiert le même type de tirage qu'A0.
TIE_DRAWS = {DRAW_A: 2, DRAW_B: 2}

# Révision publiée construite sans lire INITIAL. N et X n'ont ni propriétaire, ni
# VP, ni coordonnées enregistrés dans cette connaissance, même sous forme de zéro.
VIEW_A = Knowledge(
    "coloniser-n", "A", 3, dep=3,
    worlds=(WorldIntel("A0", 3, ("N", "X"), (0, 0),
                       WorldDetails("A", 23, 23, 5, 12, 0, 0, 0)),
            WorldIntel("N"), WorldIntel("X")),
    own_fleets=(OwnFleet("FA", "A0", 2, 1, 1),),
)
VIEW_B = Knowledge(
    "coloniser-n", "B", 3, dep=3,
    worlds=(WorldIntel("B0", 3, ("N",), (1, 1),
                       WorldDetails("B", 23, 23, 5, 12, 0, 0, 0)),
            WorldIntel("N")),
    own_fleets=(OwnFleet("FB", "B0", 1, 2, 2),),
)


def run(state=INITIAL, orders=ORDERS, draws=DRAWS):
    batch = FrozenOrders(state.game, state.turn, state.revision, orders)
    return resoudre(state, batch, lambda key, bound: draws[key])


def world(frame, ident):
    return next(w for w in frame.worlds if w.id == ident)


class ColonisationTests(unittest.TestCase):
    def test_emigration_capture(self):
        result = run()
        phase = result.phase("5")
        self.assertEqual((world(phase, "A0").population, world(phase, "A0").mp), (18, 7))
        self.assertEqual((world(phase, "B0").population, world(phase, "B0").mp), (20, 9))
        n = world(phase, "N")
        self.assertEqual((n.owner, n.population, n.vp, n.vi), ("A", 10, 1, 0))
        capture = [e for e in result.events if e.kind == "capture_emigration"]
        self.assertEqual([(e.phase, e.subject, e.player) for e in capture], [("5", "N", "A")])
        self.assertEqual(phase.fleets, INITIAL.fleets)
        self.assertEqual([d.key for d in result.draws], [DRAW_A])

    def test_transfert_puis_mouvement(self):
        result = run()
        n = world(result.phase("11"), "N")
        self.assertEqual((n.owner, n.vp, n.vi), ("A", 0, 1))
        self.assertEqual(result.phase("11").fleets, INITIAL.fleets)
        after_move = result.phase("14")
        self.assertEqual(after_move.fleets, (
            Fleet("FA", "A", "N", 2, 1, 1), Fleet("FB", "B", "N", 1, 2, 2),
        ))
        self.assertEqual(result.phase("capture"), replace(after_move, phase="capture"))
        self.assertEqual([e.kind for e in result.events if e.phase == "14"],
                         ["deplacement", "deplacement"])

    def test_mise_au_point_et_score(self):
        result = run()
        end = result.final
        self.assertEqual([world(end, k).population for k in ("A0", "B0", "N")], [20, 22, 10])
        self.assertEqual([world(end, k).mp for k in ("A0", "B0", "N")], [7, 9, 7])
        self.assertEqual([world(end, k).active for k in ("A0", "B0", "N")], [5, 5, 0])
        self.assertEqual(result.score("A").motives,
                         (("populations", 3), ("industries", 5),
                          ("industries_actives", 5), ("capacite_miniere", 2)))
        self.assertEqual((result.score("A").delta, result.score("B").delta), (15, 0))
        self.assertFalse(any(e.subject == "N" and e.phase == "mise_au_point"
                             and e.kind in ("croissance", "extraction") for e in result.events))

    def test_egalite_sans_tirage_de_departage(self):
        result = run(orders=TIE, draws=TIE_DRAWS)
        for frame in (result.phase("5"), result.phase("11"), result.phase("capture"), result.final):
            n = world(frame, "N")
            self.assertEqual((n.owner, n.population, n.vp, n.vi, n.mp), (None, 12, 1, 0, 7))
        self.assertEqual(next(r.reason for r in result.outcomes if r.id == TRANSFER.id),
                         "possession_requise")
        self.assertEqual([f.world for f in result.final.fleets], ["N", "N"])
        self.assertEqual([d.key for d in result.draws], [DRAW_A, DRAW_B])
        self.assertFalse(any(e.kind == "capture_emigration" for e in result.events))
        self.assertEqual(world(result.final, "B0").population, 20)

    def test_rejeu_et_croissance(self):
        result = run()
        self.assertEqual(run(), result)
        reports = tuple(project_report(result, view) for view in (VIEW_A, VIEW_B))
        for delivery in permutations(ORDERS):
            other = run(orders=delivery)
            self.assertEqual(other, result)
            self.assertEqual(tuple(project_report(other, view) for view in (VIEW_A, VIEW_B)), reports)
        self.assertEqual([(d.key, d.bound, d.value) for d in result.draws], [(DRAW_A, 10, 2)])
        changed = run(draws={DRAW_A: 9})
        self.assertEqual(world(changed.final, "A0").population, 19)
        self.assertEqual(changed.score("A").delta, 14)
        self.assertEqual(world(changed.final, "N"), world(result.final, "N"))
        self.assertEqual(changed.phase("5"), result.phase("5"))
        self.assertEqual([d.key for d in changed.draws], [DRAW_A])
        for draw in ({}, {DRAW_A: -1}, {DRAW_A: 10}, {DRAW_A: True}):
            with self.subTest(draw=draw), self.assertRaises(InvalidTurn):
                run(draws=draw)
