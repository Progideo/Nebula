"""Un monde capturé garde ses trésors, qui changent de propriétaire (R02 § III.6, VII.4 et VIII.1)."""

from dataclasses import replace
import unittest

from nebula.regles.errors import UnsupportedScenario
from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece
from nebula.regles.treasure_scores import SpecialTreasure
from tests.aides.parties import avec
from tests.regles.test_ali_intelligence_turn import resolve
from tests.regles.test_static_treasures_turn import FLEET, STATE as STATIC_STATE, WORLD


OBJECTS = (
    SpecialTreasurePiece("diamant-monde-prive", WORLD, "P", SpecialTreasure.SMALL_DIAMOND),
    SpecialTreasurePiece("diamant-flotte-prive", FLEET, "FA", SpecialTreasure.LARGE_DIAMOND),
    *(OrdinaryTreasure(f"statue-privee-{i}", WORLD, "P", "statue", adjective)
      for i, adjective in enumerate(("ancien", "brillant", "doré", "perdu", "royal"))),
)
PIECES = tuple(sorted(OBJECTS, key=lambda item: item.id))
STATE = avec(
    STATIC_STATE, profile=COMPLETE_PROFILE, final_turn=5, treasures=PIECES,
    worlds=(replace(STATIC_STATE.worlds[0], industries=0, active=0), *STATIC_STATE.worlds[1:]),
    fleets=tuple(replace(fleet, world="P", peaceful=False) if fleet.id == "P" else fleet
                 for fleet in STATIC_STATE.fleets),
)


class WorldCaptureTreasurePilotTests(unittest.TestCase):


    def test_refuse_famille_au_dela_du_bareme_devenue_eligible_a_la_capture(self):
        pieces = tuple(OrdinaryTreasure(f"statue-privee-{i:02}", WORLD, "P", "statue", f"titre-{i}")
                       for i in range(15))
        with self.assertRaisesRegex(UnsupportedScenario, "famille_de_tresors_hors_tranche"):
            resolve(replace(STATE, treasures=pieces))
