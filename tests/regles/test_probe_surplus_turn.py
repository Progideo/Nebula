"""Sonder avec un vaisseau d'une flotte pleine fait perdre l'excédent (NBL-D10)."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.turn_records import Mode
from nebula.regles.orders import COMPLETE_PROFILE, Action, Order
from tests.aides.parties import avec, rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_observation_research_turn import A_REPORT, B_REPORT, STATE as BASE
from tests.regles.test_radar_projection import PROBE
from tests.regles.test_research_turn import MEMBERS, record


STATE = avec(BASE, profile=COMPLETE_PROFILE,
                players=tuple(replace(p, car=2) if p.id == "A" else p for p in BASE.players),
                fleets=tuple(replace(f, vc=2, vt=1, cargo_mp=4) if f.id == "SONDE" else f for f in BASE.fleets))
A = replace(A_REPORT, own_fleets=tuple(replace(f, vc=2, vt=1, cargo_mp=4) if f.id == "SONDE" else f
                                     for f in A_REPORT.own_fleets))
SECOND = replace(PROBE, id="sonde-n", target="N")
CAR = Order("car", "A", Action.RESEARCH_CAR, "A0", amount=10)
BUILD = Order("vc", "A", Action.BUILD_VC, "A0", "SONDE", 1)


def fleet(result, phase):
    return record(result.phase(phase).fleets, "SONDE")


class ProbeSurplusTurnTests(unittest.TestCase):


    def test_sealed_replay_preserves_loss_without_database(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as directory:
            path = Path(directory) / "sondage.sqlite3"
            with DurableGame.create(path, MEMBERS, (rapport(A), rapport(B_REPORT)),
                                    clock=clock, mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                self.assertEqual(game.submit("compte-A", 4, (SECOND, PROBE)).receipt.order_count, 2)
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                self.assertEqual(record(game.report("compte-A").knowledge.own_fleets, "SONDE").cargo_mp, 4)
                game.publish(4)
            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(record(game.report("compte-A").knowledge.own_fleets, "SONDE").cargo_mp, 2)
                expected = game._read()[0]._publication._resolved[4].result
                bundle = capture_replay(game, 4)
            path.unlink()
            self.assertEqual(replay(bundle), expected)
