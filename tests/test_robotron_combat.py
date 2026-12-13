"""Deuxième lot du Robotron : profil `robotron-combat/1`.

R02 § VI.5 p. 31 (« 2 points par vaisseau détruit »), § VII.1.1 p. 36 (cibles d'un
tir : flottes, « vaisseaux de protection »), § VII.1.2 pp. 36–38 (résolution
d'un tir), § III.5.1 (VI et VP ont les caractéristiques d'un VC), § IV.5 p. 20
(industries du Robotron : 5 UP, 6 VI), § VII.3.4 p. 43 (flottes en paix),
§ VII.4 pp. 44–45 (capture), § IV.7 pp. 21–22 (blocage), § VIII.1 pp. 46–47.
NBL-D11, NBL-D60, NBL-D67, NBL-D68 à NBL-D70. Base `mines-conventions/1`.
"""

from collections import Counter
from dataclasses import asdict, fields, replace
from datetime import timedelta
import random
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula._combat_guard import combat_guard
from nebula._combat_turn import attack_power, fire_may_deplete, split_grouped_loss
from nebula._industry_turn import INDUSTRY_COST_ROLES
from nebula._jihad_turn import jihad_fire_may_deplete
from nebula._report_html import _MOTIVES, _report
from nebula.coloniser import (
    MINING_CONVENTIONS_PROFILE, ROBOTRON_COMBAT_PROFILE, ROBOTRON_DESTRUCTIONS_PROFILE, Action, Fleet,
    FrozenOrders, InvalidTurn, MiningWorld, Order, Profile, RouteOrder, Snapshot, UnsupportedScenario, World,
    action_supported, resolve_turn,
)
from nebula.knowledge import TotalFleet, WorldIntel, preview, project_report
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
from test_missionnaire_conversion import STATE as M3_STATE, prior_view, seeded_draws, war
from test_turns import H, TICK


PROFILE = ROBOTRON_COMBAT_PROFILE
BASE = MINING_CONVENTIONS_PROFILE
MOTIVE, TRACE = "vaisseaux_detruits", "destruction_du_robotron"
FIRE, CFIRE, PFIRE = Action.FIRE, Action.CONDITIONAL_FIRE, Action.FIRE_PROTECTIONS
# Carte de M3 : E0 (E), J0 (J), K0 (K), M0 (M), N (neutre, 8 habitants), P0 (P), sans industrie.
# J, K et M y sont des Robotrons ; E et P des Empereurs. ATT et DEF 1 pour tous.
STATE = replace(M3_STATE, game="robotrons-combat", profile=PROFILE, converts=None,
                players=tuple(replace(p, role="robotron") if p.role == "missionnaire" else p
                              for p in M3_STATE.players))


def setup(*fleets, state=STATE, players=None, **worlds):
    changed = tuple(replace(w, **worlds[w.id]) if w.id in worlds else w for w in state.worlds)
    roster = state.players if players is None else tuple(
        replace(p, **players[p.id]) if p.id in players else p for p in state.players)
    return replace(state, worlds=changed, players=roster, fleets=tuple(sorted(fleets, key=lambda f: f.id)))


def as_mine(state, ident, capacity=2, turns=3):
    w = next(w for w in state.worlds if w.id == ident)
    data = {f.name: getattr(w, f.name) for f in fields(World)}
    data["mining_capacity"] = capacity
    return replace(state, worlds=tuple(MiningWorld(**data, possession_turns=turns) if v.id == ident else v
                                       for v in state.worlds))


def finish(*orders, state=STATE, draws=None):
    return resolve_turn(state, FrozenOrders(state.game, state.turn, state.revision, orders),
                        draws if draws is not None else seeded_draws(0))


def refusal(state, *orders):
    try:
        finish(*orders, state=state)
    except (InvalidTurn, UnsupportedScenario) as error:
        return str(error)
    return None


def motives(result, ident):
    return dict(result.score(ident).motives)


def lost(result, ident):
    return {e.kind: e.amount for e in result.events if e.subject == ident and e.kind.startswith("perte_")}


def traces(result):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == TRACE]


def as_emperors(state, profile=BASE):
    """Le même instantané dans la base, chaque Robotron joué en Empereur."""
    return replace(state, profile=profile, players=tuple(
        replace(p, role="empereur") if p.role == "robotron" else p for p in state.players))


def view(ident, state):
    """Rapport publié du tour précédent : mondes propres et orbites des flottes, voisins signalés."""
    knowledge = prior_view(ident, replace(state, converts=()))
    seen = {w.id for w in knowledge.worlds}
    near = sorted({link for w in state.worlds if w.id in seen for link in w.links} - seen)
    knowledge = replace(knowledge, worlds=tuple(sorted(knowledge.worlds + tuple(WorldIntel(i) for i in near),
                                                       key=lambda w: w.id)))
    return PublishedReport(knowledge, tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt)
                                            for f in state.fleets if f.owner != ident and f.world in seen))


def open_game(state, clock=None):
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players},
                    tuple(view(p.id, state) for p in state.players),
                    clock=clock or (lambda: H - TICK), mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


def deposit(state, player, *orders):
    """Codes d'erreur du dépôt (`GameTurns.submit`)."""
    review = open_game(state).submit("compte-" + player.lower(), state.turn, orders).review
    return {d.code for d in review.diagnostics if d.severity == "erreur"}


def following(state, result, revision):
    return replace(state, turn=state.turn + 1, revision=revision, worlds=result.final.worlds,
                   fleets=result.final.fleets,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players))


def enabled(profile):
    return {n for n in dir(engine) if n.endswith("_supported")
            and n not in ("action_supported", "probe_cargo_supported") and getattr(engine, n)(profile)}


class ProfileTests(unittest.TestCase):
    def test_profile_is_the_base_plus_the_robotron_chain(self):
        self.assertEqual(enabled(PROFILE), enabled(BASE) | {"robotron_destructions_supported",
                                                            "robotron_combat_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)})
        for action in (Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.PLUNDER_WORLD):
            self.assertFalse(action_supported(PROFILE, action))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")] + [Profile()]
        self.assertGreater(len(profiles), 89)
        for profile in profiles:
            if profile != PROFILE:
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.robotron_combat_supported(profile))
        # R1 garde sa base : le prédicat de R2 n'y entre pas.
        self.assertNotIn("robotron_combat_supported", enabled(ROBOTRON_DESTRUCTIONS_PROFILE))
        self.assertNotIn("mining_conventions_supported", enabled(ROBOTRON_DESTRUCTIONS_PROFILE))

    def test_classes(self):
        finish()
        for role in ("missionnaire", "pirate", "marchand", "explorateur"):
            with self.subTest(role=role), self.assertRaisesRegex(UnsupportedScenario, "classe_hors_tranche"):
                finish(state=setup(players={"J": {"role": role}}))
        with self.assertRaisesRegex(UnsupportedScenario, "classe_hors_tranche"):
            finish(state=replace(STATE, profile=BASE))
        with self.assertRaisesRegex(InvalidTurn, "technologie_de_combat_invalide"):
            finish(state=setup(players={"M": {"att": 11}}))

    def test_robot_attack_and_bomb_are_refused(self):
        state = setup(war("FM", "M", "M0", 4))
        for action in (Action.ROBOT_ATTACK, Action.DROP_BOMB):
            with self.subTest(action=action):
                self.assertEqual(refusal(state, Order("m-r", "M", action, "FM", "M0", 2)), "ordre_hors_tranche")
                self.assertIn("ordre_hors_tranche", deposit(state, "M", Order("m-r", "M", action, "FM", "M0", 2)))

    def test_industry_cost_of_the_robotron(self):
        # R02 § IV.5 p. 20 : 5 UP par industrie construite, 6 VI par industrie transformée.
        self.assertIn("robotron", INDUSTRY_COST_ROLES)
        state = setup(M0={"industries": 6, "mp": 20, "vi": 12})
        knowledge = view("M", state).knowledge
        build = Order("m-i", "M", Action.BUILD_INDUSTRY, "M0", amount=1)
        convert = Order("m-v", "M", Action.CONVERT_VI_TO_INDUSTRY, "M0", amount=2)
        effects = {e.order: (e.resource, e.cost) for e in preview(knowledge, PROFILE, (build, convert)).conditional}
        self.assertEqual(effects, {"m-i": ("UP", 5), "m-v": ("VI", 12)})
        # Budget 4 UP : refusé au dépôt sur le coût publié, au lieu d'un refus à la résolution.
        self.assertIn("budget_connu_insuffisant", deposit(setup(M0={"industries": 4, "mp": 4}), "M", build))
        result = finish(build, convert, state=setup(M0={"industries": 6, "mp": 20, "vi": 12, "population": 10}))
        m0 = next(w for w in result.final.worlds if w.id == "M0")
        self.assertEqual((m0.industries, m0.vi), (9, 0))

    def test_label(self):
        self.assertEqual(_MOTIVES[MOTIVE], "Vaisseaux détruits")


class PointsTests(unittest.TestCase):
    def test_isolated_fire_as_in_r1(self):
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 10))
        result = finish(Order("m", "M", FIRE, "FM", "FE"), state=state)
        self.assertEqual(lost(result, "FE"), {"perte_vc_combat": 3})
        self.assertEqual(motives(result, "M"), {MOTIVE: 6})
        self.assertEqual(motives(result, "J"), {MOTIVE: 0})
        self.assertEqual(traces(result), [("FM", "M", "FE", 3)])

    def test_concentrated_fire_share_with_an_emperor(self):
        # NBL-D68 : 6 VC de M et 6 VC d'E sur FP (20 VC) : 6 pertes communes, part 3 et 3.
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 6), war("FP", "P", "E0", 20))
        orders = (Order("m", "M", FIRE, "FM", "FP"), Order("e", "E", FIRE, "FE", "FP"))
        result = finish(*orders, state=state)
        self.assertEqual(lost(result, "FP"), {"perte_vc_combat": 6})
        self.assertEqual(motives(result, "M"), {MOTIVE: 6})
        self.assertEqual(traces(result), [("FM", "M", "FP", 3)])
        # La lecture « toute la perte commune » donnerait 12 points ; « aucune part » (R1) 0.
        base = finish(*orders, state=as_emperors(state))
        self.assertEqual(base.events, tuple(e for e in result.events if e.kind != TRACE))
        self.assertEqual(base.score("E"), result.score("E"))

    def test_two_robotrons_and_the_largest_remainder(self):
        # 6 VC de J et 4 VC de M : puissances 300 et 200, 5 pertes : 3 et 2 (plus forts restes).
        # Le tir conditionnel de M part, déclenché par le tir de P sur une autre flotte de M (FB).
        state = setup(war("FJ", "J", "E0", 6), war("FM", "M", "E0", 4), war("FP", "P", "E0", 20),
                      war("FB", "M", "E0", 30))
        result = finish(Order("j", "J", FIRE, "FJ", "FP"), Order("m", "M", CFIRE, "FM", "FP"),
                        Order("p", "P", FIRE, "FP", "FB"), state=state)
        self.assertEqual(lost(result, "FP"), {"perte_vc_combat": 5})
        self.assertEqual((motives(result, "J"), motives(result, "M")), ({MOTIVE: 6}, {MOTIVE: 4}))
        self.assertEqual(split_grouped_loss(5, (("FJ", 300), ("FM", 200))), {"FJ": 3, "FM": 2})
        fj = next(f for f in state.fleets if f.id == "FJ")
        self.assertEqual(attack_power(fj, next(p for p in state.players if p.id == "J")), 300)

    def test_protections_count_as_vessels(self):
        # NBL-D69 : 6 VC de M sur P0 (1 VI, 1 VP) : 3 touches, les deux protections détruites, 4 points.
        state = setup(war("FM", "M", "P0", 6), P0={"vi": 1, "vp": 1})
        result = finish(Order("m", "M", PFIRE, "FM"), state=state)
        self.assertEqual(lost(result, "P0"), {"perte_vi_combat": 1, "perte_vp_combat": 1})
        self.assertEqual(motives(result, "M"), {MOTIVE: 4})
        self.assertEqual(traces(result), [("FM", "M", "P0", 2)])
        # Lecture alternative (seuls VC et VT) : 0 point. R1 ne compte pas ce tir.
        r1 = replace(state, profile=engine.MINING_CONVENTIONS_PROFILE)
        self.assertEqual(lost(finish(Order("m", "M", PFIRE, "FM"), state=as_emperors(r1)), "P0"),
                         lost(result, "P0"))

    def test_cargo_own_losses_and_silent_conditional_give_nothing(self):
        state = setup(war("FM", "M", "E0", 6), Fleet("FE", "E", "E0", 1, 6, 4, False))
        quiet = finish(Order("m", "M", CFIRE, "FM", "FE"), state=state)
        self.assertEqual(motives(quiet, "M"), {MOTIVE: 0})
        hit = finish(Order("e", "E", FIRE, "FE", "FM"), state=state)
        self.assertTrue(lost(hit, "FM"))
        self.assertEqual(motives(hit, "M"), {MOTIVE: 0})
        both = finish(Order("m", "M", FIRE, "FM", "FE"), state=state)
        self.assertEqual(motives(both, "M")[MOTIVE], 2 * (lost(both, "FE").get("perte_vc_combat", 0)
                                                          + lost(both, "FE").get("perte_vt_combat", 0)))

    def test_everything_but_robotron_scores_is_the_base(self):
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 6), war("FP", "P", "E0", 20),
                      war("FJ", "J", "P0", 5), war("FB", "M", "E0", 30), P0={"vp": 2})
        orders = (Order("m", "M", FIRE, "FM", "FP"), Order("e", "E", FIRE, "FE", "FP"),
                  Order("j", "J", PFIRE, "FJ"), Order("p", "P", CFIRE, "FP", "FB"))
        result, base = finish(*orders, state=state), finish(*orders, state=as_emperors(state))
        self.assertEqual((result.final, result.draws, result.outcomes), (base.final, base.draws, base.outcomes))
        self.assertEqual(tuple(e for e in result.events if e.kind != TRACE), base.events)
        for ident in ("E", "P"):
            self.assertEqual(result.score(ident), base.score(ident))
        self.assertEqual(motives(result, "J"), {MOTIVE: 4})

    def test_replay_and_input_order(self):
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 6), war("FP", "P", "E0", 20),
                      war("FJ", "J", "P0", 5), war("FB", "M", "E0", 30), P0={"vp": 2})
        orders = (Order("m", "M", FIRE, "FM", "FP"), Order("e", "E", FIRE, "FE", "FP"),
                  Order("j", "J", PFIRE, "FJ"), Order("p", "P", CFIRE, "FP", "FB"))
        first = finish(*orders, state=state)
        self.assertEqual(first, finish(*orders, state=state))
        rng = random.Random(7)
        for _ in range(5):
            shuffled = list(orders)
            rng.shuffle(shuffled)
            self.assertEqual(first, finish(*shuffled, state=state))


class GuardTests(unittest.TestCase):
    """NBL-D70 : ce que la base refuserait à la résolution et que l'auteur peut prévoir est refusé au dépôt."""

    def test_fire_that_may_empty_the_target(self):
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 3))
        fire = Order("m", "M", FIRE, "FM", "FE")
        self.assertEqual(refusal(state, fire), "combat_flotte_detruite_hors_tranche")
        self.assertEqual(deposit(state, "M", fire), {"tir_destruction_complete_hors_tranche"})
        self.assertEqual(deposit(state, "M", replace(fire, action=CFIRE)), {"tir_destruction_complete_hors_tranche"})
        # Pire cas : 3 touches, cargaison pleine : 6 pertes au plus. 7 VC : accepté.
        big = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 7))
        self.assertEqual(deposit(big, "M", fire), set())
        self.assertEqual(lost(finish(fire, state=big), "FE"), {"perte_vc_combat": 3})
        # Deux flottes du même auteur sur la même cible s'additionnent (D11) : 1 touche seule, 2 ensemble.
        two = setup(war("FM", "M", "M0", 2), war("FN", "M", "M0", 2), war("FE", "E", "M0", 4))
        one = Order("m1", "M", FIRE, "FM", "FE")
        self.assertEqual(deposit(two, "M", one), set())
        self.assertEqual(deposit(two, "M", one, Order("m2", "M", FIRE, "FN", "FE")),
                         {"tir_destruction_complete_hors_tranche"})
        # Les Empereurs du profil suivent la même règle.
        self.assertEqual(deposit(state, "E", Order("e", "E", FIRE, "FE", "FM")), set())
        self.assertEqual(deposit(setup(war("FM", "M", "E0", 2), war("FE", "E", "E0", 6)), "E",
                                 Order("e", "E", FIRE, "FE", "FM")), {"tir_destruction_complete_hors_tranche"})

    def test_worst_case_formula_is_shared_with_the_jihad(self):
        for shooters, attack, total, defence in (((4, 0),), 1, 6, None), (((4, 2),), 10, 16, None), \
                (((4, 0),), 1, 6, 12), (((3, 1), (2, 0)), 5, 9, 4):
            with self.subTest(shooters=shooters, attack=attack, total=total, defence=defence):
                self.assertEqual(jihad_fire_may_deplete(shooters, attack, total, defence),
                                 fire_may_deplete(shooters, min(attack + 4, 14), total, defence))
        self.assertTrue(fire_may_deplete(((6, 0),), 1, 6, None))
        self.assertFalse(fire_may_deplete(((6, 0),), 1, 7, None))

    def test_empty_target(self):
        state = setup(war("FM", "M", "E0", 6), Fleet("FZ", "E", "E0", 0, 0, 0, False), war("FE", "E", "E0", 30))
        self.assertIn("combat_flotte_vide_hors_tranche", deposit(state, "M", Order("m", "M", FIRE, "FM", "FZ")))

    def test_mixed_protections(self):
        # 2 VC d'ATT 1 : 1 touche sur 3 VI et 3 VP : la base ne répartit pas (R-J04 hors base).
        state = setup(war("FM", "M", "P0", 2), P0={"vi": 3, "vp": 3})
        shot = Order("m", "M", PFIRE, "FM")
        self.assertEqual(refusal(state, shot), "repartition_protections_mixtes_hors_tranche")
        self.assertEqual(deposit(state, "M", shot), {"repartition_protections_mixtes_hors_tranche"})
        # Destruction totale certaine, même au DEF maximal : acceptée.
        strong = setup(war("FM", "M", "P0", 40), P0={"vi": 1, "vp": 1})
        self.assertEqual(deposit(strong, "M", shot), set())
        self.assertEqual(lost(finish(shot, state=strong), "P0"), {"perte_vi_combat": 1, "perte_vp_combat": 1})

    def test_war_fleet_entering_an_enemy_industrial_world(self):
        # FO, flotte en paix de M, lui fait observer E0.
        state = setup(war("FM", "M", "N", 4), war("FE", "E", "E0", 2), war("FO", "M", "E0", 1, peaceful=True),
                      E0={"industries": 3})
        move = Order("m", "M", Action.MOVE, "FM", "E0")
        self.assertEqual(refusal(state, move), "blocage_industriel_variable_hors_tranche")
        self.assertEqual(deposit(state, "M", move), {"blocage_industriel_variable_hors_tranche"})
        # Sans industrie, la base sait capturer : accepté, E0 pris par M.
        quiet = setup(war("FM", "M", "N", 4), war("FE", "E", "E0", 2), war("FO", "M", "E0", 1, peaceful=True))
        self.assertEqual(deposit(quiet, "M", move), set())
        self.assertIsNone(refusal(quiet, move))

    def test_orders_on_a_blockaded_orbit(self):
        # FM (M) en guerre sur E0 (3 industries, 2 VP) : relevé IV.7 au poids 1, à garder stable.
        # FF, flotte en paix d'E, lui fait observer N.
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 30), war("FF", "E", "N", 1, peaceful=True),
                      E0={"industries": 3, "vp": 2, "mp": 9})
        self.assertIsNone(refusal(state))
        for order, player in ((Order("m", "M", Action.MOVE, "FM", "M0"), "M"),
                              (Order("m", "M", FIRE, "FM", "FE"), "M"),
                              (Order("e", "E", Action.BUILD_VP, "E0", amount=1), "E"),
                              (Order("e", "E", Action.MOVE, "FE", "N"), "E")):
            with self.subTest(order=order.action):
                self.assertEqual(refusal(state, order), "blocage_industriel_variable_hors_tranche")
                self.assertEqual(deposit(state, player, order), {"blocage_industriel_variable_hors_tranche"})
        # L'émigration et le budget du poids 1 : la flotte étrangère est supposée en guerre.
        # 10 VC de M contre 2 VP : les 3 industries d'E0 sont bloquées.
        state = setup(war("FM", "M", "E0", 10), war("FF", "E", "N", 1, peaceful=True),
                      E0={"industries": 3, "vp": 2, "mp": 9})
        emigrate = Order("e", "E", Action.EMIGRATE, "E0", "N", 2)
        self.assertEqual(refusal(state, emigrate), "emigration_et_blocage_hors_tranche")
        self.assertIn("emigration_et_blocage_hors_tranche", deposit(state, "E", emigrate))
        research = Order("e", "E", Action.RESEARCH_DEP, "E0", amount=2)
        self.assertEqual(refusal(state, research), "budget_de_production_insuffisant")
        self.assertEqual(deposit(state, "E", research), {"budget_sous_blocage_hors_tranche"})

    def test_capture_of_an_envelope(self):
        # Enveloppe vide de P sur N, et flotte en paix de M qui y voit : la flotte en guerre FM l'attribuerait.
        state = setup(war("FM", "M", "M0", 4), war("FQ", "M", "N", 1, peaceful=True),
                      Fleet("FZ", "P", "N", 0, 0, 0, False))
        move = Order("m", "M", Action.MOVE, "FM", "N")
        self.assertEqual(refusal(state, move), "posture_enveloppe_capturee_hors_tranche")
        self.assertEqual(deposit(state, "M", move), {"capture_en_orbite_hors_tranche"})

    def test_route_through_an_occupied_world(self):
        state = setup(war("FM", "M", "M0", 4, peaceful=True), war("FX", "P", "N", 3), war("FQ", "M", "E0", 1),
                      war("FR", "M", "N", 1, peaceful=True))
        route = RouteOrder("m", "M", Action.ROUTE, "FM", None, None, ("N", "E0"))
        self.assertEqual(refusal(state, route), "interaction_en_trajet_hors_tranche")
        self.assertEqual(deposit(state, "M", route), {"interaction_en_trajet_hors_tranche"})

    def test_war_fleet_into_an_unobserved_world(self):
        # K0 n'est pas observé par M ce tour : une flotte en guerre n'y entre pas, une flotte en paix si.
        state = setup(war("FM", "M", "N", 4), war("FP", "M", "N", 4, peaceful=True))
        self.assertEqual(deposit(state, "M", Order("m", "M", Action.MOVE, "FM", "K0")),
                         {"arrivee_en_guerre_monde_non_observe_hors_tranche"})
        self.assertEqual(deposit(state, "M", Order("m", "M", Action.MOVE, "FP", "K0")), set())

    def test_own_mine_workforce(self):
        # Mine M0 de M (capacité 2, 5 industries, 10 habitants) : la base ne sépare pas
        # la main-d'œuvre de la mine de celle des industries (D13 absent de la base).
        state = as_mine(setup(M0={"industries": 8, "mp": 20}), "M0")
        build = Order("m", "M", Action.BUILD_VI, "M0", amount=2)
        self.assertEqual(refusal(state, build), "industrie_et_main_d_oeuvre_miniere_hors_tranche")
        self.assertEqual(deposit(state, "M", build), {"main_d_oeuvre_miniere_hors_tranche"})
        roomy = as_mine(setup(M0={"industries": 3, "mp": 20, "population": 20}), "M0")
        self.assertEqual(deposit(roomy, "M", build), set())
        self.assertIsNone(refusal(roomy, build))

    def test_other_profiles_are_unchanged_at_deposit(self):
        # La garde ne vaut que pour `robotron-combat/1` : la base accepte le même tir au dépôt.
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 3))
        fire = Order("m", "M", FIRE, "FM", "FE")
        self.assertEqual(deposit(as_emperors(state), "M", fire), set())

    def test_guard_reads_only_the_published_report(self):
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 3))
        me = next(p for p in state.players if p.id == "M")
        fire = (Order("m", "M", FIRE, "FM", "FE"),)
        self.assertEqual(combat_guard(view("M", state), me, fire),
                         {"tir_destruction_complete_hors_tranche": ("m",)})
        # Même rapport, état réel différent (FE en paix, DEF 10) : même réponse.
        other = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 3, peaceful=True),
                      players={"E": {"defence": 10}})
        self.assertEqual(combat_guard(view("M", other), me, fire), combat_guard(view("M", state), me, fire))


class VisibilityTests(unittest.TestCase):
    def test_motive_is_private_and_traces_are_never_published(self):
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 6), war("FP", "P", "E0", 20),
                      war("FJ", "J", "P0", 5), P0={"vp": 2})
        orders = (Order("m", "M", FIRE, "FM", "FP"), Order("e", "E", FIRE, "FE", "FP"), Order("j", "J", PFIRE, "FJ"))
        result = finish(*orders, state=state)
        base = finish(*orders, state=as_emperors(state))
        own = PublishedReport._from_candidate(project_report(result, view("M", state).knowledge))
        self.assertIn("Vaisseaux détruits · +6", _report(own, lambda ident: "#" + ident))
        for ident in ("E", "P"):
            report = PublishedReport._from_candidate(project_report(result, view(ident, state).knowledge))
            self.assertNotIn(MOTIVE, repr(asdict(report)))
            self.assertNotIn(TRACE, repr(asdict(report)))
            # Le rapport d'un Empereur est celui de la base, Robotrons joués en Empereurs.
            self.assertEqual(report, PublishedReport._from_candidate(
                project_report(base, view(ident, as_emperors(state)).knowledge)))
        self.assertNotIn(TRACE, repr(asdict(own)))


class DurableTests(unittest.TestCase):
    def test_checkpoint_round_trip_and_next_turn(self):
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 10))
        now = [H - TICK]
        app = open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-m", 4, (Order("m", "M", FIRE, "FM", "FE"),)).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual(motives(result, "M"), {MOTIVE: 6})
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertIn((MOTIVE, 6), restored.report("compte-m", 4).score.motives)
        # Rejeu : le même lot gelé et les mêmes tirages redonnent le même résultat.
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        restored.open(following(state, result, "v5"), H + timedelta(days=7))


# --- Tirage non biaisé ---------------------------------------------------------------------------

MAXIMA = {"robotron": (10, 10), "empereur": (12, 10), "antiquaire": (10, 12)}


def fuzz_state(rng, seed):
    """Petite galaxie : deux Robotrons, un Empereur, un Antiquaire ; ATT et DEF aléatoires.

    Mondes industriels, protections (souvent mixtes), mines ; flottes de 1 à 25 vaisseaux, VT
    chargés, postures aléatoires, le plus souvent dans une à trois orbites communes.
    """
    from nebula.coloniser import ObservationResearchPlayer
    count = rng.randint(4, 8)
    ids = [f"W{i}" for i in range(count)]
    links = {w: set() for w in ids}
    for i, w in enumerate(ids):
        other = ids[(i + 1) % count]
        links[w].add(other)
        links[other].add(w)
    for _ in range(rng.randint(0, count)):
        a, b = rng.sample(ids, 2)
        links[a].add(b)
        links[b].add(a)
    roles = (("R", "robotron"), ("S", "robotron"), ("E", "empereur"), ("A", "antiquaire"))
    owners = [p for p, _ in roles]
    rng.shuffle(owners)
    worlds = []
    for i, w in enumerate(ids):
        owner = owners[i] if i < 4 else (rng.choice(owners) if rng.random() < 0.4 else None)
        population = rng.randint(1, 25) if owner else rng.choice((0, rng.randint(1, 10)))
        industries = rng.choice((0, rng.randint(1, 6))) if owner else 0
        vi, vp = rng.choice((0, 0, rng.randint(1, 5))), rng.choice((0, 0, rng.randint(1, 5)))
        world = World(w, tuple(sorted(links[w])), (i, 2 * i), owner, population, 30, industries,
                      rng.randint(0, 15), 0, vp, vi)
        if owner and rng.random() < 0.12:
            data = {f.name: getattr(world, f.name) for f in fields(World)}
            data.update(mining_capacity=rng.randint(1, 3), vi=0, vp=0)
            world = MiningWorld(**data, possession_turns=rng.randint(1, 4))
        elif not owner and rng.random() < 0.15:
            world = replace(world, mining_capacity=rng.randint(1, 3), vi=0, vp=0)
        worlds.append(world)
    players = tuple(ObservationResearchPlayer(i, r, 0, 1, 3, 1, rng.randint(0, 50),
                                              rng.randint(1, MAXIMA[r][0]), rng.randint(1, MAXIMA[r][1]))
                    for i, r in roles)
    arenas = rng.sample(ids, min(len(ids), rng.randint(1, 3)))
    fleets = []
    for ident, _ in roles:
        for n in range(rng.randint(1, 3)):
            size = rng.randint(1, 25)
            vt = rng.choice((0, 0, rng.randint(0, size)))
            cargo = rng.randint(0, size) if vt and rng.random() < 0.6 else 0
            fleets.append(Fleet(f"F{ident}{n}", ident, rng.choice(arenas) if rng.random() < 0.75 else rng.choice(ids),
                                size - vt, vt, cargo, rng.random() < 0.25))
    return Snapshot(f"r2-{seed}", 3, "v3", PROFILE, 30, players, tuple(worlds),
                    tuple(sorted(fleets, key=lambda f: f.id)))


def fuzz_orders(rng, state, ident):
    """Lot d'un joueur seul, tiré sans regarder les autres lots ni les limites de la base.

    Tirs directs et conditionnels sur une flotte étrangère quelconque de l'orbite (donc souvent
    concentrés, de plusieurs joueurs), tirs sur protections, fuites, déplacements et trajets,
    transferts, sondages, postures, constructions, industries et émigrations.
    """
    worlds = {w.id: w for w in state.worlds}
    own = [f for f in state.fleets if f.owner == ident]
    orders = []

    def new(action, subject, target=None, amount=None, path=None):
        oid = f"{ident.lower()}-{len(orders) + 1}"
        orders.append(RouteOrder(oid, ident, action, subject, None, None, tuple(path)) if path
                      else Order(oid, ident, action, subject, target, amount))

    for f in own:
        if not f.vc + f.vt:
            continue
        foes = [g for g in state.fleets if g.world == f.world and g.owner not in (None, ident) and g.vc + g.vt]
        site = worlds[f.world]
        roll = rng.random()
        if roll < 0.08:
            new(rng.choice((Action.SET_WAR, Action.SET_PEACE)), f.id)
            roll = rng.random()
        if foes and roll < 0.45:
            new(rng.choice((FIRE, FIRE, CFIRE)), f.id, rng.choice(foes).id)
        elif site.owner not in (None, ident) and (site.vi or site.vp) and roll < 0.55:
            new(PFIRE, f.id)
        elif roll < 0.72:
            new(Action.MOVE, f.id, rng.choice(site.links))
        elif roll < 0.8:
            step = rng.choice(site.links)
            new(Action.ROUTE, f.id, path=(step, rng.choice(worlds[step].links)))
        elif roll < 0.88 and f.vc:
            mates = [g for g in own if g.world == f.world and g.id != f.id]
            if mates:
                new(Action.TRANSFER_VC, f.id, rng.choice(mates).id, rng.randint(1, f.vc))
        elif roll < 0.92 and f.vc:
            new(Action.PROBE_VC, f.id, rng.choice(site.links))
    for w in state.worlds:
        if w.owner != ident:
            continue
        docked = [f for f in own if f.world == w.id]
        roll = rng.random()
        if docked and w.industries and roll < 0.3:
            new(Action.BUILD_VC, w.id, rng.choice(docked).id, rng.randint(1, 3))
        elif w.industries and roll < 0.4:
            new(rng.choice((Action.BUILD_VI, Action.BUILD_VP)), w.id, None, rng.randint(1, 2))
        elif w.industries and roll < 0.45:
            new(Action.BUILD_INDUSTRY, w.id, None, 1)
        elif w.population > 1 and roll < 0.6:
            new(Action.EMIGRATE, w.id, rng.choice(w.links), rng.randint(1, w.population - 1))
    return tuple(orders)


def submit_with_retry(app, ident, orders, turn):
    account = "compte-" + ident.lower()
    first = app.submit(account, turn, orders)
    if first.receipt is not None:
        return orders, Counter()
    codes = Counter(d.code for d in first.review.diagnostics if d.severity == "erreur")
    flagged = {i for d in first.review.diagnostics if d.severity == "erreur" for i in d.orders}
    kept = tuple(o for o in orders if o.id not in flagged)
    return (kept if kept and app.submit(account, turn, kept).receipt is not None else ()), codes


def outcome(state, orders, seed):
    try:
        return finish(*orders, state=state, draws=seeded_draws(seed)), None
    except (UnsupportedScenario, InvalidTurn) as error:
        return None, str(error)


def idle(state, seed, turns):
    """Instantané qui se résout sans aucun ordre pendant `turns` tours."""
    for _ in range(turns):
        result, refused = outcome(state, (), seed)
        if refused:
            return False
        state = following(state, result, f"v{state.turn + 1}")
    return True


def unobserved(ident, state, orders):
    """Le lot fait entrer une flotte ou des émigrants dans un monde que l'auteur n'observe pas ce tour."""
    knowledge = view(ident, state).knowledge
    fresh = {w.id for w in knowledge.worlds if w.seen_turn == knowledge.turn and w.details is not None}
    return any(place not in fresh for o in orders
               for place in (o.path if o.action is Action.ROUTE
                             else (o.target,) if o.action in (Action.MOVE, Action.EMIGRATE) else ()))


# Refus de la base que seuls les ordres d'autres joueurs (ou un monde non observé) peuvent provoquer.
HIDDEN = frozenset(("blocage_industriel_variable_hors_tranche", "emigration_et_blocage_hors_tranche",
                    "tirs_concentres_protections_hors_tranche", "fuite_combat_hors_tranche",
                    "fuite_combat_non_isole_hors_tranche", "fuite_flotte_detruite_hors_tranche",
                    "combat_flotte_detruite_hors_tranche", "combat_flotte_vide_hors_tranche",
                    "interaction_en_trajet_hors_tranche", "traversee_monde_vise_hors_tranche",
                    "repartition_protections_mixtes_hors_tranche", "neutralisation_miniere_hors_tranche",
                    "blocage_industriel_minier_hors_tranche", "posture_enveloppe_capturee_hors_tranche",
                    "enveloppe_plusieurs_camps_hors_tranche", "enveloppe_tierce_sur_monde_protege_hors_tranche",
                    "industrie_et_main_d_oeuvre_miniere_hors_tranche", "budget_de_production_insuffisant"))


def run_fuzz(base_seed, seeds, with_orders=2, without=2):
    """Tours avec ordres déposés par `GameTurns.submit` (second dépôt sans les ordres refusés), puis sans ordre.

    Chaque lot accepté est aussi résolu seul (les autres joueurs sans ordre), puis suivi de
    `without` tours sans ordre : c'est l'invariant de NBL-D70, qui ne doit jamais lever, sauf
    si le lot fait entrer une flotte en paix ou des émigrants dans un monde non observé.
    """
    rng = random.Random(base_seed)
    stats, combined, alone, deposits = Counter(), Counter(), Counter(), Counter()
    for seed in range(seeds):
        state = fuzz_state(rng, seed)
        while not idle(state, seed, with_orders + without):
            stats["instantanes_ecartes"] += 1
            state = fuzz_state(rng, seed)
        for step in range(with_orders + without):
            batch = []
            if step < with_orders:
                app = open_game(state)
                for p in state.players:
                    kept, codes = submit_with_retry(app, p.id, fuzz_orders(rng, state, p.id), state.turn)
                    deposits.update(codes)
                    batch.extend(kept)
                    if not kept:
                        continue
                    stats["lots_acceptes"] += 1
                    current, lot = state, kept
                    for k in range(1 + without):
                        result, refused = outcome(current, lot, seed)
                        if refused:
                            label = "monde_non_observe" if unobserved(p.id, state, kept) else "seul"
                            alone[(label, "avec ordres" if k == 0 else "sans ordre", refused)] += 1
                            break
                        current, lot = following(current, result, f"v{current.turn + 1}"), ()
            kind = "avec" if step < with_orders else "sans"
            result, refused = outcome(state, tuple(batch), seed)
            stats[f"tours_{kind}_ordres"] += 1
            if refused:
                combined[(kind, refused)] += 1
                break
            stats[f"tours_{kind}_ordres_resolus"] += 1
            roles = {p.id: p.role for p in state.players}
            stats["tirs_du_robotron_acceptes"] += sum(roles[o.player] == "robotron" and o.action in (FIRE, CFIRE, PFIRE)
                                                       for o in batch)
            stats["tirs_concentres"] += sum(e.kind == "tir_concentre" for e in result.events)
            stats["parts_du_robotron"] += sum(1 for e in result.events if e.kind == TRACE
                                              and any(c.kind == "tir_concentre" and c.subject == e.target
                                                      for c in result.events))
            stats["protections_detruites_par_robotron"] += sum(
                e.amount for e in result.events if e.kind == TRACE and e.target in {w.id for w in state.worlds})
            for p in state.players:
                points = motives(result, p.id).get(MOTIVE, 0)
                if roles[p.id] == "robotron":
                    expected = 2 * sum(e.amount for e in result.events if e.kind == TRACE and e.player == p.id)
                    if points != expected:
                        stats["points_incoherents"] += 1
                    stats["points_du_robotron"] += points
                elif MOTIVE in motives(result, p.id):
                    stats["motif_hors_robotron"] += 1
            state = following(state, result, f"v{state.turn + 1}")
    return stats, combined, alone, deposits


class UnbiasedFuzzTests(unittest.TestCase):
    """NBL-D70, mesuré sans biais : graines 1 à 3, 200 galaxies chacune, 2 tours avec ordres puis 2 sans."""

    def test_no_accepted_lot_raises_on_its_own(self):
        totals = Counter()
        for base_seed in (1, 2, 3):
            stats, combined, alone, deposits = run_fuzz(base_seed, 200)
            with self.subTest(graine=base_seed):
                # Invariant : un lot accepté, résolu seul puis suivi de tours sans ordre, ne lève jamais,
                # sauf entrée en paix ou émigration dans un monde non observé (information cachée).
                self.assertEqual({k: v for k, v in alone.items() if k[0] != "monde_non_observe"}, {})
                self.assertTrue(all(k[2] in HIDDEN for k in alone), alone)
                # Lots combinés : seules restent les limites de la base sur les ordres des autres joueurs.
                self.assertTrue(all(code in HIDDEN for _, code in combined), combined)
                self.assertFalse(any(kind == "sans" for kind, _ in combined), combined)
                self.assertEqual(stats["points_incoherents"] + stats["motif_hors_robotron"], 0, stats)
                self.assertGreater(stats["tours_avec_ordres_resolus"], 0.9 * stats["tours_avec_ordres"], stats)
            totals.update(stats)
            totals.update({f"refus_combine:{code}": n for (_, code), n in combined.items()})
            totals.update({f"refus_seul_non_observe:{code}": n for (_, _, code), n in alone.items()})
            totals.update({f"depot:{code}": n for code, n in deposits.items()})
        for key in ("tirs_du_robotron_acceptes", "points_du_robotron", "parts_du_robotron",
                    "protections_detruites_par_robotron", "depot:tir_destruction_complete_hors_tranche",
                    "depot:blocage_industriel_variable_hors_tranche"):
            self.assertGreater(totals[key], 0, (key, totals))


if __name__ == "__main__":
    unittest.main()
