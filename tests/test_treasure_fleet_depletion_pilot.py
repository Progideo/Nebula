"""D27 et D15 : les trésors suivent l'enveloppe après des tirs orbitaux."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, DEPLETED_FLEET_TREASURES_PROFILE, Event, Fleet, Order
from nebula.durable import DurableGame
from nebula.knowledge import DetailedFleet
from nebula.local_pilot import next_snapshot
from nebula.publication import PlayerAccessDenied
from nebula.turns import Mode, TurnFlowError
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS, seeds
from test_research_turn import record
from test_static_treasures_turn import WORLD
from test_treasure_fleet_move_turn import CARRIER, MOVE, RELIC, SUPPORT
from test_turns import H, TICK
from test_web import request


ATTACKER = Fleet("FA", "A", "P", 18, 0, 0, peaceful=False)
TARGET = replace(SUPPORT, vc=1, vt=1, cargo_mp=3)
SHOT = Order("tir-fuite-B", "A", Action.FIRE, ATTACKER.id, TARGET.id)
DROP = Order("poser-A-au-tour-suivant", "A", Action.UNLOAD_TREASURE, RELIC.id)
STATE = replace(
    CARRIER, profile=DEPLETED_FLEET_TREASURES_PROFILE, final_turn=5,
    players=tuple(replace(p, role="empereur", att=4, defence=2, car=1) if p.id == "A"
                  else replace(p, att=2, defence=1) if p.id == "B" else p for p in CARRIER.players),
    fleets=tuple(TARGET if f.id == TARGET.id else f for f in CARRIER.fleets) + (ATTACKER,),
)


class TreasureFleetDepletionPilotTests(unittest.TestCase):
    def test_fuite_videe_puis_capture_et_largage_apres_reprise(self):
        now = H - TICK
        clock = lambda: now
        reports = tuple(replace(view, foreign_fleets=(
            DetailedFleet(TARGET.id, TARGET.owner, TARGET.world, TARGET.vc, TARGET.vt),
        )) if view.knowledge.player == "A" else view for view in seeds(STATE))
        vacant = replace(TARGET, vc=0, vt=0, cargo_mp=0)
        captured = replace(vacant, owner="A", peaceful=False)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "flotte-videe-tresor.sqlite"
            with DurableGame.create(path, MEMBERS, reports, clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                for account, order in (("compte-A", SHOT), ("compte-B", MOVE)):
                    self.assertIsNotNone(game.submit(account, 4, (order,)).receipt)
                now = H
                closed = game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                result = game._read()[0]._publication._resolved[4].result
                self.assertEqual(record(result.phase("14").fleets, TARGET.id), vacant)
                self.assertEqual(record(result.phase("capture").fleets, TARGET.id), captured)
                self.assertNotIn("deplacement", {e.kind for e in result.events})
                outcome = next(o for o in result.outcomes if o.id.endswith(MOVE.id))
                self.assertEqual((outcome.applied, outcome.reason), (False, "flotte_vide"))
                self.assertIn(Event("capture", "capture_flotte_vide", TARGET.id, "A", "P"), result.events)
                self.assertEqual(result.treasures, (RELIC,))
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-A", 4)

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), closed)
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(4)
                    game.publish(4)
                    game.publish(4)
                a, b = (game.report(f"compte-{player}", 4) for player in "AB")
                self.assertEqual(dict(a.score.motives)["tresors_ordinaires"], 15)
                self.assertNotIn("tresors_ordinaires", dict(b.score.motives))
                self.assertFalse(record(b.orders, MOVE.id).applied)
                self.assertFalse(any(order.id == SHOT.id for order in b.orders))
                app = create_app(game, profile=STATE.profile, clock=clock)
                for account in MEMBERS:
                    self.assertNotIn(RELIC.id, request(app, "tour=4", account=account)["body"])

                future = next_snapshot(game, 4, "flotte-videe-r5")
                self.assertEqual(future.treasures, (RELIC,))
                self.assertEqual(record(future.fleets, TARGET.id), captured)
                restored = replace(future, fleets=tuple(
                    replace(f, owner="B") if f.id == TARGET.id else f for f in future.fleets
                ))
                with self.assertRaisesRegex(TurnFlowError, "contenants_de_tresors_differents"):
                    game.open(restored, H + TICK)
                game.open(future, H + TICK)
                self.assertIsNotNone(game.submit("compte-A", 5, (DROP,)).receipt)
                now = H + TICK
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                finished = game._read()[0]._publication._resolved[5].result
                self.assertEqual(finished.treasures, (replace(RELIC, location=WORLD, holder="P"),))
                self.assertIsNone(game.own_archive("compte-A"))
                game.publish(5)
                self.assertTrue(record(game.report("compte-A", 5).orders, DROP.id).applied)
                proofs = tuple(capture_replay(game, turn) for turn in (4, 5))

            path.unlink()
            self.assertEqual(tuple(map(replay, proofs)), (result, finished))
