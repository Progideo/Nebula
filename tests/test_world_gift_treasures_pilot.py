"""R02 III.6/VII.3.6/VIII.1 et D21 : don d'un monde porteur de trésors."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, Order, WORLD_GIFT_TREASURES_PROFILE
from nebula.durable import DurableGame
from nebula.treasure_inventory import SpecialTreasurePiece
from nebula.treasure_scores import SpecialTreasure
from nebula.turns import Mode
from test_ali_intelligence_turn import MEMBERS, seeds
from test_static_treasures_turn import FLEET
from test_turns import H, TICK
from test_world_capture_treasures_pilot import PIECES, STATE as CAPTURE_STATE


SHIP_PIECE = SpecialTreasurePiece("diamant-flotte-homonyme", FLEET, "P", SpecialTreasure.HUGE_DIAMOND)
CATALOGUE = tuple(sorted((*PIECES, SHIP_PIECE), key=lambda item: item.id))
STATE = replace(CAPTURE_STATE, profile=WORLD_GIFT_TREASURES_PROFILE,
                final_turn=CAPTURE_STATE.turn, treasures=CATALOGUE)
GIFT = Order("cadeau-B-vers-C", "B", Action.GIFT_WORLD, "P", "C")


class WorldGiftTreasuresPilotTests(unittest.TestCase):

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
