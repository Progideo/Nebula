"""R02 VI.2.2 et VIII.1 : oracles de résolution du piratage, D18."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula._piracy_turn import plan_piracy
from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, Event, Fleet, ObservationResearchPlayer, Order, PIRACY_PROFILE, Snapshot,
    UnsupportedScenario, WORLD_PLUNDER_PROFILE,
)
from nebula.durable import DurableGame
from nebula.knowledge import Knowledge, OwnPosturedFleet, TotalFleet, WorldDetails, WorldIntel, preview, project_report
from nebula.local_pilot import open_next
from nebula.publication import PlayerAccessDenied, PublishedReport
from nebula.turns import Mode
from test_research_turn import record
from test_route_turn import finish, world
from test_turns import H, TICK


PLAYERS = (
    ObservationResearchPlayer("A", "pirate", 0, 1, 3, 2),
    ObservationResearchPlayer("B", "antiquaire", 0, 1, 3, 2),
    ObservationResearchPlayer("C", "antiquaire", 0, 1, 3, 2),
)
VICTIM = Fleet("FB", "B", "N", 4, 6, 12, peaceful=False)
WAR = Order("guerre", "A", Action.SET_WAR, "FA")
MOVE = Order("route", "A", Action.MOVE, "FA", "N")


def situation(vc=30, *, victim=VICTIM, protections=(0, 0), owner="B", ready=True,
              pirates_vt=0, extra=(), players=PLAYERS):
    worlds = (world("H", ("N",), "C"),
              replace(world("N", ("P", "H"), owner), vi=protections[0], vp=protections[1]),
              world("P", ("N",), "A"))
    fleets = (Fleet("FA", "A", "N" if ready else "P", vc, pirates_vt, 0, peaceful=not ready), victim, *extra)
    return Snapshot("piratage-d18", 4, "initial", PIRACY_PROFILE, 20, players, worlds, fleets)


def report_seed(state, who):
    player = record(state.players, who)
    own_fleets = tuple(OwnPosturedFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, f.peaceful)
                       for f in state.fleets if f.owner == who)
    sites = {w.id for w in state.worlds if w.owner == who} | {f.world for f in own_fleets}
    neighbors = sites | {n for w in state.worlds if w.id in sites for n in w.links}
    worlds = tuple(WorldIntel(w.id, state.turn - 1, w.links, None, WorldDetails(
        w.owner, w.population, w.cap, w.industries, w.mp, w.mining_capacity, w.vp, w.vi))
        if w.id in sites else WorldIntel(w.id) for w in state.worlds if w.id in neighbors)
    return PublishedReport(Knowledge(state.game, who, state.turn - 1, player.dep, worlds, own_fleets))


class PiracyTurnTests(unittest.TestCase):
    def test_d18_is_inclusive_after_capture_not_a_second_world_capture(self):
        for count, expected in ((29, "B"), (30, "A"), (31, "A")):
            with self.subTest(vc=count):
                state = situation(count)
                result = finish(state, ())
                capture = result.phase("capture")
                self.assertIsNone(record(capture.worlds, "N").owner)
                self.assertEqual(record(result.phase("16").fleets, "FB"), VICTIM)
                self.assertEqual(record(result.phase("piratage").fleets, "FB").owner, expected)
                self.assertEqual(record(result.final.fleets, "FB"), replace(VICTIM, owner=expected))
                self.assertIsNone(record(result.final.worlds, "N").owner)
                self.assertEqual(result.draws, ())
                self.assertEqual(result.outcomes, ())
                self.assertEqual(result.score("A").motives, (("flottes_possedees", 5 if count == 29 else 10),))
                self.assertEqual([e for e in result.events if e.kind == "piratage_flotte"],
                                 [] if count == 29 else [Event("piratage", "piratage_flotte", "FB", "A", "B")])
                reordered = replace(state, worlds=state.worlds[::-1], fleets=state.fleets[::-1])
                self.assertEqual(finish(reordered, ()), result)

    def test_d18_excludes_peaceful_defence_and_transfers_the_entire_fleet_in_war(self):
        victim = replace(VICTIM, peaceful=True)
        # Le tour compte l'arrivée effective et les postures du poids 1.
        state = situation(1, victim=victim, ready=False)
        result = finish(state, (MOVE, WAR))
        self.assertEqual(record(result.phase("14").fleets, "FA").world, "N")
        self.assertEqual(record(result.phase("16").fleets, "FB"), victim)
        self.assertEqual(record(result.final.fleets, "FB"), replace(victim, owner="A", peaceful=False))
        self.assertEqual(result, finish(state, (WAR, MOVE)))
        self.assertEqual(record(finish(state, (MOVE,)).final.fleets, "FB"), victim)
        self.assertEqual(record(finish(situation(0, victim=victim, pirates_vt=100), ()).final.fleets, "FB"), victim)

    def test_counts_only_pirate_war_vc_and_foreign_vi_vp_once_each(self):
        other = replace(VICTIM, vc=1, vt=1, cargo_mp=0)
        # 2 vaisseaux en guerre et 3 protections non possédées : 15 VC nécessaires.
        for count, expected in ((14, "B"), (15, "A")):
            result = finish(situation(count, victim=other, protections=(2, 1), pirates_vt=50), ())
            self.assertEqual(record(result.final.fleets, "FB").owner, expected)
            self.assertEqual(record(result.final.worlds, "N").owner, "B")
        own_site = situation(6, victim=other, protections=(2, 1), owner="A")
        self.assertEqual(record(finish(own_site, ()).final.fleets, "FB").owner, "A")
        self.assertEqual(record(finish(situation(14, victim=other, protections=(2, 1), owner=None), ())
                                .final.fleets, "FB").owner, "B")
        second = Fleet("FA2", "A", "N", 5, 0, 0, peaceful=False)
        self.assertEqual(record(finish(situation(25, extra=(second,)), ()).final.fleets, "FB").owner, "A")

    def test_planner_includes_directional_allies_in_defence_but_does_not_take_them(self):
        ally = Fleet("FC", "C", "N", 4, 0, 0, peaceful=False)
        def plan(vc, allies):
            state = situation(vc, extra=(ally,))
            return plan_piracy(*({r.id: r for r in records} for records in (state.worlds, state.fleets, state.players)),
                               alliances=allies)
        self.assertEqual(plan(41, frozenset({("A", "C")})), ())
        self.assertEqual(plan(42, frozenset({("A", "C")})), (("FB", "A"),))
        self.assertEqual(plan(42, frozenset({("C", "A")})), (("FB", "A"), ("FC", "A")))

    def test_ordinary_capture_and_piracy_are_distinct_even_for_an_empty_fleet(self):
        envelope = Fleet("F0", "B", "N", 0, 0, 0)
        result = finish(situation(extra=(envelope,)), ())
        self.assertIsNone(record(result.phase("capture").fleets, "F0").owner)
        self.assertEqual(record(result.final.fleets, "F0"), replace(envelope, owner="A", peaceful=False))
        self.assertIsNone(record(result.final.worlds, "N").owner)
        self.assertEqual(result.score("A").delta, 15)

    def test_no_cascade_between_pirates_and_snapshot_exclusions_stay_explicit(self):
        rival = replace(PLAYERS[2], role="pirate")
        contested = situation(30, extra=(Fleet("FC", "C", "N", 30, 0, 0, peaceful=False),),
                              players=(*PLAYERS[:2], rival))
        self.assertFalse(any(e.kind == "piratage_flotte" for e in finish(contested, ()).events))
        old = replace(situation(), profile=WORLD_PLUNDER_PROFILE)
        with self.assertRaisesRegex(UnsupportedScenario, "classe_hors_tranche"):
            finish(old, ())
        old = replace(old, players=(replace(PLAYERS[0], role="empereur"), *PLAYERS[1:]))
        self.assertNotIn("piratage", {frame.phase for frame in finish(old, ()).phases})
        with self.assertRaisesRegex(UnsupportedScenario, "pillage_du_pirate_hors_tranche"):
            finish(situation(), (Order("piller", "A", Action.PLUNDER_WORLD, "P"),))
        with self.assertRaisesRegex(UnsupportedScenario, "cargaison_piratage_hors_tranche"):
            finish(situation(players=(replace(PLAYERS[0], car=1), *PLAYERS[1:])), ())

    def test_reports_and_preview_use_player_visibility_only(self):
        state = situation(1, victim=replace(VICTIM, peaceful=True), ready=False)
        seed_a, seed_b, seed_c = (report_seed(state, who).knowledge for who in "ABC")
        result = finish(state, (WAR, MOVE))
        a, b, c = (project_report(result, prior) for prior in (seed_a, seed_b, seed_c))
        self.assertEqual(record(a.knowledge.own_fleets, "FB"), OwnPosturedFleet("FB", "N", 4, 6, 12, False))
        self.assertFalse(any(f.id == "FB" for f in b.knowledge.own_fleets))
        self.assertEqual(record(b.foreign_fleets, "FB"), TotalFleet("FB", "A", "N", 10))
        self.assertFalse(hasattr(record(b.foreign_fleets, "FB"), "cargo_mp"))
        self.assertEqual((b.orders, b.score.motives), ((), ()))
        changed = replace(state, fleets=(state.fleets[0], replace(VICTIM, cargo_mp=3)))
        other = finish(changed, (WAR, MOVE))
        self.assertFalse(any(e.kind == "piratage_flotte" for e in other.events))
        self.assertEqual(c, project_report(other, seed_c))
        alternative_seed_a = report_seed(changed, "A").knowledge
        self.assertEqual(seed_a, alternative_seed_a)
        self.assertEqual(preview(seed_a, PIRACY_PROFILE, (WAR, MOVE)),
                         preview(alternative_seed_a, PIRACY_PROFILE, (WAR, MOVE)))

    def test_resolution_publishes_after_reopen_and_replays_without_database(self):
        state = situation()
        members = {f"compte-{who}": who for who in "ABC"}
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "piratage.sqlite3"
            with DurableGame.create(path, members, tuple(report_seed(state, p) for p in "ABC"), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(state, H)) as db:
                refused = db.submit("compte-A", 4, (Order("piller", "A", Action.PLUNDER_WORLD, "P"),))
                self.assertIsNone(refused.receipt)
                self.assertIn("pillage_du_pirate_hors_tranche", {d.code for d in refused.review.diagnostics})
                self.assertIsNotNone(db.submit("compte-A", 4, ()).receipt)
                now = H
                db.close(4)
                db.prepare_draws(4, {})
                db.resolve(4)
                with self.assertRaises(PlayerAccessDenied):
                    db.report("compte-A", 4)
            with DurableGame.reopen(path, clock=clock) as db:
                db.publish(4)
                a = db.report("compte-A", 4)
                self.assertFalse(record(a.knowledge.own_fleets, "FB").peaceful)
                self.assertEqual(a.score.total, 10)
                self.assertFalse(db.report("compte-B", 4).knowledge.own_fleets)
                next_state = open_next(db, 4, H + timedelta(hours=1), "tour-suivant")
                following = finish(next_state, ())
                self.assertEqual(record(following.final.worlds, "N").owner, "A")
                self.assertEqual(following.score("A").total, 20)
                dossier = capture_replay(db, 4)
            path.unlink()
            self.assertEqual(replay(dossier), finish(state, ()))
