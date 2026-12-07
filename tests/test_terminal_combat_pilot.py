"""Pilote v5 fictif : gel, accord, dernier tour, archives et rejeu sans base."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    AMBUSH_SUPPRESSION_PROFILE, COMBAT_PILOT_PROFILE, MINING_PILOT_PROFILE, Action, Fleet, Order, UnsupportedScenario,
)
from nebula.durable import DurableGame
from nebula.knowledge import TotalFleet, WorldDetails
from nebula.local_pilot import open_next
from nebula.publication import OwnArchive, PlayerAccessDenied, PublishedReport
from nebula.turns import AuthorizationDenied, Mode, Role, TurnFlowError
from nebula.web import create_app
from test_ambush_suppression_turn import STATE as SUPPRESSION, SUPPRESS
from test_ambush_turn import A_REPORT, B_REPORT, ROUTE, STATE as AMBUSH, report, run
from test_pilot_end_to_end import request
from test_research_turn import MEMBERS, record
from test_turns import H, TICK


STATE = replace(AMBUSH, profile=COMBAT_PILOT_PROFILE, final_turn=4,
                fleets=(*AMBUSH.fleets, Fleet("chasseur", "A", "B0", 6, 0, 0),
                        Fleet("transport", "B", "B0", 0, 1, 1)))
FIRE = Order("tir-distinct", "A", Action.FIRE, "chasseur", "transport")
REFEREE = "compte-arbitre-fictif"


def previous_reports():
    a, b = (report(prior, STATE) for prior in (A_REPORT, B_REPORT))
    home = record(STATE.worlds, "B0")
    details = WorldDetails(home.owner, home.population, home.cap, home.industries, home.mp, home.mining_capacity,
                           home.vp, home.vi)
    a = replace(a, worlds=tuple(replace(w, seen_turn=3, details=details, links=home.links) if w.id == "B0" else w
                                for w in a.worlds))
    return (PublishedReport(a, (TotalFleet("transport", "B", "B0", 1),)),
            PublishedReport(b, (TotalFleet("chasseur", "A", "B0", 6),)))


class TerminalCombatPilotTests(unittest.TestCase):
    def test_final_turn_refereed_ambush_and_direct_depletion_on_another_world(self):
        now = H - TICK
        clock = lambda: now
        reports = previous_reports()
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "pilote-v5.sqlite3"
            with DurableGame.create(path, MEMBERS, reports, clock=clock, mode=Mode.REFEREED, referee=REFEREE,
                                    first_turn=(STATE, H)) as game:
                self.assertEqual(game.submit("compte-A", 4, (ROUTE,)).receipt.order_count, 1)
                accepted = game.submit("compte-A", 4, (ROUTE, FIRE)).receipt
                self.assertEqual((accepted.revision, accepted.order_count), (2, 2))
                self.assertIsNone(game.receipt("compte-B", 4))
                now = H
                with self.assertRaisesRegex(TurnFlowError, "depot_tardif"):
                    game.submit("compte-B", 4, ())
                frozen = game.close(4)
                self.assertEqual(frozen.onr, ("B",))
                self.assertEqual(frozen.required_role, Role.REFEREE)
                self.assertEqual(tuple(r.receipt for r in frozen.accepted), (accepted,))
                self.assertEqual(frozen.reference.snapshot_revision, STATE.revision)
                self.assertEqual({o.action for o in frozen.engine_batch.orders}, {Action.ROUTE, Action.FIRE})
                game.prepare_draws(4, {})
                with self.assertRaisesRegex(TurnFlowError, "autorisation_requise"):
                    game.resolve(4)
                with self.assertRaises(AuthorizationDenied):
                    game.authorize("compte-A", frozen.reference, "Sans habilitation")
                with self.assertRaises(AuthorizationDenied):
                    game.authorize(REFEREE, replace(frozen.reference, digest="0" * 64), "Mauvais lot")
                approval = game.authorize(REFEREE, frozen.reference, "Accord fictif sur le gel")
                self.assertEqual((approval.role, approval.reference, approval.recorded_at),
                                 (Role.REFEREE, frozen.reference, H))
                self.assertFalse(game.referee_turn(REFEREE, 4).resolved)
                self.assertIsNone(game.own_archive("compte-A"))

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), frozen)
                restored = game.referee_turn(REFEREE, 4)
                self.assertEqual(restored.reference, approval.reference)
                self.assertEqual((restored.approval.recorded_at, restored.approval.reason),
                                 (approval.recorded_at, approval.reason))
                game.resolve(4)
                self.assertTrue(game.referee_turn(REFEREE, 4).resolved)
                self.assertFalse(game.referee_turn(REFEREE, 4).published)
                app = create_app(game, clock=clock, enable_archive=True, enable_submissions=True)
                self.assertEqual(request(app, "/archive", "compte-A")[0], "404 Not Found")
                for account, prior in zip(MEMBERS, reports):
                    self.assertEqual(game.report(account), prior)
                    self.assertIsNone(game.own_archive(account))
                    with self.assertRaises(PlayerAccessDenied):
                        game.report(account, 4)
                game.publish(4)
                game.publish(4)

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.own_archive("compte-A"), OwnArchive(4, "A", 1, 63, False, (4, 3)))
                self.assertEqual(game.own_archive("compte-B"), OwnArchive(4, "B", 2, 0, False, (4, 3)))
                self.assertEqual(game.report("compte-A", 3), reports[0])
                self.assertEqual(game.report("compte-B", 3), reports[1])
                a, b = (game.report(account) for account in MEMBERS)
                self.assertEqual({o.id for o in a.orders}, {ROUTE.id, FIRE.id})
                self.assertEqual(b.orders, ())
                app = create_app(game, clock=clock, enable_archive=True, enable_submissions=True)
                for account, own, other in (("compte-A", "A", "B"), ("compte-B", "B", "A")):
                    status, _, page = request(app, "/archive", account)
                    self.assertEqual(status, "200 OK")
                    self.assertIn(f"<dt>Mon pseudonyme</dt><dd>{own}</dd>", page)
                    self.assertNotIn(f"<dd>{other}</dd>", page)
                    self.assertNotIn("compte-", page)
                    self.assertIsNone(game.player_turn(account))
                    for route in ("/ordres", "/depot"):
                        self.assertEqual(request(app, route, account)[0], "404 Not Found")
                self.assertEqual(request(app, "/archive", REFEREE)[0], "404 Not Found")
                with self.assertRaisesRegex(TurnFlowError, "tour_final_hors_tranche"):
                    open_next(game, 4, H + timedelta(days=1), "interdit")
                expected = game._read()[0]._publication._resolved[4].result
                package = capture_replay(game, 4)
            path.unlink()
            result = replay(package)
        self.assertEqual(result, expected)
        self.assertEqual(record(result.phase("14").fleets, "transport"), Fleet("transport", "B", "B0", 0, 0, 0))
        self.assertEqual(record(result.final.fleets, "transport"), Fleet("transport", None, "B0", 0, 0, 0, False))
        self.assertEqual(record(result.final.fleets, "FA"), Fleet("FA", "A", "S", 4, 0, 4))
        self.assertEqual([(e.target, e.amount) for e in result.events if e.kind == "perte_vc_embuscade"], [("FB", 8)])
        self.assertEqual([(e.target, e.amount) for e in result.events if e.kind == "perte_mp_embuscade"], [("FB", 6)])
        self.assertEqual([(e.subject, e.amount) for e in result.events if e.kind == "perte_mp_combat"], [("transport", 1)])
        world = record(result.final.worlds, "A0")
        self.assertEqual((world.population, world.industries, world.active), (30, 30, 30))
        self.assertEqual((result.score("A").total, result.score("B").total), (63, 0))
        self.assertEqual(result.draws, ())

    def test_v5_retains_the_temporary_world_declaration_without_retroactive_changes(self):
        state = replace(SUPPRESSION, profile=COMBAT_PILOT_PROFILE, final_turn=4)
        safe = run(ROUTE, SUPPRESS, state=state)
        exposed = run(ROUTE, state=state)
        self.assertEqual(record(safe.final.fleets, "FA"), Fleet("FA", "A", "S", 12, 0, 10))
        self.assertEqual(record(exposed.final.fleets, "FA"), Fleet("FA", "A", "S", 4, 0, 4))
        self.assertEqual(record(safe.final.fleets, "FB"), record(exposed.final.fleets, "FB"))
        self.assertEqual(next(o.phase for o in safe.outcomes if o.id == SUPPRESS.id), "1")
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            run(ROUTE, SUPPRESS, state=replace(state, profile=AMBUSH_SUPPRESSION_PROFILE))
        with self.assertRaisesRegex(UnsupportedScenario, "ordre_hors_tranche"):
            run(ROUTE, SUPPRESS, state=replace(state, profile=MINING_PILOT_PROFILE))
