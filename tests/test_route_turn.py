from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula import _checkpoint
from nebula.coloniser import (
    DUEL_PROFILE, ROUTE_PROFILE, SHIPYARD_PROFILE, Action, CombatPlayer, Fleet, FrozenOrders, InvalidTurn,
    Order, RouteOrder, Snapshot, UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import (
    BlackHoleIntel, Knowledge, OwnFleet, WorldDetails, WorldIntel, preview, project_report, validate,
)
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from test_turns import H, TICK
from parite_fuzz import before_l
from parite_fuzz import before_p8
from parite_fuzz import before_d


def world(ident, links, owner=None):
    return World(ident, links, (1, 2), owner, 10, 10, 0, 0, 0, 0)


STATE = Snapshot(
    "trajet", 4, "itineraire", ROUTE_PROFILE, 12,
    (CombatPlayer("A", "empereur", 1, 1, 3, 1), CombatPlayer("B", "antiquaire", 0, 1, 3, 1)),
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
    return replace(state, worlds=tuple(replace(w, **changes) if w.id == ident else w for w in state.worlds))


def no_draw(*_):
    raise AssertionError("pas de tirage dans cet état")


def finish(state=STATE, orders=(ROUTE,), draw=no_draw):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders), draw)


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

    def test_simple_movement_and_exclusivity_unchanged(self):
        single = Order("simple", "A", Action.MOVE, "FA", "W1")
        for profile in (ROUTE_PROFILE, DUEL_PROFILE):
            result = finish(replace(STATE, profile=profile), (single,))
            self.assertEqual(result.final.fleets[0].world, "W1")
            self.assertEqual(tuple(e.kind for e in result.events), ("deplacement",))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            finish(replace(STATE, profile=DUEL_PROFILE))
        with self.assertRaisesRegex(InvalidTurn, "ordres_exclusifs"):
            finish(orders=(ROUTE, single))

    def test_routes_cannot_enter_black_holes(self):
        for ident in ("W1", "W3"):
            with self.subTest(ident=ident):
                state = replace_world(STATE, ident, kind="trou_noir", population=0, cap=0)
                with self.assertRaisesRegex(UnsupportedScenario, "traversee_trou_noir_hors_tranche"):
                    finish(state)

    def test_cumulative_profile_can_build_vt_then_travel(self):
        state = replace_world(STATE, "A0", industries=1, mp=1)
        state = replace(state, fleets=(Fleet("FA", "A", "A0", 0, 0, 0), STATE.fleets[1]))
        world_intel = replace(A.worlds[0], details=WorldDetails("A", 10, 10, 1, 1, 0, 0, 0))
        view = replace(A, worlds=(world_intel, *A.worlds[1:]), own_fleets=(OwnFleet("FA", "A0", 0, 0, 0),))
        build = Order("construction", "A", Action.BUILD_VT, "A0", "FA", 1)
        self.assertTrue(validate(view, ROUTE_PROFILE, (ROUTE, build)).accepted)
        result = finish(state, (ROUTE, build))
        self.assertEqual(result.final.fleets[0], Fleet("FA", "A", "W3", 0, 1, 0))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            finish(replace(state, profile=SHIPYARD_PROFILE), (ROUTE, build))

    def test_possible_transit_interactions_fail_no_result(self):
        protected = replace_world(STATE, "W1", owner="B", vi=1)
        neutral_protection = replace_world(STATE, "W1", vp=1)
        fleet_en_route = replace(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], world="W2")))
        neutral_fleet = replace(STATE, fleets=(*STATE.fleets, Fleet("FN", None, "W2", 0, 0, 0, False)))
        for state in (protected, neutral_protection, fleet_en_route, neutral_fleet):
            with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
                finish(state)
        # Lot Q, bloc D : les VI de B embusquent (Q22, NBL-D244) ; une flotte en paix ou vide n'interagit pas (Q25,
        # NBL-D246) ; les protections d'un monde neutre lèvent toujours.
        self.assertIn("embuscade", {e.kind for e in finish(protected).events})
        for state in (fleet_en_route, neutral_fleet):
            self.assertEqual(finish(state).final.fleets[0].world, "W3")
        with self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            finish(neutral_protection)
        own_protection = replace_world(STATE, "W1", owner="A", vp=1)
        self.assertEqual(finish(own_protection).final.fleets[0].world, "W3")

    def test_arrival_of_foreign_fleet_during_route_is_conservatively_outside_slice(self):
        state = replace_world(STATE, "W1", links=("A0", "W2", "EXCLUSIF_A", "B0"))
        state = replace_world(state, "B0", links=("W4", "W1"))
        foreign = Order("adverse-prive", "B", Action.MOVE, "FB", "W1")
        self.assertEqual(finish(state).final.fleets[0].world, "W3")
        for orders in ((ROUTE, foreign), (foreign, ROUTE)):
            with before_l(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
                finish(state, orders)
        # Lot L (NBL-D208) : l'arrivée d'un autre joueur sur un monde traversé n'est plus une interaction ; le trajet
        # se résout comme seul, quel que soit l'ordre de saisie.
        crossed = finish(state, (ROUTE, foreign))
        self.assertEqual(crossed, finish(state, (foreign, ROUTE)))
        self.assertEqual({f.id: f.world for f in crossed.final.fleets}, {"FA": "W3", "FB": "W1"})
        self.assertEqual([e for e in crossed.events if e.subject == "FA" and e.kind == "saut_trajet"],
                         [e for e in finish(state).events if e.subject == "FA" and e.kind == "saut_trajet"])

    def test_empty_fleet_and_tir_sur_flotte_qui_fuit(self):
        empty = replace(STATE, fleets=(replace(STATE.fleets[0], vc=0, vt=0, cargo_mp=0), STATE.fleets[1]))
        result = finish(empty)
        self.assertEqual(result.outcomes[0].reason, "flotte_vide")
        self.assertEqual(result.final.fleets[0].world, "A0")
        self.assertEqual(next(w for w in project_report(result, A).knowledge.worlds if w.id == "W2").seen_turn, 3)
        build_state = replace_world(empty, "A0", industries=1, mp=1)
        build = Order("construction", "A", Action.BUILD_VC, "A0", "FA", 1)
        self.assertEqual(finish(build_state, (ROUTE, build)).final.fleets[0].world, "W3")
        colocated = replace(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], world="A0")))
        fire = Order("tir", "B", Action.FIRE, "FB", "FA")
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "fuite_combat_hors_tranche"):
            finish(colocated, (ROUTE, fire))
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        finish(colocated, (ROUTE, fire))

    def test_author_report_knows_own_visits_only_and_preview_cannot_know_hidden_facts(self):
        result = finish()
        own_report = project_report(result, A)
        third_party = project_report(result, B)
        visited = {world.id: world for world in own_report.knowledge.worlds}
        self.assertTrue(all(visited[key].seen_turn == 4 for key in ROUTE.path))
        self.assertIsNone(visited["EXCLUSIF_A"].seen_turn)
        self.assertTrue(all(visited[key].coordinates is None for key in ROUTE.path))
        for secret in ("W1", "W2", "W3", "EXCLUSIF_A", "itin", "saut_trajet"):
            self.assertNotIn(secret, repr(asdict(third_party)))
        self.assertEqual(own_report.knowledge.encounters, ())

        endpoint = replace_world(STATE, "W3", owner="B", vi=1)
        endpoint = replace(endpoint, fleets=(STATE.fleets[0], replace(STATE.fleets[1], world="W3")))
        local_report = project_report(finish(endpoint), B)
        self.assertEqual(tuple(f.world for f in local_report.foreign_fleets), ("W3",))
        self.assertEqual(local_report.knowledge.encounters, ("A",))
        local_knowledge = {w.id: w for w in local_report.knowledge.worlds}
        self.assertIsNone(local_knowledge["W2"].seen_turn)  # Voisin connu, pas trace du trajet d'A.
        self.assertNotIn("W1", local_knowledge)

        a_preview = preview(A, ROUTE_PROFILE, (ROUTE,))
        self.assertTrue(a_preview.review.accepted)
        self.assertEqual((a_preview.certain, a_preview.conditional[0].path), ((), ROUTE.path))
        self.assertEqual(a_preview, preview(A, ROUTE_PROFILE, (ROUTE,)))  # Même rapport, aucun état réel en entrée.
        for world_intel in (WorldIntel("W2"), BlackHoleIntel("W2", 3)):
            partial = replace(A, worlds=tuple(w if w.id != "W2" else world_intel for w in A.worlds))
            self.assertFalse(validate(partial, ROUTE_PROFILE, (ROUTE,)).accepted)
        self.assertFalse(validate(replace(A, dep=2), ROUTE_PROFILE, (ROUTE,)).accepted)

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
        self.assertTrue(preview(first, ROUTE_PROFILE, (next_route,)).review.accepted)
        self.assertEqual(preview(first, ROUTE_PROFILE, (next_route,)),
                         preview(second, ROUTE_PROFILE, (next_route,)))

    def test_path_is_frozen_and_reopens_through_sqlite(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(PublishedReport(view) for view in (A, B))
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

    def test_legacy_checkpoint_and_digest_match_before_route_work(self):
        from test_coloniser_n import VIEW_A, VIEW_B
        from test_publication import ACCOUNT_A, MEMBERS, STATE as LEGACY, VIEW_C
        from test_turns import A_MOVE

        now = H - TICK
        clock = lambda: now
        reports = tuple(PublishedReport(view) for view in (VIEW_A, VIEW_B, VIEW_C))
        app = GameTurns(MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED)
        app.open(LEGACY, H)
        self.assertIsNotNone(app.submit(ACCOUNT_A, 4, (A_MOVE,)).receipt)
        now = H
        batch = app.close(4)
        payload = _checkpoint.capture(app, {})
        # Empreintes calculées sur l'implémentation précédente, avant les changements T11b.
        self.assertEqual(batch.reference.digest, "fcde310d1a8df771cbaf60a1f44850da15499bfc17223ba2439adaf7b161cb5a")
        self.assertEqual(sha256(payload.encode()).hexdigest(),
                         "f95451666960794fcfca86ade1bb65265e41233aa1568dfc5cd0a71213467810")
        resumed, plans = _checkpoint.restore(payload, clock)
        self.assertEqual(resumed.close(4), batch)
        self.assertEqual(_checkpoint.capture(resumed, plans), payload)


if __name__ == "__main__":
    unittest.main()
