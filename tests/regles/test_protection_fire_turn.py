from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.known_fleets import OwnFleet, TotalFleet
from nebula.partie.projection import project_report
from nebula.partie.turn_records import Mode
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from nebula.regles.state import Fleet
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_combat_tour import resolve
from tests.regles.test_industry_turn import revise_view
from tests.regles.test_observation_research_turn import A_REPORT, B_REPORT, STATE as OBS
from tests.regles.test_radar_projection import change
from tests.regles.test_research_turn import MEMBERS, record


STATE = change(replace(OBS, profile=COMPLETE_PROFILE), "B0", vi=16, vp=0, industries=12, mp=17)
STATE = avec(STATE, fleets=(Fleet("FA", "A", "B0", 26, 0, 0), Fleet("FB", "B", "B0", 8, 0, 0)))
FIRE = Order("tir-protections", "A", Action.FIRE_PROTECTIONS, "FA")
COUNTER = Order("riposte-b", "B", Action.CONDITIONAL_FIRE, "FB", "FA")


def run(*orders, state=STATE):
    return resolve(orders, state=state)


def view(previous, state=STATE):
    known = revise_view(previous, state, role="empereur" if previous.player == "A" else "antiquaire")
    own = tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in state.fleets if f.owner == previous.player)
    visible = {f.world for f in own} | {w.id for w in state.worlds if w.owner == previous.player}
    return avec(previous, own_fleets=own, worlds=tuple(record(known.worlds, w.id) if w.id in visible else w
                                                        for w in previous.worlds))


def update_fleet(state, ident, **fields):
    return avec(state, fleets=tuple(replace(f, **fields) if f.id == ident else f for f in state.fleets))


def target(result, phase="14"):
    return record(result.phase(phase).worlds, "B0")


class ProtectionFireTurnTests(unittest.TestCase):

    def test_ground_fire_is_an_aggression_and_uses_snapshot_before_counterfire(self):
        r = run(FIRE, COUNTER)
        self.assertEqual(r, run(COUNTER, FIRE))
        self.assertEqual(record(r.final.fleets, "FA").vc, 22)
        self.assertEqual(target(r).vi, 3)  # Calculé avec 26 VC, jamais avec les 22 survivants.
        self.assertTrue(next(o for o in r.outcomes if o.id == COUNTER.id).applied)
        self.assertEqual(record(run(COUNTER).final.fleets, "FA").vc, 26)
        self.assertEqual(record(run(FIRE).final.fleets, "FA").vc, 26)

    def test_mixed_protections_only_when_all_destroyed_r_j03_and_capture_order(self):
        case = change(update_fleet(STATE, "FA", vc=8), "B0", vi=2, vp=2)
        r = run(FIRE, state=case)
        before = target(r, "13")
        self.assertEqual(target(r), replace(before, vi=0, vp=0))
        self.assertEqual(target(r, "capture").owner, "B")  # Tir en paix, pas une mise en guerre implicite.
        partial = change(case, "B0", vi=5, vp=2)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE, state=partial)

        # 10 VT en guerre frappent 3 fois à CAtt 30, sans déclencher IV.7.
        invasion = change(update_fleet(STATE, "FA", vc=0, vt=10, peaceful=False), "B0", vi=2, vp=1)
        won = run(FIRE, state=invasion)
        self.assertEqual((target(won).vi, target(won).vp, target(won).owner), (0, 0, "B"))
        self.assertEqual(target(won, "capture").owner, "A")
        self.assertEqual((target(won, "mise_au_point").population, target(won, "mise_au_point").industries), (20, 12))


    def test_early_construction_is_in_snapshot_and_excess_never_spills_into_world(self):
        bare = change(STATE, "B0", vi=1)
        built = Order("renfort", "B", Action.BUILD_VI, "B0", amount=4)
        after = run(FIRE, built, state=bare)
        before = target(after, "13")
        self.assertEqual((before.vi, before.mp), (5, 13))
        self.assertEqual(target(after), replace(before, vi=0))
        mixed_built = replace(built, action=Action.BUILD_VP)
        mixed = change(STATE, "B0", vi=14)
        # Lot P8 (NBL-D163 à NBL-D168) : la règle complète s'applique là où ce profil refusait.
        run(FIRE, mixed_built, state=mixed)


    def test_sqlite_replay_and_publication_preserve_the_prior_view(self):
        now = H - TICK
        clock = lambda: now
        old = (rapport(view(A_REPORT)), rapport(view(B_REPORT), (TotalFleet("FA", "A", "B0", 26),)))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "protections.sqlite"
            with DurableGame.create(path, MEMBERS, old, clock=clock, mode=Mode.AUTOMATED, first_turn=(STATE, H)) as db:
                self.assertIsNotNone(db.submit("compte-A", 4, (FIRE,)).receipt)
                self.assertIsNotNone(db.submit("compte-B", 4, (COUNTER,)).receipt)
                now = H
                db.close(4)
                db.prepare_seed(4, "66" * 32)
                db.resolve(4)
                self.assertEqual(db.report("compte-A"), old[0])
                db.publish(4)
            with DurableGame.reopen(path, clock=clock) as db:
                self.assertEqual(db.report("compte-A", 3), old[0])
                self.assertEqual(record(db.report("compte-A").knowledge.worlds, "B0").details.vi, 3)
                payload = capture_replay(db, 4)
                expected = db._read()[0]._publication._resolved[4].result
            path.unlink()
            self.assertEqual(replay(payload), expected)
        source = project_report(run(FIRE), view(B_REPORT))
        self.assertEqual(record(source.knowledge.worlds, "B0").details.vi, 3)
        self.assertFalse(source.orders)
