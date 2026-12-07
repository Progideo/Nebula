"""R02 V.3 et VIII.1 : largage d'un trésor, dépôt et reprise privés."""

from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula import _checkpoint
from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, Order, TREASURE_UNLOAD_PROFILE
from nebula.durable import DurableGame
from nebula.knowledge import preview
from nebula.local_pilot import next_snapshot
from nebula.publication import PlayerAccessDenied
from nebula.treasure_inventory import SpecialTreasurePiece
from nebula.treasure_scores import SpecialTreasure
from nebula.turns import Mode, TurnFlowError
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS, seeds
from test_research_turn import record
from test_static_treasures_turn import FLEET, STATE as STATIC_STATE, WORLD
from test_turns import H, TICK
from test_web import request


PIECE = SpecialTreasurePiece("diamant-secret-largage", FLEET, "P", SpecialTreasure.SMALL_DIAMOND)
STATE = replace(
    STATIC_STATE, profile=TREASURE_UNLOAD_PROFILE, final_turn=5, treasures=(PIECE,),
    fleets=tuple(replace(f, world="P") if f.id == "P" else f for f in STATIC_STATE.fleets),
)
ORDER = Order("larguer-diamant", "B", Action.UNLOAD_TREASURE, PIECE.id)


class TreasureUnloadPilotTests(unittest.TestCase):
    def test_depot_distingue_propriete_sans_reveler_les_tresors_adverses(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "largage-confidentiel.sqlite"
            with DurableGame.create(path, MEMBERS, seeds(STATE), clock=lambda: H - TICK,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                guessing = replace(ORDER, player="A", id="essai")
                wrong = replace(guessing, subject="absent")
                found = game.submit("compte-A", 4, (guessing,))
                absent = game.submit("compte-A", 4, (wrong,))
                self.assertEqual(found, absent)
                self.assertEqual({d.code for d in found.review.diagnostics}, {"tresor_a_decharger_indisponible"})
                self.assertIsNone(found.receipt)
                # L'aperçu ne lit pas le véritable inventaire.
                view = game.report("compte-B").knowledge
                self.assertEqual(preview(view, STATE.profile, (ORDER,)),
                                 preview(view, STATE.profile, (replace(ORDER, subject="absent"),)))
                duplicate = game.submit("compte-B", 4, (ORDER, replace(ORDER, id="second")))
                self.assertIsNone(duplicate.receipt)
                self.assertEqual({d.code for d in duplicate.review.diagnostics}, {"dechargements_tresor_multiples"})
                self.assertIsNotNone(game.submit("compte-B", 4, (ORDER,)).receipt)

    def test_largage_sur_monde_adverse_score_publie_et_rejeu_hors_base(self):
        now = H - TICK
        clock = lambda: now
        received = replace(PIECE, location=WORLD, holder="P")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "largage-tresors.sqlite"
            with DurableGame.create(path, MEMBERS, seeds(STATE), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as game:
                self.assertIsNotNone(game.submit("compte-B", 4, (ORDER,)).receipt)
                now = H
                closed = game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                app, _, payload = game._read()
                result = app._publication._resolved[4].result
                self.assertEqual(result.treasures, (received,))
                self.assertEqual(record(result.phase("10").worlds, "P").owner, "A")
                self.assertEqual(record(result.phase("10").fleets, "P").cargo_mp,
                                 record(STATE.fleets, "P").cargo_mp)
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-A", 4)
                parsed = json.loads(payload)
                # Même catalogue, mais une localisation différente de celle
                # effectivement ordonnée : un point de reprise doit refuser.
                parsed["turns"][0]["result"]["treasures"][0]["holder"] = "N"
                with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                    _checkpoint.restore(json.dumps(parsed), clock)
                parsed = json.loads(payload)
                saved_result = parsed["turns"][0]["result"]
                saved_result["treasures"][0]["location"] = FLEET.value
                unload = next(outcome for outcome in saved_result["outcomes"] if outcome["phase"] == "10")
                unload["applied"] = False
                unload["reason"] = "tresor_a_decharger_indisponible"
                with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                    _checkpoint.restore(json.dumps(parsed), clock)

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), closed)
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(4)
                    game.publish(4)
                    game.publish(4)
                a, b = (game.report(f"compte-{p}", 4) for p in "AB")
                self.assertEqual(a.score.total, 83)
                self.assertEqual(dict(a.score.motives)["tresors_speciaux"], 10)
                self.assertEqual(b.score.total, 0)
                self.assertTrue(record(b.orders, ORDER.id).applied)
                self.assertFalse(any(order.id == ORDER.id for order in a.orders))
                app = create_app(game, profile=STATE.profile, clock=clock)
                for account in MEMBERS:
                    self.assertNotIn(PIECE.id, request(app, "tour=4", account=account)["body"])
                future = next_snapshot(game, 4, "largage-r5")
                self.assertEqual(future.treasures, (received,))
                with self.assertRaisesRegex(TurnFlowError, "inventaire_de_tresors_different"):
                    game.open(replace(future, treasures=(PIECE,)), H + TICK)
                game.open(future, H + TICK)
                proof = capture_replay(game, 4)
            path.unlink()
            self.assertEqual(replay(proof), result)
