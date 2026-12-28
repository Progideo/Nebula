"""Lot Q, bloc F — interface : brouillon et aperçu (Q40 à Q42, NBL-D262 à NBL-D264).

Q40 : le brouillon propose tous les ordres du moteur qu'il affichait sans les proposer (déconversion par PC, tirs de
R9 sur un monde, émigrations de convertis, cargaison de convertis, Jihad, annulation d'embuscade). Q41 : l'aperçu
signale l'ordre qu'un budget du poids 1 réduit (blocage possible, pertes d'ouverture) peut refuser. Q42 : formulaire
d'alliances. Ni le dépôt ni la résolution ne changent : tout ordre du brouillon passe par `validate`.
"""

import unittest

from nebula.ecrans.order_labels import ACTIONS
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import DetailedFleet, OwnConvertFleet, OwnPosturedFleet, TotalFleet
from nebula.partie.known_worlds import ConvertedWorldDetails, WorldDetails, WorldIntel
from nebula.partie.order_choices import choices
from nebula.partie.order_families import DRAFT_ACTIONS, GENERAL_ORDERS
from nebula.partie.order_review.exposure import weight_one_exposure
from nebula.regles.orders import DIRECTIONAL_DECLARATIONS, Action, Order

TURN = 3
ROUTE = "/ordres"


def details(owner, population=20, cap=20, industries=10, mp=10, vp=1, vi=1, converts=0, faith=None):
    if converts:
        return ConvertedWorldDetails(owner, population, cap, industries, mp, 0, vp, vi, converts=converts,
                                     faith=faith or owner)
    return WorldDetails(owner, population, cap, industries, mp, 0, vp, vi)


def knowledge(*worlds, fleets=(), encounters=("B",)):
    return Knowledge("g", "A", TURN, 1, tuple(worlds), tuple(fleets), encounters)


# A0, monde de A avec 5 convertis de sa Foi ; N, neutre ; B0, monde de B. FA : 5 VC, 2 VT, 3 MP en orbite de A0 ;
# FB : 5 VC en orbite de B0 ; FC : convertis et non-convertis à bord, en orbite de A0.
A0 = WorldIntel("A0", TURN, ("B0", "N"), None, details("A", converts=5))
N = WorldIntel("N", TURN, ("A0",), None, details(None, population=5, cap=10, industries=0, mp=0, vp=0, vi=0))
B0 = WorldIntel("B0", TURN, ("A0",), None, details("B", population=10, cap=10))
FA = OwnPosturedFleet("FA", "A0", 5, 2, 3, False)
FB = OwnPosturedFleet("FB", "B0", 5, 0, 0, False)
FC = OwnConvertFleet("FC", "A0", 4, 0, 0, False, 1, 2)
VIEW = knowledge(A0, N, B0, fleets=(FA, FB, FC))


def offered(view, profile, role, recipients=("B",)):
    found = set()
    for world in (None, *(w.id for w in view.worlds)):
        found |= {(c.action, c.subject) for c in choices(view, world, profile, recipients=recipients, own_role=role)}
    return found


class Q40InventoryTests(unittest.TestCase):
    """Q40 (NBL-D262) : inventaire des ordres du moteur et propositions du brouillon."""

    def test_every_engine_order_is_a_draft_order_with_a_label(self):
        # Avant le bloc F, sept actions manquaient : SUPPRESS_AMBUSH, DECLARE_JIHAD, EMIGRATE_CONVERTS,
        # EMIGRATE_POPULATIONS, UNLOAD_PC, FIRE_POPULATIONS, FIRE_INDUSTRIES ; et « C x C », « D x C », « C x P »,
        # « D x P » étaient admis au formulaire sans jamais être proposés.
        self.assertEqual(set(Action) - DRAFT_ACTIONS, set())
        self.assertEqual({a for a in Action if a not in ACTIONS}, {Action.ROUTE})


class Q41WeightOneTests(unittest.TestCase):
    """Q41 (NBL-D263) : l'aperçu signale l'ordre qu'un budget du poids 1 réduit peut refuser (NBL-D160)."""

    HOME = WorldIntel("A0", TURN, ("N",), None, details("A", population=10, cap=10, industries=10, mp=20, vp=0, vi=0))
    ORDERS = (Order("o001", "A", Action.BUILD_VI, "A0", None, 5), Order("o002", "A", Action.BUILD_VP, "A0", None, 1),
              Order("o003", "A", Action.EMIGRATE, "A0", "N", 3))
    HOSTILE = (DetailedFleet("FX", "B", "A0", 8, 0),)

    def view(self, home=None):
        return knowledge(home or self.HOME, N, fleets=(OwnPosturedFleet("FA", "A0", 1, 0, 0, False),))


    def test_total_fleet_and_opening_overcrowding(self):
        # Une flotte vue en total compte au plus tous ses vaisseaux comme VC.
        total = (TotalFleet("FX", "B", "A0", 8),)
        self.assertEqual(weight_one_exposure(self.view(), self.ORDERS,
                                             foreign_fleets=total)["A0"].lowest, 3)
        # v7 : 14 habitants pour 12 places, publiés 14 UP ; au pire 12 après les pertes d'ouverture.
        crowded = WorldIntel("A0", TURN, ("N",), None, details("A", population=14, cap=12, industries=14, mp=20,
                                                                   vp=0, vi=0))
        order = (Order("o001", "A", Action.RESEARCH_DEP, "A0", None, 13),)
        found = weight_one_exposure(self.view(crowded), order)
        self.assertEqual((found["A0"].lowest, found["A0"].orders), (12, ("o001",)))
        # Sous le plafond, rien à signaler sans flotte.
        self.assertEqual(weight_one_exposure(self.view(), order[:0] + (
            Order("o001", "A", Action.RESEARCH_DEP, "A0", None, 9),)), {})

    def test_no_signal_without_hidden_budget(self):
        # Pas de flotte d'un autre camp ni de surpopulation : le budget publié est celui du poids 1.
        self.assertEqual(weight_one_exposure(self.view(), self.ORDERS), {})
        # Une flotte neutre ne bloque pas ; une défense suffisante non plus.
        neutral = (DetailedFleet("FN", None, "A0", 8, 0),)
        self.assertEqual(weight_one_exposure(self.view(), self.ORDERS, foreign_fleets=neutral), {})
        defended = WorldIntel("A0", TURN, ("N",), None, details("A", population=10, cap=10, industries=10, mp=20,
                                                                    vp=7, vi=0))
        self.assertEqual(weight_one_exposure(self.view(defended), self.ORDERS,
                                             foreign_fleets=self.HOSTILE), {})


class Q42AllianceFormTests(unittest.TestCase):
    """Q42 (NBL-D264) : « A : j » et « E : j » dans un formulaire d'ordres généraux."""

    def test_general_orders_are_the_only_orders_without_world(self):
        # Règle de la refonte : tout ordre se crée sur la carte, sauf les ordres généraux.
        self.assertEqual(GENERAL_ORDERS, DIRECTIONAL_DECLARATIONS | {Action.DECLARE_JIHAD, Action.SUPPRESS_AMBUSHES})
        from nebula.partie.order_families import world_of
        for action in GENERAL_ORDERS:
            self.assertIsNone(world_of(VIEW, Order("o", "A", action, "A", None if action is Action.SUPPRESS_AMBUSHES else "B")))


if __name__ == "__main__":
    unittest.main()
