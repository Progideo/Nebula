"""Un état de partie incohérent n'entre jamais dans le moteur : il est refusé avec un motif précis.

C'est ce qui protège d'un fichier de partie abîmé ou d'un défaut d'un tour précédent.
"""

import unittest
from dataclasses import replace

from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.orders import COMPLETE_PROFILE, Profile
from nebula.regles.phases.robots import concurrent_robot_attacks
from nebula.regles.phases.turn import Turn
from nebula.regles.state import BombLedger, Converts, Fleet, MiningWorld, PopulationCargo, RobotCargo, World
from nebula.regles.state_checks import _control_snapshot
from nebula.regles.treasure_inventory import OrdinaryTreasure, TreasureLocation
from tests.aides.parties import etat, joueur

A = World("A", ("B",), (1, 1), "Ana", 20, 50, 10, 30, 0, 2, 3)
B = World("B", ("A",), (2, 1), "Mir", 20, 50, 10, 30, 0, 2, 2)
FA = Fleet("FA", "Ana", "A", 3, 1, 0)
SAIN = etat("essai", 2, "r2", COMPLETE_PROFILE, 20, (joueur("Ana"), joueur("Mir", "missionnaire")), (A, B), (FA,))


def monde(**changes):
    return {"worlds": (replace(A, **changes), B)}


def flotte(**changes):
    return {"fleets": (replace(FA, **changes),)}


def fiche(**changes):
    return {"players": (replace(SAIN.players[0], **changes), SAIN.players[1])}


IMPOSSIBLES = (
    ({"profile": Profile(slice="ancienne/1")}, "profil_ou_variante_hors_tranche"),
    ({"turn": 0}, "numero_de_tour_invalide"),
    ({"turn": 21}, "fin_de_partie"),
    ({"game": " "}, "identite_instantane_invalide"),
    ({"players": ()}, "instantane_vide"),
    ({"plunder_grants": (("Ana", "Zoé"),)}, "declarations_pilleurs_invalides"),
    ({"mp_loading_grants": (("Ana", "Ana"),)}, "declarations_chargeurs_mp_invalides"),
    ({"alliance_grants": (("Zoé", "Ana"),)}, "declarations_allies_invalides"),
    ({"population_loading_grants": (("Ana", "Zoé"),)}, "declarations_chargeurs_populations_invalides"),
    (fiche(role="inconnue"), "classe_hors_tranche"),
    (fiche(rad=4), "niveau_rad_ou_ali_hors_tranche"),
    (fiche(dep=-1), "technologie_invalide"),
    (fiche(car=0), "joueur_invalide"),
    (monde(kind="lune"), "monde_special"),
    (monde(owner="Zoé"), "proprietaire_de_monde_inconnu"),
    (monde(mp=-1), "quantite_de_monde_invalide"),
    (monde(kind="trou_noir"), "trou_noir_non_vide"),
    (monde(owner=None, mining_capacity=11), "capacite_miniere_invalide"),
    (monde(population=0), "monde_possede_sans_population"),
    (monde(mining_capacity=2), "compteur_mine_requis"),
    ({"worlds": (MiningWorld("A", ("B",), (1, 1), "Ana", 20, 50, 10, 30, 2, 2, 3, active=99), B)},
     "industrie_active_miniere_invalide"),
    (monde(coordinates=(1,)), "coordonnees_invalides"),
    (monde(links=("A",)), "liaison_invalide"),
    (monde(links=("Z",)), "liaison_invalide"),
    (flotte(world="Z"), "position_de_flotte_inconnue"),
    (flotte(owner=None), "flotte_neutre_non_vide_ou_en_paix"),
    (flotte(owner="Zoé"), "flotte_neutre_ou_en_guerre"),
    (flotte(vc=-1), "quantite_de_flotte_invalide"),
    (flotte(cargo_mp=99), "cargaison_hors_capacite"),
    ({"robots": ("A",), "converts": (Converts("A", "Mir", 2),)}, "convertis_sur_monde_robotise"),
    ({"robots": ("Z",)}, "robots_monde_invalide"),
    ({"bombs": BombLedger(("Z",))}, "bombe_flotte_inconnue"),
    ({"population_cargo": (PopulationCargo("Z", 1),)}, "cargaison_populations_flotte_inconnue"),
    ({"population_cargo": (PopulationCargo("FA", 99),)}, "cargaison_populations_au_dela_de_la_capacite"),
    ({"robot_cargo": (RobotCargo("Z", 1),)}, "cargaison_robots_flotte_inconnue"),
    ({"robot_cargo": (RobotCargo("FA", 0),)}, "cargaison_robots_invalide"),
    ({"treasures": (OrdinaryTreasure("T", TreasureLocation.WORLD, "Z", "statue", "ancienne"),)}, "contenant_de_tresor_inconnu"),
    ({"treasures": (OrdinaryTreasure("T", TreasureLocation.FLEET, "Z", "statue", "ancienne"),)}, "contenant_de_tresor_inconnu"),
)


class EtatsImpossiblesTests(unittest.TestCase):
    def test_l_etat_sain_est_admis(self):
        _control_snapshot(SAIN)

    def test_chaque_incoherence_a_son_motif(self):
        for changes, code in IMPOSSIBLES:
            with self.subTest(code=code, change=next(iter(changes))):
                with self.assertRaises((InvalidTurn, UnsupportedScenario)) as refus:
                    _control_snapshot(replace(SAIN, **changes))
                self.assertEqual(str(refus.exception).split(":")[0], code)


class RobotsDePlusieursJoueursTests(unittest.TestCase):
    """NBL-D201 : sur un monde déjà robotisé, les robots de son propriétaire se battent avec ceux des attaquants."""

    def combat(self, forces, garnison):
        turn = Turn(None, None, None, worlds={"A": replace(A, population=garnison)}, robotized={"A"})
        winner = concurrent_robot_attacks(turn, "A", forces)
        return winner, turn.worlds["A"], turn.robotized, turn.captured, {e.kind for e in turn.events}

    def test_le_plus_nombreux_garde_la_difference_et_prend_le_monde(self):
        winner, world, robotized, captured, _ = self.combat({"Bob": 30, "Mir": 5}, 10)
        self.assertEqual((winner, world.owner, world.population), ("Bob", "Bob", 15))
        self.assertEqual((robotized, captured), ({"A"}, {"A"}))

    def test_le_proprietaire_vainqueur_garde_son_monde(self):
        winner, world, _, captured, _ = self.combat({"Bob": 4, "Mir": 5}, 20)
        self.assertEqual((winner, world.owner, world.population, captured), ("Ana", "Ana", 11, set()))

    def test_a_egalite_le_monde_est_vide_et_neutre(self):
        winner, world, robotized, _, kinds = self.combat({"Bob": 10, "Mir": 1}, 10)
        self.assertEqual((winner, world.owner, world.population, robotized), (None, None, 0, set()))
        self.assertIn("monde_vide_apres_attaque", kinds)


if __name__ == "__main__":
    unittest.main()
