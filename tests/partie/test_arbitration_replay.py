"""Un tour exporté pour l'arbitre se rejoue à l'identique, et un export modifié est refusé."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.partie.arbitration_replay import ReplayError, _digest, capture_replay, replay
from nebula.partie.durable import DurableGame
from nebula.partie.turn_records import Mode
from tests.aides.parties import rapport
from tests.partie.test_turns import H, TICK
from tests.regles.test_route_turn import A, B, ROUTE, STATE as ROUTE_STATE


class ArbitrationReplayTests(unittest.TestCase):

    def test_route_shape_and_refuse_corrupted_or_mixed_replay(self):
        with TemporaryDirectory() as tmp:
            now = H - TICK
            db = Path(tmp) / "trajet.sqlite"
            with DurableGame.create(db, {"compte-a": "A", "compte-b": "B"},
                                    tuple(rapport(k) for k in (A, B)),
                                    clock=lambda: now, mode=Mode.AUTOMATED) as game:
                game.open(ROUTE_STATE, H)
                game.submit("compte-a", ROUTE_STATE.turn, (ROUTE,))
                now = H
                game.close(ROUTE_STATE.turn)
                game.prepare_seed(ROUTE_STATE.turn, "88" * 32)
                game.resolve(ROUTE_STATE.turn)
                game.publish(ROUTE_STATE.turn)
                payload = capture_replay(game, ROUTE_STATE.turn)
        self.assertEqual(tuple(e.target for e in replay(payload).events if e.kind == "saut_trajet"), ROUTE.path)
        changed = json.loads(payload)
        changed["dossier"]["ordres_moteur"][0]["path"][0] = "ailleurs"
        with self.assertRaisesRegex(ReplayError, "dossier_de_rejeu_incoherent"):
            replay(json.dumps(changed))
        mixed = json.loads(payload)
        mixed["dossier"]["aleatoire"]["reference"]["digest"] = "9" * 64
        mixed["sha256"] = _digest(mixed["dossier"])
        with self.assertRaisesRegex(ReplayError, "dossier_de_rejeu_incoherent"):
            replay(json.dumps(mixed))
        bad = json.loads(payload)
        bad["dossier"]["resultat_sha256"] = "9" * 64
        bad["sha256"] = _digest(bad["dossier"])
        with self.assertRaisesRegex(ReplayError, "resultat_de_rejeu_different"):
            replay(json.dumps(bad))
        with self.assertRaisesRegex(ReplayError, "dossier_de_rejeu_incoherent"):
            replay('{"dossier": null, "dossier": null, "sha256": "x"}')
