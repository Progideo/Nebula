"""Lot R8 : profil `robotron-cargaison/1`, robots transportés (« F_f C (x) R », « F_f D (x) R »).

R02 § V.3 pp. 23–24 (cargaison mixte `[2,7N,3C,2R]` ; « F_f C (x) R » et « F_f D (x) R » ; il faut être propriétaire
du monde, déchargeur déclaré ou devant un monde sans population « (ni même un robot) », alors capturé ; « Le
déchargement ne peut donc pas servir d'arme pour envahir quelqu'un »), § VI.5 et § VI.5.1 pp. 31–32 (1 robot tue
4 populations et réciproquement ; robots contre robots : le plus nombreux l'emporte ; points du Robotron), § IV.2
p. 15 (robots émigrés « traités comme une attaque de robots »), § VII.1.2 (défense : « nombre de MP et de pop
transportes »), § VIII.1 pp. 46–47 (poids 5 : « Les populations et robots déchargés par les flottes sont comptées
comme des populations émigrées » ; poids 13 : chargements). NBL-D136 à NBL-D141.
"""

from collections import Counter
from dataclasses import asdict, replace
from datetime import timedelta
import json
import random
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula.coloniser import (
    POPULATION_CAPTURE_PROFILE, ROBOT_CARGO_PROFILE, Action, Order, RobotCargo, action_supported, resolve_turn,
)
from nebula.drafts import choices
from nebula.knowledge import OwnRobotFleet, carried_robots, preview, robot_cargo_report_matches
import test_cargaison_capture as c4
import test_cargaison_declarations as c3
import test_cargaison_populations as c1
import test_robotron_combat as r2
from test_missionnaire_conversion import seeded_draws, war
from test_turns import H, TICK


PROFILE = ROBOT_CARGO_PROFILE
BASE = POPULATION_CAPTURE_PROFILE
LR, UR = Action.LOAD_ROBOTS, Action.UNLOAD_ROBOTS
LOAD, UNLOAD = Action.LOAD_POPULATION, Action.UNLOAD_POPULATION
# Carte de C4 (voir `test_cargaison_capture`) : E0 (Empereur E), J0 et K0 (Robotrons J et K) humains, 10
# habitants, plafond 20 ; M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; N neutre, vide.
# Liaisons : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0. CAR 1 pour tous.
STATE = replace(c4.STATE, game="robotron-cargaison", profile=PROFILE, robot_cargo=())


def setup(*fleets, robots=(), cargo=(), cp=(), dp=(), state=STATE, **worlds):
    state = c4.setup(*fleets, cargo=cargo, cp=cp, dp=dp, state=state, **worlds)
    return replace(state, robot_cargo=tuple(RobotCargo(f, n) for f, n in sorted(robots)))


def load_r(ident, player, fleet, amount=None):
    return Order(ident, player, LR, fleet, None, amount)


def unload_r(ident, player, fleet, amount=None):
    return Order(ident, player, UR, fleet, None, amount)


finish, refusal, load, unload, cargo, population, kinds, reason = (
    c1.finish, c1.refusal, c1.load, c1.unload, c1.cargo, c1.population, c1.kinds, c1.reason)
deposit, conditions, report, world, final = c3.deposit, c3.conditions, c3.report, c4.world, c4.final


def robots(result):
    return {e.fleet: e.count for e in result.robot_cargo}


def owner_pop(result, ident):
    w = final(result, ident)
    return w.owner, w.population, ident in result.robots


def motive(result, ident):
    return dict(result.score(ident).motives).get("populations_detruites")


# --- Profil -------------------------------------------------------------------------------------------------


class ProfileTests(unittest.TestCase):
    def test_profile_is_c4_plus_the_robot_cargo(self):
        self.assertEqual(r2.enabled(PROFILE), r2.enabled(BASE) | {"robot_cargo_supported",
                                                                  "robotron_robot_cargo_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)} | {LR, UR})
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n != "COMPLETE_PROFILE"] + [engine.Profile()]
        self.assertGreater(len(profiles), 98)
        for profile in profiles:
            # Le lot R9 (`robotron-tirs/1`, NBL-D145) reprend ce profil.
            if profile not in (PROFILE, engine.WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.robot_cargo_supported(profile))
                    self.assertFalse(engine.robotron_robot_cargo_supported(profile))
                    self.assertFalse(action_supported(profile, LR) or action_supported(profile, UR))
        self.assertFalse(engine.CATALOGUE[LR].supported or engine.CATALOGUE[UR].supported)
        self.assertEqual((engine.CATALOGUE[LR].phase, engine.CATALOGUE[LR].historical), ("13", "F_f C (x) R"))
        self.assertEqual((engine.CATALOGUE[UR].phase, engine.CATALOGUE[UR].historical), ("5", "F_f D (x) R"))

    def test_matrix_of_existing_profiles_is_unchanged(self):
        # Matrice de main (c7d7fce) : prédicats `*_supported` et `action_supported` des profils existants. Le lot R8
        # n'en change aucun ; la nouvelle colonne n'est vraie que pour le nouveau profil.
        profiles = [getattr(engine, n) for n in sorted(dir(engine)) if n.endswith("_PROFILE")
                    and n != "COMPLETE_PROFILE"] + [engine.Profile()]
        import inspect
        names = sorted(n for n in dir(engine) if n.endswith("_supported") and n != "action_supported"
                       and len(inspect.signature(getattr(engine, n)).parameters) == 1)
        for profile in profiles:
            if profile in (PROFILE, engine.WORLD_FIRE_PROFILE):  # Lot R9 : reprend ce profil (NBL-D145).
                continue
            flags = {n for n in names if getattr(engine, n)(profile)}
            if engine.robotron_population_capture_supported(profile):
                self.assertEqual(profile, BASE)
            self.assertFalse(flags & {"robot_cargo_supported", "robotron_robot_cargo_supported"})
        here = {n for n in names if getattr(engine, n)(PROFILE)}
        there = {n for n in names if getattr(engine, n)(BASE)}
        self.assertEqual(here - there, {"robot_cargo_supported", "robotron_robot_cargo_supported"})
        self.assertEqual(there - here, set())

    def test_snapshot_register_is_required_here_and_refused_elsewhere(self):
        self.assertEqual(refusal(replace(STATE, robot_cargo=None)), "cargaison_robots_invalide")
        self.assertEqual(refusal(replace(c4.STATE, robot_cargo=())), "cargaison_robots_hors_tranche")
        self.assertIsNone(finish(state=c4.STATE).robot_cargo)
        self.assertEqual(finish(state=STATE).robot_cargo, ())
        fm = war("FM", "M", "M0", 4)
        for entries, code in (
                ((("FM", 0),), "cargaison_robots_invalide"),
                ((("FX", 1),), "cargaison_robots_flotte_inconnue"),
                ((("FM", 5),), "cargaison_populations_au_dela_de_la_capacite")):
            with self.subTest(code=code):
                self.assertEqual(refusal(setup(fm, robots=entries)), code)
        self.assertEqual(refusal(setup(fm, robots=(("FM", 2),), cargo=(("FM", 3),))),
                         "cargaison_populations_au_dela_de_la_capacite")
        unsorted = replace(setup(fm, war("FN", "M", "M0", 4)), robot_cargo=(RobotCargo("FN", 1), RobotCargo("FM", 1)))
        self.assertEqual(refusal(unsorted), "cargaison_robots_non_triee_ou_plusieurs_fois")
        # Orders refusés hors du profil (catalogue non pris en charge).
        older = c4.setup(war("FM", "M", "M0", 4))
        self.assertIsNotNone(refusal(older, load_r("c", "M", "FM")))
        self.assertTrue(deposit(older, "M", load_r("c", "M", "FM")))


# --- « F_f C (x) R » (poids 13) -------------------------------------------------------------------------------


class LoadTests(unittest.TestCase):
    def test_owner_loads_robots_on_its_robotized_world(self):
        state = setup(war("FM", "M", "M0", 4))
        result = finish(load_r("c", "M", "FM", 3), state=state)
        self.assertEqual((robots(result), population(result, "13", "M0")), ({"FM": 3}, 7))
        self.assertEqual(kinds(result, "chargement_robots"), [("FM", "M", "M0", 3)])
        # Sans quantité, la place entière ; « x » au-delà de la place : la place.
        self.assertEqual(robots(finish(load_r("c", "M", "FM"), state=state)), {"FM": 4})
        self.assertEqual(robots(finish(load_r("c", "M", "FM", 30), state=state)), {"FM": 4})
        self.assertEqual(deposit(state, "M", load_r("c", "M", "FM", 3)), set())
        self.assertTrue({"robots_apres_les_mp_et_les_non_convertis_au_poids_13", "un_robot_reste_sur_le_monde"}
                        <= conditions(state, "M", load_r("c", "M", "FM", 3)))

    def test_an_emperor_owning_a_robotized_world_loads_too(self):
        # NBL-D137 : le droit vient du monde robotisé possédé, pas de la classe (P, Empereur, possède P0).
        state = setup(war("FP", "P", "P0", 4))
        result = finish(load_r("c", "P", "FP"), state=state)
        self.assertEqual((robots(result), population(result, "13", "P0")), ({"FP": 4}, 6))
        self.assertEqual(deposit(state, "P", load_r("c", "P", "FP")), set())

    def test_one_robot_stays_and_fleets_load_in_order(self):
        state = setup(war("FA", "M", "M0", 6), war("FB", "M", "M0", 6), M0={"population": 8})
        result = finish(load_r("a", "M", "FA"), load_r("b", "M", "FB"), state=state)
        self.assertEqual((robots(result), population(result, "13", "M0")), ({"FA": 6, "FB": 1}, 1))
        few = setup(war("FA", "M", "M0", 6), M0={"population": 1})
        result = finish(load_r("a", "M", "FA"), state=few)
        self.assertEqual((robots(result), reason(result, "a")), ({}, "aucun_robot_chargeable"))

    def test_mp_then_populations_then_robots(self):
        # Place 4, 1 non-converti à bord : 2 MP chargées au poids 13 d'abord, les robots ensuite (NBL-D137) : 1 robot.
        state = setup(war("FM", "M", "M0", 4), cargo=(("FM", 1),), M0={"mp": 10})
        result = finish(load_r("r", "M", "FM"), Order("m", "M", Action.LOAD_MP, "FM", None, 2), state=state)
        fm = next(f for f in result.final.fleets if f.id == "FM")
        self.assertEqual((fm.cargo_mp, cargo(result), robots(result)), (2, {"FM": 1}, {"FM": 1}))

    def test_refusals(self):
        state = setup(war("FE", "E", "E0", 4), war("FM", "M", "J0", 4), war("FK", "M", "P0", 4),
                      cp=(("J", "M"), ("P", "M")))
        for order, code in ((load_r("c", "E", "FE"), "aucun_robot_sur_monde_humain"),
                            (load_r("c", "M", "FM"), "possession_au_poids_13_requise"),
                            (load_r("c", "M", "FK"), "possession_au_poids_13_requise")):
            with self.subTest(code=code):
                self.assertEqual(reason(finish(order, state=state), "c"), code)
                self.assertIn(code, deposit(state, order.player, order))


# --- « F_f D (x) R » (poids 5) -------------------------------------------------------------------------------


class UnloadTests(unittest.TestCase):
    def test_reinforcement_of_its_robotized_world(self):
        state = setup(war("FM", "M", "M0", 4), robots=(("FM", 4),))
        result = finish(unload_r("d", "M", "FM"), state=state)
        self.assertEqual((robots(result), population(result, "5", "M0")), ({}, 14))
        self.assertEqual(kinds(result, "renfort_robots"), [("M0", "M", None, 4)])
        self.assertEqual(deposit(state, "M", unload_r("d", "M", "FM")), set())
        # x est une quantité : 1 déchargé, 3 restent à bord.
        self.assertEqual(robots(finish(unload_r("d", "M", "FM", 1), state=state)), {"FM": 3})
        self.assertIn("cargaison_robots_insuffisante", deposit(state, "M", unload_r("d", "M", "FM", 5)))

    def test_capture_of_an_empty_neutral_world(self):
        # § V.3 p. 24 : « aucune population (ni même un robot) » : le monde est capturé, robotisé, avec ses VI.
        fm = replace(war("FM", "M", "N", 4), peaceful=True)
        state = setup(fm, robots=(("FM", 3),), N={"population": 0, "vi": 2})
        result = finish(unload_r("d", "M", "FM"), state=state)
        self.assertEqual(owner_pop(result, "N"), ("M", 3, True))
        self.assertEqual(world(result, "5", "N").vi, 2)
        self.assertEqual(kinds(result, "capture_robots"), [("N", "M", None, None)])
        self.assertEqual(deposit(state, "M", unload_r("d", "M", "FM")), set())
        self.assertIn("prise_par_dechargement_a_verifier", conditions(state, "M", unload_r("d", "M", "FM")))
        # Un monde neutre peuplé refuse le déchargement (refus motivé, puis au dépôt).
        peopled = setup(fm, robots=(("FM", 3),), N={"population": 5})
        result = finish(unload_r("d", "M", "FM"), state=peopled)
        self.assertEqual((reason(result, "d"), robots(result), final(result, "N").owner),
                         ("dechargement_sur_monde_neutre_peuple", {"FM": 3}, None))
        self.assertEqual(deposit(peopled, "M", unload_r("d", "M", "FM")), {"dechargement_sur_monde_neutre_peuple"})

    def test_robots_unloaded_on_a_human_world_kill_as_an_attack(self):
        # NBL-D138 : sur J0 (J, 10 habitants), avec « DP : M » de J : 4 robots tuent 10 humains, 10 // 4 = 2 robots
        # tombent ; 2 restent et prennent J0, robotisé (R5). 20 points au Robotron (2 par population tuée).
        fm = replace(war("FM", "M", "J0", 4), peaceful=True)
        state = setup(fm, robots=(("FM", 4),), dp=(("J", "M"),))
        result = finish(unload_r("d", "M", "FM"), state=state)
        self.assertEqual(owner_pop(result, "J0"), ("M", 2, True))
        self.assertEqual(kinds(result, "populations_tuees"), [("J0", "M", "J", 10)])
        self.assertEqual(kinds(result, "capture_robots"), [("J0", "M", "J", None)])
        self.assertEqual(motive(result, "M"), 20)
        self.assertEqual(deposit(state, "M", unload_r("d", "M", "FM")), set())
        self.assertTrue({"robots_traites_comme_une_attaque", "autorisation_dechargement_populations_a_verifier"}
                        <= conditions(state, "M", unload_r("d", "M", "FM")))
        # 1 robot contre 10 humains : 4 tués, le robot tombe ; J0 reste à J.
        result = finish(unload_r("d", "M", "FM", 1), state=state)
        # 6 humains restent au poids 5, 7 en fin de tour (croissance des phases suivantes).
        self.assertEqual(population(result, "5", "J0"), 6)
        self.assertEqual((owner_pop(result, "J0"), robots(result)), (("J", 7, False), {"FM": 3}))
        # Sans « DP », refus motivé.
        result = finish(unload_r("d", "M", "FM"), state=replace(state, population_unloading_grants=()))
        self.assertEqual((reason(result, "d"), robots(result)),
                         ("autorisation_dechargement_populations_requise", {"FM": 4}))

    def test_an_emperor_unloading_robots_loses_a_point_per_human_killed(self):
        # NBL-D142 (R02 § VI.1 p. 27, § VI.3 p. 28 : « Il perd un point par population (convertie ou non convertie)
        # détruite ») : 4 robots de P tuent les 10 humains d'E0 (2 robots tombent) : −10 pour P, rien pour E.
        fp = replace(war("FP", "P", "E0", 4), peaceful=True)
        state = setup(fp, robots=(("FP", 4),), dp=(("E", "P"),))
        result = finish(unload_r("d", "P", "FP"), state=state)
        self.assertEqual(owner_pop(result, "E0"), ("P", 2, True))
        self.assertEqual(motive(result, "P"), -10)
        self.assertEqual(result.score("P").total, next(p.score for p in state.players if p.id == "P")
                         + result.score("P").delta)
        self.assertIsNone(motive(result, "E"))
        # Un Antiquaire de même ; des robots qui ne tuent personne (renfort, monde vide) ne coûtent rien.
        antiquary = replace(state, players=tuple(replace(p, role="antiquaire") if p.id == "P" else p
                                                 for p in state.players))
        self.assertEqual(motive(finish(unload_r("d", "P", "FP", 1), state=antiquary), "P"), -4)
        on_own = setup(replace(war("FP", "P", "P0", 4), peaceful=True), robots=(("FP", 4),))
        self.assertIsNone(motive(finish(unload_r("d", "P", "FP"), state=on_own), "P"))
        # Lot Q (NBL-D219) : des robots seulement émigrés (« E x R ») coûtent aussi −1 par humain tué (avant : rien,
        # NBL-D94).
        emperor_m = setup(N={"population": 8})
        emperor_m = replace(emperor_m, players=tuple(replace(p, role="empereur") if p.id == "M" else p
                                                     for p in emperor_m.players))
        result = finish(Order("e", "M", Action.EMIGRATE_ROBOTS, "M0", "N", 3), state=emperor_m)
        self.assertEqual(kinds(result, "populations_tuees"), [("N", "M", None, 8)])
        self.assertEqual(motive(result, "M"), -8)

    def test_robots_against_robots_on_the_world_of_another(self):
        # P0 (P, 10 robots), « DP : M » : 4 robots de M contre 10 : P garde 6 (T07).
        fm = replace(war("FM", "M", "P0", 4), peaceful=True)
        state = setup(fm, robots=(("FM", 4),), dp=(("P", "M"),))
        result = finish(unload_r("d", "M", "FM"), state=state)
        self.assertEqual(owner_pop(result, "P0"), ("P", 6, True))
        self.assertEqual(motive(result, "M"), 0)
        # 10 contre 10 : égalité, P0 vidé devient neutre.
        big = setup(replace(war("FM", "M", "P0", 10), peaceful=True), robots=(("FM", 10),), dp=(("P", "M"),))
        result = finish(unload_r("d", "M", "FM"), state=big)
        self.assertEqual(owner_pop(result, "P0"), (None, 0, False))
        self.assertEqual(kinds(result, "monde_vide_apres_dechargement_de_robots"), [("P0", "M", "P", None)])

    def test_own_human_world(self):
        # J décharge 3 robots sur J0, son monde humain (10 habitants) : les 3 robots tuent les 10 humains (12 ≥ 10),
        # 10 // 4 = 2 robots tombent, 1 reste : J0 devient robotisé, toujours à J (NBL-D138).
        fj = replace(war("FJ", "J", "J0", 4), peaceful=True)
        state = setup(fj, robots=(("FJ", 3),))
        result = finish(unload_r("d", "J", "FJ"), state=state)
        self.assertEqual(owner_pop(result, "J0"), ("J", 1, True))
        self.assertEqual(kinds(result, "robotisation_par_dechargement"), [("J0", "J", None, None)])
        self.assertEqual(kinds(result, "capture_robots"), [])
        self.assertEqual(deposit(state, "J", unload_r("d", "J", "FJ")), set())
        # Exactement 4 humains par robot : le monde se vide et devient neutre ; refusé au dépôt (NBL-D140), quand
        # la population au poids 5 peut valoir 4 × R.
        exact = setup(fj, robots=(("FJ", 3),), J0={"population": 12})
        self.assertEqual(owner_pop(finish(unload_r("d", "J", "FJ"), state=exact), "J0"), (None, 0, False))
        self.assertIn("monde_vide_apres_dechargement_de_robots_hors_tranche",
                      deposit(exact, "J", unload_r("d", "J", "FJ")))

    def test_unobserved_world_and_mines(self):
        mine = setup(replace(war("FM", "M", "N", 4), peaceful=True), robots=(("FM", 2),),
                     N={"population": 0, "mining_capacity": 2})
        self.assertEqual(refusal(mine, unload_r("d", "M", "FM")), "cargaison_populations_et_mine_hors_tranche")
        self.assertIn("cargaison_populations_et_mine_hors_tranche", deposit(mine, "M", unload_r("d", "M", "FM")))


class ConcurrencyTests(unittest.TestCase):
    def test_humans_and_robots_on_the_same_world_stay_outside(self):
        # NBL-D140 : non-convertis déchargés et robots déchargés (ou émigrés) vers le même monde au poids 5.
        fm = replace(war("FM", "M", "N", 4), peaceful=True)
        state = setup(fm, replace(war("FN", "M", "N", 4), peaceful=True), robots=(("FM", 2),), cargo=(("FN", 2),))
        # Une flotte ne donne qu'un ordre de déchargement par tour (NBL-D136).
        self.assertEqual(refusal(setup(fm, robots=(("FM", 2),), cargo=(("FM", 2),)), unload_r("r", "M", "FM"),
                                 unload("d", "M", "FM")), "ordres_populations_multiples")
        orders = (unload_r("r", "M", "FM"), unload("d", "M", "FN"))
        self.assertEqual(refusal(state, *orders), "emigration_robots_et_populations_hors_tranche")
        self.assertIn("emigration_robots_et_populations_hors_tranche", deposit(state, "M", *orders))
        emigrants = (unload_r("r", "M", "FM"), c4.emigrate("e", "M", "M0", "N", 1))
        self.assertIn("emigration_robots_et_populations_hors_tranche", deposit(state, "M", *emigrants))
        # Robots émigrés et déchargés du même joueur vers le même monde : un seul conflit.
        both = (unload_r("r", "M", "FM"), Order("e", "M", Action.EMIGRATE_ROBOTS, "M0", "N", 2))
        result = finish(*both, state=state)
        self.assertEqual(owner_pop(result, "N"), ("M", 4, True))
        self.assertEqual(deposit(state, "M", *both), set())

    def test_orders_on_a_world_the_unloading_can_take_or_empty_are_refused(self):
        # NBL-D144 (NBL-D70) : « D x R » chez un déclarant peut prendre P0 (11 robots contre 10) ou le vider
        # (10 contre 10). Tirer sur ses protections lève alors `protections_non_admissibles_au_poids_14` (son monde
        # ou un monde neutre) ; des VC vers ses VP ou ses VI, `protection_de_monde_neutre_hors_tranche`.
        code = "ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche"
        fire = Order("p", "M", Action.FIRE_PROTECTIONS, "GM")
        to_vp = Order("v", "M", Action.TRANSFER_VC_TO_VP, "FM", None, 1)
        to_vi = Order("i", "M", Action.TRANSFER_VC_TO_VI, "GM", None, 1)
        for n, raised in ((11, ("protections_non_admissibles_au_poids_14", None, None)),
                          (10, ("protections_non_admissibles_au_poids_14", "protection_de_monde_neutre_hors_tranche",
                                "protection_de_monde_neutre_hors_tranche")),
                          (4, (None, None, None))):
            state = setup(war("FM", "M", "P0", 20), war("GM", "M", "P0", 20), robots=(("FM", n),),
                          dp=(("P", "M"),), P0={"vp": 1, "vi": 1})
            dxr = unload_r("d", "M", "FM")
            for order, error in zip((fire, to_vp, to_vi), raised):
                with self.subTest(robots=n, order=order.action):
                    self.assertEqual(refusal(state, dxr, order), error)
                    self.assertIsNone(refusal(state, order))
                    # Refusé dès le dépôt, au pire cas (le propriétaire peut ramener P0 à un robot), et l'ordre
                    # seul reste accepté. Lot Q (NBL-D265) : 11 robots contre 10 ne prennent pas P0 à coup sûr :
                    # E, voisin (E0), peut y émigrer au poids 5, et P peut y construire des robots au poids 3.
                    self.assertEqual(deposit(state, "M", dxr, order), {code})
                    self.assertEqual(deposit(state, "M", order), set())
            self.assertIn("monde_d_autrui_pris_ou_vide_au_poids_5", conditions(state, "M", dxr))
        # Lot Q, bloc E (Q28, NBL-D259) et NBL-D265 : prise certaine (11 robots contre 10, sans budget de construction
        # sur P0, seul voisin E0 à M) : les transferts vers les VP et les VI de P0, devenu le sien, sont acceptés et se
        # résolvent ; le tir sur ses protections reste refusé.
        state = setup(war("FM", "M", "P0", 20), war("GM", "M", "P0", 20), robots=(("FM", 11),),
                      dp=(("P", "M"),), P0={"vp": 1, "vi": 1, "industries": 0}, E0={"owner": "M"})
        dxr = unload_r("d", "M", "FM")
        for order in (fire, to_vp, to_vi):
            with self.subTest(certain=order.action):
                certain = order.action is not Action.FIRE_PROTECTIONS
                self.assertEqual(deposit(state, "M", dxr, order), set() if certain else {code})
                if certain:
                    self.assertIsNone(refusal(state, dxr, order))
        # Monde humain d'autrui (E0, 8 humains, « DP : M ») : 2 robots le vident, 3 le prennent.
        for n in (2, 3):
            state = setup(war("FM", "M", "E0", 20), robots=(("FM", n),), dp=(("E", "M"),),
                          E0={"population": 8, "vp": 1})
            self.assertIsNotNone(refusal(state, unload_r("d", "M", "FM"), Order("p", "M", Action.FIRE_PROTECTIONS,
                                                                                 "FM")))
            self.assertEqual(deposit(state, "M", unload_r("d", "M", "FM"),
                                     Order("p", "M", Action.FIRE_PROTECTIONS, "FM")), {code})
        # Chargements, MP, attaque de robots et bombe : l'issue suit le propriétaire du moment, sans levée ; une
        # condition (ici l'attaque de robots, renfort si P0 est déjà pris).
        state = setup(war("FM", "M", "P0", 20), war("GM", "M", "P0", 20), robots=(("FM", 11),), dp=(("P", "M"),))
        load_n = Order("c", "M", Action.ROBOT_ATTACK, "GM", None, 2)
        self.assertIsNone(refusal(state, unload_r("d", "M", "FM"), load_n))
        self.assertEqual(deposit(state, "M", unload_r("d", "M", "FM"), load_n), set())
        self.assertIn("possession_apres_dechargement_de_robots_a_verifier",
                      conditions(state, "M", unload_r("d", "M", "FM"), load_n))
        # Aperçu : raisons explicites, libellées dans le brouillon.
        shown = preview(report("M", state).knowledge, PROFILE, (unload_r("d", "M", "FM"), load_n))
        effects = {e.order: e.conditions for e in shown.conditional}
        self.assertIn("monde_d_autrui_pris_ou_vide_au_poids_5", effects["d"])
        self.assertIn("possession_apres_dechargement_de_robots_a_verifier", effects["c"])
        from nebula import _draft_html
        for label in ("monde_d_autrui_pris_ou_vide_au_poids_5", "possession_apres_dechargement_de_robots_a_verifier"):
            self.assertIn(label, _draft_html._CONDITIONS)
            self.assertIn(label, _draft_html._DIAGNOSTICS)
        self.assertIn(code, _draft_html._DIAGNOSTICS)
        # Ailleurs (son monde, un monde neutre vide), rien ne change.
        own = setup(war("FM", "M", "M0", 20), war("GM", "M", "M0", 20), robots=(("FM", 2),), M0={"vp": 1})
        self.assertEqual(deposit(own, "M", unload_r("d", "M", "FM"), Order("v", "M", Action.TRANSFER_VC_TO_VP,
                                                                           "GM", None, 1)), set())

    def test_robots_of_two_players_on_one_world_stay_outside(self):
        fm = replace(war("FM", "M", "N", 4), peaceful=True)
        fp = replace(war("FP", "P", "N", 4), peaceful=True)
        state = setup(fm, fp, robots=(("FM", 2), ("FP", 3)))
        # Lot J (NBL-D203) : sur N, neutre et vide, les forces s'affrontent (A4) : P garde 3 − 2 = 1 robot et prend N.
        both = (unload_r("a", "M", "FM"), unload_r("b", "P", "FP"))
        self.assertIsNone(refusal(state, *both))
        n = next(w for w in finish(*both, state=state).final.worlds if w.id == "N")
        self.assertEqual((n.owner, n.population), ("P", 1))
        # Sur un monde possédé (M0, robotisé de M, déchargeur P déclaré) : levé jusqu'au lot Q ; bloc C (Q14,
        # NBL-D234) : conflit A4, les robots de M0 comptés avec ceux de M.
        owned = setup(replace(war("FM", "M", "M0", 4), peaceful=True), replace(war("FP", "P", "M0", 4), peaceful=True),
                      robots=(("FM", 2), ("FP", 3)), dp=(("M", "P"),))
        self.assertIsNone(refusal(owned, unload_r("a", "M", "FM"), unload_r("b", "P", "FP")))
        # Chacun seul passe : l'autre déchargement est une information cachée (cargaison d'autrui).
        self.assertIsNone(refusal(state, unload_r("a", "M", "FM")))
        self.assertIsNone(refusal(state, unload_r("b", "P", "FP")))


def attacked_m0(landed, population=20, **m0):
    """M0 (M, `population` robots, « DP : J ») ; FJ (J, 60 VC) y décharge `landed` robots au poids 5."""
    state = setup(war("FJ", "J", "M0", 60), war("FM", "M", "M0", 4), robots=(("FJ", landed),), dp=(("M", "J"),),
                  M0={"population": population, **m0})
    return state, unload_r("a", "J", "FJ", landed)


class WeightSixTests(unittest.TestCase):
    """NBL-D154 : « T x R I » du propriétaire (poids 6) après le conflit d'un « D x R » d'autrui (poids 5)."""

    TI = Action.ROBOTS_TO_INDUSTRY

    def test_combined_lot_no_longer_raises(self):
        # Revue de R9 (`/tmp/revr9/hp_r8.py`) : 15 robots de J contre 20 ; M transforme 12 robots, il en reste 5.
        state, landing = attacked_m0(15)
        to_industry = Order("b", "M", self.TI, "M0", None, 12)
        self.assertEqual((deposit(state, "J", landing), deposit(state, "M", to_industry)), (set(), set()))
        self.assertIsNone(refusal(state, landing))
        self.assertIsNone(refusal(state, to_industry))
        result = finish(landing, to_industry, state=state)
        self.assertEqual((reason(result, "b"), reason(result, "a")), ("robots_insuffisants_au_poids_6", None))
        self.assertFalse(next(o for o in result.outcomes if o.id == "b").applied)
        self.assertEqual(owner_pop(result, "M0"), ("M", 5, True))
        self.assertEqual(final(result, "M0").industries, 10)
        self.assertNotIn(self.TI.value, {e.kind for e in result.events})

    def test_every_short_case_is_refused_without_effect(self):
        # Sur `main`, chacun de ces lots combinés levait : `robots_monde_sans_population` (12 contre 12) ou
        # `etat_de_capture_invalide` (moins de robots que demandé, monde vidé ou pris par J).
        two = (Order("b", "M", self.TI, "M0", None, 12), Order("c", "M", self.TI, "M0", None, 12))
        early = (Order("b", "M", self.TI, "M0", None, 12), Order("c", "M", Action.ROBOTS_TO_VI, "M0", None, 2))
        for landed, population, orders, expected in (
                (8, 20, two[:1], ("M", 12, True)),      # égalité : tous les robots restants seraient transformés
                (19, 20, two[:1], ("M", 1, True)),
                (20, 20, two[:1], (None, 0, False)),    # monde vidé par le conflit, neutre
                (25, 20, two[:1], ("J", 5, True)),      # monde pris par J : 5 robots de J
                (17, 40, two, ("M", 23, True)),         # 24 demandés pour 23 : aucun des deux ordres
                (7, 20, early, ("M", 11, True))):       # 2 robots transformés en VI au poids 3, 18 avant le conflit
            with self.subTest(landed=landed, orders=len(orders), first=orders[-1].action):
                state, landing = attacked_m0(landed, population)
                self.assertEqual(deposit(state, "M", *orders), set())
                self.assertIsNone(refusal(state, *orders))
                result = finish(landing, *orders, state=state)
                self.assertEqual(owner_pop(result, "M0"), expected)
                self.assertEqual({o.id: o.reason for o in result.outcomes if o.id in "bc" and not o.applied},
                                 {o.id: "robots_insuffisants_au_poids_6" for o in orders if o.action is self.TI})
                self.assertEqual(final(result, "M0").industries, 10)

    def test_enough_robots_left_is_unchanged(self):
        # NBL-D55 : un tour qui se résolvait garde son résultat sur un monde resté à M. Lot Q (NBL-D221) : sur un monde
        # pris par J au poids 5, la transformation de M ne s'applique plus aux robots de J (`possession_requise`).
        for landed, population, expected, why, industries in ((1, 20, ("M", 7, True), None, 11),
                                                              (33, 20, ("J", 13, True), "possession_requise", 10)):
            with self.subTest(landed=landed):
                state, landing = attacked_m0(landed, population)
                result = finish(landing, Order("b", "M", self.TI, "M0", None, 12), state=state)
                self.assertEqual((reason(result, "b"), owner_pop(result, "M0"), final(result, "M0").industries),
                                 (why, expected, industries))

    def test_turn_flow_replay_and_checkpoint(self):
        state, landing = attacked_m0(15)
        now = [H - TICK]
        app = c3.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-j", state.turn, (landing,)).receipt)
        self.assertIsNotNone(app.submit("compte-m", state.turn, (Order("b", "M", self.TI, "M0", None, 12),)).receipt)
        now[0] = H
        batch = app.close(state.turn)
        app.resolve(state.turn, seeded_draws(4))
        result = app._publication._resolved[state.turn].result
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        self.assertEqual({(o.player, o.applied, o.reason) for o in result.outcomes},
                         {("J", True, None), ("M", False, "robots_insuffisants_au_poids_6")})
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(state.turn)
        payload = _checkpoint.capture(app, {state.turn: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[state.turn].result, result)
        # Tours suivants sans ordre.
        following = r2.following(state, result, "v5")
        self.assertEqual(owner_pop(finish(state=following), "M0"), ("M", 5, True))


# --- Combat (poids 14)-------------------------------------------------------------------------------------


def laden_fleet(shooter="K", people=4, robot_count=4, mp=2):
    """FM de M (4 VC + 13 VT, CAR 2) sur E0 porte `mp` MP, `people` non-convertis et `robot_count` robots ; FX, 18
    VC de `shooter` (ATT 4) : l'exemple de Miria et GASKOR (R02 p. 38) repris par le lot C2."""
    state = setup(c1.laden("FM", "M", "E0", 4, 13, mp), war("FX", shooter, "E0", 18),
                  cargo=(("FM", people),) if people else (), robots=(("FM", robot_count),) if robot_count else ())
    state = c1.with_car(state, "M", 2)
    return replace(state, players=tuple(replace(p, att=4) if p.id == shooter else p for p in state.players))


class CombatTests(unittest.TestCase):
    def test_robots_count_in_the_defence_and_share_the_loss(self):
        # NBL-D139 : défense avec MP + N + R (10 ici, comme les 5 MP + 7 N de l'exemple de C2 moins 2) ; 15 détruits,
        # 2 VT restent, place 4 : 2 MP perdues d'abord, puis 2 populations, au prorata 4 N / 4 R (demi-unité aux N).
        result = finish(Order("t", "K", Action.FIRE, "FX", "FM"), state=laden_fleet())
        self.assertEqual(kinds(result, "perte_mp_combat"), [("FM", "M", "FX", 2)])
        self.assertEqual(kinds(result, "perte_n_combat"), [("FM", "M", "FX", 1)])
        self.assertEqual(kinds(result, "perte_r_combat"), [("FM", "M", "FX", 1)])
        self.assertEqual((cargo(result), robots(result)), ({"FM": 3}, {"FM": 3}))
        # Points : 2 par non-converti détruit au Robotron qui tire ; aucun pour un robot détruit.
        self.assertEqual(kinds(result, "populations_detruites_en_cargaison"), [("FX", "K", "FM", 1)])
        self.assertEqual(motive(result, "K"), 2)
        self.assertEqual(motive(result, "M"), 0)

    def test_robots_alone(self):
        result = finish(Order("t", "K", Action.FIRE, "FX", "FM"), state=laden_fleet(people=0, robot_count=8))
        self.assertEqual((kinds(result, "perte_r_combat"), robots(result)), ([("FM", "M", "FX", 2)], {"FM": 6}))
        self.assertEqual((kinds(result, "populations_detruites_en_cargaison"), motive(result, "K")), ([], 0))
        # Un Empereur qui détruit des robots ne perd rien (NBL-D139) ; des non-convertis, 1 point chacun.
        result = finish(Order("t", "P", Action.FIRE, "FX", "FM"), state=laden_fleet("P", people=0, robot_count=8))
        self.assertIsNone(motive(result, "P"))
        result = finish(Order("t", "P", Action.FIRE, "FX", "FM"), state=laden_fleet("P"))
        self.assertEqual(motive(result, "P"), -1)

    def test_prorata(self):
        # 7 N et 1 R, 2 perdues : 2 × 1 / 8 = 0,25 → 0 robot.
        result = finish(Order("t", "K", Action.FIRE, "FX", "FM"), state=laden_fleet(people=7, robot_count=1))
        self.assertEqual((kinds(result, "perte_n_combat"), kinds(result, "perte_r_combat")),
                         ([("FM", "M", "FX", 2)], []))


# --- Visibilité, brouillon, reprise ------------------------------------------------------------------------


class FlowTests(unittest.TestCase):
    def cycle(self, state, player, orders, draws=4):
        now = [H - TICK]
        app = c3.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-" + player.lower(), state.turn, orders).receipt)
        now[0] = H
        batch = app.close(state.turn)
        app.resolve(state.turn, seeded_draws(draws))
        result = app._publication._resolved[state.turn].result
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(draws)), result)
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(state.turn)
        return app, result, plan

    def test_cargo_is_published_to_its_owner_only(self):
        state = setup(war("FM", "M", "M0", 4), war("FE", "E", "M0", 1))
        app, result, _ = self.cycle(state, "M", (load_r("c", "M", "FM", 3),))
        own = {f.id: f for f in app.report("compte-m").knowledge.own_fleets}
        self.assertIs(type(own["FM"]), OwnRobotFleet)
        self.assertEqual(carried_robots(own["FM"]), 3)
        self.assertTrue(robot_cargo_report_matches(app.report("compte-m").knowledge, result.robot_cargo))
        for account in ("compte-e", "compte-j", "compte-k", "compte-p"):
            published = repr(asdict(app.report(account)))
            self.assertNotIn("chargement_robots", published)
            self.assertNotIn("OwnRobotFleet", published)
            self.assertFalse(any(type(f) is OwnRobotFleet for f in app.report(account).foreign_fleets))
        self.assertNotIn("chargement_robots", repr(asdict(app.report("compte-m"))))
        # Le tour suivant s'ouvre sur ce registre ; le rapport doit correspondre à l'instantané.
        app.open(r2.following(state, result, "v5"), H + timedelta(days=7))

    def test_draft_and_preview(self):
        state = setup(war("FM", "M", "M0", 4), war("FN", "M", "N", 4), robots=(("FN", 2),))
        knowledge = report("M", state).knowledge
        offered = {(c.action, c.subject) for c in choices(knowledge, "M0", PROFILE)}
        self.assertIn((LR, "FM"), offered)
        self.assertFalse({c.action for c in choices(knowledge, "M0", BASE)} & {LR, UR})
        offered = {(c.action, c.subject, c.vacant_world) for c in choices(knowledge, "N", PROFILE)}
        self.assertIn((UR, "FN", True), offered)
        shown = preview(knowledge, PROFILE, (load_r("c", "M", "FM", 2), unload_r("d", "M", "FN")))
        self.assertTrue(shown.review.accepted)
        from nebula import _draft_html
        for code in (LR.value, UR.value):
            self.assertIn(Action(code), _draft_html._ACTIONS)
        for code in ("robots_apres_les_mp_et_les_non_convertis_au_poids_13", "un_robot_reste_sur_le_monde",
                     "comptes_comme_robots_emigres_au_poids_5", "possession_ou_autorisation_au_poids_5",
                     "robots_traites_comme_une_attaque"):
            self.assertIn(code, {**_draft_html._CONDITIONS, **_draft_html._DIAGNOSTICS})

    def test_checkpoint_recomputes_the_cargo_and_the_points(self):
        fm = replace(war("FM", "M", "J0", 4), peaceful=True)
        state = setup(fm, robots=(("FM", 4),), dp=(("J", "M"),))
        app, result, plan = self.cycle(state, "M", (unload_r("d", "M", "FM"),))
        self.assertEqual(owner_pop(result, "J0"), ("M", 2, True))
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        text = payload if isinstance(payload, str) else payload.decode()

        def rejected(old, new):
            self.assertEqual(text.count(old), 1, old)
            forged = text.replace(old, new)
            with self.assertRaises(ValueError):
                _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)

        event = '"amount":4,"kind":"dechargement_robots"'
        rejected(event, event.replace("4", "3"))
        # Points recalculés : 2 par population tuée au Robotron (20 ici), pas un de plus.
        def with_m(points):
            return replace(result, scores=tuple(
                replace(s, motives=tuple((n, points if n == "populations_detruites" else v) for n, v in s.motives))
                if s.player == "M" else s for s in result.scores))
        self.assertTrue(_checkpoint._valid_result_robot_cargo(state, result))
        self.assertFalse(_checkpoint._valid_result_robot_cargo(state, with_m(22)))
        # Champ absent dans les profils antérieurs : la clé n'apparaît pas (empreinte inchangée).
        older = c4.setup(replace(war("FE", "E", "N", 4), peaceful=True), cargo=(("FE", 4),))
        app2, _, plan2 = self.cycle(older, "E", (unload("d", "E", "FE"),))
        self.assertNotIn("robot_cargo", json.dumps(json.loads(_checkpoint.capture(app2, {4: plan2}))))

    def test_checkpoint_checks_the_rights_and_the_kills(self):
        # NBL-D143 : droits de « C x R » et « D x R » et populations tuées recalculés, comme C3 et C4 pour les
        # non-convertis. FM (M) décharge 4 robots sur J0 (« DP : M ») ; HM (M, vide) et IM (M, 2 robots) sont sur
        # K0, monde humain de K, qui n'a rien déclaré.
        state = setup(replace(war("FM", "M", "J0", 4), peaceful=True), replace(war("HM", "M", "K0", 4), peaceful=True),
                      replace(war("IM", "M", "K0", 4), peaceful=True), robots=(("FM", 4), ("IM", 2)),
                      dp=(("J", "M"),))
        app, result, plan = self.cycle(state, "M", (unload_r("d", "M", "FM"),))
        payload = _checkpoint.capture(app, {4: plan})
        base = json.loads(payload)
        self.assertEqual(_checkpoint.capture(*_checkpoint.restore(payload, lambda: H)), payload)

        def restore(mutate):
            data = json.loads(payload)
            mutate(data["turns"][-1]["result"])
            return _checkpoint.restore(json.dumps(data, sort_keys=True, separators=(",", ":")), lambda: H)

        def register(r, fleet, delta):
            counts = Counter({e["fleet"]: e["count"] for e in r["robot_cargo"]})
            counts[fleet] += delta
            r["robot_cargo"] = [{"count": n, "fleet": f} for f, n in sorted(counts.items()) if n]

        def event(r, kind, phase, subject, player, target, amount):
            r["events"].append({"amount": amount, "kind": kind, "phase": phase, "player": player,
                                "subject": subject, "target": target})

        def motive_m(r, delta):
            score = next(s for s in r["scores"] if s["player"] == "M")
            score["motives"] = [[n, v + delta if n == "populations_detruites" else v] for n, v in score["motives"]]
            score["total"] += delta

        def fake_load(r):
            # Chargement inventé sur le monde humain d'autrui (registre cohérent).
            event(r, "chargement_robots", "13", "HM", "M", "K0", 1)
            register(r, "HM", 1)

        def fake_unload(r):
            # Déchargement inventé sans « DP » (registre cohérent).
            event(r, "dechargement_robots", "5", "IM", "M", "K0", 1)
            register(r, "IM", -1)

        def fake_kill(r):
            # Populations tuées inventées, avec leur motif (2 points au Robotron).
            event(r, "populations_tuees", "5", "K0", "M", "K", 1)
            motive_m(r, 2)

        def more_killed(r):
            # 16 tués au lieu de 10 (4 robots tuent au plus les 10 humains de J0), motif ajusté.
            e = next(e for e in r["events"] if e["kind"] == "populations_tuees")
            e["amount"] += 6
            motive_m(r, 12)

        for label, mutate in (("chargement", fake_load), ("dechargement", fake_unload), ("tues", fake_kill),
                              ("tues_au_dela_du_conflit", more_killed)):
            with self.subTest(label), self.assertRaises(ValueError):
                restore(mutate)
        self.assertEqual(base["turns"][-1]["result"]["robot_cargo"], [{"count": 2, "fleet": "IM"}])

    def test_checkpoint_recomputes_the_emperor_penalty(self):
        # NBL-D142 : −10 pour l'Empereur P dont les 4 robots tuent les 10 humains d'E0 ; la reprise le recalcule.
        state = setup(replace(war("FP", "P", "E0", 4), peaceful=True), robots=(("FP", 4),), dp=(("E", "P"),))
        app, result, plan = self.cycle(state, "P", (unload_r("d", "P", "FP"),))
        self.assertEqual(motive(result, "P"), -10)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        for points in (None, -9, -20):
            score = replace(result.score("P"), motives=tuple(
                (n, v) for n, v in result.score("P").motives if n != "populations_detruites")
                + ((("populations_detruites", points),) if points is not None else ()))
            forged = replace(result, scores=tuple(score if s.player == "P" else s for s in result.scores))
            with self.subTest(points=points):
                self.assertFalse(_checkpoint._valid_result_robot_cargo(state, forged))
        self.assertTrue(_checkpoint._valid_result_robot_cargo(state, result))

    def test_combat_losses_are_checked_at_restore(self):
        # 3 VC d'ATT 4 sur FM (4 VC + 5 VT, CAR 2, 6 N et 6 R) : la garde accepte (la flotte survit au pire cas) ;
        # 4 populations perdues, 2 N et 2 R.
        state = setup(c1.laden("FM", "M", "E0", 4, 5), war("FX", "K", "E0", 3), cargo=(("FM", 6),),
                      robots=(("FM", 6),))
        state = c1.with_car(state, "M", 2)
        state = replace(state, players=tuple(replace(p, att=4) if p.id == "K" else p for p in state.players))
        app, result, plan = self.cycle(state, "K", (Order("t", "K", Action.FIRE, "FX", "FM"),))
        self.assertEqual(kinds(result, "perte_r_combat"), [("FM", "M", "FX", 2)])
        payload = _checkpoint.capture(app, {4: plan})
        text = payload if isinstance(payload, str) else payload.decode()
        old = '"amount":2,"kind":"perte_r_combat","phase":"14","player":"M"'
        self.assertEqual(text.count(old), 1)
        for new in (old.replace('"player":"M"', '"player":"K"'), old.replace('"amount":2', '"amount":3')):
            forged = text.replace(old, new)
            with self.assertRaises(ValueError):
                _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)

    def test_pilot_carries_the_profile(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from nebula.local_pilot import next_snapshot, provision_pilot
        from test_missionnaire_possession import DurableGame_reopen
        from test_robotron_destructions import REFEREE, dossier
        now = [H - TICK]
        clock = lambda: now[0]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "robots.sqlite3"
            with provision_pilot(path, dossier(), PROFILE, H, "p1", clock=clock, referee=REFEREE) as game:
                now[0] = H
                batch = game.close(1)
                game.prepare_seed(1, "42" * 32)
                game.authorize(REFEREE, batch.reference, "Recette fictive")
                game.resolve(1)
            with DurableGame_reopen(path, clock) as game:
                game.publish(1)
                nxt = next_snapshot(game, 1, "p2")
                self.assertEqual((nxt.profile, nxt.robot_cargo, nxt.population_cargo), (PROFILE, (), ()))
                game.open(nxt, H + timedelta(days=7))


# --- Tirage : générateurs de C1 à C4 étendus aux robots transportés ------------------------------------------


def robot_state(rng, seed):
    """Départ de `capture_state` (C4) dans `robotron-cargaison/1` : une flotte possédée sur quatre porte quelques
    robots dans la place restante (MP et non-convertis d'abord), porteuses de bombe exclues."""
    state = c4.capture_state(rng, seed)
    car = {p.id: p.car for p in state.players}
    carriers = set(state.bombs.fleets)
    people = {e.fleet: e.count for e in state.population_cargo or ()}
    entries = []
    for f in state.fleets:
        room = f.vc + f.vt * car.get(f.owner, 0) - f.cargo_mp - people.get(f.id, 0)
        if f.owner in car and f.id not in carriers and room > 0 and rng.random() < 0.25:
            entries.append(RobotCargo(f.id, rng.randint(1, room)))
    return replace(state, game=f"r8-{seed}", profile=PROFILE, robot_cargo=tuple(entries))


def robot_orders(rng, state, ident):
    """Lot de `capture_orders` (C4), plus des chargements de robots (sur ses mondes robotisés surtout, ailleurs
    parfois : refus attendus) et des déchargements de robots, parfois avec des humains ou des robots émigrés
    vers le même monde."""
    orders = list(c4.capture_orders(rng, state, ident))
    worlds = {w.id: w for w in state.worlds}
    robotized = set(state.robots or ())
    carried = {e.fleet: e.count for e in state.robot_cargo or ()}
    out = []
    for f in state.fleets:
        if f.owner != ident:
            continue
        here = worlds.get(f.world)
        own_robots = here is not None and here.owner == ident and f.world in robotized
        if (own_robots or rng.random() < 0.05) and rng.random() < 0.5:
            out.append(load_r(f"{ident.lower()}-r{len(out)}", ident, f.id,
                              None if rng.random() < 0.5 else rng.randint(1, 8)))
        if (carried.get(f.id) or rng.random() < 0.03) and rng.random() < 0.6:
            out.append(unload_r(f"{ident.lower()}-r{len(out)}", ident, f.id,
                                None if rng.random() < 0.5 else rng.randint(1, carried.get(f.id, 0) + 1)))
            sources = [w for w in state.worlds if w.owner == ident and w.id in robotized and f.world in w.links]
            if sources and rng.random() < 0.2:
                out.append(Order(f"{ident.lower()}-r{len(out)}", ident, Action.EMIGRATE_ROBOTS, sources[0].id,
                                 f.world, 1))
    orders += out
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def foreign_info(report, orders):
    """Ordres qui dépendent d'une cargaison d'autrui non publiée : tirs (C1), et ses déchargements de robots ou de
    populations sur un monde où un autre joueur a une flotte (robots déchargés concurrents, NBL-D140)."""
    secret = set(c1.foreign_fire(report, orders))
    crowded = {f.world for f in report.foreign_fleets if f.owner is not None}
    own = {f.id: f.world for f in report.knowledge.own_fleets}
    secret |= {o.id for o in orders if o.action in (UR, UNLOAD) and own.get(o.subject) in crowded}
    secret |= {o.id for o in orders if o.action in (Action.EMIGRATE_ROBOTS, Action.EMIGRATE) and o.target in crowded}
    return secret


R8_KINDS = frozenset(("chargement_robots", "dechargement_robots", "perte_r_combat"))
# Contrôles de C1 à C4 qui ignorent les robots à bord : place (N seuls) et robots des mondes (sans « C x R » ni
# « D x R »). Comptés à part (`<clé>_tour_r8`) quand le tour porte une cargaison de robots ; le lot R8 les reprend.
# Lot Q, bloc C : la prise par déchargement de C4 ignore les robots arrivés au même tour sur le monde (lot J, NBL-D204,
# et NBL-D234), rejoués par le point de reprise (`registre_robots_incoherent`).
C4_BLIND = ("partage_incoherent", "robots_incoherents", "partage_incoherent_c3", "ensemble_robotise_incoherent",
            "prise_incoherente")
# Lot R9 : « monde_vide_apres_tir » (NBL-D149), absent de ce profil, pour les contrôles repris par `test_robotron_tirs`.
EMPTIED = frozenset(("monde_vide_apres_attaque", "monde_vide_apres_emigration_de_robots",
                     "monde_vide_apres_dechargement_de_robots", "monde_vide_apres_tir"))


def landing_kills(result):
    """NBL-D142 et lot Q (NBL-D219) : populations humaines tuées au poids 5 par des robots déchargés ou émigrés, par
    joueur."""
    kills = Counter()
    for e in result.events:
        if e.kind == "populations_tuees" and e.phase == "5":
            kills[e.player] += e.amount
    return kills


def without_landing_kills(result):
    """Le résultat sans le −1 de NBL-D142 (Empereur, Antiquaire), pour les contrôles de C1 à C4 et de R5 à R7.

    Ceux-ci recomptent `populations_detruites` des autres classes d'après la bombe et la cargaison seules ; les
    populations tuées par des robots déchargés sont contrôlées à part (`_valid_result_robot_cargo`).
    """
    roles = {p.id: p.role for p in result.players}
    kills = {k: n for k, n in landing_kills(result).items() if roles[k] != "robotron"}
    if not kills:
        return result
    scores = []
    for score in result.scores:
        k = kills.get(score.player, 0)
        if not k:
            scores.append(score)
            continue
        motives = tuple((name, points + k) if name == "populations_detruites" else (name, points)
                        for name, points in score.motives)
        motives = tuple(m for m in motives if m != ("populations_detruites", 0))
        scores.append(replace(score, total=score.total + k, motives=motives))
    return replace(result, scores=tuple(scores))


class _LandingScoreView:
    """L'application, avec les rapports publiés au score de `without_landing_kills` (contrôles de C1 à C4)."""

    def __init__(self, app, adjusted):
        self._app, self._scores = app, {s.player: s for s in adjusted.scores}

    def __getattr__(self, name):
        return getattr(self._app, name)

    def report(self, account):
        report = self._app.report(account)
        score = self._scores[report.knowledge.player]
        return replace(report, score=replace(report.score, delta=score.delta, total=score.total, motives=score.motives))


def check_turn(stats, state, result, app):
    """Contrôles de C1 à C4 (`test_cargaison_capture.check_turn`), puis ceux du lot R8 sur un tour publié.

    Ceux de C1 à C4 qui ne voient pas les robots à bord (`C4_BLIND`) sont comptés à part sur les tours où des
    robots sont à bord, chargés ou déchargés ; ailleurs ils restent stricts. Lot R8 : registre recalculé
    (`_valid_result_robot_cargo` : ouverture, évènements, partage des pertes, points) ; partage des pertes (MP
    d'abord, place pleine) ; ensemble robotisé ; partage des chargements de non-convertis avec les robots à bord ;
    robots pris sur le monde chargé ; place MP + N + R ; chaque chargement sur un monde robotisé de l'auteur au
    poids 13, qui garde un robot ; chaque déchargement chez soi, chez un déclarant ou sur un monde neutre vide au
    poids 4 ; registre publié au seul propriétaire ; aucun évènement de cargaison de robots publié."""
    labels = [frame.phase for frame in result.phases]
    seen = Counter()
    adjusted = without_landing_kills(result)
    c4.check_turn(seen, state, adjusted, _LandingScoreView(app, adjusted) if adjusted is not result else app)
    stats["points_de_dechargement"] += sum(landing_kills(result).values())
    touched = bool(state.robot_cargo or result.robot_cargo) or any(e.kind in R8_KINDS for e in result.events)
    for key, n in seen.items():
        stats[f"{key}_tour_r8" if key in C4_BLIND and touched else key] += n
    stats["registre_robots_incoherent"] += not _checkpoint._valid_result_robot_cargo(state, result)
    # Ensemble robotisé : ouverture + prises (R5, R6, R8) + robotisation de son monde par déchargement − mondes
    # vidés − mondes bombés ; un monde attaqué par son propriétaire et robotisé (R5) compte aussi.
    expected = set(state.robots or ())
    for e in result.events:
        if e.kind in ("capture_robots", "robotisation_par_dechargement"):
            expected.add(e.subject)
        elif e.kind in EMPTIED:
            expected.discard(e.subject)
        elif e.kind == "monde_bombe":
            expected.discard(e.subject)
    attackers = {e.target: e.player for e in result.events if e.kind == "attaque_robots" and e.amount}
    for ident, player in attackers.items():
        if final(result, ident).owner == player and ident in result.robots:
            expected.add(ident)
    stats["ensemble_robotise_r8_incoherent"] += set(result.robots) != expected
    # Robots chargés au poids 13 : pris sur le monde, qui en garde au moins un (NBL-D137).
    before13 = {w.id: w for w in result.phases[labels.index("13") - 1].worlds}
    taken = Counter()
    for e in result.events:
        if e.kind == "chargement_robots":
            taken[e.target] += e.amount
    for ident, n in taken.items():
        stats["robots_charges_incoherents"] += (
            world(result, "13", ident).population != before13[ident].population - n
            or world(result, "13", ident).population < 1)
    # Partage des chargements de non-convertis (C3) avec les robots à bord : demande = min(x, place après les
    # MP, les non-convertis et les robots restés à bord) ; les robots se chargent après (NBL-D137).
    frame13 = result.phase("13")
    worlds13, fleets13 = {w.id: w for w in frame13.worlds}, {f.id: f for f in frame13.fleets}
    aboard = Counter({e.fleet: e.count for e in state.population_cargo or ()})
    aboard.update({e.fleet: e.count for e in state.robot_cargo or ()})
    for e in result.events:
        if e.kind in ("dechargement_populations", "dechargement_robots"):
            aboard[e.subject] -= e.amount
    loads = {e.subject: e for e in result.events if e.kind == "chargement_populations"}
    for o in app._publication._resolved[result.turn].batch.orders:
        if o.action is not LOAD or o.subject not in loads:
            continue
        e, f = loads[o.subject], fleets13[o.subject]
        room = f.vc + f.vt * {p.id: p.car for p in result.players}[f.owner] - f.cargo_mp - aboard[f.id]
        request = min(room, o.amount if o.amount is not None else room)
        stats["partage_r8_incoherent"] += e.amount > request or (
            e.amount < request and worlds13[e.target].population != 1)
    # NBL-D139 : une flotte qui perd des robots ou des non-convertis a perdu toutes ses MP, et garde autant de
    # populations (N + R) que sa place.
    after_14 = {f.id: f for f in result.phase("14").fleets}
    lost = Counter()
    for e in result.events:
        if e.kind in ("perte_n_combat", "perte_r_combat"):
            lost[e.subject] += e.amount
    at_14 = Counter({e.fleet: e.count for e in state.population_cargo or ()})
    at_14.update({e.fleet: e.count for e in state.robot_cargo or ()})
    for e in result.events:
        if e.kind in ("chargement_robots", "chargement_populations"):
            at_14[e.subject] += e.amount
        elif e.kind in ("dechargement_robots", "dechargement_populations"):
            at_14[e.subject] -= e.amount
    car = {p.id: p.car for p in result.players}
    for ident in lost:
        f = after_14[ident]
        stats["partage_robots_incoherent"] += (f.cargo_mp != 0
                                               or at_14[ident] - lost[ident] != f.vc + f.vt * car[f.owner])
    owners = {f.id: f.owner for f in result.final.fleets}
    before5 = {w.id: w for w in result.phases[labels.index("5") - 1].worlds}
    # Registre du poids 1 : celui de l'ouverture avec les déclarations du lot gelé (« DP », « NDP »).
    grants = set(result.population_unloading_grants or ())
    for e in result.events:
        if e.kind == "chargement_robots":
            stats["chargements_robots"] += 1
            w = world(result, "13", e.target)
            stats["chargement_robots_incoherent"] += w.owner != e.player or w.population < 1
        elif e.kind == "dechargement_robots":
            stats["dechargements_robots"] += 1
            w = before5[e.target]
            ok = w.owner == e.player or (w.owner, e.player) in grants or (w.owner is None and not w.population)
            stats["dechargement_robots_incoherent"] += not ok
            stats["dechargements_robots_chez_autrui"] += w.owner not in (None, e.player)
            stats["dechargements_robots_monde_vide"] += w.owner is None
        elif e.kind == "perte_r_combat":
            stats["robots_perdus_en_combat"] += e.amount
        elif e.kind == "monde_vide_apres_dechargement_de_robots":
            stats["mondes_vides_par_dechargement"] += 1
    cars = {p.id: p.car for p in result.players}
    people = Counter({e.fleet: e.count for e in result.population_cargo or ()})
    fleets = {f.id: f for f in result.final.fleets}
    for e in result.robot_cargo or ():
        f = fleets.get(e.fleet)
        stats["robots_au_dela_de_la_place"] += (
            f is None or f.cargo_mp + people[e.fleet] + e.count > f.vc + f.vt * cars[f.owner])
    for p in state.players:
        report = app.report("c-" + p.id)
        stats["registre_robots_publie_incoherent"] += not robot_cargo_report_matches(
            report.knowledge, tuple(e for e in result.robot_cargo or () if owners.get(e.fleet) == p.id))
        published = repr(asdict(report))
        stats["fuite_robots"] += any(kind in published for kind in (
            "chargement_robots", "dechargement_robots", "perte_r_combat"))
        stats["fuite_robots"] += any(type(f) is OwnRobotFleet for f in report.foreign_fleets)


HIDDEN = c4.FuzzTests.HIDDEN | {"emigrations_robots_concurrentes_hors_tranche"}


class FuzzTests(unittest.TestCase):
    """NBL-D70 étendue au lot R8 (NBL-D141) : générateurs de C1 à C4 avec robots à bord, chargements et
    déchargements de robots. Chaque lot accepté (dépôt `GameTurns.submit` sur le rapport publié) est rejoué seul
    puis suivi de trois tours sans ordre. Échantillon de la suite : graine 1, 40 parties ; les mesures de
    `docs/robotron.md` jouent plus loin (`/tmp/r8dev/`)."""

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, stopped, deposits, actions = r2.run_fuzz(
            1, 40, make_state=robot_state, check=check_turn, make_orders=robot_orders, idle=3,
            hidden_orders=foreign_info)
        self.assertEqual({k: n for k, n in alone.items() if k[0] not in ("monde_non_observe", "information_cachee")},
                         {})
        self.assertTrue(all(code in HIDDEN for _, code in alone), alone)
        self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
        self.assertTrue(all(code in HIDDEN for code in combined), combined)
        for key in ("fuite", "rejeu_different", "points_incoherents", "registre_robots_incoherent",
                    "chargement_robots_incoherent", "dechargement_robots_incoherent", "robots_au_dela_de_la_place",
                    "registre_robots_publie_incoherent", "fuite_robots", "partage_robots_incoherent",
                    "ensemble_robotise_r8_incoherent", "partage_r8_incoherent", "robots_charges_incoherents",
                    # Contrôles de C1 à C4 (et R5 à R7) rejoués sur les mêmes tours.
                    "fuite_cargaison", "fuite_declarations", "cargaison_incoherente", "cargaison_au_dela_de_la_place",
                    "cargaison_publiee_incoherente", "registre_incoherent_c3", "partage_incoherent_c3",
                    "prise_incoherente", "depot_monde_neutre_peuple", "monde_vide_par_chargement",
                    "pertes_populations_incoherentes", "points_cargaison_incoherents", "points_de_bombe_incoherents",
                    "populations_incoherentes", *C4_BLIND):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_acceptes", "chargements_robots", "dechargements_robots", "tours_sans_ordres_resolus"):
            self.assertGreater(stats[key], 0, (key, stats))
        for action in (LR, UR):
            self.assertGreater(actions[action.name]["acceptes"], 0, action)

    def test_mid_game_sample(self):
        # Mi-partie (`robotron_mi_partie`, départ réel, joueurs scriptés puis ordres tirés du seul rapport publié).
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(17, 2, robot_cargo=True)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {}, samples[:1])
        self.assertGreater(stats["lots_acceptes"], 10, stats)
        for key in ("registre_robots_incoherent", "chargement_robots_incoherent", "dechargement_robots_incoherent",
                    "robots_au_dela_de_la_place", "registre_robots_publie_incoherent", "fuite_robots",
                    "ensemble_robotise_r8_incoherent", "partage_r8_incoherent", "robots_charges_incoherents",
                    "cargaison_incoherente", "cargaison_publiee_incoherente", "rejeu_different"):
            self.assertEqual(stats[key], 0, (key, stats))
        self.assertGreater(stats["chargements_robots"] + stats["dechargements_robots"], 0, stats)


if __name__ == "__main__":
    unittest.main()
