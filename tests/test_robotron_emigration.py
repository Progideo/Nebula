"""Sixième lot du Robotron : profil `robotron-emigration/1`, émigration de robots « M_m E x R M_n ».

R02 § IV.2 pp. 14–15 (« Il est possible d'émigrer tous les types de populations, aussi bien des populations
normales que des convertis ou des robots. Il faut noter que l'émigration de robots est traitée comme une
attaque de robots sur le monde où ils arrivent » ; 1 UP par population émigrée), § VI.5.1 pp. 31–32 (1 robot
tue 4 populations, 4 populations tuent 1 robot), § VII.4 p. 44 (« Un monde sans population est toujours
neutre et ne peut être capturé sans ajout de populations ou de robots » ; « Le monde ne peut être capturé
que si les robots émigrés détruisent toute la population et qu'au moins un robot survit. Et cela même si
d'autres joueurs ont des vaisseaux en guerre sur ce monde »), § VIII.1 p. 46 (poids 5 : « Les robots
appartiennent au propriétaire du monde d'où il vient, pas forcément au robotron qui les a créés »).
NBL-D90 à NBL-D95. Base `robotron-attaque/1` (NBL-D82 à NBL-D88).
"""

from collections import Counter, defaultdict
from dataclasses import asdict, replace
from datetime import timedelta
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula.coloniser import (
    ROBOTRON_ATTACK_PROFILE, ROBOTRON_EMIGRATION_PROFILE, Action, Fleet, MiningWorld, Order, Profile, World,
    action_supported, resolve_turn,
)
from nebula.knowledge import preview, robotized, robots_report_matches, validate
from nebula.turns import TurnFlowError
import parite_fuzz
import test_robotron_combat as r2
import test_robotron_robots as r3
import test_robotron_attaque as r5
from test_missionnaire_conversion import seeded_draws, war
from test_turns import H, TICK


PROFILE = ROBOTRON_EMIGRATION_PROFILE
BASE = ROBOTRON_ATTACK_PROFILE
EMIGRATE = Action.EMIGRATE_ROBOTS
MOTIVE = r5.MOTIVE
# Carte de R3 : M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; E0, J0, K0 humains
# (10 habitants) ; N neutre (8 humains). Liaisons : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0. Ici, M0 et P0 ont
# 10 industries et 20 MP (budget de 10).
STATE = r3.setup(state=replace(r5.STATE, game="robotrons-emigration", profile=PROFILE),
                 M0={"industries": 10}, P0={"industries": 10})


def setup(*fleets, state=STATE, robots=None, **worlds):
    return r3.setup(*fleets, state=state, robots=robots, **worlds)


def finish(*orders, state=STATE, draws=None):
    return r2.finish(*orders, state=state, draws=draws)


def refusal(state, *orders):
    return r2.refusal(state, *orders)


def deposit(state, player, *orders):
    return r2.deposit(state, player, *orders)


def world(result, ident):
    return r3.world(result, ident)


def emigrate(ident, player, source, target, amount):
    return Order(ident, player, EMIGRATE, source, target, amount)


def points(result, ident):
    return dict(result.score(ident).motives)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


# Une flotte en paix de M en orbite de N : N est vu au tour (NBL-D93), sans capture ordinaire.
WATCH = war("FM", "M", "N", 1, peaceful=True)


# --- Tirage : émigrations de robots ajoutées aux générateurs de R2 à R5 ------------------------------


def emigration_state(rng, seed):
    """Départ de `attack_state` (R5), avec des mondes robotisés qui ont un budget et des voisins à prendre.

    Quatre fois sur cinq, un monde robotisé ordinaire (de toute classe) reçoit des industries et des MP ; sept
    fois sur dix, il gagne un voisin nouveau : neutre (vide, peuplé, parfois industriel ou protégé), ou, une
    fois sur quatre, robotisé du même propriétaire ; une flotte du propriétaire, le plus souvent en paix,
    observe le voisin neutre sept fois sur dix, une flotte d'un autre joueur s'y trouve parfois. Les mines
    robotisées gardent leur réserve (NBL-D76). Six fois sur dix, les flottes étrangères quittent l'orbite du
    monde robotisé (sinon le blocage IV.7 refuse presque toujours l'émigration).
    """
    state = r5.attack_state(rng, seed)
    worlds = {w.id: w for w in state.worlds}
    order = [w.id for w in state.worlds]
    fleets = list(state.fleets)
    robots = set(state.robots)
    others = [p.id for p in state.players]
    for ident in sorted(state.robots):
        w = worlds[ident]
        if isinstance(w, MiningWorld) or w.mining_capacity:
            continue
        if rng.random() < 0.8:
            worlds[ident] = w = replace(w, industries=max(w.industries, rng.randint(1, 12)),
                                        mp=w.mp + rng.randint(0, 20), population=w.population + rng.randint(0, 15))
        if rng.random() < 0.6:
            # Sans flotte étrangère en orbite, le monde de départ n'est pas exposé au blocage IV.7.
            fleets = [f for f in fleets if f.world != ident or f.owner == w.owner]
        if rng.random() > 0.7:
            continue
        new = f"Z{ident}"
        worlds[ident] = replace(w, links=tuple(sorted((*w.links, new))))
        cap = rng.randint(0, 30)
        if rng.random() < 0.25:
            worlds[new] = World(new, (ident,), (0, 0), w.owner, rng.randint(1, 20), cap, rng.choice((0, rng.randint(1, 6))),
                                rng.randint(0, 20), 0, rng.choice((0, rng.randint(1, 3))), rng.choice((0, rng.randint(1, 3))))
            robots.add(new)
        else:
            population = rng.choice((0, rng.randint(1, 12), rng.randint(1, 30)))
            worlds[new] = World(new, (ident,), (0, 0), None, population, max(cap, population // 2),
                                rng.choice((0, 0, rng.randint(1, 5))) if population else 0, rng.randint(0, 20), 0,
                                rng.choice((0, 0, rng.randint(1, 3))), rng.choice((0, 0, rng.randint(1, 3))))
            if rng.random() < 0.7:
                fleets.append(Fleet(f"X{ident}", w.owner, new, rng.randint(1, 5), rng.choice((0, 0, 1)), 0,
                                    rng.random() < 0.7))
            if rng.random() < 0.15:
                fleets.append(Fleet(f"Y{ident}", rng.choice(others), new, rng.choice((0, rng.randint(1, 4))), 0, 0,
                                    rng.random() < 0.5))
        order.append(new)
    return replace(state, game=f"r6-{seed}", profile=PROFILE, worlds=tuple(worlds[i] for i in order),
                   robots=tuple(sorted(robots)), fleets=tuple(sorted(fleets, key=lambda f: f.id)))


SPENDING = (frozenset(engine.BUILD_ACTIONS) | frozenset(engine.ALL_RESEARCH_ACTIONS) | engine.EMIGRATIONS
            | {Action.BUILD_ROBOTS, Action.BUILD_INDUSTRY, Action.RAISE_POPULATION_CAP})


def robot_emigrations(rng, state, ident, orders):
    """Émigrations de robots d'un joueur, tirées de l'instantané sans filtre de tranche (refus compris).

    Depuis chaque monde robotisé propre (toute classe), sept fois sur dix : vers un voisin (quatre fois sur cinq
    un voisin observé, neutre ou robotisé propre, non minier ; quelconque sinon), de 1 robot au budget publié,
    parfois tous les robots ou au-delà du budget ; parfois une seconde. Trois fois sur quatre, les autres
    dépenses du monde et les « E x N » vers la même destination sont retirés du lot (sinon le budget ou le
    mélange refusent presque toujours le lot). Parfois un « E x N » du même monde (refus), un « E x N » vers le
    même monde (mélange refusé) ou une émigration d'un monde humain (refus).
    """
    out = list(orders)
    robots = set(state.robots or ())
    worlds = {w.id: w for w in state.worlds}
    seen = {v.id for v in state.worlds if v.owner == ident} | {f.world for f in state.fleets if f.owner == ident}

    def new(action, subject, target, amount):
        out.append(Order(f"{ident.lower()}-er{len(out) + 1}", ident, action, subject, target, amount))

    for w in state.worlds:
        if w.owner != ident:
            continue
        if w.id not in robots:
            if w.links and rng.random() < 0.05:
                new(EMIGRATE, w.id, rng.choice(w.links), rng.randint(1, max(1, w.population)))
            continue
        if not w.links or rng.random() > 0.7:
            continue
        budget = min(w.industries, w.population, w.mp)
        open_targets = [i for i in w.links if i in seen and not worlds[i].mining_capacity
                        and (worlds[i].owner is None or worlds[i].owner == ident and i in robots)]
        for _ in range(1 if rng.random() < 0.8 else 2):
            target = rng.choice(open_targets if open_targets and rng.random() < 0.8 else w.links)
            if rng.random() < 0.75:
                out = [o for o in out if not (o.action in SPENDING and o.subject == w.id
                                              or o.action in engine.EMIGRATIONS and o.target == target)]
            roll = rng.random()
            amount = (w.population if roll < 0.08 else budget + 1 if roll < 0.15
                      else rng.randint(1, max(1, min(budget, w.population - 1))))
            new(EMIGRATE, w.id, target, amount)
            roll = rng.random()
            if roll < 0.04:
                new(Action.EMIGRATE, w.id, target, 1)
            elif roll < 0.08:
                others = [v for v in state.worlds if v.owner == ident and target in v.links and v.id not in robots]
                if others:
                    new(Action.EMIGRATE, rng.choice(others).id, target, 1)
    rng.shuffle(out)
    return tuple(out)


def emigration_orders(rng, state, ident):
    """Lot de R5 (toutes familles, ordres de robots et attaques compris) puis émigrations de robots ; une fois
    sur deux, seulement quelques ordres de R5 avec les émigrations (sinon le lot entier est souvent refusé)."""
    orders = r5.attack_orders(rng, state, ident)
    if rng.random() < 0.5:
        orders = tuple(rng.sample(orders, min(len(orders), rng.randint(0, 3))))
    # Identifiants renumérotés : les générateurs enchaînés peuvent en répéter (lot refusé en entier).
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(robot_emigrations(rng, state, ident,
                                                                                              orders)))


def check_turn(stats, state, result, app):
    """Contrôles de R6 sur un tour publié : ensemble robotisé et robots selon les évènements (constructions,
    transformations, émigrations, renforts, captures, attaques), monde de départ jamais vidé, points des
    populations tuées et des mondes robotisés, populations de l'Empereur, visibilité."""
    before = {w.id: w for w in state.worlds}
    robots = set(state.robots)
    change = Counter()
    for e in result.events:
        if e.kind == "arrivee_robots_construits":
            change[e.subject] += e.amount
        elif e.kind in {a.value for a in engine.ROBOT_TRANSFORMS}:
            change[e.subject] -= e.amount
        elif e.kind == "emigration_robots":
            change[e.subject] -= e.amount
            stats["emigrations_resolues"] += 1
            stats["robots_emigres"] += e.amount
        elif e.kind == "renfort_robots" and e.phase == "5":
            change[e.subject] += e.amount
            stats["renforts_par_emigration"] += 1
        elif e.kind == "capture_robots" and e.phase == "5":
            stats["captures_par_emigration"] += 1
        elif e.kind == "monde_vide_apres_emigration_de_robots":
            stats["mondes_neutres_vides_par_emigration"] += 1
        elif e.kind == "populations_tuees" and e.phase == "5":
            stats["populations_tuees_par_emigration"] += e.amount
    # Lot Q, bloc C (Q16, NBL-D236) : humains émigrés vers un monde robotisé, recalculés ici indépendamment
    # (1 robot tue 4 humains, 4 humains tuent 1 robot ; robots construits compris).
    humans_in = Counter(e.target for e in result.events if e.kind == "emigration" and e.target in robots
                        for _ in range(e.amount))
    derobotized = set()
    for ident, humans in humans_in.items():
        r = before[ident].population + change[ident]
        killed, lost = min(humans, 4 * r), min(r, humans // 4)
        stats["q16_mondes"] += 1
        if r > lost:
            change[ident] -= lost
            continue
        derobotized.add(ident)
        w = world(result, ident)
        left = humans - killed
        stats["q16_incoherent"] += (w.population, w.owner) != (left, before[ident].owner if left else None)
    expected = set(robots) - derobotized
    for e in result.events:
        if e.kind == "attaque_robots":
            stats["attaques_resolues"] += 1
        elif e.kind == "capture_robots":
            expected.add(e.subject)
        elif e.kind == "monde_vide_apres_attaque":
            expected.discard(e.subject)
        elif e.kind == "populations_tuees":
            stats["populations_tuees"] += e.amount
    attackers = defaultdict(set)  # Lot Q, bloc C : plusieurs attaquants d'un même monde (A4, NBL-D201).
    for e in result.events:
        if e.kind == "attaque_robots" and e.amount:
            attackers[e.target].add(e.player)
    attacked = set(attackers)
    taken = {e.subject for e in result.events if e.kind == "capture_robots"}
    for ident in attacked - taken - robots:
        w = world(result, ident)
        if w.owner in attackers[ident] and w.id in result.robots:
            expected.add(ident)
    stats["ensemble_robotise_incoherent"] += set(result.robots) != expected
    for ident in robots - attacked - derobotized:
        w = world(result, ident)
        stats["robots_incoherents"] += (w.population, w.owner) != (before[ident].population + change[ident],
                                                                    before[ident].owner)
    sources = {e.subject for e in result.events if e.kind == "emigration_robots"}
    stats["depart_vide"] += any(world(result, i).owner is None for i in sources - attacked)
    roles = {p.id: p.role for p in state.players}
    final = set(result.robots)
    for p in state.players:
        owned = [w for w in result.final.worlds if w.owner == p.id]
        got = points(result, p.id)
        if roles[p.id] == "robotron":
            killed = 2 * sum(e.amount for e in result.events if e.kind == "populations_tuees" and e.player == p.id)
            stats["points_populations_incoherents"] += got.get(MOTIVE) != killed
            stats["points_robotises_incoherents"] += got.get(r3.MOTIVE) != 20 * sum(w.id in final for w in owned)
        else:
            # Lot Q (NBL-D219) : −1 par humain tué par ses robots émigrés, publié seulement s'il n'est pas nul.
            killed = sum(e.amount for e in result.events if e.kind == "populations_tuees" and e.player == p.id)
            stats["motif_a_tort"] += got.get(MOTIVE) != (-killed if killed else None) or r3.MOTIVE in got
            stats["points_d_emigration_hors_robotron"] += killed
        if roles[p.id] == "empereur":
            stats["populations_incoherentes"] += got["populations"] != sum(
                w.population for w in owned if w.id not in final) // 10
        report = app.report("c-" + p.id)
        knowledge = report.knowledge
        stats["visibilite_incoherente"] += not robots_report_matches(knowledge, result.robots)
        if roles[p.id] != "robotron" and MOTIVE not in got and MOTIVE in repr(asdict(report)):
            stats["fuite"] += 1
        visible = {w.id for w in knowledge.worlds if w.seen_turn == knowledge.turn and w.details is not None}
        stats["captures_publiees_hors_vue"] += any(c not in visible for c in report.captures)
        # NBL-D94 : des robots émigrés renseignent leur propriétaire sur le monde d'arrivée.
        stats["arrivee_non_vue"] += any(e.target not in visible for e in result.events
                                        if e.kind == "emigration_robots" and e.player == p.id)
    for ident in final:
        w = world(result, ident)
        stats["monde_robotise_invalide"] += not w.population or w.owner is None


class ProfileTests(unittest.TestCase):
    def test_profile_is_r5_plus_the_robot_emigration(self):
        self.assertEqual(r2.enabled(PROFILE), r2.enabled(BASE) | {"robotron_emigration_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)} | {EMIGRATE})
        for action in (Action.DROP_BOMB, Action.PLUNDER_WORLD, Action.EMIGRATE_CONVERTS):
            self.assertFalse(action_supported(PROFILE, action))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n != "COMPLETE_PROFILE"] + [Profile()]
        self.assertGreater(len(profiles), 93)
        for profile in profiles:
            # Le lot R7 (`robotron-bombe/1`) prolonge la chaîne et reprend ce prédicat, comme le lot C1 (`cargaison-populations/1`).
            if profile not in (PROFILE, engine.ROBOTRON_BOMB_PROFILE,
                               engine.POPULATION_CARGO_PROFILE, engine.POPULATION_RIGHTS_PROFILE,
                               engine.POPULATION_CAPTURE_PROFILE, engine.ROBOT_CARGO_PROFILE, engine.WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.robotron_emigration_supported(profile))
                    self.assertFalse(action_supported(profile, EMIGRATE))
        self.assertTrue(engine.robotron_attack_supported(PROFILE))
        self.assertEqual(engine.CATALOGUE[EMIGRATE].historical, "M_m E x R M_n")
        self.assertEqual(engine.CATALOGUE[EMIGRATE].phase, "5")

    def test_robot_emigration_is_refused_in_r5(self):
        state = replace(setup(WATCH), profile=BASE)
        o = emigrate("e", "M", "M0", "N", 3)
        self.assertEqual(refusal(state, o), "ordre_hors_tranche")
        self.assertIn("ordre_hors_tranche", deposit(state, "M", o))
        # « E x N » depuis un monde robotisé : hors tranche jusqu'à R5, règle à partir de R6 (NBL-D90).
        human = r3.emigrate("e", "M", "M0", "N", 3)
        self.assertEqual(refusal(state, human), "emigration_de_robots_hors_tranche")
        self.assertEqual(refusal(setup(WATCH), human), "emigration_non_convertis_monde_robotise")
        self.assertIn("emigration_non_convertis_monde_robotise", deposit(setup(WATCH), "M", human))


class RulesTests(unittest.TestCase):
    def test_neutral_world_exchange(self):
        # NBL-D92 (NBL-D82) : 1 robot tue 4 populations, 4 populations tuent 1 robot, à l'arrondi inférieur.
        cases = ((8, 3, "M", 1, 8), (8, 2, None, 0, 8), (9, 2, None, 1, 8), (7, 2, "M", 1, 7), (0, 3, "M", 3, 0),
                 (12, 2, None, 4, 8))
        for population, amount, owner, left, killed in cases:
            with self.subTest(population=population, amount=amount):
                state = setup(WATCH, N={"population": population, "vi": 2})
                o = emigrate("e", "M", "M0", "N", amount)
                self.assertEqual(deposit(state, "M", o), set())
                result = finish(o, state=state)
                n = next(w for w in result.phase("5").worlds if w.id == "N")
                self.assertEqual((n.owner, n.population, n.vi), (owner, left, 2))
                # Des humains restés sur un monde neutre croissent ensuite comme tels ; des robots, non (NBL-D72).
                self.assertEqual(world(result, "N").population > left, owner is None and left > 0)
                self.assertEqual("N" in result.robots, owner == "M")
                self.assertEqual(points(result, "M")[MOTIVE], 2 * killed)
                self.assertEqual(world(result, "M0").population, 10 - amount)
                self.assertEqual(world(result, "M0").mp, 20 - amount)  # 1 UP par robot (NBL-D90).
                self.assertEqual(("N" in {e.subject for e in result.events if e.kind == "capture_robots"}),
                                 owner == "M")
        # Lecture alternative écartée (émigration ordinaire, § IV.2 p. 14 : capture d'un monde neutre par le seul
        # émigrant) : 3 robots s'ajouteraient aux 8 humains de N et M le prendrait avec 11 populations.

    def test_capture_under_war_fleets_and_next_turn(self):
        # § VII.4 p. 44 : « Et cela même si d'autres joueurs ont des vaisseaux en guerre sur ce monde. »
        state = setup(WATCH, war("FE", "E", "N", 3))
        result = finish(emigrate("e", "M", "M0", "N", 3), state=state)
        self.assertEqual((world(result, "N").owner, world(result, "N").population), ("M", 1))
        self.assertEqual(points(result, "M")[r3.MOTIVE], 40)
        # Un monde pris ne produit pas de MP au tour de sa capture, ni ne croît (NBL-D72).
        nxt = r2.following(state, result, "v5")
        later = finish(state=nxt)
        self.assertEqual((world(later, "N").owner, world(later, "N").population), ("M", 1))
        # La garde refusait pourtant ce lot : FE, flotte étrangère publiée sur N (NBL-D95). Depuis NBL-D103
        # (relevé repris) et NBL-D105 (enveloppes selon D15), la base résout toute issue : accepté.
        with parite_fuzz.before_p3(PROFILE):
            self.assertIn("capture_en_orbite_hors_tranche", deposit(state, "M", emigrate("e", "M", "M0", "N", 3)))
        self.assertEqual(deposit(state, "M", emigrate("e", "M", "M0", "N", 3)), set())

    def test_reinforcing_an_own_robotized_world(self):
        # NBL-D92 : comme l'attaque (§ VI.5.1 p. 32), les robots s'ajoutent, au-delà du plafond (NBL-D76).
        state = setup(robots=("M0", "N", "P0"), N={"owner": "M", "population": 19, "cap": 20})
        o = emigrate("e", "M", "M0", "N", 7)
        self.assertEqual(deposit(state, "M", o), set())
        result = finish(o, state=state)
        self.assertEqual((world(result, "N").population, world(result, "M0").population), (26, 3))
        self.assertEqual(kinds(result, "renfort_robots"), [("N", "M", None, 7)])
        self.assertEqual(points(result, "M")[MOTIVE], 0)
        self.assertNotIn("croissance", {e.kind for e in result.events if e.subject == "N"})

    def test_any_owner_of_a_robotized_world_emigrates_robots(self):
        # NBL-D90 : « Les robots appartiennent au propriétaire du monde d'où il vient » (§ VIII.1 p. 46). P
        # (Empereur) émigre ses robots vers E0, ici neutre : il le prend, sans points de Robotron.
        state = setup(war("FP", "P", "E0", 1, peaceful=True), robots=("M0", "P0"),
                      E0={"owner": None, "population": 4})
        o = emigrate("e", "P", "P0", "E0", 2)
        self.assertEqual(deposit(state, "P", o), set())
        result = finish(o, state=state)
        self.assertEqual((world(result, "E0").owner, world(result, "E0").population), ("P", 1))
        self.assertIn("E0", result.robots)
        # Lot Q (NBL-D219) : −1 par humain tué (R02 § VI.1 p. 27), au lieu de rien (NBL-D94).
        self.assertEqual(points(result, "P")[MOTIVE], -4)
        self.assertEqual(points(result, "P")["populations"], 0)  # Les robots ne comptent pas (§ IV.4).

    def test_departure_world_is_never_emptied(self):
        # NBL-D91 : comme NBL-D80, au moins un robot reste au poids 5 ; les robots construits arrivent au même
        # poids et ne comptent pas ; les robots reçus comptent au poids 6.
        state = setup(WATCH, M0={"population": 10, "industries": 12, "mp": 20})
        whole = emigrate("e", "M", "M0", "N", 10)
        self.assertEqual(refusal(state, whole), "monde_vide_apres_emigration_de_robots_hors_tranche")
        self.assertIn("monde_vide_apres_emigration_de_robots_hors_tranche", deposit(state, "M", whole))
        built = Order("c", "M", Action.BUILD_ROBOTS, "M0", None, 2)
        self.assertEqual(refusal(state, emigrate("e", "M", "M0", "N", 9), built,
                                 Order("t", "M", Action.ROBOTS_TO_VI, "M0", None, 2)),
                         "robots_insuffisants")
        result = finish(emigrate("e", "M", "M0", "N", 9), replace(built, amount=1), state=state)
        self.assertEqual(world(result, "M0").population, 2)
        # Poids 6 : 12 robots pour une industrie, robots reçus d'un autre monde propre compris.
        two = setup(WATCH, robots=("M0", "N", "P0"), N={"owner": "M", "population": 5, "industries": 2},
                    M0={"population": 20, "industries": 12})
        orders = (emigrate("e", "M", "M0", "N", 8), Order("i", "M", Action.ROBOTS_TO_INDUSTRY, "N", None, 12))
        self.assertEqual(deposit(two, "M", *orders), set())
        result = finish(*orders, state=two)
        self.assertEqual((world(result, "N").population, world(result, "N").industries), (1, 3))

    def test_budget_and_cost(self):
        # NBL-D90 : 1 UP par robot émigré (§ IV.2 p. 14), budget commun du poids 3 : min(industries, robots, MP).
        state = setup(WATCH, M0={"industries": 3})
        o = emigrate("e", "M", "M0", "N", 4)
        self.assertEqual(refusal(state, o), "budget_de_production_insuffisant")
        self.assertIn("budget_connu_insuffisant", deposit(state, "M", o))
        both = (emigrate("e", "M", "M0", "N", 2), Order("b", "M", Action.BUILD_VI, "M0", None, 1))
        self.assertEqual(deposit(state, "M", *both), set())
        self.assertEqual(world(finish(*both, state=state), "M0").mp, 17)

    def test_out_of_slice_destinations(self):
        # NBL-D93 : monde humain (propre ou d'autrui), monde robotisé d'autrui, mines, trou noir : hors tranche,
        # refusés au dépôt d'après le rapport et levés à la résolution.
        seen = (WATCH, war("GM", "M", "E0", 1, peaceful=True), war("HM", "M", "J0", 1, peaceful=True))
        state = setup(*seen)
        own_human = setup(*seen, J0={"owner": "M"})
        other_robots = setup(*seen, robots=("E0", "M0", "P0"))
        mine = setup(*seen, N={"mining_capacity": 2})
        source_mine = r2.as_mine(setup(*seen, M0={"population": 20}), "M0")
        cases = (
            (state, emigrate("e", "M", "M0", "E0", 2), "emigration_robots_monde_d_autrui_hors_tranche"),
            (other_robots, emigrate("e", "M", "M0", "E0", 2), "emigration_robots_monde_d_autrui_hors_tranche"),
            (own_human, emigrate("e", "M", "M0", "J0", 2), "emigration_robots_monde_humain_hors_tranche"),
            (mine, emigrate("e", "M", "M0", "N", 2), "emigration_robots_mine_hors_tranche"),
            (source_mine, emigrate("e", "M", "M0", "N", 2), "emigration_robots_mine_hors_tranche"),
        )
        for snapshot, o, code in cases:
            with self.subTest(code=code, target=o.target):
                self.assertEqual(refusal(snapshot, o), code)
                self.assertIn(code, deposit(snapshot, "M", o))
        # Règles : un monde humain n'a pas de robots ; liaison obligatoire.
        self.assertEqual(refusal(setup(), emigrate("e", "J", "J0", "M0", 2)), "emigration_robots_monde_humain")
        self.assertIn("emigration_robots_monde_humain", deposit(setup(), "J", emigrate("e", "J", "J0", "M0", 2)))
        self.assertEqual(refusal(setup(), emigrate("e", "M", "M0", "K0", 2)), "emigration_source_ou_liaison_invalide")
        # Monde non vu au tour : refusé au dépôt par prudence, résolu s'il est neutre.
        self.assertIn("emigration_robots_monde_non_observe_hors_tranche",
                      deposit(setup(), "M", emigrate("e", "M", "M0", "N", 3)))
        self.assertIsNone(refusal(setup(), emigrate("e", "M", "M0", "N", 3)))

    def test_concurrent_arrivals(self):
        # NBL-D93 : des robots et des populations émigrés vers un même monde au même tour sont hors tranche ;
        # le lot de l'auteur seul est refusé au dépôt, les ordres d'autrui ne se voient qu'à la résolution.
        # Lot J (NBL-D204) : sur un monde neutre, de joueurs différents, les populations arrivent (E prend N, § IV.2),
        # puis les 2 robots de M attaquent les 9 populations : 8 tuées, 2 robots détruits, E garde N avec 1.
        state = setup(WATCH, war("FE", "E", "E0", 1), war("FK", "K", "N", 1, peaceful=True), E0={"industries": 5})
        mine = (emigrate("e", "M", "M0", "N", 2), Order("x", "E", Action.EMIGRATE, "E0", "N", 1))
        self.assertIsNone(refusal(state, *mine))
        self.assertEqual((world(finish(*mine, state=state), "N").owner, world(finish(*mine, state=state), "N").population),
                         ("E", 1))
        mixed = setup(WATCH, E0={"owner": "M"})
        own = (emigrate("e", "M", "M0", "N", 2), Order("x", "M", Action.EMIGRATE, "E0", "N", 1))
        self.assertEqual(refusal(mixed, *own), "emigration_robots_et_populations_hors_tranche")
        self.assertIn("emigration_robots_et_populations_hors_tranche", deposit(mixed, "M", *own))
        # Deux mondes robotisés du même joueur vers le même monde : les robots s'additionnent.
        twin = setup(WATCH, robots=("E0", "M0", "P0"), E0={"owner": "M", "industries": 5})
        both = (emigrate("e", "M", "M0", "N", 1), emigrate("f", "M", "E0", "N", 2))
        self.assertEqual(deposit(twin, "M", *both), set())
        self.assertEqual((world(finish(*both, state=twin), "N").owner,
                          world(finish(*both, state=twin), "N").population), ("M", 1))

    def test_emigrated_robots_then_attack(self):
        # Poids 5 puis poids 14 (§ VIII.1) : N pris par l'émigration, puis renforcé par l'attaque du même tour.
        state = setup(war("FM", "M", "N", 3, peaceful=True))
        orders = (emigrate("e", "M", "M0", "N", 3), r5.attack("a", "M", "FM", 4))
        self.assertEqual(deposit(state, "M", *orders), set())
        result = finish(*orders, state=state)
        self.assertEqual((world(result, "N").owner, world(result, "N").population), ("M", 5))
        self.assertEqual(kinds(result, "renfort_robots"), [("N", "M", None, 4)])
        self.assertEqual(points(result, "M")[MOTIVE], 16)

    def test_replay_and_input_order(self):
        state = setup(WATCH, robots=("E0", "M0", "P0"), E0={"owner": "M", "industries": 5})
        orders = (emigrate("e", "M", "M0", "N", 1), emigrate("f", "M", "E0", "N", 2),
                  emigrate("g", "M", "M0", "E0", 3))
        first = finish(*orders, state=state)
        self.assertEqual(finish(*reversed(orders), state=state), first)
        self.assertEqual(finish(*orders, state=state, draws=seeded_draws(0)), first)


class GuardTests(unittest.TestCase):
    def test_blockade_and_capture(self):
        # NBL-D95 : population changée sur un monde exposé au blocage IV.7 (la base levait ; depuis
        # NBL-D103, lot P2, elle reprend le relevé et la garde ne refuse plus) ; flotte étrangère ou
        # enveloppe propre sur un monde neutre d'arrivée.
        import parite_fuzz
        exposed = setup(WATCH, war("FE", "E", "M0", 2))
        o = emigrate("e", "M", "M0", "N", 2)
        with parite_fuzz.before_p2(PROFILE):
            self.assertEqual(refusal(exposed, o), "emigration_et_blocage_hors_tranche")
        self.assertIsNone(refusal(exposed, o))
        self.assertEqual(deposit(exposed, "M", o), set())
        envelope = setup(WATCH, Fleet("GM", "M", "N", 0, 0, 0, True))
        emptied = setup(war("FM", "M", "N", 1))
        probe = Order("s", "M", Action.PROBE_VC, "FM", "K0")
        with parite_fuzz.before_p3(PROFILE):
            self.assertIn("capture_en_orbite_hors_tranche", deposit(envelope, "M", o))
            self.assertIn("capture_en_orbite_hors_tranche", deposit(emptied, "M", o, probe))
        # NBL-D105 (lot P3) : l'enveloppe GM ou FM vidée suit D15 quelle que soit l'issue ; accepté et résolu.
        for lot, orders in ((envelope, (o,)), (emptied, (o, probe))):
            self.assertNotIn("capture_en_orbite_hors_tranche", deposit(lot, "M", *orders))
            self.assertEqual({r2.chain(lot, orders, seed, 3) for seed in range(10)}, {None})
        self.assertEqual(deposit(emptied, "M", o), set())

    def test_mp_stock_counts_the_emigration(self):
        # Les MP dépensées au poids 5 ne sont plus là au poids 13 (`quantite_chargement_mp_hors_tranche`).
        state = setup(WATCH, war("GM", "M", "M0", 2, vt=5), M0={"mp": 10})
        load = Order("l", "M", Action.LOAD_MP, "GM", None, 6)
        self.assertEqual(deposit(state, "M", load, emigrate("e", "M", "M0", "N", 4)), set())
        self.assertIn("quantite_chargement_mp_hors_tranche",
                      deposit(state, "M", load, emigrate("e", "M", "M0", "N", 5)))


class VisibilityTests(unittest.TestCase):
    def test_who_learns_the_emigration(self):
        # NBL-D94 : la prise et les robots se voient au tour suivant, à qui voit le monde (NBL-D75) ; des robots
        # émigrés renseignent leur propriétaire même s'ils sont détruits ; les points restent privés.
        state = setup(war("FM", "M", "N", 1, peaceful=True), war("FK", "K", "N", 1, peaceful=True))
        result = finish(emigrate("e", "M", "M0", "N", 3), state=state)
        for ident in ("M", "K"):
            seen = r3.seen_worlds(state, result, ident)["N"]
            self.assertTrue(robotized(seen.details))
            self.assertEqual(seen.details.robots, 1)
        self.assertNotIn("N", {w.id for w in r3.report_of(state, result, "E").knowledge.worlds
                               if w.seen_turn == result.turn and w.details})
        for ident in ("E", "K"):
            self.assertNotIn("emigration_robots", repr(asdict(r3.report_of(state, result, ident))))
        self.assertNotIn(MOTIVE, repr(asdict(r3.report_of(state, result, "E"))))
        self.assertEqual(points(result, "K")[MOTIVE], 0)
        lost = setup(WATCH, N={"population": 12})
        alone = setup(N={"population": 12})
        result = finish(emigrate("e", "M", "M0", "N", 2), state=alone)
        # 12 humains contre 2 robots : 8 tués, 4 restent, puis croissent (5).
        self.assertEqual((world(result, "N").owner, world(result, "N").population), (None, 5))
        seen = r3.seen_worlds(alone, result, "M")["N"]
        self.assertEqual((seen.seen_turn, seen.details.population), (result.turn, 5))
        self.assertEqual(deposit(lost, "M", emigrate("e", "M", "M0", "N", 2)), set())


class DraftTests(unittest.TestCase):
    def test_choices_forms_and_preview(self):
        from nebula._draft_html import _CONDITIONS, _DIAGNOSTICS, _form, _label
        from nebula._draft_web import _order
        from nebula.drafts import Draft, choices
        state = setup(WATCH)
        view = r2.view("M", state).knowledge
        actions = {c.action: c for c in choices(view, "M0", PROFILE, own_role="robotron")}
        self.assertIn(EMIGRATE, actions)
        self.assertNotIn(Action.EMIGRATE, actions)
        self.assertEqual(set(actions[EMIGRATE].targets), {"E0", "J0", "N"})
        base = {c.action for c in choices(view, "M0", BASE, own_role="robotron")}
        self.assertNotIn(EMIGRATE, base)
        self.assertIn(Action.EMIGRATE, base)
        # Un Empereur propriétaire d'un monde robotisé émigre aussi ses robots (NBL-D90).
        emperor = r2.view("P", state).knowledge
        self.assertIn(EMIGRATE, {c.action for c in choices(emperor, "P0", PROFILE, own_role="empereur")})
        page = _form("/ordres", view, PROFILE, Draft(1, (), None, "jeton", 1), actions[EMIGRATE], None)
        self.assertIn("Nombre de robots", page)
        self.assertIn("Destination", page)
        self.assertIn("Une unité de production par robot", page)
        self.assertEqual(_label(view, emigrate("e", "M", "M0", "N", 3)), "Émigrer 3 robots de M0 vers N")
        effects = {e.order: e.conditions for e in preview(view, PROFILE, (emigrate("e", "M", "M0", "N", 3),)).conditional}
        self.assertIn("robots_traites_comme_une_attaque", effects["e"])
        for condition in effects["e"]:
            self.assertIn(condition, _CONDITIONS)
        for code in ("emigration_non_convertis_monde_robotise", "emigration_robots_monde_humain",
                     "emigration_robots_monde_non_observe_hors_tranche", "emigration_robots_mine_hors_tranche",
                     "emigration_robots_monde_humain_hors_tranche", "emigration_robots_monde_d_autrui_hors_tranche",
                     "emigration_robots_et_populations_hors_tranche",
                     "monde_vide_apres_emigration_de_robots_hors_tranche"):
            self.assertIn(code, _DIAGNOSTICS)
        values = {"action": EMIGRATE.value, "sujet": "M0", "cible": "N", "quantite": "3"}
        self.assertEqual(_order(view, PROFILE, values, (), (), None, False, "robotron"),
                         Order("en-attente", "M", EMIGRATE, "M0", "N", 3))
        self.assertEqual({d.code for d in validate(view, PROFILE, (emigrate("e", "M", "M0", "N", 3),)).diagnostics
                          if d.severity == "erreur"}, set())


class FlowTests(unittest.TestCase):
    def test_checkpoint_and_next_turn(self):
        state = setup(WATCH)
        now = [H - TICK]
        app = r2.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-m", 4, (emigrate("e", "M", "M0", "N", 3),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual(result.robots, ("M0", "N", "P0"))
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        # Le point de reprise n'admet que les mondes d'arrivée des émigrations de robots du lot gelé.
        text = payload if isinstance(payload, str) else payload.decode()
        for changed in ('"robots":["J0","M0","N","P0"]', '"robots":["N","P0"]'):
            forged = text.replace('"robots":["M0","N","P0"]', changed, 1)
            self.assertNotEqual(forged, text)
            with self.assertRaises(ValueError):
                _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)
        nxt = r2.following(state, result, "v5")
        with self.assertRaisesRegex(TurnFlowError, "robots_differents_du_resultat"):
            restored.open(replace(nxt, robots=("M0", "P0")), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))
        n = next(w for w in restored.report("compte-m").knowledge.worlds if w.id == "N")
        self.assertEqual(n.details.robots, 1)


class FuzzTests(unittest.TestCase):
    """NBL-D70 étendue à l'émigration de robots (NBL-D95) : générateurs de R2 à R5 avec émigrations de robots.

    Échantillon de la suite : recette, graine 1, 50 parties (chaque lot accepté rejoué seul puis trois tours
    sans ordre) ; mi-partie, graine 13, 2 parties. Les mesures de `docs/robotron.md` jouent plus loin.
    """

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, stopped, deposits, actions = r2.run_fuzz(
            1, 50, make_state=emigration_state, check=check_turn, make_orders=emigration_orders, idle=3)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {})
        self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
        hidden = r2.HIDDEN | {"emigration_vers_monde_robotise_hors_tranche", "attaques_robots_concurrentes_hors_tranche",
                              "attaque_robots_flotte_videe_hors_tranche", "emigrations_robots_concurrentes_hors_tranche"}
        self.assertTrue(all(code in hidden for code in combined), combined)
        for key in ("fuite", "rejeu_different", "robots_incoherents", "ensemble_robotise_incoherent",
                    "points_populations_incoherents", "points_robotises_incoherents", "motif_a_tort",
                    "populations_incoherentes", "visibilite_incoherente", "captures_publiees_hors_vue",
                    "monde_robotise_invalide", "depart_vide", "arrivee_non_vue", "q16_incoherent"):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_acceptes", "emigrations_resolues", "captures_par_emigration", "tours_sans_ordres_resolus"):
            self.assertGreater(stats[key], 0, (key, stats))
        self.assertGreater(actions[EMIGRATE.name]["acceptes"], 0)
        for code in ("emigration_robots_monde_d_autrui_hors_tranche", "emigration_robots_monde_humain"):
            self.assertGreater(deposits[code], 0, code)

    def test_mid_game_sample(self):
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(13, 2, emigration=True)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {}, samples[:1])
        self.assertGreater(stats["lots_acceptes"], 10, stats)
        for key in ("ensemble_robotise_incoherent", "points_populations_incoherents", "populations_incoherentes",
                    "visibilite_incoherente", "rejeu_different", "depart_vide"):
            self.assertEqual(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
