"""R02 VII.4 et D15–D27 : reprendre une flotte devenue neutre au tour précédent."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, EMPTY_FLEET_CAPTURE_TREASURES_PROFILE, Event, Order
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet
from nebula.local_pilot import next_snapshot
from nebula.publication import PlayerAccessDenied
from nebula.turns import Mode, TurnFlowError
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS, seeds
from test_research_turn import record
from test_treasure_fleet_depletion_pilot import ATTACKER, MOVE, RELIC, SHOT, STATE as PREVIOUS, TARGET
from test_turns import H, TICK
from test_web import request


STATE = replace(PREVIOUS, profile=EMPTY_FLEET_CAPTURE_TREASURES_PROFILE, fleets=tuple(
    replace(fleet, peaceful=True) if fleet.id == ATTACKER.id else fleet for fleet in PREVIOUS.fleets
))
WAR = Order("faire-camp", "A", Action.SET_WAR, ATTACKER.id)


class TreasureEmptyFleetCapturePilotTests(unittest.TestCase):
    def test_epave_neutre_un_tour_puis_capturee_et_comptee_au_suivant(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(replace(view, foreign_fleets=(
            DetailedFleet(TARGET.id, TARGET.owner, TARGET.world, TARGET.vc, TARGET.vt),
        )) if view.knowledge.player == "A" else view for view in seeds(STATE))
        vacant = replace(TARGET, owner=None, vc=0, vt=0, cargo_mp=0, peaceful=False)
        captured = replace(vacant, owner="A")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "capture-tresor-neutre.sqlite"
            with DurableGame.create(path, MEMBERS, reports, clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                for account, order in (("compte-A", SHOT), ("compte-B", MOVE)):
                    self.assertIsNotNone(game.submit(account, 4, (order,)).receipt)
                now = H
                closed = game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                neutral = game._read()[0]._publication._resolved[4].result
                self.assertEqual(neutral.treasures, (RELIC,))
                self.assertEqual(record(neutral.final.fleets, TARGET.id), vacant)
                self.assertIn(Event("capture", "neutralisation_flotte_vide", TARGET.id, "B", "P"), neutral.events)
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-A", 4)

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), closed)
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(4)
                    game.publish(4)
                for account in MEMBERS:
                    self.assertNotIn("tresors_ordinaires", dict(game.report(account, 4).score.motives))

                future = next_snapshot(game, 4, "capture-neutre-r5")
                self.assertEqual(future.treasures, (RELIC,))
                self.assertEqual(record(future.fleets, TARGET.id), vacant)
                usurped = replace(future, fleets=tuple(
                    captured if fleet.id == TARGET.id else fleet for fleet in future.fleets
                ))
                with self.assertRaisesRegex(TurnFlowError, "contenants_de_tresors_differents"):
                    game.open(usurped, H + TICK)
                game.open(future, H + TICK)
                self.assertIsNotNone(game.submit("compte-A", 5, (WAR,)).receipt)
                now = H + TICK
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                claimed = game._read()[0]._publication._resolved[5].result
                self.assertEqual(record(claimed.phase("14").fleets, TARGET.id), vacant)
                self.assertEqual(record(claimed.phase("capture").fleets, TARGET.id), captured)
                self.assertIn(Event("capture", "capture_flotte_vide", TARGET.id, "A", "P"), claimed.events)
                self.assertEqual(claimed.treasures, (RELIC,))
                self.assertIsNone(game.own_archive("compte-A"))
                game.publish(5)
                self.assertEqual(dict(game.report("compte-A", 5).score.motives)["tresors_ordinaires"], 15)
                self.assertNotIn("tresors_ordinaires", dict(game.report("compte-B", 5).score.motives))
                app = create_app(game, profile=STATE.profile, enable_archive=True, clock=clock)
                for account in MEMBERS:
                    self.assertNotIn(RELIC.id, request(app, "tour=5", account=account)["body"])
                proofs = tuple(capture_replay(game, turn) for turn in (4, 5))

            path.unlink()
            self.assertEqual(tuple(map(replay, proofs)), (neutral, claimed))
