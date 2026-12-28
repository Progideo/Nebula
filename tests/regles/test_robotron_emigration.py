"""Faire émigrer des robots (NBL-D90 à NBL-D95).

R02 § IV.2 pp. 14–15 (« Il est possible d'émigrer tous les types de populations, aussi bien des populations normales
que des convertis ou des robots. Il faut noter que l'émigration de robots est traitée comme une attaque de robots sur
le monde où ils arrivent » ; 1 UP par population émigrée), § VI.5.1 pp. 31–32 (1 robot tue 4 populations, 4
populations tuent 1 robot), § VII.4 p. 44 (« Un monde sans population est toujours neutre et ne peut être capturé
sans ajout de populations ou de robots » ; « Le monde ne peut être capturé que si les robots émigrés détruisent toute
la population et qu'au moins un robot survit. Et cela même si d'autres joueurs ont des vaisseaux en guerre sur ce
monde »), § VIII.1 p. 46 (poids 5 : « Les robots appartiennent au propriétaire du monde d'où il vient, pas forcément
au robotron qui les a créés »). NBL-D90 à NBL-D95.
"""

from collections import Counter, defaultdict
from dataclasses import asdict, replace
import unittest

from nebula.partie.report_matches import robots_report_matches
from nebula.regles.orders import (
    ALL_RESEARCH_ACTIONS, BUILD_ACTIONS, COMPLETE_PROFILE, EMIGRATIONS, ROBOT_TRANSFORMS, Action, Order,
)
from nebula.regles.state import Fleet, MiningWorld, World
from tests.aides.parties import avec
from tests.regles import test_robotron_attaque as robotron_attaque, test_robotron_combat as robotron_combat, test_robotron_robots as robotron_robots
from tests.regles.test_missionnaire_conversion import seeded_draws, war


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
EMIGRATE = Action.EMIGRATE_ROBOTS
MOTIVE = robotron_attaque.MOTIVE
# Carte de `test_robotron_robots` : M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; E0, J0, K0
# humains (10 habitants) ; N neutre (8 humains). Liaisons : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0. Ici, M0 et P0 ont 10
# industries et 20 MP (budget de 10).
STATE = robotron_robots.setup(state=replace(robotron_attaque.STATE, game="robotrons-emigration", profile=PROFILE),
                 M0={"industries": 10}, P0={"industries": 10})


def setup(*fleets, state=STATE, robots=(), **worlds):
    return robotron_robots.setup(*fleets, state=state, robots=robots, **worlds)


def finish(*orders, state=STATE, draws=None):
    return robotron_combat.finish(*orders, state=state, draws=draws)


def refusal(state, *orders):
    return robotron_combat.refusal(state, *orders)


def deposit(state, player, *orders):
    return robotron_combat.deposit(state, player, *orders)


def world(result, ident):
    return robotron_robots.world(result, ident)


def emigrate(ident, player, source, target, amount):
    return Order(ident, player, EMIGRATE, source, target, amount)


def points(result, ident):
    return dict(result.score(ident).motives)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


# Une flotte en paix de M en orbite de N : N est vu au tour (NBL-D93), sans capture ordinaire.
WATCH = war("FM", "M", "N", 1, peaceful=True)


# --- Tirage : émigrations de robots ajoutées aux générateurs de `test_robotron_combat` à `test_robotron_attaque`


def emigration_state(rng, seed):
    """Départ de `attack_state` (`test_robotron_attaque`), avec des mondes robotisés qui ont un budget et des voisins
    à prendre.

    Quatre fois sur cinq, un monde robotisé ordinaire (de toute classe) reçoit des industries et des MP ; sept
    fois sur dix, il gagne un voisin nouveau : neutre (vide, peuplé, parfois industriel ou protégé), ou, une
    fois sur quatre, robotisé du même propriétaire ; une flotte du propriétaire, le plus souvent en paix,
    observe le voisin neutre sept fois sur dix, une flotte d'un autre joueur s'y trouve parfois. Les mines
    robotisées gardent leur réserve (NBL-D76). Six fois sur dix, les flottes étrangères quittent l'orbite du
    monde robotisé (sinon le blocage IV.7 refuse presque toujours l'émigration).
    """
    state = robotron_attaque.attack_state(rng, seed)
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
    return avec(state, game=f"r6-{seed}", profile=PROFILE, worlds=tuple(worlds[i] for i in order),
                   robots=tuple(sorted(robots)), fleets=tuple(sorted(fleets, key=lambda f: f.id)))


SPENDING = (frozenset(BUILD_ACTIONS) | frozenset(ALL_RESEARCH_ACTIONS) | EMIGRATIONS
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
                                              or o.action in EMIGRATIONS and o.target == target)]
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
    """Lot de `test_robotron_attaque` (toutes familles, ordres de robots et attaques compris) puis émigrations de
    robots ; une fois sur deux, seulement quelques ordres de `test_robotron_attaque` avec les émigrations (sinon le
    lot entier est souvent refusé)."""
    orders = robotron_attaque.attack_orders(rng, state, ident)
    if rng.random() < 0.5:
        orders = tuple(rng.sample(orders, min(len(orders), rng.randint(0, 3))))
    # Identifiants renumérotés : les générateurs enchaînés peuvent en répéter (lot refusé en entier).
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(robot_emigrations(rng, state, ident,
                                                                                              orders)))


def check_turn(stats, state, result, app):
    """Contrôles de `test_robotron_emigration` sur un tour publié : ensemble robotisé et robots selon les évènements
    (constructions, transformations, émigrations, renforts, captures, attaques), monde de départ jamais vidé, points
    des populations tuées et des mondes robotisés, populations de l'Empereur, visibilité."""
    before = {w.id: w for w in state.worlds}
    robots = set(state.robots)
    change = Counter()
    for e in result.events:
        if e.kind == "arrivee_robots_construits":
            change[e.subject] += e.amount
        elif e.kind in {a.value for a in ROBOT_TRANSFORMS}:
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
    # Humains émigrés vers un monde robotisé, recalculés ici indépendamment (1 robot tue 4 humains, 4 humains tuent 1
    # robot ; robots construits compris) (NBL-D236).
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
    attackers = defaultdict(set)  # Plusieurs attaquants d'un même monde (A4, NBL-D201).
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
            stats["points_robotises_incoherents"] += got.get(robotron_robots.MOTIVE) != 20 * sum(w.id in final for w in owned)
        else:
            # −1 par humain tué par ses robots émigrés, publié seulement s'il n'est pas nul (NBL-D219).
            killed = sum(e.amount for e in result.events if e.kind == "populations_tuees" and e.player == p.id)
            stats["motif_a_tort"] += got.get(MOTIVE) != (-killed if killed else None) or robotron_robots.MOTIVE in got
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
        # Des robots émigrés renseignent leur propriétaire sur le monde d'arrivée (NBL-D94).
        stats["arrivee_non_vue"] += any(e.target not in visible for e in result.events
                                        if e.kind == "emigration_robots" and e.player == p.id)
    for ident in final:
        w = world(result, ident)
        stats["monde_robotise_invalide"] += not w.population or w.owner is None


class RulesTests(unittest.TestCase):
        # Lecture alternative écartée (émigration ordinaire, § IV.2 p. 14 : capture d'un monde neutre par le seul
        # émigrant) : 3 robots s'ajouteraient aux 8 humains de N et M le prendrait avec 11 populations.


    def test_reinforcing_an_own_robotized_world(self):
        # Comme l'attaque (§ VI.5.1 p. 32), les robots s'ajoutent, au-delà du plafond (NBL-D76, NBL-D92).
        state = setup(robots=("M0", "N", "P0"), N={"owner": "M", "population": 19, "cap": 20})
        o = emigrate("e", "M", "M0", "N", 7)
        self.assertEqual(deposit(state, "M", o), set())
        result = finish(o, state=state)
        self.assertEqual((world(result, "N").population, world(result, "M0").population), (26, 3))
        self.assertEqual(kinds(result, "renfort_robots"), [("N", "M", None, 7)])
        self.assertEqual(points(result, "M")[MOTIVE], 0)
        self.assertNotIn("croissance", {e.kind for e in result.events if e.subject == "N"})


    def test_replay_and_input_order(self):
        state = setup(WATCH, robots=("E0", "M0", "P0"), E0={"owner": "M", "industries": 5})
        orders = (emigrate("e", "M", "M0", "N", 1), emigrate("f", "M", "E0", "N", 2),
                  emigrate("g", "M", "M0", "E0", 3))
        first = finish(*orders, state=state)
        self.assertEqual(finish(*reversed(orders), state=state), first)
        self.assertEqual(finish(*orders, state=state, draws=seeded_draws(0)), first)


if __name__ == "__main__":
    unittest.main()
