"""R02 V.3/V.5/VIII.1 : un trésor embarqué suit un saut ordinaire direct."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, Event, Order, TREASURE_DIRECT_MOVE_PROFILE
from nebula.durable import DurableGame
from nebula.local_pilot import next_snapshot
from nebula.publication import OwnArchive, PlayerAccessDenied
from nebula.turns import Mode, TurnFlowError
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS
from test_research_turn import record
from test_static_treasures_turn import WORLD
from test_treasure_transfer_pilot import B_LOAD, PIECE, STATE as TRANSFER_STATE, UNLOAD, reports
from test_turns import H, TICK
from test_web import request


STATE = replace(TRANSFER_STATE, profile=TREASURE_DIRECT_MOVE_PROFILE)
MOVE = Order("trajet-C", "C", Action.MOVE, "FC", "P")
DROP = Order("poser-C", "C", Action.UNLOAD_TREASURE, PIECE.id)


class TreasureFleetMovePilotTests(unittest.TestCase):
    def test_charge_puis_saut_direct_et_largage_sur_monde_d_arrivee(self):
        now = H - TICK
        clock = lambda: now
        on_board = replace(PIECE, holder="FC")
        on_world = replace(PIECE, location=WORLD, holder="P")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "trajet-tresor.sqlite"
            with DurableGame.create(path, MEMBERS, reports(STATE), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                for account, order in (("compte-A", UNLOAD), ("compte-B", B_LOAD), ("compte-C", MOVE)):
                    self.assertIsNotNone(game.submit(account, 4, (order,)).receipt)
                now = H
                closed = game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                result = game._read()[0]._publication._resolved[4].result
                before = record(result.phase("12").fleets, "FC")
                self.assertEqual(before.world, "N")
                self.assertEqual(record(result.phase("14").fleets, "FC"), replace(before, world="P"))
                self.assertIn(Event("14", "deplacement", "FC", "C", "P"), result.events)
                self.assertEqual(result.treasures, (on_board,))
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-C", 4)

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), closed)
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(4)
                    game.publish(4)
                    game.publish(4)
                a, b, c = (game.report(f"compte-{p}", 4) for p in "ABC")
                self.assertEqual((a.score.total, b.score.total, c.score.total), (73, 0, 11))
                self.assertTrue(record(c.orders, MOVE.id).applied)
                self.assertFalse(any(order.id == MOVE.id for order in a.orders))
                app = create_app(game, profile=STATE.profile, clock=clock)
                for account in MEMBERS:
                    self.assertNotIn(PIECE.id, request(app, "tour=4", account=account)["body"])

                future = next_snapshot(game, 4, "trajet-tresors-r5")
                self.assertEqual(future.treasures, (on_board,))
                self.assertEqual(record(future.fleets, "FC").world, "P")
                stale = replace(future, fleets=tuple(
                    replace(f, world="N") if f.id == "FC" else f for f in future.fleets
                ))
                with self.assertRaisesRegex(TurnFlowError, "contenants_de_tresors_differents"):
                    game.open(stale, H + TICK)
                game.open(future, H + TICK)
                self.assertIsNotNone(game.submit("compte-C", 5, (DROP,)).receipt)
                now = H + TICK
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                self.assertIsNone(game.own_archive("compte-A"))
                finished = game._read()[0]._publication._resolved[5].result
                self.assertEqual(finished.treasures, (on_world,))
                game.publish(5)
                self.assertEqual(game.own_archive("compte-A"), OwnArchive(5, "A", 1, 156, False, (5, 4, 3)))
                self.assertEqual(game.own_archive("compte-C"), OwnArchive(5, "C", 2, 12, False, (5, 4, 3)))
                proofs = tuple(capture_replay(game, number) for number in (4, 5))

            path.unlink()
            self.assertEqual(tuple(map(replay, proofs)), (result, finished))
