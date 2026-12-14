from dataclasses import asdict, replace
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, CAPTURE_PROFILE, COMBAT_CHAINS_PROFILE, FLEE_PROFILE, Fleet, InvalidTurn,
    ObservationResearchPlayer, Order, RouteOrder, UnsupportedScenario, World,
)
from nebula.duel import NavalForce, resolve_exchange
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet, TotalFleet, WorldDetails, WorldIntel, preview, project_report
from nebula.publication import PublishedReport
from nebula.turns import Mode
from test_combat_tour import A, B, FIRE_A, FIRE_B, STATE as DUEL_STATE, resolve
from test_research_turn import MEMBERS, record
from test_turns import H, TICK
from parite_fuzz import before_p8


STATE = replace(
    DUEL_STATE, profile=FLEE_PROFILE,
    players=tuple(ObservationResearchPlayer(**asdict(p)) for p in DUEL_STATE.players),
    worlds=(*tuple(replace(w, links=(*w.links, "B0")) if w.id == "N" else w for w in DUEL_STATE.worlds),
            World("B0", ("N",), (9, 9), "B", 10, 10, 0, 0, 0, 0)),
)
MOVE = Order("a-fuite", "B", Action.MOVE, "FB", "B0")
A_VIEW = replace(A, worlds=tuple(replace(w, links=(*w.links, "B0")) if w.id == "N" else w
                                 for w in A.worlds) + (WorldIntel("B0"),))
B_VIEW = replace(B, worlds=tuple(replace(w, links=(*w.links, "B0")) if w.id == "N" else w
                                 for w in B.worlds) +
                           (WorldIntel("B0", 3, ("N",), (9, 9), WorldDetails("B", 10, 10, 0, 0, 0, 0, 0)),))


def run(*orders, state=STATE):
    return resolve(orders, state=state)


class FleeTurnTests(unittest.TestCase):
    def test_miria_gaskor_effective_defence_is_halved_then_survivors_move(self):
        result = run(FIRE_A, MOVE)
        self.assertEqual(result, run(MOVE, FIRE_A))
        before = record(result.phase("13").fleets, "FB")
        after = record(result.phase("14").fleets, "FB")
        self.assertEqual((before.world, before.vc, before.vt, before.cargo_mp), ("N", 4, 13, 12))
        self.assertEqual((after.world, after.vc, after.vt, after.cargo_mp), ("B0", 0, 9, 12))
        self.assertEqual(record(result.final.fleets, "FA").vc, 18)
        self.assertEqual([(e.kind, e.subject, e.target, e.amount) for e in result.events if e.phase == "14"],
                         [("tir_flotte", "FA", "FB", None), ("perte_vc_combat", "FB", "FA", 4),
                          ("perte_vt_combat", "FB", "FA", 4), ("deplacement", "FB", "B0", None)])
        self.assertEqual(result.draws, ())
        # Le cas stationnaire du même profil reste celui de la p. 38, pas la fuite.
        self.assertEqual(record(run(FIRE_A).final.fleets, "FB"), replace(before, vc=0, vt=2, cargo_mp=4))
        self.assertEqual(record(run(MOVE).final.fleets, "FB"), replace(before, world="B0"))

    def test_exact_defence_and_overloaded_cargo_keep_the_attested_calculation(self):
        a = NavalForce(18, 0, 0, 67, 90, 1)
        b = NavalForce(4, 13, 12, 55, 100, 2)
        waiting = resolve_exchange(a, b, a_fires=True, b_fires=False)
        flight = resolve_exchange(a, b, a_fires=True, b_fires=False, b_flees=True)
        self.assertEqual((waiting.at_b.hit, waiting.at_b.defence), (13, Fraction(917, 850)))
        self.assertEqual((flight.at_b.hit, flight.at_b.defence), (13, Fraction(917, 1700)))
        self.assertEqual(resolve_exchange(b, a, a_fires=False, b_fires=True, a_flees=True).at_a, flight.at_b)
        # Avec 29 MP de départ, 10 pertes laissent 7 VT et une capacité de 14.
        loaded = replace(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], cargo_mp=29)))
        r = run(FIRE_A, MOVE, state=loaded)
        self.assertEqual(record(r.final.fleets, "FB"), Fleet("FB", "B", "B0", 0, 7, 14))
        self.assertEqual(next(e.amount for e in r.events if e.kind == "perte_mp_combat"), 15)

    def test_older_profiles_still_reject_and_unchanged_duels_agree(self):
        baseline = run(FIRE_A, FIRE_B)
        self.assertEqual(record(baseline.final.fleets, "FA").vc, 11)
        self.assertEqual(record(baseline.final.fleets, "FB").vt, 2)
        for profile in (COMBAT_CHAINS_PROFILE, CAPTURE_PROFILE):
            older = replace(STATE, profile=profile)
            with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "fuite_combat_hors_tranche"):
                run(FIRE_A, MOVE, state=older)
            # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
            run(FIRE_A, MOVE, state=older)
            self.assertEqual(run(FIRE_A, FIRE_B, state=older).final, baseline.final)

    def test_disputed_routes_concentrated_attacks_chains_and_destroyed_fugitives_stay_guarded(self):
        with self.assertRaisesRegex(InvalidTurn, "ordres_exclusifs"):
            run(FIRE_A, FIRE_B, MOVE)
        with self.assertRaisesRegex(UnsupportedScenario, "deplacement_hors_saut_direct"):
            run(FIRE_A, replace(MOVE, target="N"))
        route = RouteOrder("a-fuite", "B", Action.ROUTE, "FB", path=("B0", "N"))
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "fuite_combat_hors_tranche"):
            run(FIRE_A, route)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE_A, route)
        tiny = replace(STATE, fleets=(STATE.fleets[0], replace(STATE.fleets[1], vc=1, vt=0, cargo_mp=0)))
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "fuite_flotte_detruite_hors_tranche"):
            run(FIRE_A, MOVE, state=tiny)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE_A, MOVE, state=tiny)
        extra = replace(STATE, fleets=(*STATE.fleets, Fleet("FA2", "A", "N", 3, 0, 0),
                                      Fleet("FB2", "B", "N", 3, 0, 0)))
        concentrated = Order("tir-double", "A", Action.FIRE, "FA2", "FB")
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "tirs_concentres_hors_tranche"):
            run(FIRE_A, MOVE, concentrated, state=extra)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE_A, MOVE, concentrated, state=extra)
        chain = Order("tir-chaine", "B", Action.FIRE, "FB2", "FA")
        with before_p8(None), self.assertRaisesRegex(UnsupportedScenario, "fuite_combat_non_isole_hors_tranche"):
            run(FIRE_A, MOVE, chain, state=extra)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE_A, MOVE, chain, state=extra)

    def test_disjoint_combat_and_attested_capture_at_a_fugitives_destination(self):
        state = replace(STATE,
                        worlds=tuple(replace(w, owner="A") if w.id == "B0" else w for w in STATE.worlds),
                        fleets=(STATE.fleets[0], replace(STATE.fleets[1], peaceful=False),
                                Fleet("FA2", "A", "A0", 10, 0, 0), Fleet("FB2", "B", "A0", 10, 0, 0)))
        shot_a = Order("autre-tir-a", "A", Action.FIRE, "FA2", "FB2")
        shot_b = Order("autre-tir-b", "B", Action.FIRE, "FB2", "FA2")
        orders = (shot_a, FIRE_A, shot_b, MOVE)
        result = run(*orders, state=state)
        self.assertEqual(result, run(*reversed(orders), state=state))
        self.assertEqual(record(result.final.fleets, "FB"), Fleet("FB", "B", "B0", 0, 9, 12, False))
        self.assertEqual(record(result.final.fleets, "FA2").vc, 4)
        self.assertEqual(record(result.final.fleets, "FB2").vc, 3)
        self.assertEqual(record(result.phase("14").worlds, "B0").owner, "A")
        self.assertEqual(record(result.phase("capture").worlds, "B0").owner, "B")

    def test_published_preview_does_not_anticipate_the_move_or_cargo(self):
        seen = (DetailedFleet("FB", "B", "N", 4, 13),)
        before = preview(A_VIEW, FLEE_PROFILE, (FIRE_A,), foreign_fleets=seen)
        self.assertTrue(before.review.accepted)
        self.assertEqual(before.certain, ())
        self.assertNotIn(MOVE.id, repr(before))
        result = run(FIRE_A, MOVE)
        first, second = (project_report(result, v) for v in (A_VIEW, B_VIEW))
        self.assertEqual(first.foreign_fleets, ())
        self.assertIsNone(record(first.knowledge.worlds, "B0").details)
        self.assertEqual(record(second.knowledge.own_fleets, "FB").cargo_mp, 12)
        self.assertEqual(record(second.knowledge.own_fleets, "FB").world, "B0")

    def test_flight_dossier_replays_after_sqlite_reopen(self):
        now = H - TICK
        clock = lambda: now
        reports = (PublishedReport(A_VIEW, (DetailedFleet("FB", "B", "N", 4, 13),)),
                   PublishedReport(B_VIEW, (TotalFleet("FA", "A", "N", 18),)))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "fuite.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (FIRE_A,)).receipt)
                self.assertIsNotNone(db.submit("compte-B", 4, (MOVE,)).receipt)
                now = H
                db.close(4)
                db.prepare_seed(4, "89" * 32)
                db.resolve(4)
                self.assertEqual(db.report("compte-B"), reports[1])
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-B", 3), reports[1])
                self.assertEqual(record(db.report("compte-B").knowledge.own_fleets, "FB").world, "B0")
                payload = capture_replay(db, 4)
                resolved = db._read()[0]._publication._resolved[4].result
            path.unlink()
            self.assertEqual(replay(payload), resolved)
