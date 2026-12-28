"""R02 V.3 et VIII.1 : largage d'un trésor, dépôt et reprise privés."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, Order, TREASURE_UNLOAD_PROFILE
from nebula.durable import DurableGame
from nebula.knowledge import preview
from nebula.treasure_inventory import SpecialTreasurePiece
from nebula.treasure_scores import SpecialTreasure
from nebula.turns import Mode
from test_ali_intelligence_turn import MEMBERS, seeds
from test_static_treasures_turn import FLEET, STATE as STATIC_STATE
from test_turns import H, TICK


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

