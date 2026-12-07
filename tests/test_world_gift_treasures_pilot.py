"""R02 III.6/VII.3.6/VIII.1 et D21 : don d'un monde porteur de trésors."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nebula.arbitration_replay import capture_replay, replay
from nebula.coloniser import Action, Order, WORLD_GIFT_TREASURES_PROFILE
from nebula.durable import DurableGame
from nebula.publication import OwnArchive, PlayerAccessDenied
from nebula.treasure_inventory import SpecialTreasurePiece
from nebula.treasure_scores import SpecialTreasure
from nebula.turns import Mode, TurnFlowError
from nebula.web import create_app
from test_ali_intelligence_turn import MEMBERS, seeds
from test_research_turn import record
from test_static_treasures_turn import FLEET
from test_turns import H, TICK
from test_web import request
from test_world_capture_treasures_pilot import PIECES, STATE as CAPTURE_STATE


SHIP_PIECE = SpecialTreasurePiece("diamant-flotte-homonyme", FLEET, "P", SpecialTreasure.HUGE_DIAMOND)
CATALOGUE = tuple(sorted((*PIECES, SHIP_PIECE), key=lambda item: item.id))
STATE = replace(CAPTURE_STATE, profile=WORLD_GIFT_TREASURES_PROFILE,
                final_turn=CAPTURE_STATE.turn, treasures=CATALOGUE)
GIFT = Order("cadeau-B-vers-C", "B", Action.GIFT_WORLD, "P", "C")


class WorldGiftTreasuresPilotTests(unittest.TestCase):
    def test_capture_puis_cadeau_au_dernier_tour_attribue_une_fois_le_score(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "cadeau-tresors.sqlite"
            with DurableGame.create(path, MEMBERS, seeds(STATE, {"B": ("C",)}), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                receipt = game.submit("compte-B", 4, (GIFT,)).receipt
                self.assertIsNotNone(receipt)
                now = H
                closed = game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                result = game._read()[0]._publication._resolved[4].result
                self.assertEqual(record(result.phase("14").worlds, "P").owner, "A")
                self.assertEqual(record(result.phase("capture").worlds, "P").owner, "B")
                self.assertEqual(record(result.phase("17").worlds, "P").owner, "C")
                self.assertEqual(record(result.final.fleets, "P").owner, "B")
                self.assertEqual(result.treasures, CATALOGUE)
                for account in MEMBERS:
                    self.assertIsNone(game.own_archive(account))
                    with self.assertRaises(PlayerAccessDenied):
                        game.report(account, 4)

            with DurableGame.reopen(path, clock=clock) as game:
                self.assertEqual(game.close(4), closed)
                with patch("nebula.publication.resolve_turn", side_effect=AssertionError("tour recalculé")):
                    game.resolve(4)
                    game.publish(4)
                    game.publish(4)
                former, intermediary, recipient = (game.report(f"compte-{p}", 4) for p in "ABC")
                self.assertEqual(former.score.total, 20)  # Grand diamant sur la flotte FA.
                self.assertEqual(intermediary.score.total, 40)  # Seulement le diamant de sa flotte P.
                motifs = dict(recipient.score.motives)
                self.assertEqual(motifs["tresors_ordinaires"], 5)
                self.assertEqual(motifs["tresors_speciaux"], 10)
                self.assertEqual(motifs["bonus_final_collections"], 500)
                self.assertNotIn("tresors_familles", motifs)
                self.assertEqual(game.own_archive("compte-C"), OwnArchive(4, "C", 1, 519, False, (4, 3)))
                self.assertEqual(game.own_archive("compte-B"), OwnArchive(4, "B", 2, 40, False, (4, 3)))
                self.assertEqual(game.own_archive("compte-A"), OwnArchive(4, "A", 3, 20, False, (4, 3)))
                self.assertTrue(any(order.id == GIFT.id and order.applied for order in intermediary.orders))
                self.assertFalse(any(order.id == GIFT.id for order in recipient.orders))

                app = create_app(game, profile=STATE.profile, enable_archive=True, clock=clock)
                b = request(app, "tour=4", account="compte-B")["body"]
                c = request(app, "tour=4", account="compte-C")["body"]
                self.assertNotIn("Bonus final des collections", b)
                self.assertIn("Bonus final des collections · +500", c)
                for html in (b, c):
                    for item in CATALOGUE:
                        self.assertNotIn(item.id, html)
                    for account in MEMBERS:
                        self.assertNotIn(account, html)
                with self.assertRaisesRegex(TurnFlowError, "partie_terminee"):
                    game.open(replace(STATE, turn=5, revision="interdit"), H + TICK)
                dossier = capture_replay(game, 4)

            path.unlink()
            self.assertEqual(replay(dossier), result)

    def test_nom_absent_du_rapport_bloque_le_depot_et_la_capture_reste_acquise(self):
        now = H - TICK
        clock = lambda: now
        with TemporaryDirectory() as folder:
            path = Path(folder) / "cadeau-nom-inconnu.sqlite"
            with DurableGame.create(path, MEMBERS, seeds(STATE), clock=clock,
                                    mode=Mode.AUTOMATED, first_turn=(STATE, H)) as game:
                submission = game.submit("compte-B", 4, (GIFT,))
                self.assertIsNone(submission.receipt)
                self.assertEqual({d.code for d in submission.review.diagnostics}, {"destinataire_non_autorise"})
                now = H
                game.close(4)
                game.prepare_draws(4, {})
                game.resolve(4)
                game.publish(4)
                score = game.report("compte-B", 4).score
                self.assertEqual(score.total, 3390)
                self.assertEqual(dict(score.motives)["bonus_final_familles"], 100)
                self.assertEqual(game.own_archive("compte-C").total, 1)
