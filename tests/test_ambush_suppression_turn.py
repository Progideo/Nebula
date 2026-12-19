"""Oracles du Z m ciblé au poids 1, dans la tranche d'orbite attestée."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, AMBUSH_SUPPRESSION_PROFILE, CATALOGUE, FLEET_AMBUSH_PROFILE, Fleet, InvalidTurn, Order,
    UnsupportedScenario, exclusive_conflicts,
)
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet, WorldDetails, preview, project_report, validate
from nebula.publication import PublishedReport
from nebula.turns import Mode
from test_ambush_turn import A_REPORT, B_REPORT, ROUTE, STATE as BASE, report, run
from test_radar_projection import change
from test_research_turn import MEMBERS, record
from test_turns import H, TICK
from parite_fuzz import before_d


STATE = change(replace(BASE, profile=AMBUSH_SUPPRESSION_PROFILE), "N", owner="B", population=10, cap=10)
SUPPRESS = Order("laisser-passer", "B", Action.SUPPRESS_AMBUSH, "N")


def view_b(state=STATE):
    known = report(B_REPORT, state)
    n = record(state.worlds, "N")
    details = WorldDetails(n.owner, n.population, n.cap, n.industries, n.mp, n.mining_capacity, n.vp, n.vi)
    worlds = tuple(replace(w, seen_turn=known.turn, details=details, links=n.links) if w.id == "N" else w
                   for w in known.worlds)
    return replace(known, worlds=worlds)


class AmbushSuppressionTests(unittest.TestCase):
    def test_world_declaration_suppresses_ambush_but_does_not_change_posture_or_travel(self):
        self.assertEqual((CATALOGUE[SUPPRESS.action].historical, CATALOGUE[SUPPRESS.action].phase), ("Z m", "1"))
        self.assertFalse(CATALOGUE[SUPPRESS.action].exclusive)
        before = run(ROUTE, state=STATE)
        self.assertEqual(record(before.final.fleets, "FA"), Fleet("FA", "A", "S", 4, 0, 4))
        suppressed = run(ROUTE, SUPPRESS, state=STATE)
        self.assertEqual(suppressed, run(SUPPRESS, ROUTE, state=STATE))
        self.assertEqual(record(suppressed.final.fleets, "FA"), Fleet("FA", "A", "S", 12, 0, 10))
        self.assertEqual(record(suppressed.final.fleets, "FB"), record(STATE.fleets, "FB"))
        self.assertEqual(record(suppressed.final.worlds, "N").owner, "B")
        self.assertEqual([(e.phase, e.subject, e.player) for e in suppressed.events if e.kind == "annulation_embuscade"],
                         [("1", "N", "B")])
        self.assertEqual(tuple(e.target for e in suppressed.events if e.kind == "saut_trajet"), ROUTE.path)
        self.assertFalse(any(e.kind == "embuscade" for e in suppressed.events))
        self.assertEqual(suppressed.draws, ())

    def test_declaration_expires_and_does_not_cover_other_worlds(self):
        first = run(SUPPRESS, ROUTE, state=STATE)
        reverse = replace(ROUTE, path=("N", "A0"))
        later = replace(STATE, turn=5, revision="suite", worlds=first.final.worlds,
                        fleets=first.final.fleets, players=first.players)
        result = run(reverse, state=later)
        self.assertEqual(record(result.final.fleets, "FA"), Fleet("FA", "A", "A0", 4, 0, 4))
        self.assertIn("embuscade", {e.kind for e in result.events})
        elsewhere = run(replace(SUPPRESS, subject="B0"), ROUTE, state=STATE)
        self.assertEqual(record(elsewhere.final.fleets, "FA"), Fleet("FA", "A", "S", 4, 0, 4))

    def test_owned_protections_can_be_suppressed_without_resolving_their_fire(self):
        batteries = change(STATE, "N", vi=1, vp=2)
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(ROUTE, state=batteries)
        # Lot Q, bloc D (Q22, NBL-D244) : sans `Z m`, les VI et VP de B embusquent FA.
        self.assertIn("embuscade", {e.kind for e in run(ROUTE, state=batteries).events})
        safe = run(ROUTE, SUPPRESS, state=batteries)
        self.assertEqual(record(safe.final.fleets, "FA"), Fleet("FA", "A", "S", 12, 0, 10))
        world = record(safe.final.worlds, "N")
        self.assertEqual((world.owner, world.vi, world.vp), ("B", 1, 2))

    def test_not_exclusive_and_does_not_neutralize_a_direct_fire(self):
        state = replace(STATE, fleets=(*STATE.fleets, Fleet("poste", "A", "N", 10, 0, 0)))
        fire = Order("riposte-active", "B", Action.FIRE, "FB", "poste")
        self.assertEqual(exclusive_conflicts((fire, SUPPRESS)), ())
        r = run(fire, SUPPRESS, ROUTE, state=state)
        non_suppressed = run(fire, ROUTE, state=state)
        self.assertEqual(r.final, non_suppressed.final)
        self.assertLess(record(r.final.fleets, "poste").vc, 10)
        self.assertEqual([o.phase for o in r.outcomes if o.id == SUPPRESS.id], ["1"])
        self.assertTrue(next(o.applied for o in r.outcomes if o.id == fire.id))

    def test_wrong_ownership_bad_shape_foreign_or_moving_fleets_remain_outside_slice(self):
        for illegal in (replace(SUPPRESS, player="A"), replace(SUPPRESS, subject="FB"), replace(SUPPRESS, subject="S")):
            with self.subTest(order=illegal), self.assertRaisesRegex(InvalidTurn, "annulation_embuscade_monde_non_possede"):
                run(illegal, state=STATE)
        for illegal in (replace(SUPPRESS, subject=""), replace(SUPPRESS, target="FB"), replace(SUPPRESS, amount=1)):
            with self.subTest(order=illegal), self.assertRaisesRegex(InvalidTurn, "ordre_mal_forme"):
                run(illegal, state=STATE)
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(SUPPRESS, state=replace(STATE, profile=FLEET_AMBUSH_PROFILE))
        other = replace(STATE, fleets=(*STATE.fleets, Fleet("poste", "A", "N", 1, 0, 0, False)))
        with self.assertRaisesRegex(UnsupportedScenario, "annulation_embuscade_forces_tierces_hors_tranche"):
            run(ROUTE, SUPPRESS, state=other)
        move = Order("partir", "B", Action.MOVE, "FB", "B0")
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(ROUTE, SUPPRESS, move, state=STATE)
        # Lot Q, bloc D (Q24, NBL-D245) : `Z m` sur le monde d'un trajet croisé ; FA passe sans embuscade.
        crossed = run(ROUTE, SUPPRESS, move, state=STATE)
        self.assertNotIn("embuscade", {e.kind for e in crossed.events})
        self.assertEqual(record(crossed.final.fleets, "FA").world, ROUTE.path[-1])

    def test_preview_and_reports_keep_the_declaration_private(self):
        a, b = report(A_REPORT, STATE), view_b()
        self.assertTrue(validate(b, STATE.profile, (SUPPRESS,)).accepted)
        self.assertFalse(validate(a, STATE.profile, (replace(SUPPRESS, player="A"),)).accepted)
        older = replace(b, worlds=tuple(replace(w, seen_turn=b.turn - 1) if w.id == "N" else w for w in b.worlds))
        self.assertFalse(validate(older, STATE.profile, (SUPPRESS,)).accepted)
        simulation = preview(b, STATE.profile, (SUPPRESS,))
        self.assertEqual((simulation.certain, len(simulation.conditional)), ((), 1))
        r = run(ROUTE, SUPPRESS, state=STATE)
        traveller, owner = (project_report(r, view) for view in (a, b))
        self.assertEqual(tuple(o.id for o in traveller.orders), (ROUTE.id,))
        self.assertEqual(tuple(o.id for o in owner.orders), (SUPPRESS.id,))
        self.assertNotIn(SUPPRESS.id, repr(traveller))

    def test_official_submit_and_replay_persist_only_the_frozen_order(self):
        a, b = report(A_REPORT, STATE), view_b()
        reports = (PublishedReport(a, (DetailedFleet("FB", "B", "N", 3, 1),)), PublishedReport(b))
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "z.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as game:
                self.assertEqual(game.submit("compte-B", 4, (SUPPRESS,)).receipt.order_count, 1)
                self.assertEqual(game.submit("compte-A", 4, (ROUTE,)).receipt.order_count, 1)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                self.assertEqual(game.report("compte-A"), reports[0])
                game.publish(4)
                result = game._read()[0]._publication._resolved[4].result
            with DurableGame.reopen(path, clock=clock) as game:
                actual = record(game.report("compte-A", 4).knowledge.own_fleets, "FA")
                self.assertEqual((actual.world, actual.vc, actual.cargo_mp), ("S", 12, 10))
                self.assertEqual(game.report("compte-B", 4).orders[0].phase, "1")
                payload = capture_replay(game, 4)
            path.unlink()
            self.assertEqual(replay(payload), result)
