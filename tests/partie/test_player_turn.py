"""Ce qu'un joueur voit au moment de donner ses ordres : rien de l'état réel des autres."""

from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.durable import DurableGame
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from tests.aides.parties import rapport
from tests.partie.test_publication import ACCOUNT_A, ACCOUNT_B, C_FLEET, C_HOME, MEMBERS, STATE, VIEW_C
from tests.partie.test_turns import A_MOVE, H, TICK, TURN
from tests.regles.test_tour_de_colonisation import VIEW_A, VIEW_B


class PlayerTurnContext(unittest.TestCase):
    def setUp(self):
        self.now = H - TICK
        self.clock = lambda: self.now
        self.reports = tuple(rapport(v) for v in (VIEW_A, VIEW_B, VIEW_C))

    def assert_private(self, source):
        self.assertIsNone(source.player_turn(ACCOUNT_A))
        with self.assertRaises(PlayerAccessDenied):
            source.player_turn("non-membre")
        source.open(STATE, H)
        before = source.player_turn(ACCOUNT_A)
        self.assertEqual((before.number, before.deadline, before.knowledge, before.profile),
                         (TURN, H, VIEW_A, STATE.profile))
        self.assertIsNone(before.receipt)
        received = source.submit(ACCOUNT_B, TURN, ()).receipt
        self.assertEqual(source.player_turn(ACCOUNT_A), before)
        self.assertEqual(source.player_turn(ACCOUNT_B).receipt, received)
        own = source.submit(ACCOUNT_A, TURN, (A_MOVE,)).receipt
        self.now = H
        source.close(TURN)
        now = source.player_turn(ACCOUNT_A)
        self.assertEqual(now.receipt, own)
        self.assertTrue(now.sealed)
        payload = repr(asdict(now))
        for secret in (*MEMBERS, C_HOME, C_FLEET, "engine_batch", "digest", "onr"):
            self.assertNotIn(secret, payload)
        return now

    def test_contexte_propre_et_lecture_du_lot_gele(self):
        source = GameTurns(MEMBERS, self.reports, clock=self.clock, mode=Mode.AUTOMATED)
        self.assert_private(source)

    def test_projection_sqlite_identique_apres_reouverture(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "fixture.sqlite"
            with DurableGame.create(path, MEMBERS, self.reports,
                                    clock=self.clock, mode=Mode.AUTOMATED) as source:
                expected = self.assert_private(source)
            with DurableGame.reopen(path, clock=self.clock) as source:
                payload = path.read_bytes()
                self.assertEqual(source.player_turn(ACCOUNT_A), expected)
                self.assertEqual(path.read_bytes(), payload)
