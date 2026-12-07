"""Recette D26 : transfert sans condition de classe, publication et reprise."""

from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula import _checkpoint
from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, Fleet, Order, TREASURE_TRANSFER_PROFILE
from nebula.durable import DurableGame
from nebula.knowledge import TotalFleet, preview
from nebula.local_pilot import next_snapshot
from nebula.publication import PlayerAccessDenied
from nebula.treasure_inventory import SpecialTreasurePiece
from nebula.treasure_scores import SpecialTreasure
from nebula.turns import Mode
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS, seeds
from test_research_turn import record
from test_static_treasures_turn import FLEET, STATE as STATIC_STATE, WORLD
from test_turns import H, TICK
from test_web import request


PIECE = SpecialTreasurePiece("objet-prive-charge", FLEET, "FA", SpecialTreasure.SMALL_DIAMOND)
STATE = replace(
    STATIC_STATE, profile=TREASURE_TRANSFER_PROFILE, final_turn=5, treasures=(PIECE,),
    fleets=(*(replace(f, world="N") if f.id == "FC" else f for f in STATIC_STATE.fleets),
            Fleet("FA-cachee", "A", "P", 1, 0, 0, peaceful=True)),
)
UNLOAD = Order("poser-A", "A", Action.UNLOAD_TREASURE, PIECE.id)
A_LOAD = Order("charger-A", "A", Action.LOAD_TREASURE, PIECE.id, "reserve")
B_LOAD = Order("charger-B", "B", Action.LOAD_TREASURE, PIECE.id, "FC")
C_LOAD = Order("charger-C", "C", Action.LOAD_TREASURE, PIECE.id, "P")


def reports(state=STATE):
    # Ces flottes sont celles de l'orbite N effectivement visibles dans
    # les trois rapports. Aucune classe adverse n'est fournie au dépôt.
    views = ((TotalFleet("reserve", "B", "N", 3),),
             (TotalFleet("FA", "A", "N", 2), TotalFleet("FC", "C", "N", 3)),
             (TotalFleet("P", "B", "N", 24),))
    return tuple(replace(r, foreign_fleets=seen) for r, seen in zip(seeds(state), views))


class TreasureTransferPilotTests(unittest.TestCase):
    def test_largage_puis_transfert_unique_et_rejeu_sans_fuite(self):
        now = H - TICK
        clock = lambda: now
        expected = replace(PIECE, holder="FC")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "transfert-tresor.sqlite"
            with DurableGame.create(path, MEMBERS, reports(), clock=clock, mode=Mode.AUTOMATED,
                                    first_turn=(STATE, H)) as game:
                self.assertIsNotNone(game.submit("compte-A", 4, (A_LOAD, UNLOAD)).receipt)
                self.assertIsNotNone(game.submit("compte-B", 4, (B_LOAD,)).receipt)
                self.assertIsNotNone(game.submit("compte-C", 4, (C_LOAD,)).receipt)
                now = H
                closed = game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                app, _, payload = game._read()
                result = app._publication._resolved[4].result
                self.assertEqual(result.treasures, (expected,))
                self.assertEqual(record(result.phase("12").worlds, "N").owner, "B")
                self.assertEqual(record(result.phase("12").fleets, "FC").cargo_mp, 0)
                for invalid in (A_LOAD, C_LOAD):
                    outcome = next(o for o in result.outcomes if o.id.endswith(invalid.id))
                    self.assertEqual(outcome.reason, "tresor_a_charger_indisponible")
                with self.assertRaises(PlayerAccessDenied):
                    game.report("compte-C", 4)

                # Même catalogue et transition de poids 10 valide, mais un
                # faux refus au poids 12 ne doit pas annuler le transfert.
                parsed = json.loads(payload)
                saved = parsed["turns"][0]["result"]
                saved["treasures"][0].update(location=WORLD.value, holder="N")
                outcome = next(o for o in saved["outcomes"] if o["id"].endswith(B_LOAD.id))
                outcome.update(applied=False, reason="tresor_a_charger_indisponible")
                with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
                    _checkpoint.restore(json.dumps(parsed), clock)

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), closed)
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(4)
                    game.publish(4)
                    game.publish(4)
                a, b, c = (game.report(f"compte-{p}", 4) for p in "ABC")
                self.assertEqual((a.score.total, b.score.total, c.score.total), (73, 0, 11))
                self.assertEqual(dict(c.score.motives)["tresors_speciaux"], 10)
                self.assertTrue(record(a.orders, UNLOAD.id).applied)
                self.assertTrue(record(b.orders, B_LOAD.id).applied)
                self.assertFalse(record(a.orders, A_LOAD.id).applied)
                self.assertFalse(record(c.orders, C_LOAD.id).applied)
                self.assertFalse(any(order.id == B_LOAD.id for order in c.orders))

                app = create_app(game, profile=STATE.profile, clock=clock)
                for account in MEMBERS:
                    page = request(app, "tour=4", account=account)["body"]
                    self.assertNotIn(PIECE.id, page)
                    for identity in MEMBERS:
                        self.assertNotIn(identity, page)
                future = next_snapshot(game, 4, "chargement-r5")
                self.assertEqual(future.treasures, (expected,))
                game.open(future, H + TICK)
                proof = capture_replay(game, 4)

            path.unlink()
            self.assertEqual(replay(proof), result)

    def test_depot_et_apercu_ne_confirment_ni_objet_ni_flotte_cachee(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "chargement-confidentiel.sqlite"
            with DurableGame.create(path, MEMBERS, reports(), clock=lambda: H - TICK,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                unknown = replace(B_LOAD, subject="objet-absent")
                known = game.submit("compte-B", 4, (B_LOAD,))
                self.assertEqual(known.review, game.submit("compte-B", 4, (unknown,)).review)
                self.assertIsNotNone(known.receipt)
                rep = game.report("compte-B")
                actual = preview(rep.knowledge, STATE.profile, (B_LOAD,), foreign_fleets=rep.foreign_fleets)
                guess = preview(rep.knowledge, STATE.profile, (unknown,), foreign_fleets=rep.foreign_fleets)
                self.assertEqual(actual.review, guess.review)
                self.assertEqual(actual.conditional[0].conditions, guess.conditional[0].conditions)
                self.assertEqual(actual.certain, ())
                self.assertEqual(guess.certain, ())
                hidden = game.submit("compte-B", 4, (replace(B_LOAD, target="FA-cachee"),))
                missing = game.submit("compte-B", 4, (replace(B_LOAD, target="flotte-absente"),))
                self.assertEqual(hidden, missing)
                self.assertEqual({d.code for d in hidden.review.diagnostics}, {"flotte_destinataire_indisponible"})
                duplicate = game.submit("compte-B", 4, (B_LOAD, replace(B_LOAD, id="deux")))
                self.assertIsNone(duplicate.receipt)
                self.assertEqual({d.code for d in duplicate.review.diagnostics}, {"chargements_tresor_multiples"})
