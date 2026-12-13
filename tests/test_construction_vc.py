"""Oracles T02 issus de R02 §III.4, IV–IV.2, V.5, VII.2/VII.4 et VIII.1."""

from dataclasses import replace
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from nebula.coloniser import (
    Action, CATALOGUE, CONSTRUCTION_PROFILE, Fleet, FrozenOrders, InvalidTurn, Order, Player,
    Profile, Snapshot, UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import (
    DetailedFleet, Knowledge, OwnFleet, TotalFleet, WorldDetails, WorldIntel, preview,
    project_report, validate,
)
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode, TurnFlowError
from test_coloniser_n import INITIAL, run as coloniser_n
from test_turns import H, TICK


STATE = Snapshot(
    "construction", 4, "t02-1", CONSTRUCTION_PROFILE, 10,
    (Player("A", "empereur", 1, 1, 1, 1), Player("B", "antiquaire", 0, 1, 1, 1)),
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
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


def fleet(frame, name="FA"):
    return next(f for f in frame.fleets if f.id == name)


def world(frame, name="A0"):
    return next(w for w in frame.worlds if w.id == name)


class ConstructionT02(unittest.TestCase):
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

    def test_meme_poids_independant_de_l_ordre_et_allocation_partagee(self):
        second = replace(BUILD, id="y-construire", amount=2)
        first = replace(BUILD, amount=1)
        result = resolve((MOVE, second, first))
        self.assertEqual(fleet(result.final).vc, 3)
        self.assertEqual(world(result.phase("3")).mp, 0)
        for permuted in permutations((MOVE, second, first)):
            self.assertEqual(resolve(permuted), result)
        value = resolve((EMIGRATE, first), draw=lambda key, bound: 9)
        self.assertEqual((world(value.phase("3")).mp, world(value.phase("3")).population), (2, 3))
        self.assertEqual((world(value.phase("5")).mp, world(value.phase("5")).population), (0, 1))
        self.assertEqual(fleet(value.final).vc, 1)
        overspend = Mock()
        for broken in ((EMIGRATE, second), (second, EMIGRATE)):
            checked = validate(VIEW_A, CONSTRUCTION_PROFILE, broken)
            self.assertFalse(checked.accepted)
            self.assertEqual(checked.diagnostics[0].orders, (EMIGRATE.id, second.id))
            with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
                resolve(broken, draw=overspend)
        overspend.assert_not_called()

    def test_chaque_facteur_est_une_borne_des_up(self):
        draw = Mock()
        for bottleneck in ("industries", "population", "mp"):
            with self.subTest(bottleneck=bottleneck):
                worlds = tuple(replace(w, **{bottleneck: 2}) if w.id == "A0" else w
                               for w in STATE.worlds)
                visible = tuple(replace(w, details=replace(w.details, **{bottleneck: 2}))
                                if w.id == "A0" else w for w in VIEW_A.worlds)
                self.assertFalse(validate(replace(VIEW_A, worlds=visible), CONSTRUCTION_PROFILE,
                                          (BUILD,)).accepted)
                with self.assertRaisesRegex(InvalidTurn, "budget_de_production_insuffisant"):
                    resolve((BUILD,), replace(STATE, worlds=worlds), draw)
        draw.assert_not_called()

    def test_sans_construction_pas_de_mouvement_et_neutralite_sans_protection(self):
        self.assertFalse(validate(VIEW_A, CONSTRUCTION_PROFILE, (MOVE,)).accepted)
        movement = resolve((MOVE,))
        self.assertEqual((fleet(movement.phase("14")).world, fleet(movement.phase("14")).owner),
                         ("A0", "A"))
        self.assertEqual((fleet(movement.final).world, fleet(movement.final).owner,
                          fleet(movement.final).peaceful), ("A0", None, False))
        self.assertEqual((movement.outcomes[0].applied, movement.outcomes[0].reason), (False, "flotte_vide"))
        self.assertEqual([e.kind for e in movement.events], ["neutralisation_flotte_vide"])
        a = project_report(movement, VIEW_A)
        self.assertFalse(a.knowledge.own_fleets)
        self.assertEqual(a.foreign_fleets, (DetailedFleet("FA", None, "A0", 0, 0),))
        self.assertNotIn(None, a.knowledge.encounters)

        observer = Fleet("FO", "A", "A0", 1, 0, 0)
        with_peaceful = replace(STATE, fleets=(*STATE.fleets, observer))
        observed = project_report(resolve((MOVE,), with_peaceful), VIEW_A)
        self.assertEqual(observed.knowledge.own_fleets, (OwnFleet("FO", "A0", 1, 0, 0),))
        self.assertEqual(observed.foreign_fleets, (DetailedFleet("FA", None, "A0", 0, 0),))
        self.assertEqual(observed.knowledge.encounters, ())

        following = replace(STATE, turn=5, revision="t02-2", fleets=movement.final.fleets)
        self.assertEqual(fleet(resolve((), following).final), fleet(movement.final))
        with self.assertRaisesRegex(InvalidTurn, "construction_source_ou_flotte_invalide"):
            resolve((BUILD,), following)

    def test_capture_de_flotte_vide_sur_monde_protege_reste_hors_tranche(self):
        protected = replace(STATE, worlds=tuple(replace(w, vi=1) if w.id == "A0" else w
                                                for w in STATE.worlds))
        from parite_fuzz import before_p5
        with before_p5(CONSTRUCTION_PROFILE), self.assertRaisesRegex(
                UnsupportedScenario, "capture_de_flotte_vide_sur_monde_protege"):
            resolve((MOVE,), protected)
        # NBL-D107 (lot P5) : D15. Le VI d'A est le seul camp en guerre : l'enveloppe FA reste à A, en paix.
        kept = fleet(resolve((MOVE,), protected).final)
        self.assertEqual((kept.owner, kept.world, kept.peaceful), ("A", "A0", True))
        self.assertEqual(fleet(resolve((BUILD, MOVE), protected).final).world, "N")

    def test_rejet_si_monde_flotte_ou_orbite_ne_correspondent_pas(self):
        for bad in (replace(BUILD, subject="B0"), replace(BUILD, target="FB"),
                    replace(BUILD, target="secret"), replace(BUILD, subject="N")):
            diagnostic = validate(VIEW_A, CONSTRUCTION_PROFILE, (bad,)).diagnostics[0]
            self.assertEqual((diagnostic.code, diagnostic.orders),
                             ("construction_source_ou_flotte_non_autorisee", (BUILD.id,)))
            with self.assertRaisesRegex(InvalidTurn, "construction_source_ou_flotte_invalide"):
                resolve((bad,))
        for amount in (0, -1, True):
            with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                resolve((replace(BUILD, amount=amount),))

    def test_apercu_conditionnel_et_projection_sans_fuite(self):
        checked = validate(VIEW_A, CONSTRUCTION_PROFILE, (MOVE, BUILD))
        self.assertTrue(checked.accepted)
        estimate = preview(VIEW_A, CONSTRUCTION_PROFILE, (MOVE, BUILD))
        self.assertFalse(estimate.certain)
        self.assertEqual({effect.order for effect in estimate.conditional}, {MOVE.id, BUILD.id})
        self.assertEqual(preview(VIEW_A, CONSTRUCTION_PROFILE, (BUILD, MOVE)), estimate)
        result = resolve((MOVE, BUILD))
        a = project_report(result, VIEW_A)
        b = project_report(result, VIEW_B)
        self.assertEqual(a.knowledge.own_fleets, (OwnFleet("FA", "N", 3, 0, 0),))
        self.assertIn(TotalFleet("FA", "A", "N", 3), b.foreign_fleets)
        self.assertFalse(b.orders)
        self.assertIsNone(next(w for w in a.knowledge.worlds if w.id == "B0").coordinates)
        self.assertIsNone(next(w for w in a.knowledge.worlds if w.id == "B0").details)
        changed = replace(STATE, worlds=tuple(replace(w, mp=999) if w.id == "B0" else w
                                              for w in STATE.worlds))
        self.assertEqual(project_report(resolve((MOVE, BUILD), changed), VIEW_A), a)

    def test_profil_precedent_ne_change_ni_rejeu_ni_perimetre(self):
        old = coloniser_n()
        self.assertEqual(tuple(frame.phase for frame in old.phases),
                         ("5", "11", "14", "capture", "mise_au_point"))
        self.assertEqual(coloniser_n(), old)
        with self.assertRaisesRegex(UnsupportedScenario, "capture_de_flotte_vide"):
            resolve((MOVE,), replace(STATE, profile=Profile()))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            resolve((replace(BUILD, player="A"),), INITIAL)
        self.assertEqual(validate(VIEW_A, Profile(), (BUILD,)).diagnostics[0].code, "ordre_hors_tranche")

    def test_version_de_tranche_inchangeable_apres_debut_de_partie(self):
        now = H - TICK
        game = GameTurns({"a": "A", "b": "B"}, (PublishedReport(VIEW_A), PublishedReport(VIEW_B)),
                         clock=lambda: now, mode=Mode.AUTOMATED)
        game.open(STATE, H)
        game.submit("a", STATE.turn, (BUILD, MOVE))
        now = H
        game.close(STATE.turn)
        game.resolve(STATE.turn, lambda key, bound: 9)
        game.publish(STATE.turn)
        following = replace(STATE, turn=5, revision="t02-2")
        with self.assertRaisesRegex(TurnFlowError, "profil_de_partie_inchangeable"):
            game.open(replace(following, profile=Profile()), H)
        game.open(following, H)

    def test_checkpoint_restaure_et_rejoue_les_ordres_de_construction(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "t02.sqlite"
            now = H - TICK
            clock = lambda: now
            initial = (PublishedReport(VIEW_A), PublishedReport(VIEW_B))
            with DurableGame.create(path, {"a": "A", "b": "B"}, initial, clock=clock,
                                    mode=Mode.AUTOMATED) as game:
                game.open(STATE, H)
                self.assertEqual(game.submit("a", STATE.turn, (BUILD, MOVE)).receipt.order_count, 2)
                now = H
                game.close(STATE.turn)
                game.prepare_draws(STATE.turn, {})
            with DurableGame.reopen(path, clock=clock) as game:
                game.resolve(STATE.turn)
                game.publish(STATE.turn)
                self.assertEqual(game.report("a").knowledge.own_fleets, (OwnFleet("FA", "N", 3, 0, 0),))

    def test_checkpoint_vieux_et_nouveau_format_compatible_sans_migration(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "t02.sqlite"
            now = H - TICK
            clock = lambda: now
            initial = (PublishedReport(VIEW_A), PublishedReport(VIEW_B))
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
