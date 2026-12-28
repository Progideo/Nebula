"""La capture ordinaire d'un monde et des flottes vides en orbite (R02 § VII.4, NBL-D15)."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.order_review.review import validate
from nebula.partie.projection import project_report
from nebula.partie.turn_records import Mode
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order, RouteOrder
from nebula.regles.state import Fleet
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_observation_research_turn import A_REPORT, B_REPORT, STATE as OBS, prior_view
from tests.regles.test_radar_projection import change, finish
from tests.regles.test_research_turn import MEMBERS, record


STATE = change(replace(OBS, profile=COMPLETE_PROFILE), "B0", population=10, industries=0, mp=11)
STATE = avec(STATE, fleets=(Fleet("FA", "A", "N", 3, 1, 0), Fleet("FB", "B", "B0", 2, 1, 1)))
WAR = Order("z-guerre", "A", Action.SET_WAR, "FA")
MOVE = Order("a-saut", "A", Action.MOVE, "FA", "B0")


def run(*orders, state=STATE):
    return finish(*orders, state=state)


def set_fleet(state, ident, **changes):
    return avec(state, fleets=tuple(replace(f, **changes) if f.id == ident else f for f in state.fleets))


class CaptureTurnTests(unittest.TestCase):
    def test_unique_armed_direct_arrival_captures_only_after_weight_fourteen(self):
        r = run(WAR, MOVE)
        self.assertEqual(r, run(MOVE, WAR))
        f1 = record(r.phase("1").fleets, "FA")
        f14 = record(r.phase("14").fleets, "FA")
        w14, won, settled = (record(r.phase(p).worlds, "B0") for p in ("14", "capture", "mise_au_point"))
        self.assertEqual((f1.world, f1.peaceful, f14.world, f14.vc), ("N", False, "B0", 3))
        self.assertEqual((w14.owner, won.owner, settled.owner, settled.population, settled.mp),
                         ("B", "A", "A", 10, 11))
        self.assertEqual(record(r.final.fleets, "FB"), STATE.fleets[1])
        self.assertEqual({(o.id, o.phase, o.applied) for o in r.outcomes},
                         {(WAR.id, "1", True), (MOVE.id, "14", True)})
        self.assertEqual(next(e for e in r.events if e.kind == "capture_ordinaire").player, "A")
        self.assertFalse(any(e.kind in ("embuscade", "croissance") for e in r.events))
        calm = run(MOVE)
        self.assertEqual(record(calm.final.worlds, "B0").owner, "B")
        self.assertEqual(record(calm.final.worlds, "B0").population, 11)

    def test_protection_keeps_its_owner_and_arrival_is_not_an_ambush(self):
        for stock in ({"vi": 1}, {"vp": 1}):
            with self.subTest(stock=stock):
                protected = change(STATE, "B0", **stock)
                r = run(WAR, MOVE, state=protected)
                self.assertEqual(record(r.final.worlds, "B0").owner, "B")
                self.assertEqual(record(r.final.fleets, "FA"), Fleet("FA", "A", "B0", 3, 1, 0, False))
                self.assertFalse(any(e.kind == "capture_ordinaire" for e in r.events))
                passage = RouteOrder("trajet", "A", Action.ROUTE, "FA", path=("B0", "T"))
                # La protection de B embusque FA à B0 (NBL-D244).
                ambushed = run(WAR, passage, state=protected)
                self.assertIn(("embuscade", "B0"), {(e.kind, e.target) for e in ambushed.events if e.subject == "FA"})

    def test_neutral_populated_world_can_be_captured_but_empty_world_cannot(self):
        neutral = change(STATE, "B0", owner=None)
        r = run(WAR, MOVE, state=neutral)
        self.assertEqual(record(r.phase("capture").worlds, "B0").owner, "A")
        barren = change(neutral, "B0", population=0)
        no_capture = run(WAR, MOVE, state=barren)
        self.assertIsNone(record(no_capture.phase("capture").worlds, "B0").owner)
        self.assertFalse(any(e.kind == "capture_ordinaire" for e in no_capture.events))

    def test_two_armed_owners_neutralize_without_growth_or_fleet_award(self):
        competing = set_fleet(STATE, "FB", peaceful=False)
        r = run(WAR, MOVE, state=competing)
        self.assertIsNone(record(r.final.worlds, "B0").owner)
        self.assertEqual(record(r.final.worlds, "B0").population, 10)
        self.assertEqual(record(r.final.fleets, "FB").owner, "B")
        self.assertEqual(record(r.final.fleets, "FA").owner, "A")
        self.assertTrue(any(e.kind == "neutralisation_monde_dispute" for e in r.events))

    def test_a_world_taken_twice_has_one_capture_link_for_an_authorized_view(self):
        state = change(change(STATE, "N", cap=5), "B0", industries=1, population=11, cap=11)
        migration = Order("émigrer", "B", Action.EMIGRATE, "B0", "N", amount=1)
        result = run(WAR, migration, state=state)
        self.assertEqual(record(result.phase("5").worlds, "N").owner, "B")
        self.assertEqual(record(result.phase("capture").worlds, "N").owner, "A")
        self.assertEqual(project_report(result, A_REPORT).captures, ("N",))
        self.assertEqual(project_report(result, B_REPORT).captures, ("N",))

    def test_published_capture_preserves_previous_observation_rights_and_report_archive(self):
        state = set_fleet(STATE, "FB", world="T")
        b = prior_view(B_REPORT, state, "antiquaire")
        a = prior_view(A_REPORT, state, "empereur")
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as directory:
            path = Path(directory) / "capture.sqlite3"
            reports = tuple(rapport(v) for v in (a, b))
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(state, H)) as game:
                self.assertIsNotNone(game.submit("compte-A", 4, (WAR, MOVE)).receipt)
                now = H
                game.close(4)
                game.prepare_seed(4, "2d" * 32)
                game.resolve(4)
                self.assertEqual(game.report("compte-A"), reports[0])
                game.publish(4)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.report("compte-B", 3), reports[1])
                winner = game.report("compte-A")
                former = game.report("compte-B")
                self.assertIn("B0", winner.captures)
                self.assertNotIn("B0", former.captures)
                self.assertEqual(record(winner.knowledge.worlds, "B0").details.owner, "A")
                self.assertEqual(record(former.knowledge.worlds, "B0"), record(b.worlds, "B0"))
                self.assertFalse(validate(former.knowledge, COMPLETE_PROFILE,
                                         (Order("ancien-monde", "B", Action.RESEARCH_DEP, "B0", amount=1),)).accepted)
                dossier = capture_replay(game, 4)
                self.assertEqual(dossier, capture_replay(game, 4))
                self.assertEqual(replay(dossier), game._read()[0]._publication._resolved[4].result)
        observed = project_report(run(WAR, MOVE), prior_view(B_REPORT, STATE, "antiquaire"))
        self.assertEqual(record(observed.knowledge.worlds, "B0").details.owner, "A")
        self.assertIn("B0", observed.captures)
