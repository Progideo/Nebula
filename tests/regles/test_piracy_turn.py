"""Le piratage automatique des flottes (R02 § VI.2.2 et VIII.1, NBL-D18)."""

from dataclasses import replace
import unittest

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import OwnPosturedFleet, TotalFleet
from nebula.partie.known_worlds import WorldDetails, WorldIntel
from nebula.partie.order_review.review import validate
from nebula.partie.projection import project_report
from nebula.regles.orders import COMPLETE_PROFILE, CRUEL_PROFILE, Action, Order, game_profile
from nebula.regles.piracy_turn import plan_piracy
from nebula.regles.result import Event
from nebula.regles.state import Fleet, ObservationResearchPlayer
from tests.aides.parties import avec, etat, rapport
from tests.regles.test_research_turn import record
from tests.regles.test_route_turn import finish, world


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
    return etat("piratage-d18", 4, "initial", COMPLETE_PROFILE, 20, players, worlds, fleets)


def report_seed(state, who):
    player = record(state.players, who)
    own_fleets = tuple(OwnPosturedFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, f.peaceful)
                       for f in state.fleets if f.owner == who)
    sites = {w.id for w in state.worlds if w.owner == who} | {f.world for f in own_fleets}
    neighbors = sites | {n for w in state.worlds if w.id in sites for n in w.links}
    worlds = tuple(WorldIntel(w.id, state.turn - 1, w.links, None, WorldDetails(
        w.owner, w.population, w.cap, w.industries, w.mp, w.mining_capacity, w.vp, w.vi))
        if w.id in sites else WorldIntel(w.id) for w in state.worlds if w.id in neighbors)
    return rapport(Knowledge(state.game, who, state.turn - 1, player.dep, worlds, own_fleets))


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
                reordered = avec(state, worlds=state.worlds[::-1], fleets=state.fleets[::-1])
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

    def test_en_cruel_toute_classe_pirate_a_vingt_contre_un(self):
        """Un vaisseau et un VP adverses demandent 40 VC. Une partie standard garde ce droit au Pirate (NBL-D509)."""
        empires = tuple(replace(p, role="empereur") for p in PLAYERS)
        victim = replace(VICTIM, vc=1, vt=0, cargo_mp=0)
        idle = Fleet("FC", "C", "N", 0, 5, 0, peaceful=True)

        def owners(vc, profile):
            state = situation(vc, victim=victim, protections=(0, 1), extra=(idle,), players=empires)
            final = finish(replace(state, profile=profile), ()).final
            return record(final.fleets, "FB").owner, record(final.fleets, "FC").owner, record(final.worlds, "N").owner

        for vc, profile, expected in ((39, CRUEL_PROFILE, "BC"), (40, CRUEL_PROFILE, "AA"),
                                      (40, game_profile(cruel=True, diplomacy=True), "AA"), (99, COMPLETE_PROFILE, "BC")):
            with self.subTest(vc=vc, profile=profile):
                self.assertEqual(owners(vc, profile), (*expected, "B"))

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
        changed = avec(state, fleets=(state.fleets[0], replace(VICTIM, cargo_mp=3)))
        other = finish(changed, (WAR, MOVE))
        self.assertFalse(any(e.kind == "piratage_flotte" for e in other.events))
        self.assertEqual(c, project_report(other, seed_c))
        alternative_seed_a = report_seed(changed, "A").knowledge
        self.assertEqual(seed_a, alternative_seed_a)
        self.assertEqual(validate(seed_a, COMPLETE_PROFILE, (WAR, MOVE)),
                         validate(alternative_seed_a, COMPLETE_PROFILE, (WAR, MOVE)))
