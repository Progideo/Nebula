"""R02 VII.3.6/VIII.1 : chargement puis cadeau d'une flotte porteuse."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, Event, FLEET_GIFT_TREASURES_PROFILE, Order
from nebula.durable import DurableGame
from nebula.local_pilot import next_snapshot
from nebula.publication import PlayerAccessDenied
from nebula.turns import Mode, TurnFlowError
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS, seeds
from test_research_turn import record
from test_static_treasures_turn import WORLD
from test_treasure_transfer_pilot import B_LOAD, PIECE, STATE as TRANSFER_STATE, UNLOAD, reports
from test_turns import H, TICK
from test_web import request


STATE = replace(TRANSFER_STATE, profile=FLEET_GIFT_TREASURES_PROFILE)
GIFT = Order("cadeau-C-vers-B", "C", Action.GIFT_FLEET, "FC", "B")
DROP = Order("poser-B", "B", Action.UNLOAD_TREASURE, PIECE.id)


class TreasureFleetGiftPilotTests(unittest.TestCase):
    def test_le_cadeau_transmet_le_score_et_le_droit_de_larguer_au_tour_suivant(self):
        now = H - TICK
        clock = lambda: now
        initial_reports = tuple(replace(view, known_names=named.known_names)
                                for view, named in zip(reports(STATE), seeds(STATE, {"C": ("B",)})))
        on_board = replace(PIECE, holder="FC")
        on_world = replace(PIECE, location=WORLD, holder="N")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "cadeau-flotte-tresors.sqlite"
            with DurableGame.create(path, MEMBERS, initial_reports, clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                for account, order in (("compte-A", UNLOAD), ("compte-B", B_LOAD), ("compte-C", GIFT)):
                    self.assertIsNotNone(game.submit(account, 4, (order,)).receipt)
                now = H
                closed = game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                result = game._read()[0]._publication._resolved[4].result
                before = record(result.phase("piratage").fleets, "FC")
                self.assertEqual(before.owner, "C")
                self.assertEqual(record(result.phase("17").fleets, "FC"), replace(before, owner="B", peaceful=True))
                self.assertIn(Event("17", "cadeau_flotte", "FC", "C", "B"), result.events)
                self.assertEqual(result.treasures, (on_board,))
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-B", 4)

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), closed)
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(4)
                    game.publish(4)
                    game.publish(4)
                a, b, c = (game.report(f"compte-{p}", 4) for p in "ABC")
                self.assertEqual((a.score.total, b.score.total, c.score.total), (73, 30, 1))
                self.assertEqual(dict(b.score.motives)["tresors_speciaux"], 30)
                self.assertNotIn("tresors_speciaux", dict(c.score.motives))
                self.assertTrue(record(c.orders, GIFT.id).applied)
                self.assertFalse(any(order.id == GIFT.id for order in a.orders))
                app = create_app(game, profile=STATE.profile, clock=clock)
                for account in MEMBERS:
                    self.assertNotIn(PIECE.id, request(app, "tour=4", account=account)["body"])

                future = next_snapshot(game, 4, "cadeau-flotte-tresors-r5")
                self.assertEqual(future.treasures, (on_board,))
                self.assertEqual(record(future.fleets, "FC").owner, "B")
                stale = replace(future, fleets=tuple(
                    replace(f, owner="C") if f.id == "FC" else f for f in future.fleets
                ))
                with self.assertRaisesRegex(TurnFlowError, "contenants_de_tresors_differents"):
                    game.open(stale, H + TICK)
                game.open(future, H + TICK)
                self.assertIsNotNone(game.submit("compte-B", 5, (DROP,)).receipt)
                now = H + TICK
                game.close(5)
                game.prepare_draws(5, {})
                game.resolve(5)
                finished = game._read()[0]._publication._resolved[5].result
                self.assertEqual(finished.treasures, (on_world,))
                game.publish(5)
                self.assertEqual(game.own_archive("compte-B").total, 60)
                self.assertEqual(game.own_archive("compte-C").total, 2)
                proofs = tuple(capture_replay(game, number) for number in (4, 5))

            path.unlink()
            self.assertEqual(tuple(map(replay, proofs)), (result, finished))
