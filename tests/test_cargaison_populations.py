"""Lot C1 de la cargaison de populations : profil `cargaison-populations/1`, « F_f C (x) N » et « F_f D (x) N ».

R02 § V.3 pp. 23–24 (cargaison mixte `[2,7N,3C,2R]`, ordres « F_f C (x) N » et « F_f D (x) N », propriétaire du
monde), § IV.3.5 p. 18 (place : 1 par VC, CAR par VT), § IV.6 p. 21 (au plus 10 au-delà de la limite),
§ VIII.1 pp. 46–47 (déchargement au poids 5 compté comme émigration ; chargement au poids 13, MP d'abord).
NBL-D108 à NBL-D113. Base `robotron-bombe/1` (R7), dont le profil reprend tous les prédicats.
"""

from collections import Counter
from dataclasses import asdict, replace
from datetime import timedelta
import random
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula.coloniser import (
    CATALOGUE, POPULATION_CARGO_PROFILE, ROBOTRON_BOMB_PROFILE, Action, BombLedger, Order, PopulationCargo,
    action_supported, resolve_turn,
)
from nebula.knowledge import (
    OwnPopulationFleet, carried_population, population_cargo_report_matches, preview, validate,
)
from nebula.turns import TurnFlowError
import test_robotron_combat as r2
import test_robotron_robots as r3
import test_robotron_bombe as r7
from test_missionnaire_conversion import seeded_draws, war
from test_turns import H, TICK


PROFILE = POPULATION_CARGO_PROFILE
BASE = ROBOTRON_BOMB_PROFILE
LOAD, UNLOAD = Action.LOAD_POPULATION, Action.UNLOAD_POPULATION
# Carte de R7 : M0 (Robotron M) et P0 (Empereur P) robotisés ; E0 (Empereur E), J0 et K0 (Robotrons J et K)
# humains, 10 habitants, plafond 20 ; N neutre (8 humains). CAR 1 pour tous.
# Liaisons : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0.
STATE = replace(r7.STATE, game="cargaison-populations", profile=PROFILE, population_cargo=())


def setup(*fleets, cargo=(), bombs=(), state=STATE, **worlds):
    state = r3.setup(*fleets, state=state, **worlds)
    return replace(state, bombs=BombLedger(tuple(sorted(bombs)), ()),
                   population_cargo=tuple(PopulationCargo(f, n) for f, n in sorted(cargo)))


def with_car(state, ident, car):
    return replace(state, players=tuple(replace(p, car=car) if p.id == ident else p for p in state.players))


def finish(*orders, state=STATE, draws=None):
    return r2.finish(*orders, state=state, draws=draws)


def refusal(state, *orders):
    return r2.refusal(state, *orders)


def deposit(state, player, *orders):
    return r2.deposit(state, player, *orders)


def load(ident, player, fleet, amount=None):
    return Order(ident, player, LOAD, fleet, None, amount)


def unload(ident, player, fleet, amount=None):
    return Order(ident, player, UNLOAD, fleet, None, amount)


def cargo(result):
    return {e.fleet: e.count for e in result.population_cargo}


def population(result, phase, ident):
    return next(w.population for w in result.phase(phase).worlds if w.id == ident)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


def reason(result, ident):
    return next(o.reason for o in result.outcomes if o.id == ident)


# --- Tirage : cargaison ajoutée aux générateurs de R2 à R7 -------------------------------------------------


def cargo_state(rng, seed):
    """Départ de `bomb_state` (R7) avec des non-convertis à bord d'une flotte possédée sur trois.

    Les porteuses de bombe restent vides (NBL-D113) ; la quantité tient dans la place restante après les MP.
    """
    state = r7.bomb_state(rng, seed)
    car = {p.id: p.car for p in state.players}
    carriers = set(state.bombs.fleets)
    entries = []
    for f in state.fleets:
        room = f.vc + f.vt * car.get(f.owner, 0) - f.cargo_mp
        if f.owner in car and f.id not in carriers and room > 0 and rng.random() < 0.35:
            entries.append(PopulationCargo(f.id, rng.randint(1, room)))
    return replace(state, game=f"c1-{seed}", profile=PROFILE, population_cargo=tuple(entries))


def cargo_orders(rng, state, ident):
    """Lot de R7 puis chargements et déchargements tirés de l'instantané, sans filtre de tranche.

    Une flotte charge deux fois sur cinq (n'importe où : refus compris) et une flotte chargée décharge une
    fois sur deux ; quantité absente une fois sur deux, parfois au-delà de la cargaison.
    """
    orders = list(r7.bomb_orders(rng, state, ident))
    if rng.random() < 0.5:
        orders = rng.sample(orders, min(len(orders), rng.randint(0, 3)))
    carried = {e.fleet: e.count for e in state.population_cargo or ()}
    out = []
    for f in state.fleets:
        if f.owner != ident:
            continue
        if rng.random() < 0.4:
            out.append(load(f"{ident.lower()}-c{len(out)}", ident, f.id,
                            None if rng.random() < 0.5 else rng.randint(1, 15)))
        if (f.id in carried or rng.random() < 0.03) and rng.random() < 0.5:
            out.append(unload(f"{ident.lower()}-c{len(out)}", ident, f.id,
                              None if rng.random() < 0.5 else rng.randint(1, carried.get(f.id, 0) + 2)))
    orders += out
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def foreign_fire(report, orders):
    """Tirs sur une flotte d'autrui : sa cargaison n'est pas publiée (p. 52, `[?]`, NBL-D112)."""
    foreign = {f.id for f in report.foreign_fleets}
    return {o.id for o in orders if o.action in engine.COMBAT_ACTIONS and o.target in foreign}


def check_turn(stats, state, result, app):
    """Contrôles du lot C1 sur un tour publié, puis ceux de R7 (et, sans bombe, de R6).

    Cargaison finale = ouverture − déchargements + chargements ; place respectée (MP + non-convertis) ; un
    habitant reste sur chaque monde chargé ; chaque joueur ne voit que sa propre cargaison (NBL-D112).
    """
    r7.check_turn(stats, state, result, app)
    expected = Counter({e.fleet: e.count for e in state.population_cargo or ()})
    for e in result.events:
        if e.kind == "dechargement_populations":
            expected[e.subject] -= e.amount
            stats["dechargements_populations"] += 1
        elif e.kind == "chargement_populations":
            expected[e.subject] += e.amount
            stats["chargements_populations"] += 1
            stats["monde_vide_par_chargement"] += population(result, "13", e.target) < 1
    final = cargo(result) if result.population_cargo is not None else None
    stats["cargaison_incoherente"] += final != {k: n for k, n in expected.items() if n}
    cars = {p.id: p.car for p in result.players}
    fleets = {f.id: f for f in result.final.fleets}
    for ident, count in (final or {}).items():
        f = fleets.get(ident)
        stats["cargaison_au_dela_de_la_place"] += (
            f is None or f.cargo_mp + count > f.vc + f.vt * cars[f.owner])
    owners = {f.id: f.owner for f in result.final.fleets}
    for p in state.players:
        report = app.report("c-" + p.id)
        stats["cargaison_publiee_incoherente"] += not population_cargo_report_matches(
            report.knowledge, tuple(e for e in result.population_cargo or () if owners.get(e.fleet) == p.id))
        published = repr(asdict(report))
        stats["fuite_cargaison"] += "chargement_populations" in published or "dechargement_populations" in published
        stats["fuite_cargaison"] += any(type(f) is OwnPopulationFleet for f in report.foreign_fleets)


# --- Profil et instantané ----------------------------------------------------------------------------------


class ProfileTests(unittest.TestCase):
    def test_profile_is_r7_plus_the_population_cargo(self):
        self.assertEqual(r2.enabled(PROFILE), r2.enabled(BASE) | {"robotron_population_cargo_supported",
                                                                  "population_cargo_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)} | {LOAD, UNLOAD})
        for action in (Action.EMIGRATE_CONVERTS, Action.PLUNDER_WORLD, Action.GIFT_FLEET):
            self.assertFalse(action_supported(PROFILE, action))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")] + [engine.Profile()]
        self.assertGreater(len(profiles), 95)
        for profile in profiles:
            if profile != PROFILE:
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.population_cargo_supported(profile))
                    self.assertFalse(engine.robotron_population_cargo_supported(profile))
                    self.assertFalse(action_supported(profile, LOAD))
                    self.assertFalse(action_supported(profile, UNLOAD))
        self.assertEqual((CATALOGUE[LOAD].phase, CATALOGUE[LOAD].historical, CATALOGUE[LOAD].exclusive),
                         ("13", "F_f C (x) N", False))
        self.assertEqual((CATALOGUE[UNLOAD].phase, CATALOGUE[UNLOAD].historical, CATALOGUE[UNLOAD].exclusive),
                         ("5", "F_f D (x) N", False))

    def test_orders_and_cargo_are_refused_before_c1(self):
        state = replace(setup(war("FE", "E", "E0", 3, 2, True)), profile=BASE, population_cargo=None)
        for o in (load("c", "E", "FE"), unload("d", "E", "FE")):
            self.assertEqual(refusal(state, o), "ordre_hors_tranche")
            self.assertIn("ordre_hors_tranche", deposit(state, "E", o))
        self.assertEqual(refusal(replace(state, population_cargo=())), "cargaison_populations_hors_tranche")

    def test_snapshot_checks(self):
        fe = war("FE", "E", "E0", 3, 2, True)
        self.assertEqual(refusal(replace(setup(fe), population_cargo=None)), "cargaison_populations_invalide")
        self.assertEqual(refusal(setup(fe, cargo=(("FX", 1),))), "cargaison_populations_flotte_inconnue")
        self.assertEqual(refusal(setup(fe, cargo=(("FE", 0),))), "cargaison_populations_invalide")
        # 3 VC + 2 VT à CAR 1 : 5 places.
        self.assertIsNone(refusal(setup(fe, cargo=(("FE", 5),))))
        self.assertEqual(refusal(setup(fe, cargo=(("FE", 6),))), "cargaison_populations_au_dela_de_la_capacite")
        self.assertEqual(refusal(setup(replace(fe, cargo_mp=1), cargo=(("FE", 5),))),
                         "cargaison_populations_au_dela_de_la_capacite")
        twice = replace(setup(fe), population_cargo=(PopulationCargo("FE", 1), PopulationCargo("FE", 1)))
        self.assertEqual(refusal(twice), "cargaison_populations_non_triee_ou_plusieurs_fois")
        self.assertEqual(refusal(setup(fe, cargo=(("FE", 1),), bombs=("FE",))),
                         "cargaison_populations_et_bombe_hors_tranche")


# --- Règles chiffrées --------------------------------------------------------------------------------------


class RulesTests(unittest.TestCase):
    def test_load_fills_the_hold_at_phase_13(self):
        # § IV.3.5 : 3 VC + 2 VT à CAR 1 portent 5 ; E0 passe de 10 à 5 au poids 13.
        state = setup(war("FE", "E", "E0", 3, 2, True))
        result = finish(load("c", "E", "FE"), state=state)
        self.assertEqual(cargo(result), {"FE": 5})
        self.assertEqual((population(result, "11", "E0"), population(result, "13", "E0")), (10, 5))
        self.assertEqual(kinds(result, "chargement_populations"), [("FE", "E", "E0", 5)])
        # La croissance de fin de tour vaut pour la seule population du monde : même fin qu'un monde de 5
        # habitants sans chargement ; la cargaison ne travaille ni ne croît (NBL-D111).
        five = finish(state=setup(war("FE", "E", "E0", 3, 2, True), E0={"population": 5}))
        self.assertEqual(population(result, "mise_au_point", "E0"), population(five, "mise_au_point", "E0"))

    def test_car_3_example_of_the_rules(self):
        # § IV.3.5 p. 18 : « 4 VC et 2 VT, CAR 3 » portent 4 + 2 × 3 = 10.
        state = with_car(setup(war("FE", "E", "E0", 4, 2, True), E0={"population": 20}), "E", 3)
        self.assertEqual(cargo(finish(load("c", "E", "FE"), state=state)), {"FE": 10})
        # x est un plafond (NBL-D109) : 7 demandés, 7 chargés ; 15 demandés, 10 chargés.
        self.assertEqual(cargo(finish(load("c", "E", "FE", 7), state=state)), {"FE": 7})
        self.assertEqual(cargo(finish(load("c", "E", "FE", 15), state=state)), {"FE": 10})
        # Le monde garde un habitant : 4 habitants, 3 chargés.
        few = with_car(setup(war("FE", "E", "E0", 4, 2, True), E0={"population": 4}), "E", 3)
        result = finish(load("c", "E", "FE"), state=few)
        self.assertEqual((cargo(result), population(result, "13", "E0")), ({"FE": 3}, 1))
        lonely = setup(war("FE", "E", "E0", 4, 2, True), E0={"population": 1})
        result = finish(load("c", "E", "FE"), state=lonely)
        self.assertEqual((cargo(result), reason(result, "c")), ({}, "aucune_population_chargeable"))

    def test_mp_are_loaded_first(self):
        # § VIII.1 p. 47 : « chargement MP, puis populations » ; 3 MP sur 5 places, 2 non-convertis.
        state = setup(war("FE", "E", "E0", 3, 2, True), E0={"mp": 20})
        result = finish(load("c", "E", "FE"), Order("m", "E", Action.LOAD_MP, "FE", None, 3), state=state)
        fe = next(f for f in result.final.fleets if f.id == "FE")
        self.assertEqual((fe.cargo_mp, cargo(result)), (3, {"FE": 2}))
        # Déjà 4 non-convertis à bord : « F_f C MP » ne prend que la place libre (1).
        loaded = setup(war("FE", "E", "E0", 3, 2, True), E0={"mp": 20}, cargo=(("FE", 4),))
        result = finish(Order("m", "E", Action.LOAD_MP, "FE"), state=loaded)
        self.assertEqual(next(f for f in result.final.fleets if f.id == "FE").cargo_mp, 1)
        self.assertEqual(cargo(result), {"FE": 4})

    def test_unload_counts_as_emigration_at_phase_5(self):
        state = setup(war("FE", "E", "E0", 3, 2, True), cargo=(("FE", 5),))
        result = finish(unload("d", "E", "FE", 2), state=state)
        self.assertEqual((cargo(result), population(result, "5", "E0")), ({"FE": 3}, 12))
        self.assertEqual(kinds(result, "dechargement_populations"), [("FE", "E", "E0", 2)])
        self.assertEqual(cargo(finish(unload("d", "E", "FE"), state=state)), {})
        # Déchargé au poids 5, rechargé au poids 13 : 5 − 5 + 5.
        result = finish(unload("d", "E", "FE"), load("c", "E", "FE"), state=state)
        self.assertEqual((cargo(result), population(result, "13", "E0")), ({"FE": 5}, 10))
        self.assertEqual(refusal(state, unload("d", "E", "FE", 6)), "cargaison_populations_insuffisante")
        self.assertIn("cargaison_populations_insuffisante", deposit(state, "E", unload("d", "E", "FE", 6)))
        self.assertIn("aucune_population_a_decharger", deposit(setup(war("FE", "E", "E0", 3, 2, True)), "E",
                                                               unload("d", "E", "FE")))

    def test_unload_limit_is_the_cap_plus_10(self):
        # § IV.6 p. 21 : 18 habitants, plafond 20 ; 12 déchargés portent E0 à 30, 13 la dépasseraient.
        fleet = war("FE", "E", "E0", 20, 0, True)
        ok = setup(fleet, cargo=(("FE", 12),), E0={"population": 18})
        self.assertEqual(population(finish(unload("d", "E", "FE"), state=ok), "5", "E0"), 30)
        self.assertEqual(deposit(ok, "E", unload("d", "E", "FE")), set())
        over = setup(fleet, cargo=(("FE", 13),), E0={"population": 18})
        self.assertEqual(refusal(over, unload("d", "E", "FE")), "surpopulation_a_l_arrivee")
        self.assertIn("surpopulation_a_l_arrivee", deposit(over, "E", unload("d", "E", "FE")))
        self.assertEqual(deposit(over, "E", unload("d", "E", "FE", 12)), set())

    def test_only_on_ones_own_world(self):
        # § V.3 p. 24 : propriétaire du monde (chargeur ou déchargeur déclaré : lot C3 ; monde vide : lot C4).
        state = setup(war("FE", "E", "N", 3, 2, True), cargo=(("FE", 2),))
        result = finish(load("c", "E", "FE"), unload("d", "E", "FE"), state=state)
        self.assertEqual((reason(result, "c"), reason(result, "d")),
                         ("possession_au_poids_13_requise", "possession_au_poids_5_requise"))
        self.assertEqual((cargo(result), population(result, "13", "N")), ({"FE": 2}, 8))
        for o in (load("c", "E", "FE"), unload("d", "E", "FE")):
            self.assertIn("cargaison_populations_monde_d_autrui_hors_tranche", deposit(state, "E", o))
        # Flotte d'autrui.
        self.assertIn("logistique_flotte_non_possedee", {refusal(state, load("c", "K", "FE"))})

    def test_robotized_worlds_and_mines(self):
        state = setup(war("FM", "M", "M0", 3, 2, True), cargo=(("FM", 2),))
        result = finish(load("c", "M", "FM"), state=state)
        self.assertEqual(reason(result, "c"), "aucun_non_converti_sur_monde_robotise")
        self.assertIn("aucun_non_converti_sur_monde_robotise", deposit(state, "M", load("c", "M", "FM")))
        self.assertEqual(refusal(state, unload("d", "M", "FM")), "dechargement_sur_monde_robotise_hors_tranche")
        self.assertIn("dechargement_sur_monde_robotise_hors_tranche", deposit(state, "M", unload("d", "M", "FM")))
        mine = r2.as_mine(setup(war("FE", "E", "E0", 3, 2, True), cargo=(("FE", 2),)), "E0")
        for o in (load("c", "E", "FE"), unload("d", "E", "FE")):
            self.assertEqual(refusal(mine, o), "cargaison_populations_et_mine_hors_tranche")
            self.assertIn("cargaison_populations_et_mine_hors_tranche", deposit(mine, "E", o))

    def test_out_of_slice(self):
        shrink, contention = "cargaison_de_populations_hors_tranche", "chargements_populations_concurrents_hors_tranche"
        state = setup(war("FE", "E", "E0", 30, 2, True), war("GE", "E", "E0", 3, 0, True),
                      war("FM", "M", "N", 30, 1, True), cargo=(("FE", 2),))
        cases = (
            ("E", (Order("s", "E", Action.PROBE_VC, "FE", "N"),), shrink),
            ("E", (Order("t", "E", Action.TRANSFER_VC, "FE", "GE", 1),), shrink),
            ("E", (Order("b", "E", Action.BUILD_BOMB, "FE"),), shrink),
            ("M", (load("c", "M", "FM"), Order("b", "M", Action.BUILD_BOMB, "FM")), shrink),
            ("E", (load("c", "E", "FE"), load("k", "E", "GE")), contention),
        )
        for player, orders, code in cases:
            with self.subTest(orders=orders):
                self.assertEqual(refusal(state, *orders), code)
                self.assertIn(code, deposit(state, player, *orders))
        carrier = setup(war("FE", "E", "E0", 30, 2, True), bombs=("FE",))
        self.assertEqual(refusal(carrier, load("c", "E", "FE")), shrink)
        self.assertIn(shrink, deposit(carrier, "E", load("c", "E", "FE")))
        # Une flotte chargée peut recevoir des vaisseaux et se déplacer.
        self.assertIsNone(refusal(state, Order("t", "E", Action.TRANSFER_VC, "GE", "FE", 1),
                                  Order("m", "E", Action.MOVE, "FE", "N")))
        self.assertEqual(refusal(state, load("c", "E", "FE"), load("k", "E", "FE")), "ordres_populations_multiples")

    def test_fire_on_a_loaded_fleet_is_out_of_slice(self):
        # § VII.1.2 p. 37 : la cargaison entre dans la défense de la flotte visée ; partage de la perte entre MP
        # et populations : lot C2. Pour K, la cargaison de FE est une information cachée (`[?]`).
        fire = "tir_sur_cargaison_populations_hors_tranche"
        state = setup(war("FE", "E", "E0", 3, 2), war("FK", "K", "E0", 2), cargo=(("FE", 2),))
        direct = Order("t", "K", Action.FIRE, "FK", "FE")
        self.assertEqual(refusal(state, direct), fire)
        self.assertEqual(deposit(state, "K", direct), set())
        # § VII.1.3 p. 39 : le tir conditionnel ne part que si E commet une agression ; sinon le tour se résout.
        conditional = Order("t", "K", Action.CONDITIONAL_FIRE, "FK", "FE")
        self.assertEqual(deposit(state, "K", conditional), set())
        quiet = finish(conditional, state=state)
        self.assertEqual(next(o.reason for o in quiet.outcomes if o.id == "t"), "condition_non_remplie")
        self.assertEqual(cargo(quiet), {"FE": 2})
        current, result = state, quiet
        for turn in range(3):
            current = r2.following(current, result, f"v{turn + 2}")
            result = finish(state=current)
        self.assertEqual(cargo(result), {"FE": 2})
        # E tire sur FK avec une autre flotte, non chargée : le tir conditionnel part sur FE et lève.
        armed = setup(war("FE", "E", "E0", 3, 2), war("GE", "E", "E0", 1), war("FK", "K", "E0", 8),
                      cargo=(("FE", 2),))
        aggression = Order("a", "E", Action.FIRE, "GE", "FK")
        self.assertIsNone(refusal(armed, aggression))
        self.assertEqual(refusal(armed, aggression, conditional), fire)
        self.assertEqual(deposit(armed, "E", aggression), set())
        # Chargée au poids 13 du même tour, FE est visée au poids 14.
        empty = setup(war("FE", "E", "E0", 3, 2), war("FK", "K", "E0", 2))
        self.assertEqual(refusal(empty, load("c", "E", "FE"), Order("t", "K", Action.FIRE, "FK", "FE")), fire)
        self.assertIsNone(refusal(empty, Order("t", "K", Action.FIRE, "FK", "FE")))
        # Ses propres flottes chargées (ou qui chargent) ne tirent pas : la riposte les viserait.
        for orders in ((Order("t", "E", Action.FIRE, "FE", "FK"),),
                       (load("c", "E", "FE"), Order("t", "E", Action.CONDITIONAL_FIRE, "FE", "FK"))):
            self.assertEqual(refusal(state, *orders), "cargaison_de_populations_hors_tranche")
            self.assertIn("cargaison_de_populations_hors_tranche", deposit(state, "E", *orders))

    def test_cargo_does_not_count_as_controlled_population(self):
        # § VI.1 p. 27 : l'Empereur compte les populations de ses mondes, pas celles de ses soutes.
        state = setup(war("FE", "E", "E0", 30, 2, True), E0={"population": 20})
        idle, loaded = finish(state=state), finish(load("c", "E", "FE"), state=state)
        self.assertEqual(cargo(loaded), {"FE": 19})
        self.assertLess(loaded.score("E").total, idle.score("E").total)

    def test_replay_and_input_order(self):
        state = setup(war("FE", "E", "E0", 3, 2, True), war("GM", "M", "N", 3, 2, True), cargo=(("FE", 5),))
        orders = (unload("d", "E", "FE", 2), load("c", "E", "FE"), load("g", "M", "GM"))
        first = finish(*orders, state=state)
        self.assertEqual(first, finish(*reversed(orders), state=state))
        self.assertEqual(first, resolve_turn(state, engine.FrozenOrders(state.game, state.turn, state.revision,
                                                                        orders), seeded_draws(0)))


# --- Visibilité, brouillons, déroulé -----------------------------------------------------------------------


class VisibilityTests(unittest.TestCase):
    def test_only_the_owner_sees_the_cargo(self):
        # NBL-D112 : `F_8 [4N]=3T` pour soi ; `[?]=3` pour les autres, ici sans cargaison publiée.
        state = setup(war("FE", "E", "E0", 3, 2, True), war("FK", "K", "E0", 1, 0, True))
        result = finish(load("c", "E", "FE"), state=state)
        own = r3.report_of(state, result, "E")
        fe = next(f for f in own.knowledge.own_fleets if f.id == "FE")
        self.assertIsInstance(fe, OwnPopulationFleet)
        self.assertEqual(carried_population(fe), 5)
        self.assertTrue(population_cargo_report_matches(own.knowledge, result.population_cargo))
        foreign = r3.report_of(state, result, "K")
        published = repr(asdict(foreign))
        self.assertNotIn("population=5", published)
        self.assertNotIn("chargement_populations", published)
        self.assertFalse(any(isinstance(f, OwnPopulationFleet) for f in foreign.foreign_fleets))
        self.assertTrue(population_cargo_report_matches(foreign.knowledge, ()))
        with self.assertRaisesRegex(ValueError, "cargaison_populations_publiee_invalide"):
            OwnPopulationFleet(*(getattr(fe, n) for n in ("id", "world", "vc", "vt", "cargo_mp", "peaceful")), 0)


class DraftTests(unittest.TestCase):
    def test_choices_forms_and_preview(self):
        from nebula._draft_html import _CONDITIONS, _DIAGNOSTICS, _form, _label
        from nebula._draft_web import _order
        from nebula.drafts import Draft, choices
        state = setup(war("FE", "E", "E0", 3, 2, True), war("GE", "E", "E0", 3, 0, True),
                      war("HE", "E", "N", 3, 0, True), cargo=(("FE", 2),))
        view = r2.view("E", state).knowledge
        actions = {(c.action, c.subject) for c in choices(view, "E0", PROFILE, own_role="empereur")}
        self.assertTrue({(LOAD, "FE"), (LOAD, "GE"), (UNLOAD, "FE")} <= actions)
        self.assertNotIn((UNLOAD, "GE"), actions)
        self.assertFalse({c.action for c in choices(view, "N", PROFILE, own_role="empereur")} & {LOAD, UNLOAD})
        self.assertFalse({c.action for c in choices(view, "E0", BASE, own_role="empereur")} & {LOAD, UNLOAD})
        # « Charger » seulement s'il reste de la place (sans VT : VC > MP + cargaison ; avec VT, la CAR non
        # publiée peut en laisser) et si le monde a plus d'un habitant (NBL-D109).
        full = setup(war("FE", "E", "E0", 2, 0, True), replace(war("GE", "E", "E0", 3, 0, True), cargo_mp=3),
                     war("HE", "E", "E0", 3, 0, True), replace(war("JE", "E", "E0", 1, 1, True), cargo_mp=1),
                     cargo=(("FE", 2), ("JE", 1)))
        full_view = r2.view("E", full).knowledge
        loads = {c.subject for c in choices(full_view, "E0", PROFILE, own_role="empereur") if c.action is LOAD}
        self.assertEqual(loads, {"HE", "JE"})
        lone = r2.view("E", setup(war("HE", "E", "E0", 3, 0, True), E0={"population": 1})).knowledge
        self.assertNotIn(LOAD, {c.action for c in choices(lone, "E0", PROFILE, own_role="empereur")})
        choice = next(c for c in choices(view, "E0", PROFILE, own_role="empereur") if c.action is UNLOAD)
        page = _form("/ordres", view, PROFILE, Draft(1, (), None, "jeton", 1), choice, None)
        self.assertIn("Décharger des populations non converties FE", page)
        self.assertIn("Nombre de non-convertis (facultatif)", page)
        self.assertIn("Phase 5", page)
        self.assertEqual(_label(view, load("c", "E", "GE")),
                         "Charger des populations non converties · flotte GE · Quantité maximale")
        self.assertEqual(_label(view, unload("d", "E", "FE", 2)), "Décharger des populations non converties · flotte FE")
        orders = (unload("d", "E", "FE", 2), load("c", "E", "GE"))
        effects = {e.order: e.conditions for e in preview(view, PROFILE, orders).conditional}
        self.assertEqual(set(effects), {"d", "c"})
        for ident in ("d", "c"):
            for condition in effects[ident]:
                self.assertIn(condition, _CONDITIONS)
        for code in ("ordres_populations_multiples", "cargaison_populations_monde_d_autrui_hors_tranche",
                     "cargaison_populations_et_mine_hors_tranche", "dechargement_sur_monde_robotise_hors_tranche",
                     "aucun_non_converti_sur_monde_robotise", "aucune_population_a_decharger",
                     "cargaison_populations_insuffisante", "cargaison_de_populations_hors_tranche",
                     "chargements_populations_concurrents_hors_tranche", "possession_au_poids_5_a_verifier",
                     "possession_au_poids_13_a_verifier"):
            self.assertIn(code, _DIAGNOSTICS)
        self.assertEqual(_order(view, PROFILE, {"action": LOAD.value, "sujet": "GE"}, (), (), None, False, "empereur"),
                         Order("en-attente", "E", LOAD, "GE"))
        self.assertEqual({d.code for d in validate(view, PROFILE, orders).diagnostics if d.severity == "erreur"}, set())

    def test_report_page_shows_the_cargo(self):
        from nebula._report_html import _world_details
        state = setup(war("FE", "E", "E0", 3, 2, True))
        result = finish(load("c", "E", "FE"), state=state)
        report = r3.report_of(state, result, "E")
        e0 = next(w for w in report.knowledge.worlds if w.id == "E0")
        page = _world_details(report, e0, (), lambda ident: f"/monde/{ident}")
        self.assertIn("FE · 3 VC + 2 VT · 0 MP + 5 non-convertis en cargaison · En paix", page)


class FlowTests(unittest.TestCase):
    def test_checkpoint_and_next_turn(self):
        state = setup(war("FE", "E", "E0", 3, 2, True))
        now = [H - TICK]
        app = r2.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-e", 4, (load("c", "E", "FE"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual(result.population_cargo, (PopulationCargo("FE", 5),))
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        text = payload if isinstance(payload, str) else payload.decode()
        original = '"population_cargo":[{"count":5,"fleet":"FE"}]'
        self.assertIn(original, text)
        for changed in ('"population_cargo":[{"count":6,"fleet":"FE"}]', '"population_cargo":[]'):
            forged = text.replace(original, changed, 1)
            with self.assertRaises(ValueError):
                _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)
        nxt = r2.following(state, result, "v5")
        with self.assertRaisesRegex(TurnFlowError, "cargaison_populations_differente_du_resultat"):
            restored.open(replace(nxt, population_cargo=()), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))
        fe = next(f for f in restored.report("compte-e").knowledge.own_fleets if f.id == "FE")
        self.assertEqual(carried_population(fe), 5)
        # Tour suivant : 2 déchargés depuis le rapport publié.
        self.assertIsNotNone(restored.submit("compte-e", 5, (unload("d", "E", "FE", 2),)).receipt)

    def test_older_profiles_have_no_cargo_field(self):
        # Les points de reprise d'avant C1 restent identiques : `population_cargo` absent quand il vaut None.
        state = r7.setup(war("FM", "M", "N", 1, peaceful=True))
        app = r2.open_game(state)
        app.submit("compte-m", 4, ())
        self.assertNotIn('"population_cargo"', str(_checkpoint.capture(app, {})))


class FuzzTests(unittest.TestCase):
    """NBL-D70 étendue à la cargaison (NBL-D113) : générateurs de R2 à R7 avec non-convertis à bord.

    Échantillon de la suite : recette, graine 1, 40 parties (chaque lot accepté rejoué seul puis trois tours
    sans ordre) ; mi-partie, graine 17, 2 parties. Les mesures de `docs/cargaison-populations.md` jouent plus loin.
    """

    HIDDEN = r2.HIDDEN | {
        "emigration_vers_monde_robotise_hors_tranche", "attaques_robots_concurrentes_hors_tranche",
        "attaque_robots_flotte_videe_hors_tranche", "emigrations_robots_concurrentes_hors_tranche",
        "bombes_concurrentes_hors_tranche", "bombe_et_attaque_robots_hors_tranche",
        "bombe_flotte_videe_hors_tranche", "enveloppe_monde_sans_population_hors_tranche",
        "cargaison_populations_et_perte_de_vaisseaux_hors_tranche", "tir_sur_cargaison_populations_hors_tranche"}

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, stopped, deposits, actions = r2.run_fuzz(
            1, 40, make_state=cargo_state, check=check_turn, make_orders=cargo_orders, idle=3,
            hidden_orders=foreign_fire)
        self.assertEqual({k: n for k, n in alone.items() if k[0] not in ("monde_non_observe", "information_cachee")},
                         {})
        self.assertTrue(all(code == "tir_sur_cargaison_populations_hors_tranche"
                            for label, code in alone if label == "information_cachee"), alone)
        self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
        self.assertTrue(all(code in self.HIDDEN for code in combined), combined)
        for key in ("fuite", "fuite_cargaison", "rejeu_different", "cargaison_incoherente",
                    "cargaison_au_dela_de_la_place", "cargaison_publiee_incoherente", "monde_vide_par_chargement",
                    "registre_incoherent", "points_de_bombe_incoherents", "points_incoherents"):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_acceptes", "chargements_populations", "dechargements_populations",
                    "tours_sans_ordres_resolus"):
            self.assertGreater(stats[key], 0, (key, stats))
        for action in (LOAD, UNLOAD):
            self.assertGreater(actions[action.name]["acceptes"], 0, action)

    def test_mid_game_sample(self):
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(17, 2, cargo=True)
        self.assertEqual({k: n for k, n in alone.items() if k[0] not in ("monde_non_observe", "information_cachee")},
                         {}, samples[:1])
        self.assertTrue(all(k[2].endswith(":tir_sur_cargaison_populations_hors_tranche")
                            for k in alone if k[0] == "information_cachee"), alone)
        self.assertGreater(stats["lots_acceptes"], 10, stats)
        for key in ("cargaison_incoherente", "cargaison_au_dela_de_la_place", "cargaison_publiee_incoherente",
                    "fuite_cargaison", "rejeu_different", "monde_vide_par_chargement"):
            self.assertEqual(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
