"""R02 VII.1.5 : une flotte en guerre et immobile au monde traversé."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, FLEET_AMBUSH_PROFILE, MINING_CONVENTIONS_PROFILE, Fleet, Order, RouteOrder, UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.knowledge import OwnFleet, project_report
from nebula.publication import PublishedReport
from nebula.turns import Mode
from test_observation_research_turn import A_REPORT, B_REPORT, STATE as BASE, prior_view, run
from test_radar_projection import change
from test_research_turn import MEMBERS, record
from test_turns import H, TICK
from parite_fuzz import before_d, before_l, before_p8


STATE = replace(BASE, profile=FLEET_AMBUSH_PROFILE,
                fleets=(Fleet("FA", "A", "A0", 12, 0, 10), Fleet("FB", "B", "N", 3, 1, 0, False)))
ROUTE = RouteOrder("traverser", "A", Action.ROUTE, "FA", path=("N", "S"))
STOP = Order("arriver", "A", Action.MOVE, "FA", "N")


def report(prior, state=STATE):
    visible = prior_view(prior, state, "empereur" if prior.player == "A" else "antiquaire")
    return replace(visible, own_fleets=tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp)
                                           for f in state.fleets if f.owner == prior.player))


class FleetAmbushTests(unittest.TestCase):
    def test_doubles_vc_and_vt_attack_when_crossing_and_continues_with_survivors(self):
        result = run(ROUTE, state=STATE)
        # B : (3*50 + 30)*2/100 donne 3,6, arrondi à 4 touches.
        # A : défense 100% avec facteur de charge 1+10/12, soit 8 pertes.
        self.assertEqual(record(result.final.fleets, "FA"), Fleet("FA", "A", "S", 4, 0, 4))
        self.assertEqual(record(result.final.fleets, "FB"), record(STATE.fleets, "FB"))
        trace = [(e.kind, e.target, e.amount) for e in result.events if e.phase == "14"]
        self.assertEqual(trace, [
            ("saut_trajet", "N", None),
            ("embuscade", "N", None),
            ("perte_vc_embuscade", "FB", 8),
            ("perte_mp_embuscade", "FB", 6),
            ("saut_trajet", "S", None),
        ])
        with self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(ROUTE, state=replace(STATE, profile=MINING_CONVENTIONS_PROFILE))

    def test_no_ambush_at_arrival_or_from_peaceful_or_committed_fleet(self):
        at_end = run(STOP, state=STATE)
        self.assertEqual(record(at_end.final.fleets, "FA"), Fleet("FA", "A", "N", 12, 0, 10))
        peaceful = replace(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], peaceful=True)))
        r = run(ROUTE, state=peaceful)
        self.assertEqual(record(r.final.fleets, "FA").vc, 12)
        committed = replace(STATE, fleets=(*STATE.fleets, Fleet("poste", "A", "N", 1, 0, 0)))
        inactive = Order("condition", "B", Action.CONDITIONAL_FIRE, "FB", "poste")
        r = run(ROUTE, inactive, state=committed)
        self.assertEqual(r, run(inactive, ROUTE, state=committed))
        self.assertEqual(record(r.final.fleets, "FA").vc, 12)
        self.assertFalse(next(o for o in r.outcomes if o.id == inactive.id).applied)
        for result in (at_end, r):
            self.assertNotIn("embuscade", {e.kind for e in result.events})

    def test_moving_enemy_foreign_protections_multiple_and_destruction_refused(self):
        moving = Order("mouvement-b", "B", Action.MOVE, "FB", "B0")
        with before_l(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(ROUTE, moving, state=STATE)
        # Lot L (NBL-D208) : une flotte qui part du monde traversé ne fait pas d'embuscade (§ VII.1.5 p. 40).
        crossed = run(ROUTE, moving, state=STATE)
        self.assertEqual(record(crossed.final.fleets, "FA").world, "S")
        self.assertEqual(record(crossed.final.fleets, "FB").world, "B0")
        self.assertEqual(tuple(e.target for e in crossed.events if e.kind == "saut_trajet"), ROUTE.path)
        self.assertNotIn("embuscade", {e.kind for e in crossed.events})
        self.assertEqual(record(crossed.final.fleets, "FA"), record(run(ROUTE, state=replace(
            STATE, fleets=tuple(f for f in STATE.fleets if f.id != "FB"))).final.fleets, "FA"))
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(ROUTE, state=change(STATE, "N", vi=1))
        multiple = replace(STATE, fleets=(*STATE.fleets, Fleet("second", "B", "N", 1, 0, 0, False)))
        with before_d(), self.assertRaisesRegex(UnsupportedScenario, "embuscade_multiple_ou_neutre_hors_tranche"):
            run(ROUTE, state=multiple)
        # Lot Q, bloc D (NBL-D243, NBL-D244) : protections et flottes multiples embusquent ensemble (tir concentré).
        for state in (change(STATE, "N", vi=1, owner="B", population=10, cap=10), multiple):
            self.assertIn("embuscade", {e.kind for e in run(ROUTE, state=state).events})
        # Les protections d'un monde neutre lèvent toujours (le joueur neutre n'a pas de niveau d'ATT).
        with self.assertRaisesRegex(UnsupportedScenario, "interaction_en_trajet_hors_tranche"):
            run(ROUTE, state=change(STATE, "N", vi=1))
        small = replace(STATE, fleets=(replace(STATE.fleets[0], vc=2, cargo_mp=0), STATE.fleets[1]))
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "embuscade_flotte_detruite_hors_tranche"):
            run(ROUTE, state=small)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(ROUTE, state=small)

    def test_cyclic_extremities_are_not_counted_as_another_ambush(self):
        loop = replace(ROUTE, path=("N", "A0", "N"))
        with self.assertRaisesRegex(UnsupportedScenario, "embuscade_revisite_extremite_hors_tranche"):
            run(loop, state=STATE)
        home = change(STATE, "A0", industries=0)
        home = replace(home, fleets=(home.fleets[0], replace(home.fleets[1], world="A0")))
        with self.assertRaisesRegex(UnsupportedScenario, "embuscade_revisite_extremite_hors_tranche"):
            run(loop, state=home)
        peaceful = replace(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], peaceful=True)))
        got = run(loop, state=peaceful)
        self.assertEqual(record(got.final.fleets, "FA"), Fleet("FA", "A", "N", 12, 0, 10))
        self.assertEqual(tuple(e.target for e in got.events if e.kind == "saut_trajet"), loop.path)
        self.assertNotIn("embuscade", {e.kind for e in got.events})

    def test_isolated_ambush_and_direct_depletion_on_another_world_can_coexist(self):
        state = replace(STATE, fleets=(*STATE.fleets, Fleet("chasseur", "A", "B0", 6, 0, 0),
                                       Fleet("transport", "B", "B0", 0, 1, 0)))
        strike = Order("tir-distinct", "A", Action.FIRE, "chasseur", "transport")
        result = run(ROUTE, strike, state=state)
        self.assertEqual(result, run(strike, ROUTE, state=state))
        self.assertEqual(record(result.final.fleets, "transport"), Fleet("transport", None, "B0", 0, 0, 0, False))
        self.assertEqual(record(result.final.fleets, "FA").vc, 4)
        self.assertEqual(record(result.final.fleets, "FA").world, "S")

    def test_private_report_and_durable_replay_after_removing_database(self):
        a, b = (report(x) for x in (A_REPORT, B_REPORT))
        r = run(ROUTE, state=STATE)
        self.assertEqual(project_report(r, b), project_report(run(state=STATE), b))
        self.assertEqual(record(project_report(r, a).knowledge.own_fleets, "FA").cargo_mp, 4)
        self.assertFalse(project_report(r, a).knowledge.encounters)
        now = H - TICK
        def clock():
            return now
        with TemporaryDirectory() as directory:
            path = Path(directory) / "embuscade.sqlite3"
            with DurableGame.create(path, MEMBERS, (PublishedReport(a), PublishedReport(b)), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                self.assertEqual(game.submit("compte-A", 4, (ROUTE,)).receipt.order_count, 1)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                self.assertEqual(game.report("compte-A").knowledge.turn, 3)
                game.publish(4)
            with DurableGame.reopen(path, clock=clock) as game:
                observed = game.report("compte-A")
                self.assertEqual(record(observed.knowledge.own_fleets, "FA").cargo_mp, 4)
                expected = game._read()[0]._publication._resolved[4].result
                package = capture_replay(game, 4)
            path.unlink()
            self.assertEqual(replay(package), expected)
