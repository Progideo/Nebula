"""Lots C1 et C2 de la cargaison de populations : profil `cargaison-populations/1`, « F_f C (x) N », « F_f D (x) N »,
combat, sondage et cession d'une flotte chargée.

R02 § V.3 pp. 23–24 (cargaison mixte `[2,7N,3C,2R]`, ordres « F_f C (x) N » et « F_f D (x) N », propriétaire du
monde), § IV.3.5 p. 18 (place : 1 par VC, CAR par VT), § IV.6 p. 21 (au plus 10 au-delà de la limite),
§ VIII.1 pp. 46–47 (déchargement au poids 5 compté comme émigration ; chargement au poids 13, MP d'abord).
NBL-D108 à NBL-D113. Base `robotron-bombe/1` (R7), dont le profil reprend tous les prédicats.
Lot C2 : § VII.1.2 pp. 36–38 (la cargaison, « nombre de MP et de pop transportes », entre dans la défense ;
exemple de Miria et GASKOR), § VI.1, § VI.3, § VI.5 (points des populations détruites), § VII.4 p. 44 (seules
les flottes vides sont capturées). NBL-D114 à NBL-D118.
"""

from collections import Counter
from dataclasses import asdict, replace
from datetime import timedelta
import random
import re
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula.coloniser import (
    CATALOGUE, POPULATION_CARGO_PROFILE, ROBOTRON_BOMB_PROFILE, Action, BombLedger, Fleet, Order, PopulationCargo,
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


def combat_orders(rng, state, ident):
    """Lot C2 : le lot de `cargo_orders`, plus des tirs sur les flottes chargées d'autrui (directs ou
    conditionnels, tirés de l'instantané : le dépôt juge sur le rapport publié) et des sondages et cessions
    de vaisseaux de ses flottes chargées, parfois au-delà de la place."""
    orders = list(cargo_orders(rng, state, ident))
    carried = {e.fleet: e.count for e in state.population_cargo or ()}
    own = [f for f in state.fleets if f.owner == ident]
    busy = {o.subject for o in orders}
    out = []
    for f in own:
        if f.id in busy or not f.vc + f.vt:
            continue
        targets = [g for g in state.fleets if g.world == f.world and g.owner not in (None, ident) and g.vc + g.vt]
        loaded = [g for g in targets if carried.get(g.id)]
        if (loaded or targets) and rng.random() < 0.5:
            g = rng.choice(loaded or targets)
            action = Action.FIRE if rng.random() < 0.7 else Action.CONDITIONAL_FIRE
            out.append(Order(f"{ident.lower()}-t{len(out)}", ident, action, f.id, g.id))
            continue
        if carried.get(f.id) and rng.random() < 0.5:
            others = [g for g in own if g.id != f.id and g.world == f.world]
            roll = rng.random()
            if roll < 0.4 and f.vc:
                out.append(Order(f"{ident.lower()}-s{len(out)}", ident, Action.PROBE_VC, f.id,
                                 rng.choice(next(w for w in state.worlds if w.id == f.world).links)))
            elif others and (f.vc or f.vt):
                ship = Action.TRANSFER_VC if f.vc and (not f.vt or rng.random() < 0.5) else Action.TRANSFER_VT
                most = f.vc if ship is Action.TRANSFER_VC else f.vt
                out.append(Order(f"{ident.lower()}-x{len(out)}", ident, ship, f.id, rng.choice(others).id,
                                 rng.randint(1, most)))
    orders += out
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def foreign_fire(report, orders):
    """Tirs sur une flotte d'autrui : sa cargaison n'est pas publiée (p. 52, `[?]`, NBL-D112)."""
    foreign = {f.id for f in report.foreign_fleets}
    return {o.id for o in orders if o.action in engine.COMBAT_ACTIONS and o.target in foreign}


CARGO_KILL = "populations_detruites_en_cargaison"
r5_MOTIVE = "populations_detruites"


def without_cargo_kills(result):
    """Le résultat sans les points des populations transportées détruites (NBL-D116), pour les contrôles de R7.

    R7 recompte `populations_detruites` d'après les seules bombes (autres classes) ou attaques et émigrations
    de robots (Robotron) ; le lot C2 y ajoute les populations transportées détruites, contrôlées à part.
    """
    roles = {p.id: p.role for p in result.players}
    kills = Counter()
    for e in result.events:
        if e.kind == CARGO_KILL:
            kills[e.player] += e.amount
    if not kills:
        return result
    scores = []
    for score in result.scores:
        k = kills[score.player]
        if not k:
            scores.append(score)
            continue
        change = 2 * k if roles[score.player] == "robotron" else -k
        motives = tuple((name, points - change) if name == r5_MOTIVE else (name, points)
                        for name, points in score.motives)
        if roles[score.player] != "robotron":
            motives = tuple(m for m in motives if m != (r5_MOTIVE, 0))
        scores.append(replace(score, total=score.total - change, motives=motives))
    return replace(result, scores=tuple(scores))


class _ScoreView:
    """Les rapports publiés, avec le score du résultat sans les points de NBL-D116 (contrôles de R5 à R7)."""

    def __init__(self, app, adjusted):
        self._app, self._scores = app, {s.player: s for s in adjusted.scores}

    def report(self, account):
        report = self._app.report(account)
        score = self._scores[report.knowledge.player]
        return replace(report, score=replace(report.score, delta=score.delta, total=score.total, motives=score.motives))


def check_turn(stats, state, result, app):
    """Contrôles des lots C1 et C2 sur un tour publié, puis ceux de R7 (et, sans bombe, de R6).

    Cargaison finale = ouverture − déchargements + chargements − pertes du combat ; place respectée (MP +
    non-convertis) ; un habitant reste sur chaque monde chargé ; populations perdues seulement quand les MP
    sont toutes perdues (NBL-D115) ; points des populations détruites (NBL-D116) ; chaque joueur ne voit que sa
    propre cargaison (NBL-D112, NBL-D118).
    """
    adjusted = without_cargo_kills(result)
    r7.check_turn(stats, state, adjusted, _ScoreView(app, adjusted) if adjusted is not result else app)
    expected = Counter({e.fleet: e.count for e in state.population_cargo or ()})
    lost, killed = Counter(), Counter()
    for e in result.events:
        if e.kind == "dechargement_populations":
            expected[e.subject] -= e.amount
            stats["dechargements_populations"] += 1
        elif e.kind == "chargement_populations":
            expected[e.subject] += e.amount
            stats["chargements_populations"] += 1
            stats["monde_vide_par_chargement"] += population(result, "13", e.target) < 1
        elif e.kind == "perte_n_combat":
            expected[e.subject] -= e.amount
            lost[e.subject] += e.amount
        elif e.kind == CARGO_KILL:
            killed[e.player] += e.amount
    opening = Counter({e.fleet: e.count for e in state.population_cargo or ()})
    loaded_13 = Counter(opening)
    for e in result.events:
        if e.kind == "dechargement_populations":
            loaded_13[e.subject] -= e.amount
        elif e.kind == "chargement_populations":
            loaded_13[e.subject] += e.amount
    stats["sondages_cessions_de_flotte_chargee"] += sum(
        opening[e.subject] > 0 for e in result.events
        if e.kind == "sondage_vc" or e.kind.startswith("transfert_vc") or e.kind.startswith("transfert_vt"))
    fired_at = {e.target for e in result.events if e.kind == "tir_flotte"}
    concentrated = {e.subject for e in result.events if e.kind == "tir_concentre"}
    stats["tirs_sur_flotte_chargee"] += len({t for t in fired_at | concentrated if loaded_13[t] > 0})
    stats["populations_perdues_en_combat"] += sum(lost.values())
    stats["pertes_populations_incoherentes"] += sum(lost.values()) != sum(killed.values())
    after_14 = {f.id: f for f in result.phase("14").fleets}
    cars = {p.id: p.car for p in result.players}
    for ident in lost:
        # NBL-D115 : les MP sont perdues d'abord ; la flotte garde autant de populations que sa place.
        f = after_14[ident]
        stats["partage_incoherent"] += f.cargo_mp != 0 or loaded_13[ident] - lost[ident] != f.vc + f.vt * cars[f.owner]
    final = cargo(result) if result.population_cargo is not None else None
    stats["cargaison_incoherente"] += final != {k: n for k, n in expected.items() if n}
    fleets = {f.id: f for f in result.final.fleets}
    for ident, count in (final or {}).items():
        f = fleets.get(ident)
        stats["cargaison_au_dela_de_la_place"] += (
            f is None or f.cargo_mp + count > f.vc + f.vt * cars[f.owner])
    owners = {f.id: f.owner for f in result.final.fleets}
    roles = {p.id: p.role for p in state.players}
    bombs = Counter(e.player for e in result.events if e.kind == "largage_bombe")
    bomb_humans = Counter()
    for e in result.events:
        if e.kind == "populations_tuees_par_bombe":
            bomb_humans[e.player] += e.amount
        elif e.kind == "populations_tuees" and e.phase == "5" and result.robot_cargo is None:
            # Lot Q (NBL-D219) : −1 par humain tué par des robots émigrés (Empereur, Antiquaire). Dès R8,
            # `test_robotron_cargaison.without_landing_kills` retire ces points avant ce contrôle.
            bomb_humans[e.player] += e.amount
    for p in state.players:
        report = app.report("c-" + p.id)
        stats["cargaison_publiee_incoherente"] += not population_cargo_report_matches(
            report.knowledge, tuple(e for e in result.population_cargo or () if owners.get(e.fleet) == p.id))
        published = repr(asdict(report))
        stats["fuite_cargaison"] += any(kind in published for kind in (
            "chargement_populations", "dechargement_populations", "perte_n_combat", CARGO_KILL))
        stats["fuite_cargaison"] += any(type(f) is OwnPopulationFleet for f in report.foreign_fleets)
        if roles[p.id] != "robotron":
            # NBL-D116 : −1 par population transportée détruite, avec les humains tués par sa bombe (NBL-D99).
            got = dict(result.score(p.id).motives).get(r5_MOTIVE)
            stats["points_cargaison_incoherents"] += got != (-(killed[p.id] + bomb_humans[p.id]) or None)
        stats["points_cargaison"] += killed[p.id]


# --- Profil et instantané ----------------------------------------------------------------------------------


class ProfileTests(unittest.TestCase):
    def test_profile_is_r7_plus_the_population_cargo(self):
        self.assertEqual(r2.enabled(PROFILE), r2.enabled(BASE) | {"robotron_population_cargo_supported",
                                                                  "population_cargo_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)} | {LOAD, UNLOAD})
        for action in (Action.EMIGRATE_CONVERTS, Action.PLUNDER_WORLD, Action.GIFT_FLEET):
            self.assertFalse(action_supported(PROFILE, action))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n != "COMPLETE_PROFILE"] + [engine.Profile()]
        self.assertGreater(len(profiles), 95)
        for profile in profiles:
            # Le lot C3 (`cargaison-populations/2`, NBL-D119) reprend ce profil.
            # Le lot C5 (`missionnaire-cargaison/1`, NBL-D130) reprend C1 et C2 dans la chaîne du Missionnaire.
            if profile not in (PROFILE, engine.POPULATION_RIGHTS_PROFILE, engine.POPULATION_CAPTURE_PROFILE,
                               engine.ROBOT_CARGO_PROFILE, engine.WORLD_FIRE_PROFILE,
                               engine.MISSIONARY_CARGO_PROFILE, engine.MISSIONARY_WORLD_FIRE_PROFILE):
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


def laden(ident, owner, at, vc, vt=0, mp=0, peaceful=False):
    return Fleet(ident, owner, at, vc, vt, mp, peaceful)


def gaskor(shooter="K", att=4, people=7, mp=5):
    """Exemple de R02 p. 38 : F_258 de GASKOR [12]=4+13T à CAR 2, visée par les 18 VC de Miria (CAtt 67).

    Ici FE d'E (DEF 1, CAR 2) porte `mp` MP et `people` non-convertis ; FX, 18 VC de `shooter` (ATT 4, CAtt 67).
    """
    state = setup(laden("FE", "E", "E0", 4, 13, mp), war("FX", shooter, "E0", 18),
                  cargo=(("FE", people),) if people else ())
    state = with_car(state, "E", 2)
    return replace(state, players=tuple(replace(p, att=att) if p.id == shooter else p for p in state.players))


def motive(result, ident, name="populations_detruites"):
    return dict(result.score(ident).motives).get(name)


class CombatTests(unittest.TestCase):
    """Lot C2 : combat d'une flotte chargée de populations (NBL-D115, NBL-D116)."""

    def test_rules_example_with_populations(self):
        # n = ⌈18 × 67 / 100⌉ = 13 ; CD = (4 × 100 + 13 × 70) / (17 × 100) × (1 + 12/30) ≈ 1,078 ;
        # Nd = ⌈13 × 1,078⌉ = 15 : 4 VC et 11 VT. Restent 2 VT à CAR 2, place 4 : `[4]=2T` dans l'exemple.
        # NBL-D115 : les 5 MP partent d'abord, puis 3 non-convertis ; 4 restent à bord.
        result = finish(Order("t", "K", Action.FIRE, "FX", "FE"), state=gaskor())
        fe = next(f for f in result.final.fleets if f.id == "FE")
        self.assertEqual((fe.vc, fe.vt, fe.cargo_mp), (0, 2, 0))
        self.assertEqual(cargo(result), {"FE": 4})
        self.assertEqual(kinds(result, "perte_mp_combat"), [("FE", "E", "FX", 5)])
        self.assertEqual(kinds(result, "perte_n_combat"), [("FE", "E", "FX", 3)])
        self.assertEqual(kinds(result, "populations_detruites_en_cargaison"), [("FX", "K", "FE", 3)])
        # NBL-D116 : 2 points par population détruite au Robotron (§ VI.5 p. 31).
        self.assertEqual(motive(result, "K"), 6)
        self.assertIsNone(motive(result, "E"))
        # La même cargaison de 12 en MP seules : même défense, aucune population perdue.
        mp_only = finish(Order("t", "K", Action.FIRE, "FX", "FE"), state=gaskor(people=0, mp=12))
        self.assertEqual(kinds(mp_only, "perte_mp_combat"), [("FE", "E", "FX", 8)])
        self.assertEqual(motive(mp_only, "K"), 0)
        # 2 MP et 2 non-convertis : la cargaison (4) tient dans la place restante, rien n'est perdu ; la
        # défense baisse (CD = 0,771 × 1,133 ≈ 0,874 ; Nd = ⌈13 × 0,874⌉ = 12, soit 4 VC et 8 VT).
        light = finish(Order("t", "K", Action.FIRE, "FX", "FE"), state=gaskor(people=2, mp=2))
        fe = next(f for f in light.final.fleets if f.id == "FE")
        self.assertEqual((fe.vc, fe.vt, fe.cargo_mp, cargo(light)), (0, 5, 2, {"FE": 2}))
        self.assertEqual(kinds(light, "perte_n_combat"), [])

    def test_defence_counts_the_populations(self):
        # § VII.1.2 : C = « nombre de MP et de pop transportes ». FE, 3 VC + 2 VT à CAR 1, visée par 2 VC
        # (n = 1) : vide, CD = (3 × 100 + 2 × 70) / 500 = 0,88, 1 VC détruit ; pleine de populations (5/5),
        # CD = 1,76, 2 VC détruits ; la place de 3 garde 3 non-convertis sur 5.
        shot = Order("t", "K", Action.FIRE, "FK", "FE")
        empty = finish(shot, state=setup(war("FE", "E", "E0", 3, 2), war("FK", "K", "E0", 2)))
        self.assertEqual(kinds(empty, "perte_vc_combat"), [("FE", "E", "FK", 1)])
        full = finish(shot, state=setup(war("FE", "E", "E0", 3, 2), war("FK", "K", "E0", 2), cargo=(("FE", 5),)))
        self.assertEqual(kinds(full, "perte_vc_combat"), [("FE", "E", "FK", 2)])
        self.assertEqual(cargo(full), {"FE": 3})
        self.assertEqual(motive(full, "K"), 4)

    def test_other_classes_lose_a_point_per_population(self):
        # § VI.1 p. 27 (Empereur) : « Il perd un point par population (convertie ou non convertie) détruite ».
        result = finish(Order("t", "P", Action.FIRE, "FX", "FE"), state=gaskor(shooter="P"))
        self.assertEqual(cargo(result), {"FE": 4})
        self.assertEqual(motive(result, "P"), -3)
        self.assertEqual(result.score("P").delta, -3 + dict(result.score("P").motives)["populations"]
                         + dict(result.score("P").motives)["industries"]
                         + dict(result.score("P").motives)["industries_actives"]
                         + dict(result.score("P").motives)["capacite_miniere"])
        # Sans perte, le motif n'est pas publié (comme NBL-D99).
        quiet = finish(Order("t", "P", Action.FIRE, "FX", "FE"), state=gaskor(shooter="P", people=2, mp=2))
        self.assertIsNone(motive(quiet, "P"))

    def test_concentrated_fire_splits_the_kills(self):
        # NBL-D11 : J (2 VC) et K (2 VC) sur FE pleine : n = ⌈4 × 50 / 100⌉ = 2, CD = 1,76, Nd = 4 : 3 VC et
        # 1 VT. Place restante 1 : 4 non-convertis perdus, partagés au prorata de la puissance (100 et 100),
        # plus forts restes puis ordre des flottes (NBL-D60) : 2 et 2.
        state = setup(war("FE", "E", "E0", 3, 2), war("FJ", "J", "E0", 2), war("FK", "K", "E0", 2),
                      cargo=(("FE", 5),))
        result = finish(Order("j", "J", Action.FIRE, "FJ", "FE"), Order("k", "K", Action.FIRE, "FK", "FE"),
                        state=state)
        self.assertEqual(cargo(result), {"FE": 1})
        self.assertEqual(kinds(result, "perte_n_combat"), [("FE", "E", None, 4)])
        self.assertEqual(sorted(kinds(result, "populations_detruites_en_cargaison")),
                         [("FJ", "J", "FE", 2), ("FK", "K", "FE", 2)])
        self.assertEqual((motive(result, "J"), motive(result, "K")), (4, 4))
        # J (1 VC) et K (2 VC) : n = ⌈150 / 100⌉ = 2, mêmes pertes ; parts 4 × 50/150 et 4 × 100/150, soit
        # 1,33 et 2,67 → 1 et 2, l'unité restante au plus grand reste (K) : 1 et 3.
        uneven = finish(Order("j", "J", Action.FIRE, "FJ", "FE"), Order("k", "K", Action.FIRE, "FK", "FE"),
                        state=setup(war("FE", "E", "E0", 3, 2), war("FJ", "J", "E0", 1), war("FK", "K", "E0", 2),
                                    cargo=(("FE", 5),)))
        self.assertEqual(sorted(kinds(uneven, "populations_detruites_en_cargaison")),
                         [("FJ", "J", "FE", 1), ("FK", "K", "FE", 3)])
        self.assertEqual((motive(uneven, "J"), motive(uneven, "K")), (2, 6))

    def test_loaded_fleet_fires_and_takes_the_return_fire(self):
        # Depuis C2, une flotte chargée tire (le tir de riposte se résout) ; tir conditionnel déclenché.
        # FE : 1 VC + 10 VT, 11 non-convertis (pleine). FK : 9 VC. E tire : n = ⌈(50 + 300) / 100⌉ = 4, 4 VC de
        # FK détruits. K riposte : n = ⌈4,5⌉ = 5, CD = (100 + 700) / 1100 × 2 ≈ 1,45, Nd = 8 (1 VC et 7 VT) ;
        # restent 3 VT, place 3 : 8 non-convertis perdus, 16 points pour K.
        state = setup(war("FE", "E", "E0", 1, 10), war("FK", "K", "E0", 9), cargo=(("FE", 11),))
        aggression = Order("a", "E", Action.FIRE, "FE", "FK")
        reply = Order("r", "K", Action.CONDITIONAL_FIRE, "FK", "FE")
        self.assertEqual(deposit(state, "E", aggression), set())
        self.assertEqual(deposit(state, "K", reply), set())
        result = finish(aggression, reply, state=state)
        self.assertEqual(reason(result, "r"), None)
        self.assertEqual(kinds(result, "perte_vc_combat"), [("FK", "K", "FE", 4), ("FE", "E", "FK", 1)])
        self.assertEqual(cargo(result), {"FE": 3})
        self.assertEqual(motive(result, "K"), 16)
        # Sans agression d'E, le tir conditionnel ne part pas et la cargaison reste à bord.
        quiet = finish(reply, state=state)
        self.assertEqual(reason(quiet, "r"), "condition_non_remplie")
        self.assertEqual(cargo(quiet), {"FE": 11})
        # Chargée au poids 13 du même tour, FE est visée au poids 14 avec sa cargaison.
        empty = setup(war("FE", "E", "E0", 3, 2), war("FK", "K", "E0", 2))
        loaded = finish(load("c", "E", "FE"), Order("t", "K", Action.FIRE, "FK", "FE"), state=empty)
        self.assertEqual(cargo(loaded), {"FE": 3})
        self.assertEqual(kinds(loaded, "perte_n_combat"), [("FE", "E", "FK", 2)])

    def test_fleeing_loaded_fleet(self):
        # VII.1.6 : la défense d'une flotte qui fuit est divisée par deux, après la cargaison. FE (3 VC + 2 VT,
        # 5 non-convertis) fuit vers N : CD = 0,88 ; n = 1, 1 VC détruit ; place 4, un non-converti perdu.
        state = setup(war("FE", "E", "E0", 3, 2), war("FK", "K", "E0", 2), cargo=(("FE", 5),))
        result = finish(Order("m", "E", Action.MOVE, "FE", "N"), Order("t", "K", Action.FIRE, "FK", "FE"),
                        state=state)
        fe = next(f for f in result.final.fleets if f.id == "FE")
        self.assertEqual((fe.world, fe.vc, fe.vt), ("N", 2, 2))
        self.assertEqual(cargo(result), {"FE": 4})

    def test_replay_checkpoint_and_next_turn(self):
        # E0 protégé (1 VP) reste à E malgré les deux flottes en guerre (§ VII.4 p. 44).
        state = setup(war("FE", "E", "E0", 3, 2), war("FK", "K", "E0", 2), cargo=(("FE", 5),), E0={"vp": 1})
        now = [H - TICK]
        app = r2.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-k", 4, (Order("t", "K", Action.FIRE, "FK", "FE"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual(result.population_cargo, (PopulationCargo("FE", 3),))
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        text = payload if isinstance(payload, str) else payload.decode()
        original = '"population_cargo":[{"count":3,"fleet":"FE"}]'
        self.assertIn(original, text)
        forged = text.replace(original, '"population_cargo":[{"count":5,"fleet":"FE"}]', 1)
        with self.assertRaises(ValueError):
            _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)
        # Contrefaçon cohérente en arithmétique : une perte de plus, une cargaison de moins ; les points du
        # tireur ne la suivent pas (NBL-D116), le point de reprise la refuse.
        loss = re.search(r'\{[^{}]*"kind":"perte_n_combat"[^{}]*\}', text).group(0)
        forged = text.replace(loss, loss.replace('"amount":2', '"amount":3')).replace(
            original, '"population_cargo":[{"count":2,"fleet":"FE"}]', 1)
        with self.assertRaisesRegex(ValueError, "point_de_reprise_incoherent"):
            _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)
        # NBL-D118 : E voit sa cargaison réduite ; K ne voit ni la cargaison ni sa perte, seulement ses points.
        own = restored.report("compte-e")
        fe = next(f for f in own.knowledge.own_fleets if f.id == "FE")
        self.assertEqual((fe.vc, fe.vt, carried_population(fe)), (1, 2, 3))
        foreign = repr(asdict(restored.report("compte-k")))
        for word in ("perte_n_combat", "populations_detruites_en_cargaison", "population=3", "population=5"):
            self.assertNotIn(word, foreign)
        self.assertEqual(dict(restored.report("compte-k").score.motives)["populations_detruites"], 4)
        nxt = r2.following(state, result, "v5")
        restored.open(nxt, H + timedelta(days=7))
        self.assertIsNotNone(restored.submit("compte-e", 5, (unload("d", "E", "FE", 3),)).receipt)


class ShrinkTests(unittest.TestCase):
    """Lot C2 (NBL-D117) : sondage et cession de vaisseaux d'une flotte chargée, bornés par la place."""

    def test_probe_and_transfer_within_the_hold(self):
        shrink = "cargaison_de_populations_hors_tranche"
        # FE : 3 VC + 2 VT à CAR 1, 1 MP et 2 non-convertis (place 5, cargaison 3).
        state = setup(laden("FE", "E", "E0", 3, 2, 1, True), war("GE", "E", "E0", 1, 0, True), cargo=(("FE", 2),))
        probe = Order("s", "E", Action.PROBE_VC, "FE", "N")
        one, two = (Order("t", "E", Action.TRANSFER_VC, "FE", "GE", 1), Order("u", "E", Action.TRANSFER_VT, "FE", "GE", 1))
        for orders in ((probe,), (one,), (probe, one), (two,)):
            with self.subTest(orders=orders):
                self.assertIsNone(refusal(state, *orders))
                self.assertEqual(deposit(state, "E", *orders), set())
        result = finish(probe, one, state=state)
        fe = next(f for f in result.final.fleets if f.id == "FE")
        self.assertEqual((fe.vc, fe.vt, fe.cargo_mp, cargo(result)), (1, 2, 1, {"FE": 2}))
        # Trois vaisseaux retirés : place 2 < 3.
        for orders in ((probe, one, two), (Order("t", "E", Action.TRANSFER_VC, "FE", "GE", 3),),
                       (Order("w", "E", Action.TRANSFER_VC_TO_VI, "FE", None, 3),)):
            with self.subTest(orders=orders):
                self.assertEqual(refusal(state, *orders), shrink)
                self.assertIn(shrink, deposit(state, "E", *orders))
        # Le refus ne dépend que de l'ouverture : un déchargement du même tour ne libère pas la place.
        self.assertEqual(refusal(state, unload("d", "E", "FE"), probe, one, two), shrink)

    def test_the_hold_uses_the_car_of_the_record(self):
        # 1 VC + 2 VT à CAR 2, 4 non-convertis (place 5) : céder le VC laisse 4 places. L'aperçu, sans la CAR,
        # pose une condition ; le dépôt juge avec la CAR de la fiche.
        state = with_car(setup(war("FE", "E", "E0", 1, 2, True), war("GE", "E", "E0", 1, 0, True),
                               cargo=(("FE", 4),)), "E", 2)
        give = Order("t", "E", Action.TRANSFER_VC, "FE", "GE", 1)
        self.assertIsNone(refusal(state, give))
        self.assertEqual(deposit(state, "E", give), set())
        view = r2.view("E", state).knowledge
        review = validate(view, PROFILE, (give,))
        self.assertIn(("condition", "place_de_cargaison_a_verifier"), {(d.severity, d.code) for d in review.diagnostics})
        self.assertTrue(review.accepted)
        # Un VT de plus cédé : place 2 < 4, refus au dépôt seulement (l'aperçu ne connaît pas la CAR).
        more = Order("u", "E", Action.TRANSFER_VT, "FE", "GE", 1)
        self.assertEqual(refusal(state, give, more), "cargaison_de_populations_hors_tranche")
        self.assertIn("cargaison_de_populations_hors_tranche", deposit(state, "E", give, more))
        # Sans VT restant, l'aperçu refuse quelle que soit la CAR.
        both = Order("v", "E", Action.TRANSFER_VT, "FE", "GE", 2)
        self.assertIn("cargaison_de_populations_hors_tranche",
                      {d.code for d in validate(view, PROFILE, (give, both)).diagnostics if d.severity == "erreur"})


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
    """NBL-D70 étendue à la cargaison (NBL-D113, lot C2) : générateurs de R2 à R7 avec non-convertis à bord,
    tirs sur les flottes chargées d'autrui, sondages et cessions de ses flottes chargées (`combat_orders`).

    Échantillon de la suite : recette, graine 1, 40 parties (chaque lot accepté rejoué seul puis trois tours
    sans ordre) ; mi-partie, graine 17, 2 parties. Aucune levée d'un lot seul hors monde non observé : depuis
    C2, plus aucune levée par information cachée. Les mesures de `docs/cargaison-populations.md` jouent plus loin.
    """

    HIDDEN = r2.HIDDEN | {
        "emigration_vers_monde_robotise_hors_tranche", "attaques_robots_concurrentes_hors_tranche",
        "attaque_robots_flotte_videe_hors_tranche", "emigrations_robots_concurrentes_hors_tranche",
        "bombes_concurrentes_hors_tranche", "bombe_et_attaque_robots_hors_tranche",
        "bombe_flotte_videe_hors_tranche", "enveloppe_monde_sans_population_hors_tranche"}

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, stopped, deposits, actions = r2.run_fuzz(
            1, 40, make_state=cargo_state, check=check_turn, make_orders=combat_orders, idle=3,
            hidden_orders=foreign_fire)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {})
        self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
        self.assertTrue(all(code in self.HIDDEN for code in combined), combined)
        for key in ("fuite", "fuite_cargaison", "rejeu_different", "cargaison_incoherente",
                    "cargaison_au_dela_de_la_place", "cargaison_publiee_incoherente", "monde_vide_par_chargement",
                    "registre_incoherent", "points_de_bombe_incoherents", "points_incoherents",
                    "pertes_populations_incoherentes", "partage_incoherent", "points_cargaison_incoherents"):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_acceptes", "chargements_populations", "dechargements_populations",
                    "tours_sans_ordres_resolus", "tirs_sur_flotte_chargee", "populations_perdues_en_combat",
                    "sondages_cessions_de_flotte_chargee"):
            self.assertGreater(stats[key], 0, (key, stats))
        for action in (LOAD, UNLOAD):
            self.assertGreater(actions[action.name]["acceptes"], 0, action)

    def test_mid_game_sample(self):
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(17, 2, cargo=True)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {}, samples[:1])
        self.assertGreater(stats["lots_acceptes"], 10, stats)
        for key in ("cargaison_incoherente", "cargaison_au_dela_de_la_place", "cargaison_publiee_incoherente",
                    "fuite_cargaison", "rejeu_different", "monde_vide_par_chargement", "pertes_populations_incoherentes",
                    "partage_incoherent", "points_cargaison_incoherents"):
            self.assertEqual(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
