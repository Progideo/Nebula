"""Recette du plafonnement D25 et du classement des familles du pilote /3."""

from dataclasses import replace
import unittest

from nebula.regles.errors import UnsupportedScenario
from nebula.regles.orders import COMPLETE_PROFILE
from nebula.regles.treasure_inventory import OrdinaryTreasure
from tests.aides.parties import avec
from tests.regles.test_ali_intelligence_turn import resolve
from tests.regles.test_static_treasures_turn import STATE as STATIC_STATE, WORLD


def treasure_group():
    shared = (("objet-partage", "statue", "ancien"),)
    names = tuple((f"objet-nom-{i:02}", "statue", f"adjectif-{i:02}") for i in range(1, 14))
    adjectives = tuple((f"objet-adjectif-{i:02}", f"nom-{i:02}", "ancien") for i in range(1, 14))
    return tuple(OrdinaryTreasure(key, WORLD, "N", noun, adjective)
                 for key, noun, adjective in sorted(shared + names + adjectives))


PIECES = treasure_group()
STATE = avec(
    STATIC_STATE, profile=COMPLETE_PROFILE, final_turn=5, treasures=PIECES,
    players=(replace(STATIC_STATE.players[0], score=4000), *STATIC_STATE.players[1:]),
)


class TerminalTreasureFamiliesPilotTests(unittest.TestCase):


    def test_profil_nouveau_refuse_les_groupes_hors_bareme(self):
        for noun, adjective in (("statue", "adjectif-en-plus"), ("nom-en-plus", "ancien")):
            with self.subTest(noun=noun, adjective=adjective):
                extra = OrdinaryTreasure("z-objet-en-plus", WORLD, "N", noun, adjective)
                with self.assertRaisesRegex(UnsupportedScenario, "famille_de_tresors_hors_tranche"):
                    resolve(replace(STATE, treasures=(*PIECES, extra)))
