import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.arbitration_replay import FORMAT, ReplayError, _digest, capture_replay, replay
from nebula.durable import DurableGame
from nebula.publication import PublishedReport
from nebula.turns import Mode
from test_coloniser_n import VIEW_A, VIEW_B
from test_durable import PLAN
from test_publication import ACCOUNT_A, ACCOUNT_B, MEMBERS, STATE, VIEW_C
from test_route_turn import A, B, ROUTE, STATE as ROUTE_STATE
from test_turns import A_ORDERS, B_ORDERS, H, TICK


class ArbitrationReplayTests(unittest.TestCase):
    def test_export_without_identity_or_recalculation_then_replay_after_closed_storage(self):
        for seeded in (False, True):
            with self.subTest(seeded=seeded), TemporaryDirectory() as tmp:
                db = Path(tmp) / "jeu.sqlite"
                now = H - TICK
                reports = tuple(PublishedReport(k) for k in (VIEW_A, VIEW_B, VIEW_C))
                with DurableGame.create(db, MEMBERS, reports, clock=lambda: now, mode=Mode.REFEREED,
                                        referee="compte-arbitre-prive") as game:
                    game.open(STATE, H)
                    game.submit(ACCOUNT_A, STATE.turn, A_ORDERS)
                    game.submit(ACCOUNT_B, STATE.turn, B_ORDERS)
                    now = H
                    batch = game.close(STATE.turn)
                    game.authorize("compte-arbitre-prive", batch.reference, "commentaire-prive-arbitre")
                    if seeded:
                        game.prepare_seed(STATE.turn, "49" * 32)
                    else:
                        game.prepare_draws(STATE.turn, PLAN)
                    game.resolve(STATE.turn)
                    with self.assertRaisesRegex(ReplayError, "tour_non_publie"):
                        capture_replay(game, STATE.turn)
                    game.publish(STATE.turn)
                    original = game._read()[0]._publication._resolved[STATE.turn].result
                    self.assertTrue(original.draws)
                    with patch("nebula.publication.resolve_turn") as resolver:
                        payload = capture_replay(game, STATE.turn)
                        self.assertEqual(payload, capture_replay(game, STATE.turn))
                        resolver.assert_not_called()
                    for secret in (*MEMBERS, "compte-arbitre-prive", "commentaire-prive-arbitre"):
                        self.assertNotIn(secret, payload)
                    for absent in ("reports", "recipients", "authorization", "submissions", "onr"):
                        self.assertNotIn(f'"{absent}"', payload)
                    self.assertEqual(json.loads(payload)["dossier"]["format"], FORMAT)
                db.unlink()
                self.assertEqual(replay(payload), original)

    def test_route_shape_and_refuse_corrupted_or_mixed_replay(self):
        with TemporaryDirectory() as tmp:
            now = H - TICK
            db = Path(tmp) / "trajet.sqlite"
            with DurableGame.create(db, {"compte-a": "A", "compte-b": "B"},
                                    tuple(PublishedReport(k) for k in (A, B)),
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
