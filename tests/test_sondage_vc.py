"""Oracles T03 (R02 § III.3, IV.3.4, V.1 et VIII.1)."""

from dataclasses import asdict, replace
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from nebula.coloniser import (
    Action, CATALOGUE, CONSTRUCTION_PROFILE, Fleet, FrozenOrders, InvalidTurn, Order, Player,
    PROBE_PROFILE, Snapshot, UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import (
    BlackHoleIntel, DetailedFleet, Knowledge, OwnFleet, WorldDetails, WorldIntel,
    preview, project_report, validate,
)
from nebula.publication import GamePublication, PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_construction_vc import STATE as T02, resolve as resolve_t02
from test_turns import H, TICK
from test_web import request


STATE = Snapshot(
    "sondages", 4, "t03-a", PROBE_PROFILE, 12,
    (Player("A", "empereur", 1, 1, 1, 1), Player("B", "antiquaire", 0, 1, 1, 1)),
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
    result = resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)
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
        self.assertFalse(validate(A, PROBE_PROFILE, (PROBE, MOVE)).accepted)
        failed = resolve((MOVE, PROBE))
        self.assertEqual((fleet(failed.phase("14")).vc, fleet(failed.final).world), (0, "A0"))
        self.assertEqual(next(o.reason for o in failed.outcomes if o.id == MOVE.id), "flotte_vide")
        good = resolve((BUILD, MOVE, PROBE))
        self.assertEqual((fleet(good.phase("2")).vc, fleet(good.phase("3")).vc,
                          fleet(good.final).world), (0, 1, "N"))
        self.assertTrue(validate(A, PROBE_PROFILE, (MOVE, BUILD, PROBE)).accepted)
        self.assertEqual(good, resolve((MOVE, PROBE, BUILD)))

    def test_trou_noir_identifie_prive_sans_traversee_coordonnees_ni_voisinage(self):
        result = resolve((HOLE,))
        a, b = project_report(result, A), project_report(result, B)
        hole = next(w for w in a.knowledge.worlds if w.id == "H")
        self.assertIs(type(hole), BlackHoleIntel)
        self.assertEqual((hole.seen_turn, hole.kind, hole.coordinates, hole.links, hole.details),
                         (4, "trou_noir", None, (), None))
        self.assertEqual(next(w for w in b.knowledge.worlds if w.id == "H"), WorldIntel("H"))
        self.assertEqual(result.draws, ())
        self.assertEqual((fleet(result.final).world, fleet(result.final).vc), ("A0", 0))
        move = replace(MOVE, target="H")
        with self.assertRaisesRegex(UnsupportedScenario, "traversee_trou_noir_hors_tranche"):
            resolve((move,))
        next_view = Knowledge("sondages", "A", 4, 1, a.knowledge.worlds, A.own_fleets)
        self.assertFalse(validate(next_view, PROBE_PROFILE, (move,)).accepted)
        fresh = resolve((), replace(STATE, turn=5, revision="t03-b"))
        remembered = next(w for w in project_report(fresh, next_view).knowledge.worlds if w.id == "H")
        self.assertEqual(remembered, hole)

    def test_fiche_de_rapport_tn_identifie_uniquement_chez_l_auteur(self):
        publication = GamePublication({"a": "A", "b": "B"}, (PublishedReport(A), PublishedReport(B)))
        publication._resolve(STATE, FrozenOrders(STATE.game, STATE.turn, STATE.revision, (HOLE,)),
                             lambda key, bound: 9)
        publication.publish(STATE.turn)
        app = create_app(publication)
        a = request(app, "tour=4&monde=H", account="a")["body"]
        b = request(app, "tour=4&monde=H", account="b")["body"]
        self.assertIn("Trou noir identifié au tour 04", a)
        self.assertNotIn("Trou noir", b)
        self.assertIn("Signalé · non observé", b)

    def test_choix_ne_revele_jamais_ce_que_le_sondage_decouvrira(self):
        ordinary = replace(STATE, worlds=tuple(replace(w, kind="ordinaire") if w.id == "H" else w
                                              for w in STATE.worlds))
        for truth in (STATE, ordinary):
            with self.subTest(actual_kind=world(truth, "H").kind):
                self.assertTrue(validate(A, truth.profile, (HOLE,)).accepted)
                draft = preview(A, truth.profile, (HOLE,))
                self.assertFalse(draft.certain)
                self.assertEqual(draft.conditional[0].target, "H")
                self.assertNotIn("trou_noir", str(draft))
        self.assertNotEqual(project_report(resolve((HOLE,), ordinary), A),
                            project_report(resolve((HOLE,), STATE), A))
        self.assertEqual(project_report(resolve((HOLE,), ordinary), B),
                         project_report(resolve((HOLE,), STATE), B))

    def test_pas_de_vc_emprunte_a_la_construction_ni_de_priorite_de_ligne(self):
        draw = Mock()
        two = (PROBE, HOLE)
        for permutation in permutations(two):
            self.assertFalse(validate(A, PROBE_PROFILE, permutation).accepted)
            with self.assertRaisesRegex(InvalidTurn, "vc_de_sondage_insuffisants"):
                resolve_turn(STATE, FrozenOrders(STATE.game, STATE.turn, STATE.revision, permutation), draw)
        w = replace(STATE, fleets=(replace(STATE.fleets[0], vc=2), STATE.fleets[1]))
        self.assertEqual(resolve(two, w), resolve(two[::-1], w))
        no_vc = replace(STATE, fleets=(replace(STATE.fleets[0], vc=0, vt=1), STATE.fleets[1]))
        with self.assertRaisesRegex(InvalidTurn, "vc_de_sondage_insuffisants"):
            resolve((BUILD, PROBE), no_vc)
        draw.assert_not_called()

    def test_possession_liaison_cargaison_et_quantite_implicite(self):
        for invalid in (replace(PROBE, subject="FB"), replace(PROBE, target="hors-graphe"),
                        replace(PROBE, target="A0")):
            with self.assertRaisesRegex(InvalidTurn, "sondage_flotte_ou_liaison_invalide"):
                resolve((invalid,))
            self.assertFalse(validate(A, PROBE_PROFILE, (invalid,)).accepted)
        with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
            resolve((replace(PROBE, amount=1),))
        overfill = replace(STATE, fleets=(replace(STATE.fleets[0], cargo_mp=1), STATE.fleets[1]))
        with self.assertRaisesRegex(UnsupportedScenario, "cargaison_sondage_hors_tranche"):
            resolve((PROBE,), overfill)
        loaded_view = replace(A, own_fleets=(replace(A.own_fleets[0], cargo_mp=1),))
        self.assertEqual(validate(loaded_view, PROBE_PROFILE, (PROBE,)).diagnostics[0].code,
                         "cargaison_sondage_hors_tranche")
        cargo = replace(STATE, fleets=(replace(STATE.fleets[0], vt=1, cargo_mp=1), STATE.fleets[1]))
        transport_view = replace(loaded_view, own_fleets=(replace(loaded_view.own_fleets[0], vt=1),))
        self.assertTrue(validate(transport_view, PROBE_PROFILE, (PROBE, MOVE)).accepted)
        moved = resolve((PROBE, MOVE), cargo)
        self.assertEqual((fleet(moved.final).vc, fleet(moved.final).cargo_mp, fleet(moved.final).world),
                         (0, 1, "N"))

    def test_profils_anciens_ne_gagnent_ni_phase_ni_ordre(self):
        old = resolve_t02((), T02)
        self.assertEqual(tuple(frame.phase for frame in old.phases),
                         ("3", "5", "11", "14", "capture", "mise_au_point"))
        regular = replace(STATE, profile=CONSTRUCTION_PROFILE, worlds=tuple(
            replace(w, kind="ordinaire") if w.id == "H" else w for w in STATE.worlds
        ))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            resolve((PROBE,), regular)
        self.assertFalse(validate(A, CONSTRUCTION_PROFILE, (PROBE,)).accepted)

    def test_rejeu_sqlite_conserve_l_action_et_le_savoir_tn_prive(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "t03.sqlite"
            now = H - TICK
            clock = lambda: now
            with DurableGame.create(path, {"a": "A", "b": "B"}, (PublishedReport(A), PublishedReport(B)),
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
