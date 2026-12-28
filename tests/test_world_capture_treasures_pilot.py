"""R02 III.6/VII.4/VIII.1 : possession des trésors d'un monde capturé."""

from dataclasses import replace
import unittest

from nebula.coloniser import TREASURE_FAMILIES_PROFILE, WORLD_CAPTURE_TREASURES_PROFILE, UnsupportedScenario
from nebula.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece
from nebula.treasure_scores import SpecialTreasure
from test_ali_intelligence_turn import resolve
from test_static_treasures_turn import FLEET, STATE as STATIC_STATE, WORLD


OBJECTS = (
    SpecialTreasurePiece("diamant-monde-prive", WORLD, "P", SpecialTreasure.SMALL_DIAMOND),
    SpecialTreasurePiece("diamant-flotte-prive", FLEET, "FA", SpecialTreasure.LARGE_DIAMOND),
    *(OrdinaryTreasure(f"statue-privee-{i}", WORLD, "P", "statue", adjective)
      for i, adjective in enumerate(("ancien", "brillant", "doré", "perdu", "royal"))),
)
PIECES = tuple(sorted(OBJECTS, key=lambda item: item.id))
STATE = replace(
    STATIC_STATE, profile=WORLD_CAPTURE_TREASURES_PROFILE, final_turn=5, treasures=PIECES,
    worlds=(replace(STATIC_STATE.worlds[0], industries=0, active=0), *STATIC_STATE.worlds[1:]),
    fleets=tuple(replace(fleet, world="P", peaceful=False) if fleet.id == "P" else fleet
                 for fleet in STATIC_STATE.fleets),
)


class WorldCaptureTreasurePilotTests(unittest.TestCase):

    def test_ancien_profil_conserve_refus_de_la_capture_du_contenant(self):
        state = replace(STATE, profile=TREASURE_FAMILIES_PROFILE)
        with self.assertRaisesRegex(UnsupportedScenario, "contenant_de_tresor_non_statique"):
            resolve(state)

    def test_refuse_famille_au_dela_du_bareme_devenue_eligible_a_la_capture(self):
        pieces = tuple(OrdinaryTreasure(f"statue-privee-{i:02}", WORLD, "P", "statue", f"titre-{i}")
                       for i in range(15))
        with self.assertRaisesRegex(UnsupportedScenario, "famille_de_tresors_hors_tranche"):
            resolve(replace(STATE, treasures=pieces))
