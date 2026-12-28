"""Oracles du Z m ciblé au poids 1, dans la tranche d'orbite attestée."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.known_fleets import DetailedFleet
from nebula.partie.known_worlds import WorldDetails
from nebula.partie.turn_records import Mode
from nebula.regles.order_shape import exclusive_conflicts
from nebula.regles.orders import CATALOGUE, COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_ambush_turn import ROUTE, STATE as BASE, report, run
from tests.regles.test_observation_research_turn import A_REPORT, B_REPORT
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import MEMBERS, record


STATE = change(replace(BASE, profile=COMPLETE_PROFILE), "N", owner="B", population=10, cap=10)
SUPPRESS = Order("laisser-passer", "B", Action.SUPPRESS_AMBUSH, "N")


def view_b(state=STATE):
    known = report(B_REPORT, state)
    n = record(state.worlds, "N")
    details = WorldDetails(n.owner, n.population, n.cap, n.industries, n.mp, n.mining_capacity, n.vp, n.vi)
    worlds = tuple(replace(w, seen_turn=known.turn, details=details, links=n.links) if w.id == "N" else w
                   for w in known.worlds)
    return avec(known, worlds=worlds)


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
        later = avec(STATE, turn=5, revision="suite", worlds=first.final.worlds,
                        fleets=first.final.fleets, players=first.players)
        result = run(reverse, state=later)
        self.assertEqual(record(result.final.fleets, "FA"), Fleet("FA", "A", "A0", 4, 0, 4))
        self.assertIn("embuscade", {e.kind for e in result.events})
        elsewhere = run(replace(SUPPRESS, subject="B0"), ROUTE, state=STATE)
        self.assertEqual(record(elsewhere.final.fleets, "FA"), Fleet("FA", "A", "S", 4, 0, 4))

    def test_owned_protections_can_be_suppressed_without_resolving_their_fire(self):
        batteries = change(STATE, "N", vi=1, vp=2)
        # Lot Q, bloc D (Q22, NBL-D244) : sans `Z m`, les VI et VP de B embusquent FA.
        self.assertIn("embuscade", {e.kind for e in run(ROUTE, state=batteries).events})
        safe = run(ROUTE, SUPPRESS, state=batteries)
        self.assertEqual(record(safe.final.fleets, "FA"), Fleet("FA", "A", "S", 12, 0, 10))
        world = record(safe.final.worlds, "N")
        self.assertEqual((world.owner, world.vi, world.vp), ("B", 1, 2))

    def test_not_exclusive_and_does_not_neutralize_a_direct_fire(self):
        state = avec(STATE, fleets=(*STATE.fleets, Fleet("poste", "A", "N", 10, 0, 0)))
        fire = Order("riposte-active", "B", Action.FIRE, "FB", "poste")
        self.assertEqual(exclusive_conflicts((fire, SUPPRESS)), ())
        r = run(fire, SUPPRESS, ROUTE, state=state)
        non_suppressed = run(fire, ROUTE, state=state)
        self.assertEqual(r.final, non_suppressed.final)
        self.assertLess(record(r.final.fleets, "poste").vc, 10)
        self.assertEqual([o.phase for o in r.outcomes if o.id == SUPPRESS.id], ["1"])
        self.assertTrue(next(o.applied for o in r.outcomes if o.id == fire.id))


    def test_official_submit_and_replay_persist_only_the_frozen_order(self):
        a, b = report(A_REPORT, STATE), view_b()
        reports = (rapport(a, (DetailedFleet("FB", "B", "N", 3, 1),)), rapport(b))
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
