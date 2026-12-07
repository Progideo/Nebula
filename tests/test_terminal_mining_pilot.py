"""Quatre conventions en un dernier tour, puis archives privées et rejeu."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import (
    Action, Fleet, FrozenOrders, MINING_CONVENTIONS_PROFILE, MINING_PILOT_PROFILE, MiningWorld, Order,
    UnsupportedScenario, World, resolve_turn,
)
from nebula.durable import DurableGame
from nebula.knowledge import Knowledge, OwnFleet, TotalFleet, WorldDetails, WorldIntel
from nebula.publication import OwnArchive, PublishedReport
from nebula.turns import Mode
from nebula.web import create_app
from test_concentrated_fire_turn import A_TO_B, C_TO_B, STATE as INPUT
from test_pilot_end_to_end import request
from test_research_turn import record
from test_turns import H, TICK


WORLDS = (
    record(INPUT.worlds, "N"),
    MiningWorld("S", ("N", "U"), (1, 1), "A", 7, 8, 0, 0, 10, 0, possession_turns=1),
    World("U", ("S", "T"), (2, 1), "A", 11, 11, 1, 4, 0, 0),
    World("T", ("U",), (3, 1), None, 4, 8, 0, 9, 3, 0),
)
STATE = replace(INPUT, profile=MINING_PILOT_PROFILE, final_turn=4, worlds=WORLDS,
                fleets=(*INPUT.fleets, Fleet("SONDE-A", "A", "S", 2, 1, 3)))
PROBE = Order("sonde", "A", Action.PROBE_VC, "SONDE-A", "N")
EMIGRATION = Order("prise-mine", "A", Action.EMIGRATE, "U", "T", amount=1)
DRAW = (STATE.game, STATE.turn, "mise_au_point", "croissance", "S", 0)
ORDERS = (A_TO_B, C_TO_B, PROBE, EMIGRATION)


def report(player):
    own = tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in STATE.fleets if f.owner == player)
    orbit = {f.world for f in own}
    published = []
    for world in WORLDS:
        if player == "A" or world.id == "N":
            details = WorldDetails(world.owner, world.population, world.cap, world.industries, world.mp,
                                   world.mining_capacity, world.vp, world.vi)
            published.append(WorldIntel(world.id, 3, world.links, details=details))
    foreign = tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt) for f in STATE.fleets
                    if f.world in orbit and f.owner != player)
    return PublishedReport(Knowledge(STATE.game, player, 3, 3, tuple(published), own), foreign)


class TerminalMiningPilotTests(unittest.TestCase):
    def test_terminal_archive_uses_all_four_arbitrages(self):
        old = replace(STATE, profile=MINING_CONVENTIONS_PROFILE)
        with self.assertRaisesRegex(UnsupportedScenario, "fin_de_partie"):
            resolve_turn(old, FrozenOrders(old.game, old.turn, old.revision, ORDERS), lambda *_: 0)

        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "pilote-v4.sqlite3"
            with DurableGame.create(path, dict(zip("abc", "ABC")), tuple(report(p) for p in "ABC"),
                                    clock=clock, mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                self.assertEqual(game.submit("a", 4, (A_TO_B, PROBE, EMIGRATION)).receipt.order_count, 3)
                self.assertEqual(game.submit("c", 4, (C_TO_B,)).receipt.order_count, 1)
                self.assertIsNone(game.receipt("b", 4))
                now = H
                game.close(4)
                game.prepare_draws(4, {DRAW: (10, 0)})
                game.resolve(4)
                app = create_app(game, clock=clock, enable_archive=True, enable_submissions=True)
                self.assertEqual(request(app, "/archive", "a")[0], "404 Not Found")
                game.publish(4)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.own_archive("a"), OwnArchive(4, "A", 1, 17, False, (4, 3)))
                self.assertTrue(game.own_archive("b").tied)
                self.assertTrue(game.own_archive("c").tied)
                self.assertIsNone(game.player_turn("a"))
                app = create_app(game, clock=clock, enable_archive=True, enable_submissions=True)
                self.assertEqual(request(app, "/archive", "a")[0], "200 OK")
                self.assertEqual(request(app, "/ordres", "a")[0], "404 Not Found")
                self.assertEqual(request(app, "/archive", "inconnu")[0], "404 Not Found")
                expected = game._read()[0]._publication._resolved[4].result
                payload = capture_replay(game, 4)
            path.unlink()
            result = replay(payload)
        self.assertEqual(result, expected)
        standing, captured = (record(result.final.worlds, ident) for ident in ("S", "T"))
        self.assertEqual((standing.population, standing.mp, standing.possession_turns), (8, 8, 2))
        self.assertEqual((captured.owner, captured.population, captured.mp, captured.possession_turns), ("A", 5, 9, 1))
        self.assertEqual(record(result.final.fleets, "SONDE-A").cargo_mp, 2)
        self.assertEqual(record(result.final.fleets, "FB").vc, 11)
