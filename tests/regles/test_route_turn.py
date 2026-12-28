"""Un trajet de plusieurs mondes : distance, fuite et arrivée."""

from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.durable import DurableGame
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnFleet
from nebula.partie.known_worlds import WorldIntel
from nebula.partie.order_review.review import validate
from nebula.partie.projection import project_report
from nebula.partie.publication import PublishedReport
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from nebula.regles.errors import InvalidTurn
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, RouteOrder
from nebula.regles.state import Fleet, FrozenOrders, ObservationResearchPlayer, World
from tests.aides.parties import avec, etat, rapport, resoudre
from tests.partie.test_turns import H, TICK


def world(ident, links, owner=None):
    return World(ident, links, (1, 2), owner, 10, 10, 0, 0, 0, 0)


STATE = etat(
    "trajet", 4, "itineraire", COMPLETE_PROFILE, 12,
    (ObservationResearchPlayer("A", "empereur", 1, 1, 3, 1), ObservationResearchPlayer("B", "antiquaire", 0, 1, 3, 1)),
    (world("A0", ("W1",), "A"), world("W1", ("A0", "W2", "EXCLUSIF_A")),
     world("W2", ("W1", "W3")), world("W3", ("W2", "W4")), world("W4", ("W3", "B0")),
     world("B0", ("W4",), "B"), world("EXCLUSIF_A", ("W1",))),
    (Fleet("FA", "A", "A0", 2, 1, 1), Fleet("FB", "B", "B0", 2, 0, 0)),
)
ROUTE = RouteOrder("itin", "A", Action.ROUTE, "FA", path=("W1", "W2", "W3"))
A = Knowledge(STATE.game, "A", 3, 3, (WorldIntel("A0", 3, ("W1",)), WorldIntel("W1", 3, ("A0", "W2")),
                                      WorldIntel("W2", 3, ("W1", "W3")), WorldIntel("W3")),
              (OwnFleet("FA", "A0", 2, 1, 1),))
B = Knowledge(STATE.game, "B", 3, 3, (WorldIntel("B0", 3, ("W4",)), WorldIntel("W4")),
              (OwnFleet("FB", "B0", 2, 0, 0),))


def replace_world(state, ident, **changes):
    return avec(state, worlds=tuple(replace(w, **changes) if w.id == ident else w for w in state.worlds))


def no_draw(*_):
    raise AssertionError("pas de tirage dans cet état")


def finish(state=STATE, orders=(ROUTE,), draw=no_draw):
    return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


class RouteTurnTests(unittest.TestCase):
    def test_three_hops_at_dep_3_without_origin_and_official_visits(self):
        result = finish()
        self.assertEqual(next(f for f in result.phase("11").fleets if f.id == "FA").world, "A0")
        self.assertEqual(next(f for f in result.phase("14").fleets if f.id == "FA").world, "W3")
        self.assertEqual(next(f for f in result.final.fleets if f.id == "FA"), replace(STATE.fleets[0], world="W3"))
        self.assertEqual(tuple(e.target for e in result.events if e.kind == "saut_trajet"), ROUTE.path)
        self.assertEqual(tuple((o.id, o.phase, o.applied) for o in result.outcomes), (("itin", "14", True),))
        self.assertEqual(result, finish())

    def test_dep_and_each_link_checked_but_never_start_as_step_one(self):
        for path, error in ((ROUTE.path + ("W4",), "dep_insuffisant"),
                            (("W1", "W3"), "trajet_liaison_invalide"),
                            (("A0", "W1"), "trajet_liaison_invalide"),
                            (("W1", "inconnu"), "trajet_liaison_invalide")):
            with self.subTest(path=path):
                with self.assertRaisesRegex(InvalidTurn, error):
                    finish(orders=(replace(ROUTE, path=path),))
        for invalid in (replace(ROUTE, amount=1), replace(ROUTE, target="W3"),
                        replace(ROUTE, path=("W1",)), replace(ROUTE, path=["W1", "W2"]),
                        Order("itin", "A", Action.ROUTE, "FA")):
            with self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                finish(orders=(invalid,))


    def test_arrival_of_foreign_fleet_during_route_is_conservatively_outside_slice(self):
        state = replace_world(STATE, "W1", links=("A0", "W2", "EXCLUSIF_A", "B0"))
        state = replace_world(state, "B0", links=("W4", "W1"))
        foreign = Order("adverse-prive", "B", Action.MOVE, "FB", "W1")
        self.assertEqual(finish(state).final.fleets[0].world, "W3")
        for orders in ((ROUTE, foreign), (foreign, ROUTE)):
            pass  # AVANT
        # L'arrivée d'un autre joueur sur un monde traversé n'est plus une interaction ; le trajet se résout comme seul,
        # quel que soit l'ordre de saisie (NBL-D208).
        crossed = finish(state, (ROUTE, foreign))
        self.assertEqual(crossed, finish(state, (foreign, ROUTE)))
        self.assertEqual({f.id: f.world for f in crossed.final.fleets}, {"FA": "W3", "FB": "W1"})
        self.assertEqual([e for e in crossed.events if e.subject == "FA" and e.kind == "saut_trajet"],
                         [e for e in finish(state).events if e.subject == "FA" and e.kind == "saut_trajet"])

    def test_empty_fleet_and_tir_sur_flotte_qui_fuit(self):
        empty = avec(STATE, fleets=(replace(STATE.fleets[0], vc=0, vt=0, cargo_mp=0), STATE.fleets[1]))
        result = finish(empty)
        self.assertEqual(result.outcomes[0].reason, "flotte_vide")
        self.assertEqual(result.final.fleets[0].world, "A0")
        self.assertEqual(next(w for w in project_report(result, A).knowledge.worlds if w.id == "W2").seen_turn, 3)
        build_state = replace_world(empty, "A0", industries=1, mp=1)
        build = Order("construction", "A", Action.BUILD_VC, "A0", "FA", 1)
        self.assertEqual(finish(build_state, (ROUTE, build)).final.fleets[0].world, "W3")
        colocated = avec(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], world="A0")))
        fire = Order("tir", "B", Action.FIRE, "FB", "FA")
        # Règles du combat au complet (NBL-D163 à NBL-D168).
        finish(colocated, (ROUTE, fire))


    def test_seeded_replay_same_and_hidden_enemy_mp_does_not_change_preview(self):
        base = replace_world(STATE, "B0", population=7, cap=12)
        variant = replace_world(base, "B0", mp=99004)
        before, after = (finish(state, draw=lambda key, bound: 4) for state in (base, variant))
        self.assertEqual(before, finish(base, draw=lambda key, bound: 4))
        self.assertGreater(len(before.draws), 0)
        self.assertNotEqual(before.final, after.final)
        first, second = (PublishedReport._from_candidate(project_report(result, A)).knowledge
                         for result in (before, after))
        next_route = replace(ROUTE, path=("W2", "W1"))
        self.assertEqual(first, second)
        self.assertTrue(validate(first, COMPLETE_PROFILE, (next_route,)).accepted)
        self.assertEqual(validate(first, COMPLETE_PROFILE, (next_route,)),
                         validate(second, COMPLETE_PROFILE, (next_route,)))

    def test_path_is_frozen_and_reopens_through_sqlite(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(rapport(view) for view in (A, B))
        members = {"compte-A": "A", "compte-B": "B"}
        other = GameTurns(members, reports, clock=clock, mode=Mode.AUTOMATED)
        other.open(STATE, H)
        self.assertIsNotNone(other.submit("compte-A", 4, (replace(ROUTE, path=("W1", "W2")),)).receipt)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "route.sqlite3"
            with DurableGame.create(path, members, reports, clock=clock, mode=Mode.AUTOMATED) as game:
                game.open(STATE, H)
                submitted = game.submit("compte-A", 4, (ROUTE,))
                self.assertIsNotNone(submitted.receipt)
                now = H
                batch = game.close(4)
                self.assertNotEqual(batch.reference.digest, other.close(4).reference.digest)
                self.assertEqual(batch.engine_batch.orders[0].path, ROUTE.path)
                game.prepare_seed(4, "42" * 32)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), batch)
                game.resolve(4)
            with DurableGame.reopen(path, clock=clock) as game:
                game.publish(4)
                self.assertEqual(game.report("compte-A").knowledge.own_fleets[0].world, "W3")
                self.assertNotIn("W2", repr(asdict(game.report("compte-B"))))


if __name__ == "__main__":
    unittest.main()
