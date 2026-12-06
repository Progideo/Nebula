"""Oracle du lot 2 validé, § 5. Les résultats ci-dessous ne sont pas générés."""
import unittest
from dataclasses import asdict, replace
from itertools import permutations
from unittest.mock import Mock

from nebula.coloniser import (
    Action, Fleet, FrozenOrders, InvalidTurn, Order, Player, Profile, Snapshot,
    UnsupportedScenario, World, resolve_turn,
)
from nebula.knowledge import (
    Knowledge, OwnFleet, WorldDetails, WorldIntel, preview, project_report, validate,
)


PROFILE = Profile()
INITIAL = Snapshot(
    game="coloniser-n", turn=4, revision="pilote-v1", profile=PROFILE, final_turn=27,
    players=(Player("A", "empereur", ali=1, rad=1, dep=3, car=1),
             Player("B", "antiquaire", ali=0, rad=1, dep=3, car=1)),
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
    return resolve_turn(state, batch, lambda key, bound: draws[key])


def world(frame, ident):
    return next(w for w in frame.worlds if w.id == ident)


def report_world(report, ident):
    return next(w for w in report.knowledge.worlds if w.id == ident)


class ColoniserN(unittest.TestCase):
    def test_V01_emigration_capture(self):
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

    def test_V02_transfert_puis_mouvement(self):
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

    def test_V03_mise_au_point_et_score(self):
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

    def test_V04_exclusivite_sans_effet(self):
        x_move = replace(MOVE_A, id="a-mouvement-x", target="X")
        ids = tuple(sorted((MOVE_A.id, x_move.id)))
        for order in (MOVE_A, x_move):
            self.assertTrue(validate(VIEW_A, PROFILE, (order,)).accepted)
        for pair in permutations((MOVE_A, x_move)):
            with self.subTest(pair=pair):
                review = validate(VIEW_A, PROFILE, pair)
                self.assertFalse(review.accepted)
                self.assertEqual([(d.code, d.orders) for d in review.diagnostics],
                                 [("ordres_exclusifs", ids)])
                estimate = preview(VIEW_A, PROFILE, pair)
                self.assertFalse(estimate.certain or estimate.conditional)
                rng = Mock(side_effect=AssertionError("aucun tirage permis"))
                with self.assertRaises(InvalidTurn) as failure:
                    resolve_turn(INITIAL, FrozenOrders("coloniser-n", 4, "pilote-v1", pair), rng)
                self.assertEqual(failure.exception.conflicts, (ids,))
                rng.assert_not_called()
        shot = Order("a-tir", "A", Action.CONDITIONAL_FIRE, "FA", "FB")
        ids = tuple(sorted((shot.id, MOVE_A.id)))
        for pair in permutations((shot, MOVE_A)):
            self.assertIn(("ordres_exclusifs", ids),
                          [(d.code, d.orders) for d in validate(VIEW_A, PROFILE, pair).diagnostics])
            rng = Mock()
            with self.assertRaises(InvalidTurn) as failure:
                resolve_turn(INITIAL, FrozenOrders("coloniser-n", 4, "pilote-v1", pair), rng)
            self.assertEqual(failure.exception.conflicts, (ids,))
            rng.assert_not_called()
        with self.assertRaises(UnsupportedScenario):
            run(orders=(shot,))
        corrected = run(orders=(MOVE_A, TRANSFER, A_EMIG, B_EMIG, MOVE_B))
        self.assertEqual(corrected, run())
        self.assertEqual(world(INITIAL, "N").owner, None)
        self.assertEqual(VIEW_A.encounters, ())

    def test_V05_egalite_sans_tirage_de_departage(self):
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

    def test_V06_rapports_individuels(self):
        result = run()
        a, b = (project_report(result, view) for view in (VIEW_A, VIEW_B))
        self.assertEqual((report_world(a, "N").details.owner, report_world(b, "N").details.owner),
                         ("A", "A"))
        self.assertEqual((report_world(a, "N").coordinates, report_world(b, "N").coordinates),
                         ((1, 0), None))
        self.assertEqual(a.captures, ("N",))
        self.assertEqual(b.captures, ("N",))
        self.assertEqual(a.knowledge.own_fleets, (OwnFleet("FA", "N", 2, 1, 1),))
        self.assertEqual(b.knowledge.own_fleets, (OwnFleet("FB", "N", 1, 2, 2),))
        self.assertEqual(asdict(a.foreign_fleets[0]),
                         {"id": "FB", "owner": "B", "world": "N", "vc": 1, "vt": 2})
        self.assertEqual(asdict(b.foreign_fleets[0]),
                         {"id": "FA", "owner": "A", "world": "N", "total": 3})
        self.assertEqual((a.score.delta, b.score.delta), (15, 0))
        self.assertEqual({r.id for r in a.orders}, {A_EMIG.id, MOVE_A.id, TRANSFER.id})
        self.assertEqual({r.id for r in b.orders}, {B_EMIG.id, MOVE_B.id})
        self.assertEqual((a.knowledge.encounters, b.knowledge.encounters), (("B",), ("A",)))
        with self.assertRaisesRegex(TypeError, "connaissance_publiee_requise"):
            preview(a.knowledge, PROFILE, ())
        for report, hidden_worlds, hidden_orders in (
            (a, ("B0", "X"), (B_EMIG, MOVE_B)), (b, ("A0",), (A_EMIG, MOVE_A, TRANSFER)),
        ):
            payload = repr(asdict(report))
            for key in ("email", "civil", "draws", "seed", "final_turn", "diagnostics", "reason"):
                self.assertNotIn(key, payload)
            for order in hidden_orders:
                self.assertNotIn(order.id, payload)
            for ident in hidden_worlds:
                intel = report_world(report, ident)
                self.assertIsNone(intel.seen_turn)
                self.assertIsNone(intel.details)
                self.assertIsNone(intel.coordinates)
                self.assertEqual(intel.links, ())
        self.assertNotIn("X", {w.id for w in b.knowledge.worlds})

    def test_V07_apercu_invariant_aux_secrets(self):
        a_orders = (A_EMIG, TRANSFER, MOVE_A)
        hidden_stock = replace(INITIAL, worlds=tuple(
            replace(w, mp=13) if w.id == "B0" else w for w in INITIAL.worlds
        ))
        cases = ((INITIAL, ORDERS, DRAWS), (hidden_stock, ORDERS, DRAWS), (INITIAL, TIE, TIE_DRAWS))
        public, official = [], []
        for state, orders, draws in cases:
            submission = tuple(o for o in orders if o.player == VIEW_A.player)
            self.assertEqual(set(submission), set(a_orders))
            public.append((validate(VIEW_A, PROFILE, submission), preview(VIEW_A, PROFILE, submission)))
            official.append(run(state, orders, draws))
        self.assertEqual(public[0], public[1])
        self.assertEqual(public[0], public[2])
        check, estimate = public[0]
        self.assertTrue(check.accepted)
        self.assertEqual([(d.code, d.orders, d.severity) for d in check.diagnostics],
                         [("possession_et_vp_a_verifier", (TRANSFER.id,), "condition")])
        self.assertEqual(estimate.certain, ())
        self.assertEqual({e.order for e in estimate.conditional}, {o.id for o in a_orders})
        self.assertEqual((world(official[0].final, "N").vi, world(official[2].final, "N").vi), (1, 0))
        self.assertEqual(project_report(official[0], VIEW_A), project_report(official[1], VIEW_A))
        self.assertNotEqual(project_report(official[0], VIEW_B), project_report(official[1], VIEW_B))

    def test_V08_rejeu_et_croissance(self):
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

    def test_garde_fous_de_la_tranche(self):
        n = world(INITIAL, "N")
        cases = (
            replace(INITIAL, profile=replace(PROFILE, chose=True)),
            replace(INITIAL, final_turn=INITIAL.turn),
            replace(INITIAL, fleets=(replace(INITIAL.fleets[0], peaceful=False), INITIAL.fleets[1])),
            replace(INITIAL, worlds=(*INITIAL.worlds[:2], replace(n, kind="trou_noir"), INITIAL.worlds[-1])),
            replace(INITIAL, other_mechanics=("tresor",)),
        )
        for state in cases:
            with self.subTest(state=state), self.assertRaises(UnsupportedScenario):
                run(state)
        with self.assertRaises(InvalidTurn):
            run(orders=(*ORDERS, replace(A_EMIG, id="a-emig-2", amount=1)))
        with self.assertRaises(InvalidTurn):
            resolve_turn(INITIAL, FrozenOrders("coloniser-n", 4, "autre-revision", ORDERS), Mock())
