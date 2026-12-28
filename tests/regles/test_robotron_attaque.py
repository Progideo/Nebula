"""Lancer des robots depuis une flotte (NBL-D82 à NBL-D88).

R02 § VI.5 p. 31 (propriété spéciale « la robotisation, l'attaque de robots » ; 2 points par population détruite), §
VI.5.1 pp. 31–32 (« 1 robot tue 4 populations et réciproquement 4 populations tuent 1 robot » ; « la Flotte f
Transforme x/2 VC en Robots » ; s'il reste des robots, le Robotron capture le monde ; contre un monde robotisé, le
plus grand nombre l'emporte et garde la différence, 60 contre 40 : 20 ; les VC destinés aux robots sont détruits en
premier sous le feu), § VII.1.3 p. 39 (agression pour le tir conditionnel), § VII.4 pp. 44–45 (capture avec les
protections, même sous des vaisseaux en guerre ; un monde sans population est neutre et ne se prend qu'avec des
populations ou des robots), § VIII.1 p. 47 (attaques au poids 14, conflits résolus après les déplacements). NBL-D82 à
NBL-D88.
"""

from collections import Counter
from dataclasses import asdict, replace
import unittest

from nebula.partie.known_worlds import robotized
from nebula.partie.report_matches import robots_report_matches
from nebula.regles.orders import COMBAT_ACTIONS, COMPLETE_PROFILE, MOVEMENTS, ROBOT_TRANSFORMS, Action, Order
from nebula.regles.state import Fleet
from tests.aides.parties import avec
from tests.aides import situation_robots_a_construire as robotron_construction
from tests.regles import test_robotron_combat as robotron_combat, test_robotron_robots as robotron_robots
from tests.regles.test_missionnaire_conversion import war


PROFILE = COMPLETE_PROFILE
BASE = COMPLETE_PROFILE
ATTACK = Action.ROBOT_ATTACK
MOTIVE = "populations_detruites"
# Carte de `test_robotron_robots` : M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; J0 et K0 sont
# les mondes humains des Robotrons J et K ; E0 celui de l'Empereur E (10 humains) ; N neutre (8 humains).
STATE = replace(robotron_construction.STATE, game="robotrons-attaque", profile=PROFILE)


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


def fleet(result, ident):
    return next(f for f in result.final.fleets if f.id == ident)


def attack(ident, player, subject, amount):
    return Order(ident, player, ATTACK, subject, None, amount)


def points(result, ident):
    return dict(result.score(ident).motives)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


# --- Tirage : attaques de robots ajoutées aux générateurs de `test_robotron_combat` à `situation_robots_a_construire`


def attack_state(rng, seed):
    """Départ de `construction_state` (`situation_robots_a_construire`), avec des flottes de Robotrons sur des mondes
    de toute sorte.

    Une à trois flottes de plus par Robotron, une fois sur deux en paix, sur un monde humain d'un autre
    joueur, un monde neutre (parfois vidé de sa population), un monde humain propre ou un monde robotisé
    (propre ou d'autrui) ; une sur cinq porte des MP ; quelques enveloppes vides.
    """
    state = robotron_construction.construction_state(rng, seed)
    worlds = list(state.worlds)
    for i, w in enumerate(worlds):
        if w.owner is None and not w.mining_capacity and rng.random() < 0.3:
            worlds[i] = replace(w, population=0, industries=rng.choice((0, 0, rng.randint(1, 5))),
                                vi=rng.choice((0, rng.randint(0, 3))))
    fleets = list(state.fleets)
    robotrons = [p.id for p in state.players if p.role == "robotron"]
    for ident in robotrons:
        for n in range(rng.randint(1, 3)):
            target = rng.choice(worlds)
            vc = rng.randint(1, 25)
            vt = rng.choice((0, 0, 0, rng.randint(1, 3)))
            cargo = rng.randint(1, vc) if rng.random() < 0.2 else 0
            # Sur un monde industriel d'un autre joueur, une flotte en guerre bloque dès l'amorce : en paix
            # le plus souvent, pour que l'attaque y soit jouée.
            foreign_industry = target.industries and target.owner not in (None, ident)
            peaceful = rng.random() < (0.9 if foreign_industry else 0.5)
            fleets.append(Fleet(f"A{ident}{n}", ident, target.id, vc, vt, cargo, peaceful))
    if rng.random() < 0.15:
        target = rng.choice(worlds)
        fleets.append(Fleet("ZZ", rng.choice([p.id for p in state.players]), target.id, 0, 0, 0, False))
    return avec(state, game=f"r5-{seed}", profile=PROFILE, worlds=tuple(worlds),
                   fleets=tuple(sorted(fleets, key=lambda f: f.id)))


def attack_orders(rng, state, ident, orders=None):
    """Lot de `situation_robots_a_construire` (toutes familles, ordres de robots compris) puis attaques de robots du
    même joueur.

    Tirées sans filtre : chaque flotte avec des VC attaque une fois sur deux ; x pair entre 2 et tous ses
    VC, parfois impair, parfois au-delà des VC ; parfois une mise en paix ou un déchargement de MP avant ;
    les autres ordres de la flotte sont le plus souvent retirés (ordre exclusif), pas toujours. Les autres
    classes en déposent aussi parfois (refus attendu).
    """
    out = list(robotron_construction.construction_orders(rng, state, ident) if orders is None else orders)
    robotron = next(p.role for p in state.players if p.id == ident) == "robotron"
    for f in state.fleets:
        if f.owner != ident or not f.vc or rng.random() > (0.5 if robotron else 0.05):
            continue
        if rng.random() < 0.85:
            out = [o for o in out if o.subject != f.id or o.action not in MOVEMENTS | COMBAT_ACTIONS
                   | {Action.FIRE_PROTECTIONS}]
        roll = rng.random()
        if roll < 0.1:
            amount = 2 * rng.randint(1, f.vc) + 1
        elif roll < 0.18:
            amount = 2 * (f.vc + rng.randint(1, 3))
        elif roll < 0.3:
            amount = 2 * f.vc
        else:
            amount = 2 * rng.randint(1, max(1, f.vc // rng.choice((1, 2, 3))))
        if rng.random() < 0.3:
            out.append(Order(f"{ident.lower()}p{len(out) + 1}", ident, Action.SET_PEACE, f.id))
        if f.cargo_mp and rng.random() < 0.3:
            out.append(Order(f"{ident.lower()}d{len(out) + 1}", ident, Action.UNLOAD_MP, f.id))
        out.append(Order(f"{ident.lower()}a{len(out) + 1}", ident, ATTACK, f.id, None, amount))
    rng.shuffle(out)
    return tuple(out)


def check_turn(stats, state, result, app):
    """Contrôles de `test_robotron_attaque` sur un tour publié : mondes robotisés et robots selon les événements,
    points des populations tuées, populations de l'Empereur, visibilité des robots publiés."""
    before = {w.id: w for w in state.worlds}
    robots = set(state.robots)
    change = Counter()
    for e in result.events:
        if e.kind == "arrivee_robots_construits":
            change[e.subject] += e.amount
        elif e.kind in {a.value for a in ROBOT_TRANSFORMS}:
            change[e.subject] -= e.amount
    expected = set(robots)
    for e in result.events:
        if e.kind == "attaque_robots":
            stats["attaques_resolues"] += 1
            stats["robots_lances"] += e.amount
        elif e.kind == "capture_robots":
            expected.add(e.subject)
            stats["captures_par_robots"] += 1
        elif e.kind == "monde_vide_apres_attaque":
            expected.discard(e.subject)
            stats["mondes_vides_apres_attaque"] += 1
        elif e.kind == "populations_tuees":
            stats["populations_tuees"] += e.amount
        elif e.kind == "renfort_robots":
            stats["renforts"] += 1
    # Robotisation d'un monde humain propre au poids 14 (possédé à l'ouverture ou pris par émigration au
    # poids 5) : ni capture ni vide, mais le monde devient robotisé.
    attackers = {e.target: e.player for e in result.events if e.kind == "attaque_robots" and e.amount}
    attacked = set(attackers)
    taken = {e.subject for e in result.events if e.kind == "capture_robots"}
    for ident in attacked - taken - robots:
        w = world(result, ident)
        if w.owner == attackers[ident] and w.id in result.robots:
            expected.add(ident)
            stats["robotisations_propres"] += 1
    stats["ensemble_robotise_incoherent"] += set(result.robots) != expected
    for ident in robots - attacked:
        w = world(result, ident)
        stats["robots_incoherents"] += (w.population, w.owner) != (before[ident].population + change[ident],
                                                                    before[ident].owner)
    roles = {p.id: p.role for p in state.players}
    final = set(result.robots)
    for p in state.players:
        owned = [w for w in result.final.worlds if w.owner == p.id]
        got = points(result, p.id)
        if roles[p.id] == "robotron":
            killed = 2 * sum(e.amount for e in result.events if e.kind == "populations_tuees" and e.player == p.id)
            stats["points_populations_incoherents"] += got.get(MOTIVE) != killed
            stats["points_populations"] += killed
            stats["points_robotises_incoherents"] += got.get(robotron_robots.MOTIVE) != 20 * sum(w.id in final for w in owned)
        else:
            stats["motif_a_tort"] += MOTIVE in got or robotron_robots.MOTIVE in got
        if roles[p.id] == "empereur":
            stats["populations_incoherentes"] += got["populations"] != sum(
                w.population for w in owned if w.id not in final) // 10
        report = app.report("c-" + p.id)
        knowledge = report.knowledge
        stats["visibilite_incoherente"] += not robots_report_matches(knowledge, result.robots)
        published = repr(asdict(report))
        if roles[p.id] != "robotron" and MOTIVE in published:
            stats["fuite"] += 1
        for w in knowledge.worlds:
            if w.seen_turn == knowledge.turn and w.details is not None and robotized(w.details):
                stats["robots_publies_hors_population"] += w.details.robots != w.details.population
        visible = {w.id for w in knowledge.worlds if w.seen_turn == knowledge.turn and w.details is not None}
        stats["captures_publiees_hors_vue"] += any(c not in visible for c in report.captures)
    for ident in final:
        w = world(result, ident)
        stats["monde_robotise_invalide"] += not w.population or w.owner is None


class RulesTests(unittest.TestCase):
        # Lecture alternative écartée (4 populations tuent un robot à l'arrondi supérieur) : 37 populations
        # tueraient 10 robots, E0 deviendrait vide et neutre au lieu d'être pris avec 1 robot.


    def test_empty_neutral_world_is_taken_by_the_robots(self):
        # § VII.4 p. 44 : un monde sans population « ne peut être capturé sans ajout de populations ou de
        # robots » : les robots lancés suffisent (NBL-D83). Lecture alternative : aucune capture.
        state = setup(war("FM", "M", "N", 3), N={"population": 0, "vi": 1})
        result = finish(attack("a", "M", "FM", 4), state=state)
        self.assertEqual((world(result, "N").owner, world(result, "N").population, world(result, "N").vi),
                         ("M", 4, 1))
        self.assertEqual(points(result, "M")[MOTIVE], 0)
        self.assertIn("N", result.robots)


    def test_own_human_world_that_holds_stays_human(self):
        # « Si ce sont les populations qui restent, il ne se passe rien » (§ VI.5.1 p. 32). 4 robots contre 30 humains
        # de J0 : 16 humains tués, 4 robots détruits ; 14 humains restent, et croissent comme des humains à la mise au
        # point (+2).
        state = setup(war("FJ", "J", "J0", 6), J0={"industries": 3, "population": 30, "cap": 30})
        result = finish(attack("a", "J", "FJ", 4), state=state)
        j0 = world(result, "J0")
        self.assertEqual((j0.owner, j0.population), ("J", 16))
        self.assertEqual([e.amount for e in result.events if e.kind == "croissance" and e.subject == "J0"], [2])
        self.assertNotIn("J0", result.robots)
        self.assertEqual(points(result, "J")[MOTIVE], 32)
        self.assertEqual(points(result, "J").get("mondes_robotises", 0), 0)


    def test_fire_destroys_the_robot_vc_first(self):
        # § VI.5.1 p. 32 : les VC qui devaient se transformer sont détruits en premier. FE (Empereur, en
        # guerre) tire sur FM qui attaque E0 avec 10 robots (5 VC sur 8).
        state = setup(war("FM", "M", "E0", 8), war("FE", "E", "E0", 6))
        fire = Order("f", "E", Action.FIRE, "FE", "FM")
        alone = finish(attack("a", "M", "FM", 10), state=state)
        hit = finish(attack("a", "M", "FM", 10), fire, state=state)
        lost = robotron_combat.lost(hit, "FM").get("perte_vc_combat", 0)
        self.assertGreater(lost, 0)
        launched = kinds(hit, "attaque_robots")[0][3]
        self.assertEqual(launched, 2 * max(0, 5 - lost))
        self.assertEqual(fleet(hit, "FM").vc, 8 - max(5, lost))
        self.assertEqual(kinds(alone, "attaque_robots")[0][3], 10)

    def test_attack_triggers_conditional_fire(self):
        # § VII.1.3 p. 39 : l'attaque de robots est une agression. Sans elle, FE ne tire pas.
        state = setup(war("FM", "M", "E0", 8), war("FE", "E", "E0", 6))
        guard = Order("c", "E", Action.CONDITIONAL_FIRE, "FE", "FM")
        quiet = finish(guard, state=state)
        self.assertEqual(robotron_combat.lost(quiet, "FM"), {})
        fired = finish(guard, attack("a", "M", "FM", 4), state=state)
        self.assertIn("perte_vc_combat", robotron_combat.lost(fired, "FM"))


    def test_replay_and_input_order(self):
        state = setup(war("FM", "M", "E0", 6), war("GM", "M", "E0", 2), war("FK", "K", "P0", 9))
        orders = (attack("a", "M", "FM", 4), attack("b", "M", "GM", 2), attack("c", "K", "FK", 12))
        first = finish(*orders, state=state)
        self.assertEqual(finish(*reversed(orders), state=state), first)
        self.assertEqual(finish(*orders, state=state), first)


class GuardTests(unittest.TestCase):
    def test_twin_without_the_lot_keeps_the_rules_before_p3(self):
        # J0, monde industriel d'E, porte FV, enveloppe d'E en paix, et F1 (6 VC de J) (NBL-D105). Avant P3, la base
        # levait sans le lot (enveloppe et plusieurs camps) et excusait le lot ; le jumeau sans le lot garde cette
        # lecture, sinon « SET_PEACE F3 », que main acceptait, serait refusé.
        for j_peace in (True, False):
            with self.subTest(j_peace=j_peace):
                state = setup(Fleet("F3", "E", "J0", 10, 1, 0, False), Fleet("F7", "E", "J0", 0, 0, 0, True),
                              Fleet("F1", "J", "J0", 6, 0, 0, j_peace),
                              J0={"owner": "E", "population": 2, "cap": 3, "industries": 3})
                lot = (Order("e0", "E", Action.SET_PEACE, "F3"),)
                self.assertEqual(robotron_combat.deposit(state, "E", *lot), set())
                self.assertEqual({robotron_combat.chain(state, lot, seed, 3) for seed in range(5)}, {None})

    def test_blockade(self):
        # Sur un monde industriel exposé au blocage IV.7 (flotte étrangère publiée, ou flotte propre en guerre sur le
        # monde d'un autre), la population change au poids 14 : la base levait (NBL-D88). Depuis NBL-D103, elle reprend
        # le relevé ; la garde ne refuse plus.
        industrial = setup(war("FM", "M", "E0", 6), E0={"industries": 5})
        o = attack("a", "M", "FM", 4)
        self.assertIsNone(refusal(industrial, o))
        self.assertEqual(deposit(industrial, "M", o), set())
        # En paix, la flotte ne bloque pas : l'attaque passe.
        calm = setup(war("FM", "M", "E0", 6, peaceful=True), E0={"industries": 5})
        self.assertIsNone(refusal(calm, o))
        self.assertEqual(deposit(calm, "M", o), set())
        # Une flotte étrangère publiée, même en paix, peut bloquer après la prise : relevé repris.
        watched = setup(war("FM", "M", "E0", 6, peaceful=True), war("FJ", "J", "E0", 1, peaceful=True),
                        E0={"industries": 5})
        self.assertEqual(deposit(watched, "M", o), set())

    def test_envelopes(self):
        state = setup(war("FM", "M", "E0", 6), Fleet("FE", "E", "E0", 0, 0, 0, False))
        o = attack("a", "M", "FM", 4)
        # Quelle que soit l'issue (monde robotisé, humains restants, monde vidé), la base attribue l'enveloppe FE selon
        # NBL-D15 ; la garde accepte, le lot et les tours suivants se résolvent (NBL-D105).
        self.assertEqual(deposit(state, "M", o), set())
        self.assertEqual({robotron_combat.chain(state, (o,), seed, 3) for seed in range(20)}, {None})


if __name__ == "__main__":
    unittest.main()
