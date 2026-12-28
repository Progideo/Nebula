"""Le blocage des industries par des VC adverses en guerre (R02 § IV.7, NBL-D07)."""

from dataclasses import replace
from itertools import permutations
import unittest

from nebula.regles.industry_blockade import Blockade, industry_blockade
from nebula.regles.ordinary_capture import OrbitFleet


def without_resource_limit(owner, industries, vi, vp, fleets, **options):
    return industry_blockade(owner, industries, industries, industries, vi, vp, fleets, **options)


class IndustryBlockadeTests(unittest.TestCase):
    def test_r02_example_three_industries_blocked(self):
        gaskor = OrbitFleet("G", "Gaskor", 10, 0, False)
        self.assertEqual(industry_blockade("Miria", 30, 100, 25, 3, 1, (gaskor,)), Blockade(3, 22))

    def test_armed_hostile_vc_aggregate_and_directional_exemption(self):
        fleets = (OrbitFleet("C1", "C", 5, 40, False), OrbitFleet("E1", "E", 4, 10, False),
                  OrbitFleet("E2", "E", 2, 20, False), OrbitFleet("D1", "D", 3, 7, False),
                  OrbitFleet("P1", "P", 40, 0, True))
        # C et E totalisent 11 VC, D en défend 3 avec un VI et un VP.
        # Déclarer E allié ne suffit pas à empêcher E de bloquer D.
        self.assertEqual(without_resource_limit("D", 10, 1, 1, fleets, alliances=frozenset({("D", "E")})),
                         Blockade(5, 5))
        # C lève son blocage de D, mais le joueur en paix ne bloque jamais.
        for orbit in permutations(fleets):
            self.assertEqual(without_resource_limit("D", 10, 1, 1, orbit, alliances=frozenset({("C", "D")})),
                             Blockade(0, 10))

    def test_plafond_et_zero(self):
        orbit = (OrbitFleet("F", "E", 40, 0, False),)
        self.assertEqual(without_resource_limit("D", 3, 1, 0, orbit), Blockade(3, 0))
        self.assertEqual(without_resource_limit("D", 0, 1, 0, orbit), Blockade(0, 0))
        self.assertEqual(without_resource_limit("D", 5, 4, 2, (OrbitFleet("F", "E", 13, 0, False),)),
                         Blockade(3, 2))
        self.assertEqual(without_resource_limit("D", 5, 0, 0, (replace(orbit[0], peaceful=True),)), Blockade(0, 5))

    def test_convention_d07_own_peace_defends_but_does_not_block(self):
        friendly = OrbitFleet("M", "Miria", 2, 20, True)
        hostile = OrbitFleet("G", "Gaskor", 10, 0, False)
        self.assertEqual(industry_blockade("Miria", 30, 100, 25, 3, 1, (friendly, hostile)),
                         Blockade(1, 24))
        self.assertEqual(industry_blockade("Miria", 30, 100, 25, 3, 1, (hostile,)), Blockade(3, 22))
        self.assertEqual(industry_blockade("Miria", 30, 100, 25, 3, 1, (replace(friendly, peaceful=False), hostile)),
                         Blockade(1, 24))
        self.assertEqual(industry_blockade("Gaskor", 30, 100, 25, 0, 0, (friendly,)), Blockade(0, 25))

    def test_entrees_invalides_et_flotte_neutre_armee(self):
        enemy = OrbitFleet("E1", "E", 8, 0, False)
        with self.assertRaisesRegex(ValueError, "etat_de_blocage_invalide"):
            without_resource_limit("D", True, 0, 0, ())
        with self.assertRaisesRegex(ValueError, "etat_de_blocage_invalide"):
            without_resource_limit("D", 12, 0, 0, (enemy,), alliances=frozenset({("E",)}))
        with self.assertRaisesRegex(ValueError, "flotte_de_blocage_invalide"):
            without_resource_limit("D", 12, 0, 0, (enemy, enemy))
        # Les VC du neutre bloquent comme ceux d'un ennemi, quelle que soit la posture publiée (NBL-D346).
        for peaceful in (False, True):
            self.assertEqual(without_resource_limit("D", 12, 0, 0, (replace(enemy, owner=None, peaceful=peaceful),)),
                             Blockade(8, 4))
        self.assertEqual(without_resource_limit("D", 12, 0, 0, (replace(enemy, owner=None, vc=0),)), Blockade(0, 12))
