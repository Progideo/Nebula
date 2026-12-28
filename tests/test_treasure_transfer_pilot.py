"""Recette D26 : transfert sans condition de classe, publication et reprise."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nebula.coloniser import Action, Fleet, Order, TREASURE_TRANSFER_PROFILE
from nebula.durable import DurableGame
from nebula.knowledge import TotalFleet, preview
from nebula.treasure_inventory import SpecialTreasurePiece
from nebula.treasure_scores import SpecialTreasure
from nebula.turns import Mode
from test_ali_intelligence_turn import MEMBERS, seeds
from test_static_treasures_turn import FLEET, STATE as STATIC_STATE
from test_turns import H, TICK


PIECE = SpecialTreasurePiece("objet-prive-charge", FLEET, "FA", SpecialTreasure.SMALL_DIAMOND)
STATE = replace(
    STATIC_STATE, profile=TREASURE_TRANSFER_PROFILE, final_turn=5, treasures=(PIECE,),
    fleets=(*(replace(f, world="N") if f.id == "FC" else f for f in STATIC_STATE.fleets),
            Fleet("FA-cachee", "A", "P", 1, 0, 0, peaceful=True)),
)
UNLOAD = Order("poser-A", "A", Action.UNLOAD_TREASURE, PIECE.id)
B_LOAD = Order("charger-B", "B", Action.LOAD_TREASURE, PIECE.id, "FC")


def reports(state=STATE):
    # Ces flottes sont celles de l'orbite N effectivement visibles dans
    # les trois rapports. Aucune classe adverse n'est fournie au dépôt.
    views = ((TotalFleet("reserve", "B", "N", 3),),
             (TotalFleet("FA", "A", "N", 2), TotalFleet("FC", "C", "N", 3)),
             (TotalFleet("P", "B", "N", 24),))
    return tuple(replace(r, foreign_fleets=seen) for r, seen in zip(seeds(state), views))


class TreasureTransferPilotTests(unittest.TestCase):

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
