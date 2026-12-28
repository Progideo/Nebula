"""Lot Q, bloc F — interface : brouillon et aperçu (Q40 à Q42, NBL-D262 à NBL-D264).

Q40 : le brouillon propose tous les ordres du moteur qu'il affichait sans les proposer (déconversion par PC, tirs de
R9 sur un monde, émigrations de convertis, cargaison de convertis, Jihad, annulation d'embuscade). Q41 : l'aperçu
signale l'ordre qu'un budget du poids 1 réduit (blocage possible, pertes d'ouverture) peut refuser. Q42 : formulaire
d'alliances. Ni le dépôt ni la résolution ne changent : tout ordre du brouillon passe par `knowledge.validate`.
"""

import unittest

from nebula import coloniser as engine
from nebula.coloniser import (
    ALLIANCES_PROFILE, AMBUSH_SUPPRESSION_PROFILE, MISSIONARY_CARGO_PROFILE, MISSIONARY_DECONVERSION_PROFILE,
    MISSIONARY_EMIGRATION_PROFILE, MISSIONARY_JIHAD_PROFILE, MISSIONARY_WORLD_FIRE_PROFILE, PROBE_CAPTURE_PILOT_PROFILE,
    TRADE_PILOT_PROFILE, WORLD_FIRE_PROFILE, Action, Order, Profile,
)
from nebula._draft_html import _ACTIONS
from nebula.drafts import DRAFT_ACTIONS, GENERAL_ORDERS, choices
from nebula.knowledge import (
    ConvertedWorldDetails, DetailedFleet, Knowledge, OwnConvertFleet, OwnPosturedFleet, TotalFleet, WorldDetails,
    WorldIntel, preview, weight_one_exposure,
)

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
        self.assertEqual({a for a in Action if a not in _ACTIONS}, {Action.ROUTE})

    def test_missionary_orders_are_offered(self):
        cases = (
            (MISSIONARY_EMIGRATION_PROFILE, {(Action.EMIGRATE_CONVERTS, "A0"), (Action.EMIGRATE_POPULATIONS, "A0")}),
            (MISSIONARY_DECONVERSION_PROFILE, {(Action.UNLOAD_PC, "FA")}),
            (MISSIONARY_JIHAD_PROFILE, {(Action.DECLARE_JIHAD, "A")}),
            (MISSIONARY_CARGO_PROFILE, {(Action.LOAD_CONVERTS, "FA"), (Action.LOAD_POPULATIONS, "FA"),
                                        (Action.UNLOAD_CONVERTS, "FC"), (Action.UNLOAD_POPULATIONS, "FC")}),
            (MISSIONARY_WORLD_FIRE_PROFILE, {(Action.FIRE_POPULATIONS, "FB"), (Action.FIRE_INDUSTRIES, "FB")}),
        )
        for profile, expected in cases:
            with self.subTest(profile=profile.slice):
                self.assertLessEqual(expected, offered(VIEW, profile, "missionnaire"))
        # Le profil d'avant M4 ne propose aucun de ces ordres.
        self.assertFalse({a for a, _ in offered(VIEW, engine.MISSIONARY_CONVERSION_PROFILE, "missionnaire")}
                         & {Action.EMIGRATE_CONVERTS, Action.UNLOAD_PC, Action.DECLARE_JIHAD})

    def test_offers_follow_published_facts(self):
        jihad = offered(VIEW, MISSIONARY_JIHAD_PROFILE, "missionnaire")
        # Sans convertis publiés, seulement « E x P » ; une flotte sans MP ne décharge pas de PC.
        plain = knowledge(WorldIntel("A0", TURN, ("N",), None, details("A")), N, fleets=(FA, FB))
        mine = offered(plain, MISSIONARY_DECONVERSION_PROFILE, "missionnaire")
        self.assertIn((Action.EMIGRATE_POPULATIONS, "A0"), mine)
        self.assertNotIn((Action.EMIGRATE_CONVERTS, "A0"), mine)
        self.assertNotIn((Action.UNLOAD_PC, "FB"), jihad)
        # Le Jihad n'est proposé qu'au Missionnaire, vers un joueur rencontré.
        self.assertNotIn(Action.DECLARE_JIHAD, {a for a, _ in offered(VIEW, MISSIONARY_JIHAD_PROFILE, "empereur")})
        alone = knowledge(A0, N, B0, fleets=(FA,), encounters=())
        self.assertNotIn(Action.DECLARE_JIHAD, {a for a, _ in offered(alone, MISSIONARY_JIHAD_PROFILE, "missionnaire")})
        # « C x C » : seulement le Missionnaire et ses propres convertis.
        cargo = offered(VIEW, MISSIONARY_CARGO_PROFILE, "empereur")
        self.assertNotIn((Action.LOAD_CONVERTS, "FA"), cargo)
        foreign_faith = knowledge(WorldIntel("A0", TURN, ("N",), None, details("A", converts=5, faith="M")), N,
                                  fleets=(FA,))
        self.assertNotIn((Action.LOAD_CONVERTS, "FA"), offered(foreign_faith, MISSIONARY_CARGO_PROFILE, "missionnaire"))
        # Tirs de R9 : seulement sur le monde d'un autre joueur, jamais sur le sien ni sur un neutre.
        fire = offered(VIEW, WORLD_FIRE_PROFILE, "robotron")
        self.assertEqual({s for a, s in fire if a in engine.WORLD_FIRE_ACTIONS}, {"FB"})
        self.assertFalse({a for a, _ in offered(VIEW, engine.ROBOTRON_COMBAT_PROFILE, "robotron")}
                         & engine.WORLD_FIRE_ACTIONS)
        # « Z m » : seulement sur son propre monde.
        self.assertEqual({s for a, s in offered(VIEW, AMBUSH_SUPPRESSION_PROFILE, None)
                          if a is Action.SUPPRESS_AMBUSH}, {"A0"})


class Q41WeightOneTests(unittest.TestCase):
    """Q41 (NBL-D263) : l'aperçu signale l'ordre qu'un budget du poids 1 réduit peut refuser (NBL-D160)."""

    HOME = WorldIntel("A0", TURN, ("N",), None, details("A", population=10, cap=10, industries=10, mp=20, vp=0, vi=0))
    ORDERS = (Order("o001", "A", Action.BUILD_VI, "A0", None, 5), Order("o002", "A", Action.BUILD_VP, "A0", None, 1),
              Order("o003", "A", Action.EMIGRATE, "A0", "N", 3))
    HOSTILE = (DetailedFleet("FX", "B", "A0", 8, 0),)

    def view(self, home=None):
        return knowledge(home or self.HOME, N, fleets=(OwnPosturedFleet("FA", "A0", 1, 0, 0, False),))

    def test_worst_case_follows_weight_then_entry_order(self):
        # 8 VC de B contre 1 VC d'A : 7 des 10 UP bloquées au pire. Poids 3 : 5 UP refusées, 1 UP passe ; poids 5 :
        # 1 + 3 > 3, l'émigration est refusée.
        for profile in (TRADE_PILOT_PROFILE, PROBE_CAPTURE_PILOT_PROFILE, ALLIANCES_PROFILE):
            with self.subTest(profile=profile.slice):
                found = weight_one_exposure(self.view(), profile, self.ORDERS, foreign_fleets=self.HOSTILE)
                self.assertEqual(found["A0"].orders, ("o001", "o003"))
                self.assertEqual((found["A0"].published, found["A0"].lowest, found["A0"].required), (10, 3, 9))
                effects = preview(self.view(), profile, self.ORDERS, foreign_fleets=self.HOSTILE).conditional
                flagged = {e.order for e in effects if "refus_possible_au_poids_1" in e.conditions}
                self.assertEqual(flagged, {"o001", "o003"})
        # Saisie inverse à poids égal : la petite dépense passe d'abord, puis 5 UP ne tiennent plus.
        reverse = (self.ORDERS[1], self.ORDERS[0])
        self.assertEqual(weight_one_exposure(self.view(), TRADE_PILOT_PROFILE, reverse,
                                             foreign_fleets=self.HOSTILE)["A0"].orders, ("o001",))

    def test_no_signal_without_hidden_budget(self):
        self.assertEqual(weight_one_exposure(self.view(), Profile(), self.ORDERS, foreign_fleets=self.HOSTILE), {})
        # Pas de flotte d'un autre camp ni de surpopulation : le budget publié est celui du poids 1.
        self.assertEqual(weight_one_exposure(self.view(), TRADE_PILOT_PROFILE, self.ORDERS), {})
        # Une flotte neutre ne bloque pas ; une défense suffisante non plus.
        neutral = (DetailedFleet("FN", None, "A0", 8, 0),)
        self.assertEqual(weight_one_exposure(self.view(), TRADE_PILOT_PROFILE, self.ORDERS, foreign_fleets=neutral), {})
        defended = WorldIntel("A0", TURN, ("N",), None, details("A", population=10, cap=10, industries=10, mp=20,
                                                                    vp=7, vi=0))
        self.assertEqual(weight_one_exposure(self.view(defended), TRADE_PILOT_PROFILE, self.ORDERS,
                                             foreign_fleets=self.HOSTILE), {})

    def test_total_fleet_and_opening_overcrowding(self):
        # Une flotte vue en total compte au plus tous ses vaisseaux comme VC.
        total = (TotalFleet("FX", "B", "A0", 8),)
        self.assertEqual(weight_one_exposure(self.view(), TRADE_PILOT_PROFILE, self.ORDERS,
                                             foreign_fleets=total)["A0"].lowest, 3)
        # v7 : 14 habitants pour 12 places, publiés 14 UP ; au pire 12 après les pertes d'ouverture.
        crowded = WorldIntel("A0", TURN, ("N",), None, details("A", population=14, cap=12, industries=14, mp=20,
                                                                   vp=0, vi=0))
        order = (Order("o001", "A", Action.RESEARCH_DEP, "A0", None, 13),)
        found = weight_one_exposure(self.view(crowded), PROBE_CAPTURE_PILOT_PROFILE, order)
        self.assertEqual((found["A0"].lowest, found["A0"].orders), (12, ("o001",)))
        # Sous le plafond, rien à signaler sans flotte.
        self.assertEqual(weight_one_exposure(self.view(), PROBE_CAPTURE_PILOT_PROFILE, order[:0] + (
            Order("o001", "A", Action.RESEARCH_DEP, "A0", None, 9),)), {})

    def test_signal_matches_the_engine_when_the_fleet_is_at_war(self):
        # Mêmes galaxies que les recettes de P7 : FA, 8 VC d'A en guerre sur N (à E, 2 VI).
        import parite_fuzz as fuzz
        from test_parite_depot_resolution import P7_PROFILES, p7_state, played, refused, spend
        lots = (
            (spend("a", Action.BUILD_INDUSTRY, 1), spend("b", Action.RESEARCH_DEP, 3), spend("c", Action.BUILD_VI, 2)),
            (spend("e", Action.RESEARCH_DEP, 5), spend("f", Action.BUILD_VI, 2), spend("g", Action.BUILD_VP, 1)),
            (spend("f", Action.BUILD_VI, 2), spend("e", Action.RESEARCH_DEP, 5), spend("g", Action.BUILD_VP, 1)),
            (Order("m", "E", Action.EMIGRATE, "N", "E0", 3), spend("r", Action.RESEARCH_DEP, 4)),
        )
        for profile in P7_PROFILES:
            state = p7_state(profile)
            view, foreign = fuzz.view_of(state, "E")
            role = next(p.role for p in state.players if p.id == "E")
            for orders in lots:
                with self.subTest(profile=profile.slice, orders=[o.id for o in orders]):
                    found = weight_one_exposure(view, profile, orders, foreign_fleets=foreign, own_role=role)
                    predicted = set(found["N"].orders) if "N" in found else set()
                    result = played(state, *orders)
                    actual = {o.id for o in orders if refused(result, o.id) is not None}
                    self.assertEqual(predicted, actual)
                    self.assertTrue(actual)


class Q42AllianceFormTests(unittest.TestCase):
    """Q42 (NBL-D264) : « A : j » et « E : j » dans un formulaire d'ordres généraux."""

    def test_general_orders_are_the_only_orders_without_world(self):
        # Règle de la refonte : tout ordre se crée sur la carte, sauf les ordres généraux.
        self.assertEqual(GENERAL_ORDERS, engine.DIRECTIONAL_DECLARATIONS | {Action.DECLARE_JIHAD, Action.SUPPRESS_AMBUSHES})
        from nebula.drafts import world_of
        for action in GENERAL_ORDERS:
            self.assertIsNone(world_of(VIEW, Order("o", "A", action, "A", None if action is Action.SUPPRESS_AMBUSHES else "B")))


if __name__ == "__main__":
    unittest.main()
