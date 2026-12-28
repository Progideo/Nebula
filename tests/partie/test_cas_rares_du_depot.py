"""Cas rares du dépôt : l'ordre semble permis, mais ce que le joueur sait de son monde dit qu'il échouerait.

Ana possède A. FA est sa flotte au-dessus de A, FB celle de Bob au même endroit.
"""

import unittest

from nebula.partie.deposit_guard import (
    ATTACK_VC, BLOCKED_BUDGET, LOST_WORLD_CONVERSION, OVERCROWDED_BUDGET, combat_guard,
)
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnPosturedFleet
from nebula.partie.known_worlds import ActiveIndustryMineDetails, RobotIndustryWorldDetails, WorldDetails, WorldIntel
from nebula.partie.publication import PublishedReport
from nebula.regles.orders import Action, Order
from tests.aides.parties import joueur

TOUR = 3


def refus(monde, *orders, role="empereur", flottes=(), etrangeres=()):
    """`{motif: ordres refusés}` pour un lot d'Ana, dont le monde A est `monde`."""
    knowledge = Knowledge("essai", "Ana", TOUR, 3, (WorldIntel("A", TOUR, ("B",), (1, 1), monde), WorldIntel("B")),
                          flottes)
    return combat_guard(PublishedReport(knowledge, etrangeres), joueur("Ana", role), orders)


def ordre(ident, action, target=None, amount=None, subject="A"):
    return Order(ident, "Ana", action, subject, target, amount)


def robots(population, cap, industries=10):
    """Monde d'Ana peuplé de robots, sans protection."""
    return RobotIndustryWorldDetails("Ana", population, cap, industries, 50, 0, 0, 0, "robotron", population)


class RareDepositTests(unittest.TestCase):
    def test_des_robots_trop_nombreux_ne_meurent_pas_a_l_ouverture(self):
        """20 robots pour un plafond de 5 : 10 départs laissent 10 robots, donc le monde reste à Ana (NBL-D76)."""
        conversion = ordre("c", Action.CONVERT_VI_TO_INDUSTRY, amount=1)
        depart = ordre("e", Action.EMIGRATE, "B", 10)
        self.assertNotIn(LOST_WORLD_CONVERSION, refus(robots(20, 5), conversion, depart, role="robotron"))
        humains = WorldDetails("Ana", 20, 5, 10, 50, 0, 0, 0)
        self.assertEqual(refus(humains, conversion, depart)[LOST_WORLD_CONVERSION], ("c",))

    def test_budget_d_une_mine_surpeuplee_borne_par_ses_industries_actives(self):
        """Mine de 20 habitants pour 15 places et 10 industries, dont 4 seulement seront actives."""
        mine = ActiveIndustryMineDetails("Ana", 20, 15, 10, 50, 2, 0, 0, 5, "empereur", 4)
        self.assertEqual(refus(mine, ordre("p", Action.BUILD_VP, amount=5)), {OVERCROWDED_BUDGET: ("p",)})
        self.assertEqual(refus(mine, ordre("p", Action.BUILD_VP, amount=4)), {})

    def test_mettre_sa_flotte_en_paix_ne_leve_pas_sa_defense_contre_un_blocage(self):
        """Une flotte propre défend son monde même en paix (NBL-D07) ; sans elle, les 8 VC de Bob bloquent tout."""
        monde = WorldDetails("Ana", 20, 50, 8, 50, 0, 0, 0)
        lot = (ordre("d", Action.RESEARCH_DEP, amount=1), ordre("s", Action.SET_PEACE, subject="FA"))
        bob = (DetailedFleet("FB", "Bob", "A", 8, 0),)
        flotte = (OwnPosturedFleet("FA", "A", 8, 0, 0, False),)
        self.assertEqual(refus(monde, *lot, flottes=flotte, etrangeres=bob), {})
        self.assertEqual(refus(monde, *lot, etrangeres=bob), {BLOCKED_BUDGET: ("d",)})

    def test_les_robots_transformes_en_vc_comptent_pour_l_attaque(self):
        """Un VC lance deux robots : FA en a 1, et 4 robots transformés lui en donnent 2 de plus."""
        flotte = (OwnPosturedFleet("FA", "A", 1, 0, 0, False),)
        attaque = ordre("t", Action.ROBOT_ATTACK, amount=6, subject="FA")
        renfort = ordre("r", Action.ROBOTS_TO_VC, "FA", 4)
        self.assertEqual(refus(robots(20, 50), renfort, attaque, role="robotron", flottes=flotte), {})
        self.assertEqual(refus(robots(20, 50), attaque, role="robotron", flottes=flotte), {ATTACK_VC: ("t",)})


if __name__ == "__main__":
    unittest.main()
