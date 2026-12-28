"""Cinquième lot du Robotron : profil `robotron-attaque/1`, attaque de robots « F_f T x R ».

R02 § VI.5 p. 31 (propriété spéciale « la robotisation, l'attaque de robots » ; 2 points par population
détruite), § VI.5.1 pp. 31–32 (« 1 robot tue 4 populations et réciproquement 4 populations tuent 1
robot » ; « la Flotte f Transforme x/2 VC en Robots » ; s'il reste des robots, le Robotron capture le
monde ; contre un monde robotisé, le plus grand nombre l'emporte et garde la différence, 60 contre 40 :
20 ; les VC destinés aux robots sont détruits en premier sous le feu), § VII.1.3 p. 39 (agression pour
le tir conditionnel), § VII.4 pp. 44–45 (capture avec les protections, même sous des vaisseaux en
guerre ; un monde sans population est neutre et ne se prend qu'avec des populations ou des robots),
§ VIII.1 p. 47 (attaques au poids 14, conflits résolus après les déplacements). NBL-D82 à NBL-D88. Base
`robotron-construction/1` (NBL-D77 à NBL-D81).
"""

from collections import Counter
from dataclasses import asdict, replace
from datetime import timedelta
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula.coloniser import (
    ROBOT_ACTIONS, ROBOTRON_ATTACK_PROFILE, ROBOTRON_CONSTRUCTION_PROFILE, Action, Fleet, InvalidTurn, MiningWorld,
    Order, Profile, UnsupportedScenario, action_supported, resolve_turn,
)
from nebula.knowledge import preview, robotized, robots_report_matches
from nebula.turns import TurnFlowError
import parite_fuzz
import test_robotron_combat as r2
import test_robotron_robots as r3
import test_robotron_construction as r4
from test_missionnaire_conversion import seeded_draws, war
from test_turns import H, TICK


PROFILE = ROBOTRON_ATTACK_PROFILE
BASE = ROBOTRON_CONSTRUCTION_PROFILE
ATTACK = Action.ROBOT_ATTACK
MOTIVE = "populations_detruites"
# Carte de R3 : M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; J0 et K0 sont les
# mondes humains des Robotrons J et K ; E0 celui de l'Empereur E (10 humains) ; N neutre (8 humains).
STATE = replace(r4.STATE, game="robotrons-attaque", profile=PROFILE)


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


def fleet(result, ident):
    return next(f for f in result.final.fleets if f.id == ident)


def attack(ident, player, subject, amount):
    return Order(ident, player, ATTACK, subject, None, amount)


def points(result, ident):
    return dict(result.score(ident).motives)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


# --- Tirage : attaques de robots ajoutées aux générateurs de R2 à R4 --------------------------------


def attack_state(rng, seed):
    """Départ de `construction_state` (R4), avec des flottes de Robotrons sur des mondes de toute sorte.

    Une à trois flottes de plus par Robotron, une fois sur deux en paix, sur un monde humain d'un autre
    joueur, un monde neutre (parfois vidé de sa population), un monde humain propre ou un monde robotisé
    (propre ou d'autrui) ; une sur cinq porte des MP ; quelques enveloppes vides.
    """
    state = r4.construction_state(rng, seed)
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
    return replace(state, game=f"r5-{seed}", profile=PROFILE, worlds=tuple(worlds),
                   fleets=tuple(sorted(fleets, key=lambda f: f.id)))


def attack_orders(rng, state, ident, orders=None):
    """Lot de R4 (toutes familles, ordres de robots compris) puis attaques de robots du même joueur.

    Tirées sans filtre : chaque flotte avec des VC attaque une fois sur deux ; x pair entre 2 et tous ses
    VC, parfois impair, parfois au-delà des VC ; parfois une mise en paix ou un déchargement de MP avant ;
    les autres ordres de la flotte sont le plus souvent retirés (ordre exclusif), pas toujours. Les autres
    classes en déposent aussi parfois (refus attendu).
    """
    out = list(r4.construction_orders(rng, state, ident) if orders is None else orders)
    robotron = next(p.role for p in state.players if p.id == ident) == "robotron"
    for f in state.fleets:
        if f.owner != ident or not f.vc or rng.random() > (0.5 if robotron else 0.05):
            continue
        if rng.random() < 0.85:
            out = [o for o in out if o.subject != f.id or o.action not in engine.MOVEMENTS | engine.COMBAT_ACTIONS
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
    """Contrôles de R5 sur un tour publié : mondes robotisés et robots selon les événements, points des
    populations tuées, populations de l'Empereur, visibilité des robots publiés."""
    before = {w.id: w for w in state.worlds}
    robots = set(state.robots)
    change = Counter()
    for e in result.events:
        if e.kind == "arrivee_robots_construits":
            change[e.subject] += e.amount
        elif e.kind in {a.value for a in engine.ROBOT_TRANSFORMS}:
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
            stats["points_robotises_incoherents"] += got.get(r3.MOTIVE) != 20 * sum(w.id in final for w in owned)
        else:
            stats["motif_a_tort"] += MOTIVE in got or r3.MOTIVE in got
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


class ProfileTests(unittest.TestCase):
    def test_profile_is_r4_plus_the_robot_attack(self):
        self.assertEqual(r2.enabled(PROFILE), r2.enabled(BASE) | {"robotron_attack_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)} | {ATTACK})
        for action in (Action.DROP_BOMB, Action.PLUNDER_WORLD):
            self.assertFalse(action_supported(PROFILE, action))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n not in ("COMPLETE_PROFILE", "CRUEL_PROFILE")] + [Profile()]
        self.assertGreater(len(profiles), 92)
        for profile in profiles:
            # Les lots R6 (`robotron-emigration/1`) et R7 (`robotron-bombe/1`) prolongent la chaîne,
            # avec le lot C1 (`cargaison-populations/1`).
            if profile not in (PROFILE, engine.ROBOTRON_EMIGRATION_PROFILE, engine.ROBOTRON_BOMB_PROFILE,
                               engine.POPULATION_CARGO_PROFILE, engine.POPULATION_RIGHTS_PROFILE,
                               engine.POPULATION_CAPTURE_PROFILE, engine.ROBOT_CARGO_PROFILE, engine.WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.robotron_attack_supported(profile))
                    self.assertFalse(action_supported(profile, ATTACK))
        self.assertTrue(engine.robotron_construction_supported(PROFILE))
        self.assertNotIn("robotron_attack_supported", r2.enabled(BASE))

    def test_attack_is_refused_in_r4(self):
        state = replace(setup(war("FM", "M", "E0", 4)), profile=BASE)
        o = attack("a", "M", "FM", 4)
        self.assertEqual(refusal(state, o), "ordre_hors_tranche")
        self.assertIn("ordre_hors_tranche", deposit(state, "M", o))


class RulesTests(unittest.TestCase):
    def test_exchange_and_rounding(self):
        # NBL-D82 : 1 robot tue 4 populations, 4 populations tuent 1 robot, à l'arrondi inférieur.
        cases = ((37, 1, 37, "M"), (45, 0, 40, "E"), (40, 0, 40, None), (41, 0, 40, "E"), (3, 10, 3, "M"))
        for population, robots, killed, owner in cases:
            with self.subTest(population=population):
                # Flotte en paix : sinon, sur E0 resté humain, la capture ordinaire la donnerait à M.
                state = setup(war("FM", "M", "E0", 6, peaceful=True), E0={"population": population, "cap": 50})
                result = finish(attack("a", "M", "FM", 10), state=state)
                e0 = world(result, "E0")
                self.assertEqual(e0.owner, owner)
                expected_population = robots if owner == "M" else population - killed
                self.assertEqual(e0.population, expected_population)
                self.assertEqual("E0" in result.robots, owner == "M")
                self.assertEqual(points(result, "M")[MOTIVE], 2 * killed)
                self.assertEqual(deposit(state, "M", attack("a", "M", "FM", 10)), set())
        # Lecture alternative écartée (4 populations tuent un robot à l'arrondi supérieur) : 37 populations
        # tueraient 10 robots, E0 deviendrait vide et neutre au lieu d'être pris avec 1 robot.

    def test_capture_with_protections_under_war_fleets(self):
        # § VII.4 p. 44 : « avec ses protections ... même si d'autres joueurs ont des vaisseaux en guerre ».
        state = setup(war("FM", "M", "E0", 10), war("FE", "E", "E0", 3), war("FJ", "J", "E0", 2),
                      E0={"vi": 2, "vp": 1})
        result = finish(attack("a", "M", "FM", 6), state=state)
        e0 = world(result, "E0")
        self.assertEqual((e0.owner, e0.population, e0.vi, e0.vp), ("M", 4, 2, 1))
        self.assertIn(("E0", "M", "E", None), kinds(result, "capture_robots"))
        self.assertEqual(fleet(result, "FM").vc, 7)
        self.assertEqual(points(result, "M")[r3.MOTIVE], 40)
        # Au tour suivant, aucune capture ordinaire ne le reprend (NBL-D76), sans ordre.
        nxt = r2.following(state, result, "v5")
        self.assertEqual(world(finish(state=nxt), "E0").owner, "M")

    def test_empty_neutral_world_is_taken_by_the_robots(self):
        # § VII.4 p. 44 : un monde sans population « ne peut être capturé sans ajout de populations ou de
        # robots » : les robots lancés suffisent (NBL-D83). Lecture alternative : aucune capture.
        state = setup(war("FM", "M", "N", 3), N={"population": 0, "vi": 1})
        result = finish(attack("a", "M", "FM", 4), state=state)
        self.assertEqual((world(result, "N").owner, world(result, "N").population, world(result, "N").vi),
                         ("M", 4, 1))
        self.assertEqual(points(result, "M")[MOTIVE], 0)
        self.assertIn("N", result.robots)

    def test_own_human_world_is_robotized(self):
        # § III.1.5 p. 7 : robotiser un monde suppose d'avoir détruit ses humains ; l'attaque sur son propre
        # monde le fait (NBL-D83), au prix de ses populations, qui rapportent leurs 2 points (NBL-D84).
        state = setup(war("FJ", "J", "J0", 6), J0={"industries": 3})
        result = finish(attack("a", "J", "FJ", 6), state=state)
        j0 = world(result, "J0")
        self.assertEqual((j0.owner, j0.population), ("J", 4))
        self.assertIn("J0", result.robots)
        self.assertEqual(points(result, "J")[MOTIVE], 20)
        self.assertEqual(kinds(result, "capture_robots"), [])
        # Au tour suivant, J0 est robotisé : construction de robots admise, pas de croissance.
        nxt = r2.following(state, result, "v5")
        self.assertEqual(world(finish(Order("b", "J", Action.BUILD_ROBOTS, "J0", None, 2), state=nxt),
                               "J0").population, 6)

    def test_own_human_world_that_holds_stays_human(self):
        # Revue de R5 : « Si ce sont les populations qui restent, il ne se passe rien » (§ VI.5.1 p. 32).
        # 4 robots contre 30 humains de J0 : 16 humains tués, 4 robots détruits ; 14 humains restent, et
        # croissent comme des humains à la mise au point (+2).
        state = setup(war("FJ", "J", "J0", 6), J0={"industries": 3, "population": 30, "cap": 30})
        result = finish(attack("a", "J", "FJ", 4), state=state)
        j0 = world(result, "J0")
        self.assertEqual((j0.owner, j0.population), ("J", 16))
        self.assertEqual([e.amount for e in result.events if e.kind == "croissance" and e.subject == "J0"], [2])
        self.assertNotIn("J0", result.robots)
        self.assertEqual(points(result, "J")[MOTIVE], 32)
        self.assertEqual(points(result, "J").get("mondes_robotises", 0), 0)

    def test_reinforcing_an_own_robotized_world(self):
        # § VI.5.1 p. 32 : « augmenter le nombre de robots qu'il possède sur un monde ».
        state = setup(war("FM", "M", "M0", 5))
        result = finish(attack("a", "M", "FM", 8), state=state)
        self.assertEqual(world(result, "M0").population, 18)
        self.assertEqual(points(result, "M")[MOTIVE], 0)

    def test_robotized_world_of_another_player(self):
        # § VI.5.1 p. 32 : le plus grand nombre l'emporte et garde la différence (60 contre 40 : 20) ;
        # égalité : monde vide et neutre (A4). Robots détruits : aucun point (NBL-D84).
        for amount, owner, population in ((12, "M", 2), (8, "P", 2), (10, None, 0)):
            with self.subTest(amount=amount):
                state = setup(war("FM", "M", "P0", 7))
                result = finish(attack("a", "M", "FM", amount), state=state)
                p0 = world(result, "P0")
                self.assertEqual((p0.owner, p0.population), (owner, population))
                self.assertEqual("P0" in result.robots, owner is not None)
                self.assertEqual(points(result, "M")[MOTIVE], 0)

    def test_fire_destroys_the_robot_vc_first(self):
        # § VI.5.1 p. 32 : les VC qui devaient se transformer sont détruits en premier. FE (Empereur, en
        # guerre) tire sur FM qui attaque E0 avec 10 robots (5 VC sur 8).
        state = setup(war("FM", "M", "E0", 8), war("FE", "E", "E0", 6))
        fire = Order("f", "E", Action.FIRE, "FE", "FM")
        alone = finish(attack("a", "M", "FM", 10), state=state)
        hit = finish(attack("a", "M", "FM", 10), fire, state=state)
        lost = r2.lost(hit, "FM").get("perte_vc_combat", 0)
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
        self.assertEqual(r2.lost(quiet, "FM"), {})
        fired = finish(guard, attack("a", "M", "FM", 4), state=state)
        self.assertIn("perte_vc_combat", r2.lost(fired, "FM"))

    def test_several_fleets_of_one_player_add_up(self):
        state = setup(war("FM", "M", "E0", 3), war("GM", "M", "E0", 3))
        result = finish(attack("a", "M", "FM", 2), attack("b", "M", "GM", 2), state=state)
        self.assertEqual((world(result, "E0").owner, world(result, "E0").population), ("M", 2))

    def test_rule_refusals(self):
        state = setup(war("FM", "M", "E0", 3), war("FE", "E", "J0", 3), war("FC", "M", "N", 3, ),
                      war("FJ", "J", "E0", 3))
        cargo = replace(state, fleets=tuple(replace(f, vt=1, cargo_mp=1) if f.id == "FM" else f
                                            for f in state.fleets))
        mine = r2.as_mine(state, "E0")
        cases = (
            (state, attack("a", "M", "FM", 3), "robots_quantite_non_multiple"),
            (state, attack("a", "M", "FM", 8), "vc_d_attaque_insuffisants"),
            (state, attack("a", "M", "FM", 6), "attaque_robots_flotte_videe_hors_tranche"),
            (state, attack("a", "E", "FE", 2), "attaque_robots_reservee_au_robotron"),
            (state, attack("a", "M", "FE", 2), ("attaque_robots_flotte_invalide",
                                                "attaque_robots_flotte_ou_orbite_non_autorisee")),
            (cargo, attack("a", "M", "FM", 2), "attaque_robots_cargaison_hors_tranche"),
            (mine, attack("a", "M", "FM", 2), "attaque_robots_mine_hors_tranche"),
        )
        for snapshot, o, code in cases:
            code, shown = code if isinstance(code, tuple) else (code, code)
            with self.subTest(code=code):
                self.assertEqual(refusal(snapshot, o), code)
                self.assertIn(shown, deposit(snapshot, o.player, o))
        # Deux joueurs sur un même monde : connu seulement à la résolution (NBL-D86) ; conflit A4 depuis le lot I
        # (NBL-D201), au lieu de `attaques_robots_concurrentes_hors_tranche`.
        both = (attack("a", "M", "FM", 2), attack("b", "J", "FJ", 2))
        self.assertIsNone(refusal(state, *both))
        self.assertEqual(deposit(state, "M", both[0]), set())
        # Ordre exclusif : ni tir ni déplacement de la même flotte.
        self.assertEqual(refusal(state, attack("a", "M", "FM", 2), Order("m", "M", Action.MOVE, "FM", "N")),
                         "ordres_exclusifs")

    def test_points_and_growth(self):
        # NBL-D84 : 2 points par population humaine tuée ; NBL-D74 : 20 par monde robotisé possédé ;
        # NBL-D72 : un monde robotisé ne croît pas ; l'Empereur ne compte plus ses humains morts.
        state = setup(war("FM", "M", "E0", 6), E0={"population": 9})
        result = finish(attack("a", "M", "FM", 4), state=state)
        self.assertEqual(points(result, "M"), {"vaisseaux_detruits": 0, r3.MOTIVE: 40, MOTIVE: 18})
        self.assertEqual(points(result, "E")["populations"], 0)
        nxt = r2.following(state, result, "v5")
        self.assertEqual(world(finish(state=nxt), "E0").population, 2)
        self.assertEqual(points(finish(state=nxt), "M")[MOTIVE], 0)

    def test_replay_and_input_order(self):
        state = setup(war("FM", "M", "E0", 6), war("GM", "M", "E0", 2), war("FK", "K", "P0", 9))
        orders = (attack("a", "M", "FM", 4), attack("b", "M", "GM", 2), attack("c", "K", "FK", 12))
        first = finish(*orders, state=state)
        self.assertEqual(finish(*reversed(orders), state=state), first)
        self.assertEqual(finish(*orders, state=state), first)


class GuardTests(unittest.TestCase):
    def test_twin_without_the_lot_keeps_the_rules_before_p3(self):
        # NBL-D105 : J0, monde industriel d'E, porte FV, enveloppe d'E en paix, et F1 (6 VC de J). Avant
        # P3, la base levait sans le lot (enveloppe et plusieurs camps) et excusait le lot ; le jumeau sans
        # le lot garde cette lecture, sinon « SET_PEACE F3 », que main acceptait, serait refusé.
        for j_peace in (True, False):
            with self.subTest(j_peace=j_peace):
                state = setup(Fleet("F3", "E", "J0", 10, 1, 0, False), Fleet("F7", "E", "J0", 0, 0, 0, True),
                              Fleet("F1", "J", "J0", 6, 0, 0, j_peace),
                              J0={"owner": "E", "population": 2, "cap": 3, "industries": 3})
                lot = (Order("e0", "E", Action.SET_PEACE, "F3"),)
                self.assertEqual(r2.deposit(state, "E", *lot), set())
                self.assertEqual({r2.chain(state, lot, seed, 3) for seed in range(5)}, {None})

    def test_blockade(self):
        # NBL-D88 : sur un monde industriel exposé au blocage IV.7 (flotte étrangère publiée, ou flotte
        # propre en guerre sur le monde d'un autre), la population change au poids 14 : la base levait.
        # Depuis NBL-D103 (lot P2), elle reprend le relevé ; la garde ne refuse plus.
        import parite_fuzz
        industrial = setup(war("FM", "M", "E0", 6), E0={"industries": 5})
        o = attack("a", "M", "FM", 4)
        with parite_fuzz.before_p2(PROFILE):
            self.assertEqual(refusal(industrial, o), "blocage_industriel_variable_hors_tranche")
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
        with parite_fuzz.before_p3(PROFILE):
            self.assertIn("capture_en_orbite_hors_tranche", deposit(state, "M", o))
        # NBL-D105 (lot P3) : quelle que soit l'issue (monde robotisé, humains restants, monde vidé), la
        # base attribue l'enveloppe FE selon D15 ; la garde accepte, le lot et les tours suivants se résolvent.
        self.assertEqual(deposit(state, "M", o), set())
        self.assertEqual({r2.chain(state, (o,), seed, 3) for seed in range(20)}, {None})

    def test_vc_floor_counts_own_orders(self):
        # VC du poids 14 : publiés, plus constructions et VC transformés ou reçus, moins sondages et retraits.
        state = setup(war("FM", "M", "M0", 2), war("GM", "M", "M0", 4), M0={"industries": 5, "population": 20})
        self.assertIn("vc_d_attaque_insuffisants", deposit(state, "M", attack("a", "M", "FM", 6)))
        give = Order("t", "M", Action.TRANSFER_VC, "GM", "FM", 3)
        self.assertEqual(deposit(state, "M", attack("a", "M", "FM", 6), give), set())
        self.assertEqual(deposit(state, "M", attack("a", "M", "FM", 6),
                                 Order("r", "M", Action.ROBOTS_TO_VC, "M0", "FM", 4)), set())
        probe = Order("s", "M", Action.PROBE_VC, "FM", "E0")
        self.assertIn("attaque_robots_flotte_videe_hors_tranche", deposit(state, "M", attack("a", "M", "FM", 2),
                                                                           probe))
        self.assertEqual(refusal(state, attack("a", "M", "FM", 2), probe),
                         "attaque_robots_flotte_videe_hors_tranche")

    def test_cargo_and_loading(self):
        state = setup(war("FJ", "J", "J0", 4), J0={"mp": 10})
        load = Order("l", "J", Action.LOAD_MP, "FJ", None, 2)
        self.assertIn("attaque_robots_cargaison_hors_tranche", deposit(state, "J", attack("a", "J", "FJ", 2), load))


class VisibilityTests(unittest.TestCase):
    def test_who_learns_the_attack(self):
        # NBL-D87 : comme une capture ordinaire, la prise et les robots se voient avec la population, à qui
        # voit le monde à la fin du tour ; les points restent privés.
        state = setup(war("FM", "M", "E0", 6), war("FJ", "J", "E0", 1, peaceful=True), war("FE", "E", "J0", 1))
        result = finish(attack("a", "M", "FM", 4), state=state)
        for ident in ("M", "J"):
            report = r3.report_of(state, result, ident)
            seen = {w.id: w for w in report.knowledge.worlds}["E0"]
            self.assertTrue(robotized(seen.details))
            self.assertEqual(seen.details.robots, 2)
            self.assertIn("E0", report.captures)
        e = r3.report_of(state, result, "E")
        self.assertNotIn("E0", {w.id for w in e.knowledge.worlds if w.seen_turn == result.turn and w.details})
        self.assertNotIn("E0", e.captures)
        for ident in ("E", "J"):
            published = repr(asdict(r3.report_of(state, result, ident)))
            self.assertNotIn("populations_tuees", published)
            self.assertNotIn("attaque_robots", published)
        self.assertNotIn(MOTIVE, repr(asdict(r3.report_of(state, result, "E"))))
        self.assertEqual(points(result, "J")[MOTIVE], 0)
        self.assertIn(MOTIVE, repr(asdict(r3.report_of(state, result, "M"))))

    def test_emigration_towards_a_world_seen_robotized_earlier(self):
        # NBL-D87 : l'ensemble robotisé varie ; seule l'observation fraîche refuse au dépôt.
        from nebula.knowledge import validate
        state = setup(war("FE", "E", "P0", 1))
        published = r2.view("E", state)
        emigrate = r3.emigrate("x", "E", "E0", "P0", 2)
        fresh = validate(published.knowledge, PROFILE, (emigrate,))
        self.assertIn("emigration_vers_monde_robotise_hors_tranche", {d.code for d in fresh.diagnostics})
        stale = replace(published.knowledge, worlds=tuple(
            replace(w, seen_turn=w.seen_turn - 1) if w.id == "P0" else w for w in published.knowledge.worlds))
        old = validate(stale, PROFILE, (emigrate,))
        # Revue de R5 : le refus reste prudent sur une observation ancienne (sinon le tour entier s'arrête
        # dans le cas le plus probable, où le monde est encore robotisé).
        self.assertEqual({(d.severity, d.code) for d in old.diagnostics if "robot" in d.code},
                         {("erreur", "emigration_vers_monde_robotise_hors_tranche")})
        self.assertIn("emigration_vers_monde_robotise_hors_tranche",
                      {d.code for d in validate(stale, BASE, (emigrate,)).diagnostics})


class DraftTests(unittest.TestCase):
    def test_attack_choices_and_forms(self):
        from nebula._draft_html import _CONDITIONS, _DIAGNOSTICS, _form, _label
        from nebula._draft_web import _order
        from nebula.drafts import Draft, DraftUnavailable, choices
        state = setup(war("FM", "M", "E0", 3), war("GM", "M", "E0", 0), war("FJ", "J", "E0", 2))
        view = r2.view("M", state).knowledge
        offered = [c for c in choices(view, "E0", PROFILE, own_role="robotron") if c.action is ATTACK]
        self.assertEqual([c.subject for c in offered], ["FM"])
        self.assertFalse([c for c in choices(view, "E0", BASE, own_role="robotron") if c.action is ATTACK])
        self.assertFalse([c for c in choices(view, "E0", PROFILE, own_role="empereur") if c.action is ATTACK])
        mine = r2.view("M", r2.as_mine(state, "E0")).knowledge
        self.assertFalse([c for c in choices(mine, "E0", PROFILE, own_role="robotron") if c.action is ATTACK])
        page = _form("/ordres", view, PROFILE, Draft(1, (), None, "jeton", 1), offered[0], None)
        self.assertIn("Nombre de robots", page)
        self.assertIn('step="2"', page)
        self.assertIn("Deux robots par VC", page)
        self.assertEqual(_label(view, attack("a", "M", "FM", 4)),
                         "Lancer une attaque de robots · flotte FM sur E0 · 4 robots")
        effects = {e.order: e.conditions for e in preview(view, PROFILE, (attack("a", "M", "FM", 4),)).conditional}
        for condition in effects["a"]:
            self.assertIn(condition, _CONDITIONS)
        for code in ("vc_d_attaque_insuffisants", "attaque_robots_mine_hors_tranche",
                     "attaque_robots_reservee_au_robotron"):
            self.assertIn(code, _DIAGNOSTICS)
        values = {"action": ATTACK.value, "sujet": "FM", "quantite": "4"}
        self.assertEqual(_order(view, PROFILE, values, (), (), None, False, "robotron"),
                         Order("en-attente", "M", ATTACK, "FM", None, 4))
        with self.assertRaises(DraftUnavailable):
            _order(view, PROFILE, values, (), (), None, False, None)


class FlowTests(unittest.TestCase):
    def test_checkpoint_and_next_turn(self):
        state = setup(war("FM", "M", "E0", 6))
        now = [H - TICK]
        app = r2.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-m", 4, (attack("a", "M", "FM", 4),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual(result.robots, ("E0", "M0", "P0"))
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        nxt = r2.following(state, result, "v5")
        self.assertEqual(nxt.robots, ("E0", "M0", "P0"))
        with self.assertRaisesRegex(TurnFlowError, "robots_differents_du_resultat"):
            restored.open(replace(nxt, robots=("M0", "P0")), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))
        report = restored.report("compte-m")
        e0 = next(w for w in report.knowledge.worlds if w.id == "E0")
        self.assertEqual(e0.details.robots, 2)
        self.assertEqual(restored.player_turn("compte-m").own_role, "robotron")


class FuzzTests(unittest.TestCase):
    """NBL-D70 étendue à l'attaque de robots (NBL-D88) : générateurs de R2 à R4 avec attaques de robots.

    Échantillon de la suite : recette, graine 1, 60 parties (chaque lot accepté rejoué seul puis trois tours
    sans ordre) ; mi-partie, graine 12, 3 parties. Les mesures de `docs/archives/robotron.md` jouent plus loin.
    """

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, stopped, deposits, actions = r2.run_fuzz(
            1, 60, make_state=attack_state, check=check_turn, make_orders=attack_orders, idle=3)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {})
        self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
        hidden = r2.HIDDEN | {"emigration_vers_monde_robotise_hors_tranche", "attaques_robots_concurrentes_hors_tranche",
                              "attaque_robots_flotte_videe_hors_tranche"}
        self.assertTrue(all(code in hidden for code in combined), combined)
        for key in ("points_incoherents", "fuite", "rejeu_different", "robots_incoherents",
                    "ensemble_robotise_incoherent", "points_populations_incoherents", "points_robotises_incoherents",
                    "motif_a_tort", "populations_incoherentes", "visibilite_incoherente",
                    "robots_publies_hors_population", "captures_publiees_hors_vue", "monde_robotise_invalide"):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_acceptes", "attaques_resolues", "captures_par_robots", "populations_tuees",
                    "tours_sans_ordres_resolus"):
            self.assertGreater(stats[key], 0, (key, stats))
        self.assertGreater(actions[ATTACK.name]["acceptes"], 0)
        for code in ("robots_quantite_non_multiple", "vc_d_attaque_insuffisants",
                     "attaque_robots_reservee_au_robotron"):
            self.assertGreater(deposits[code], 0, code)

    def test_mid_game_sample(self):
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(12, 3, attack=True)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {}, samples[:1])
        self.assertGreater(stats["lots_acceptes"], 20, stats)
        for key in ("ensemble_robotise_incoherent", "points_populations_incoherents", "populations_incoherentes",
                    "visibilite_incoherente", "rejeu_different"):
            self.assertEqual(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
