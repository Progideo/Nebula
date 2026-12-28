"""Deuxième lot du Robotron : profil `robotron-combat/1`.

R02 § VI.5 p. 31 (« 2 points par vaisseau détruit »), § VII.1.1 p. 36 (cibles d'un
tir : flottes, « vaisseaux de protection »), § VII.1.2 pp. 36–38 (résolution
d'un tir), § III.5.1 (VI et VP ont les caractéristiques d'un VC), § IV.5 p. 20
(industries du Robotron : 5 UP, 6 VI), § VII.3.4 p. 43 (flottes en paix),
§ VII.4 pp. 44–45 (capture), § IV.7 pp. 21–22 (blocage), § VIII.1 pp. 46–47.
NBL-D11, NBL-D60, NBL-D67, NBL-D68 à NBL-D70. Base `mines-conventions/1`.
"""

from collections import Counter, defaultdict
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
    HIDDEN_BUDGET_REFUSAL, FrozenOrders, InvalidTurn, MiningWorld, Order, Profile, RouteOrder, Snapshot, UnsupportedScenario, World,
    action_supported, resolve_turn,
)
from nebula.knowledge import TotalFleet, WorldDetails, WorldIntel, preview, project_report
from nebula.publication import PublishedReport
from nebula.turns import GameTurns, Mode
import parite_fuzz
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
    """Rapport publié du tour précédent : mondes propres et orbites des flottes, voisins signalés.

    Lot R3 : les mondes robotisés de l'instantané (`state.robots`) sont publiés comme `project_report`
    les publie, avec la population (NBL-D75).
    """
    knowledge = prior_view(ident, replace(state, converts=()))
    if state.robots:
        knowledge = replace(knowledge, worlds=tuple(
            replace(w, details=robot_details(w.details)) if w.id in state.robots and w.details is not None else w
            for w in knowledge.worlds))
    seen = {w.id for w in knowledge.worlds}
    near = sorted({link for w in state.worlds if w.id in seen for link in w.links} - seen)
    knowledge = replace(knowledge, worlds=tuple(sorted(knowledge.worlds + tuple(WorldIntel(i) for i in near),
                                                       key=lambda w: w.id)))
    foreign = tuple(TotalFleet(f.id, f.owner, f.world, f.vc + f.vt)
                    for f in state.fleets if f.owner != ident and f.world in seen)
    if state.bombs is not None:
        # Lot R7 (NBL-D100) : flottes porteuses (`F#`) et mondes bombés (`M#`), comme `project_report`.
        from nebula.knowledge import BombedWorldIntel, BombTotalFleet, OwnBombFleet
        carriers, bombed = set(state.bombs.fleets), set(state.bombs.worlds)
        knowledge = replace(knowledge, own_fleets=tuple(
            OwnBombFleet(*(getattr(f, n.name) for n in fields(f))) if f.id in carriers else f
            for f in knowledge.own_fleets), worlds=tuple(
            BombedWorldIntel(*(getattr(w, n.name) for n in fields(w))) if w.id in bombed and w.details is not None
            and w.seen_turn == knowledge.turn else w for w in knowledge.worlds))
        foreign = tuple(BombTotalFleet(*(getattr(f, n.name) for n in fields(f))) if f.id in carriers else f
                        for f in foreign)
    if state.population_cargo:
        # Lot C1 (NBL-D112) : ses propres flottes chargées publient leurs non-convertis.
        from nebula.knowledge import OwnPopulationFleet
        carried = {e.fleet: e.count for e in state.population_cargo}
        knowledge = replace(knowledge, own_fleets=tuple(
            OwnPopulationFleet(*(getattr(f, n.name) for n in fields(f)), carried[f.id]) if f.id in carried else f
            for f in knowledge.own_fleets))
    if getattr(state, "robot_cargo", None):
        # Lot R8 (NBL-D136) : ses propres flottes publient aussi leurs robots à bord.
        from nebula.knowledge import OwnPosturedFleet, OwnRobotFleet, carried_population
        robots = {e.fleet: e.count for e in state.robot_cargo}
        knowledge = replace(knowledge, own_fleets=tuple(
            OwnRobotFleet(*(getattr(f, n.name) for n in fields(OwnPosturedFleet)), carried_population(f),
                          robots[f.id]) if f.id in robots else f
            for f in knowledge.own_fleets))
    return PublishedReport(knowledge, foreign)


def robot_details(details):
    """Variante robotisée des détails, comme `project_report` dans `robotron-robots/1`."""
    from nebula.knowledge import _ROBOT_VARIANTS, ActiveIndustryMineDetails, IndustryMineDetails
    if type(details) is ActiveIndustryMineDetails:
        # Hors de D13, `project_report` ne publie pas l'activité d'une mine.
        details = IndustryMineDetails(*(getattr(details, f.name) for f in fields(IndustryMineDetails)))
    variant = _ROBOT_VARIANTS[type(details)]
    return variant(**{f.name: getattr(details, f.name) for f in fields(details)}, robots=details.population)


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
    # Lot R5 : les mondes robotisés suivent le résultat (inchangés dans R3 et R4, `None` ailleurs).
    return replace(state, turn=state.turn + 1, revision=revision, worlds=result.final.worlds,
                   fleets=result.final.fleets, robots=result.robots, bombs=result.bombs,
                   population_cargo=result.population_cargo,
                   population_loading_grants=result.population_loading_grants,
                   population_unloading_grants=result.population_unloading_grants,
                   robot_cargo=result.robot_cargo,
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
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n not in ("COMPLETE_PROFILE", "CRUEL_PROFILE")] + [Profile()]
        self.assertGreater(len(profiles), 89)
        for profile in profiles:
            # Les lots R3 (`robotron-robots/1`), R4 (`robotron-construction/1`), R5 (`robotron-attaque/1`),
            # R6 (`robotron-emigration/1`) et R7 (`robotron-bombe/1`) prolongent la chaîne,
            # avec le lot C1 (`cargaison-populations/1`).
            if profile not in (PROFILE, engine.ROBOTRON_ROBOTS_PROFILE, engine.ROBOTRON_CONSTRUCTION_PROFILE,
                               engine.ROBOTRON_ATTACK_PROFILE, engine.ROBOTRON_EMIGRATION_PROFILE,
                               engine.ROBOTRON_BOMB_PROFILE,
                               engine.POPULATION_CARGO_PROFILE, engine.POPULATION_RIGHTS_PROFILE,
                               engine.POPULATION_CAPTURE_PROFILE, engine.ROBOT_CARGO_PROFILE, engine.WORLD_FIRE_PROFILE):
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
        with parite_fuzz.before_p8(PROFILE):
            self.assertEqual(refusal(state, fire), "combat_flotte_detruite_hors_tranche")
        # Lot P8 (NBL-D163) : la base résout désormais ce cas ; lot G (NBL-D191) : la garde ne le refuse plus.
        self.assertEqual(lost(finish(fire, state=state), "FE"), {"perte_vc_combat": 3})
        self.assertEqual(deposit(state, "M", fire), set())
        self.assertEqual(deposit(state, "M", replace(fire, action=CFIRE)), set())
        self.assertIsNone(chain(state, (fire,), 0, 3))
        self.assertEqual(motives(finish(fire, state=state), "M"), {MOTIVE: 6})
        # Pire cas : 3 touches, cargaison pleine : 6 pertes au plus. 7 VC : accepté.
        big = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 7))
        self.assertEqual(deposit(big, "M", fire), set())
        self.assertEqual(lost(finish(fire, state=big), "FE"), {"perte_vc_combat": 3})
        # Deux flottes du même auteur sur la même cible s'additionnent (D11) : 1 touche seule, 2 ensemble.
        two = setup(war("FM", "M", "M0", 2), war("FN", "M", "M0", 2), war("FE", "E", "M0", 4))
        one = Order("m1", "M", FIRE, "FM", "FE")
        self.assertEqual(deposit(two, "M", one), set())
        both = (one, Order("m2", "M", FIRE, "FN", "FE"))
        self.assertEqual(deposit(two, "M", *both), set())
        self.assertIsNone(chain(two, both, 0, 3))
        # Les Empereurs du profil suivent la même règle.
        self.assertEqual(deposit(state, "E", Order("e", "E", FIRE, "FE", "FM")), set())
        small = setup(war("FM", "M", "E0", 2), war("FE", "E", "E0", 6))
        self.assertEqual(deposit(small, "E", Order("e", "E", FIRE, "FE", "FM")), set())
        self.assertIsNone(chain(small, (Order("e", "E", FIRE, "FE", "FM"),), 0, 3))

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
        # Lot G (NBL-D191) : sans effet depuis P8 (NBL-D164), le tir sur une enveloppe publiée n'est plus refusé.
        shot = Order("m", "M", FIRE, "FM", "FZ")
        self.assertNotIn("combat_flotte_vide_hors_tranche", deposit(state, "M", shot))
        self.assertIsNone(chain(state, (shot,), 0, 3))

    def test_mixed_protections(self):
        # 2 VC d'ATT 1 : 1 touche sur 3 VI et 3 VP : la base ne répartit pas (R-J04 hors base).
        state = setup(war("FM", "M", "P0", 2), P0={"vi": 3, "vp": 3})
        shot = Order("m", "M", PFIRE, "FM")
        with parite_fuzz.before_p8(PROFILE):
            self.assertEqual(refusal(state, shot), "repartition_protections_mixtes_hors_tranche")
        # Lot P8 (NBL-D163) : la base applique D12 ; lot G (NBL-D191) : la garde ne le refuse plus.
        self.assertEqual(lost(finish(shot, state=state), "P0"), {"perte_vp_combat": 1})
        self.assertEqual(deposit(state, "M", shot), set())
        self.assertIsNone(chain(state, (shot,), 0, 3))
        # Destruction totale certaine, même au DEF maximal : acceptée.
        strong = setup(war("FM", "M", "P0", 40), P0={"vi": 1, "vp": 1})
        self.assertEqual(deposit(strong, "M", shot), set())
        self.assertEqual(lost(finish(shot, state=strong), "P0"), {"perte_vi_combat": 1, "perte_vp_combat": 1})

    def test_mixed_protections_made_by_the_lot(self):
        # NBL-D155 : les VI et VP versés au monde par le lot (poids 11) précèdent le tir (poids 14). Sur `main`,
        # la garde lisait les seules protections publiées : « FM * M » et « FM T 2 VC VI » vers J0 (1 VP) étaient
        # acceptés et la résolution levait `repartition_protections_mixtes_hors_tranche`.
        code = "repartition_protections_mixtes_hors_tranche"
        shot = Order("a", "M", PFIRE, "FM")
        state = setup(war("FM", "M", "J0", 3, 3), J0={"vp": 1, "population": 3})
        for orders, raised in (
                ((Order("b", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 2),), code),
                ((Order("b", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 1),
                  Order("c", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 1)), code),
                # Résolu ici (DEF 1), mais le DEF de J n'est pas publié : au pire (12), 2 VC et 3 VT en laissent une.
                ((Order("b", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 1),), None)):
            with self.subTest(orders=len(orders), amount=orders[0].amount):
                with parite_fuzz.before_p8(PROFILE):
                    self.assertEqual(refusal(state, shot, *orders), raised)
                self.assertIsNone(refusal(state, shot, *orders))  # Lot P8 (NBL-D163) : D12.
                self.assertEqual(deposit(state, "M", shot, *orders), set())  # Lot G (NBL-D191).
                self.assertIsNone(chain(state, (shot, *orders), 0, 3))
                self.assertEqual(deposit(state, "M", *orders), set())
        self.assertEqual(deposit(state, "M", shot), set())
        # VP versés par une autre flotte de l'auteur vers un monde qui n'a que des VI.
        vi_only = setup(war("FM", "M", "J0", 3), war("GM", "M", "J0", 3), J0={"vi": 1, "population": 3})
        to_vp = Order("b", "M", Action.TRANSFER_VC_TO_VP, "GM", None, 2)
        with parite_fuzz.before_p8(PROFILE):
            self.assertEqual(refusal(vi_only, shot, to_vp), code)
        self.assertIsNone(refusal(vi_only, shot, to_vp))  # Lot P8 (NBL-D163) : D12 ; la garde refuse toujours.
        self.assertEqual(deposit(vi_only, "M", shot, to_vp), set())  # Lot G (NBL-D191).
        self.assertIsNone(chain(vi_only, (shot, to_vp), 0, 3))
        self.assertEqual(deposit(vi_only, "M", shot), set())
        # Destruction totale certaine au DEF maximal, protections du lot comprises : acceptée et résolue.
        strong = setup(war("FM", "M", "J0", 60), J0={"vp": 1, "population": 3})
        orders = (shot, Order("b", "M", Action.TRANSFER_VC_TO_VI, "FM", None, 1))
        self.assertEqual(deposit(strong, "M", *orders), set())
        self.assertEqual(lost(finish(*orders, state=strong), "J0"), {"perte_vi_combat": 1, "perte_vp_combat": 1})

    def test_war_fleet_entering_an_enemy_industrial_world(self):
        # FO, flotte en paix de M, lui fait observer E0.
        state = setup(war("FM", "M", "N", 4), war("FE", "E", "E0", 2), war("FO", "M", "E0", 1, peaceful=True),
                      E0={"industries": 3})
        move = Order("m", "M", Action.MOVE, "FM", "E0")
        # Depuis NBL-D103 (lot P2), la base reprend le relevé après l'arrivée : E0, disputé, est neutralisé.
        # Lot G (NBL-D195) : la garde ne refuse plus le changement de camp d'un monde industriel.
        with parite_fuzz.before_p2(PROFILE):
            self.assertEqual(refusal(state, move), "blocage_industriel_variable_hors_tranche")
        self.assertIsNone(refusal(state, move))
        self.assertEqual(deposit(state, "M", move), set())
        self.assertIsNone(chain(state, (move,), 0, 3))
        # Sans industrie, la base sait capturer : accepté, E0 pris par M.
        quiet = setup(war("FM", "M", "N", 4), war("FE", "E", "E0", 2), war("FO", "M", "E0", 1, peaceful=True))
        self.assertEqual(deposit(quiet, "M", move), set())
        self.assertIsNone(refusal(quiet, move))

    def test_orders_on_a_blockaded_orbit(self):
        # FM (M) en guerre sur E0 (3 industries, 2 VP) : relevé IV.7 au poids 1, gardé stable avant
        # NBL-D103 (lot P2), repris après chaque phase depuis. FF, flotte en paix d'E, lui fait observer N.
        state = setup(war("FM", "M", "E0", 4), war("FE", "E", "E0", 30), war("FF", "E", "N", 1, peaceful=True),
                      E0={"industries": 3, "vp": 2, "mp": 9})
        self.assertIsNone(refusal(state))
        for order, player in ((Order("m", "M", Action.MOVE, "FM", "M0"), "M"),
                              (Order("m", "M", FIRE, "FM", "FE"), "M"),
                              (Order("e", "E", Action.BUILD_VP, "E0", amount=1), "E"),
                              (Order("e", "E", Action.MOVE, "FE", "N"), "E")):
            with self.subTest(order=order.action):
                with parite_fuzz.before_p2(PROFILE):
                    self.assertEqual(refusal(state, order), "blocage_industriel_variable_hors_tranche")
                self.assertIsNone(refusal(state, order))
                self.assertEqual(deposit(state, player, order), set())
        # L'émigration et le budget du poids 1 : la flotte étrangère est supposée en guerre.
        # 10 VC de M contre 2 VP : les 3 industries d'E0 sont bloquées ; l'émigration dépasse le budget.
        state = setup(war("FM", "M", "E0", 10), war("FF", "E", "N", 1, peaceful=True),
                      E0={"industries": 3, "vp": 2, "mp": 9})
        emigrate = Order("e", "E", Action.EMIGRATE, "E0", "N", 2)
        with parite_fuzz.before_p2(PROFILE):
            self.assertEqual(refusal(state, emigrate), "emigration_et_blocage_hors_tranche")
        # NBL-D160 (lot P7) : la base n'exécute plus que ce que le budget du poids 1 couvre et refuse l'ordre
        # (`budget_du_poids_1_insuffisant`), au lieu du tour ; lot G (NBL-D193) : la garde refuse toujours
        # l'émigration et la recherche, dont un autre ordre du lot peut dépendre.
        research = Order("e", "E", Action.RESEARCH_DEP, "E0", amount=2)
        for order in (emigrate, research):
            with self.subTest(order=order.action):
                with parite_fuzz.before_p7(PROFILE):
                    self.assertEqual(refusal(state, order), "budget_de_production_insuffisant")
                self.assertEqual([(o.applied, o.reason) for o in finish(order, state=state).outcomes],
                                 [(False, HIDDEN_BUDGET_REFUSAL)])
                self.assertEqual(deposit(state, "E", order), {"budget_sous_blocage_hors_tranche"})

    def test_capture_of_an_envelope(self):
        # Enveloppe vide de P sur N, et flotte en paix de M qui y voit : la flotte en guerre FM l'attribuerait.
        state = setup(war("FM", "M", "M0", 4), war("FQ", "M", "N", 1, peaceful=True),
                      Fleet("FZ", "P", "N", 0, 0, 0, False))
        move = Order("m", "M", Action.MOVE, "FM", "N")
        with parite_fuzz.before_p3(PROFILE):
            self.assertEqual(refusal(state, move), "posture_enveloppe_capturee_hors_tranche")
            self.assertEqual(deposit(state, "M", move), {"capture_en_orbite_hors_tranche"})
        # NBL-D105 (lot P3) : la base applique D15 (FZ passe à M, en guerre) ; la garde accepte.
        self.assertIsNone(refusal(state, move))
        self.assertEqual(deposit(state, "M", move), set())
        fz = next(f for f in finish(move, state=state).final.fleets if f.id == "FZ")
        self.assertEqual((fz.owner, fz.peaceful), ("M", False))
        self.assertEqual(self.draws_raising(state, move, idle=3), set())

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
        # Mine M0 de M (capacité 2, 8 industries, 10 habitants). Depuis NBL-D89 (lot P4), la base
        # compte la main-d'œuvre de la mine selon D13 : le tour se résout (7 industries actives) et
        # les tours suivants sans ordre aussi ; lot G (NBL-D196) : la garde ne refuse plus une mine humaine.
        state = as_mine(setup(M0={"industries": 8, "mp": 20}), "M0")
        build = Order("m", "M", Action.BUILD_VI, "M0", amount=2)
        self.assertIsNone(refusal(state, build))
        self.assertEqual(next(w for w in finish(build, state=state).final.worlds if w.id == "M0").active, 7)
        self.assertIsNone(chain(state, (build,), 0, 3))
        self.assertEqual(deposit(state, "M", build), set())
        roomy = as_mine(setup(M0={"industries": 3, "mp": 20, "population": 20}), "M0")
        self.assertEqual(deposit(roomy, "M", build), set())
        self.assertIsNone(refusal(roomy, build))

    def test_research_beyond_the_ceiling(self):
        # Robotron M au plafond (ATT 10, DEF 10, RAD 3) : 2 UP de plus lèvent dans la base (IV.3).
        for field, action in (("att", Action.RESEARCH_ATT), ("defence", Action.RESEARCH_DEF),
                              ("rad", Action.RESEARCH_RAD)):
            with self.subTest(action=action):
                state = setup(players={"M": {field: 3 if field == "rad" else 10}},
                              M0={"industries": 6, "mp": 20, "population": 20})
                research = Order("m", "M", action, "M0", amount=2)
                self.assertEqual(refusal(state, research), "up_au_dela_du_plafond")
                self.assertEqual(deposit(state, "M", research), {"up_au_dela_du_plafond"})
        # ATT 9 et 10 UP (coût 10) : le plafond est atteint exactement, accepté et résolu.
        state = setup(players={"M": {"att": 9}}, M0={"industries": 10, "mp": 30, "population": 30})
        research = Order("m", "M", Action.RESEARCH_ATT, "M0", amount=10)
        self.assertEqual(deposit(state, "M", research), set())
        self.assertIsNone(refusal(state, research))

    def test_explicit_load_beyond_the_stock(self):
        # 3 MP demandées sur M0 qui n'en a qu'1 : la base ne sait pas réduire la quantité.
        state = setup(war("FM", "M", "M0", 2, 4), M0={"mp": 1})
        load = Order("m", "M", Action.LOAD_MP, "FM", amount=3)
        self.assertEqual(refusal(state, load), "quantite_chargement_mp_hors_tranche")
        self.assertEqual(deposit(state, "M", load), {"quantite_chargement_mp_hors_tranche"})
        # Le stock compte les dépenses du lot sur le monde : 9 MP, 6 construites, 3 chargées.
        state = setup(war("FM", "M", "M0", 2, 4), M0={"mp": 9, "industries": 6, "population": 20})
        build = Order("b", "M", Action.BUILD_VI, "M0", amount=6)
        self.assertEqual(deposit(state, "M", build, Order("m", "M", Action.LOAD_MP, "FM", amount=3)), set())
        self.assertIsNone(refusal(state, build, Order("m", "M", Action.LOAD_MP, "FM", amount=3)))
        self.assertEqual(deposit(state, "M", build, Order("m", "M", Action.LOAD_MP, "FM", amount=4)),
                         {"quantite_chargement_mp_hors_tranche"})
        self.assertEqual(refusal(state, build, Order("m", "M", Action.LOAD_MP, "FM", amount=4)),
                         "quantite_chargement_mp_hors_tranche")

    def test_two_loads_on_one_world(self):
        state = setup(war("FM", "M", "M0", 5), war("FN", "M", "M0", 5), M0={"mp": 3})
        loads = (Order("m1", "M", Action.LOAD_MP, "FM", amount=2), Order("m2", "M", Action.LOAD_MP, "FN", amount=2))
        self.assertEqual(refusal(state, *loads), "conflit_chargement_mp_hors_tranche")
        self.assertEqual(deposit(state, "M", *loads), {"conflit_chargement_mp_hors_tranche"})
        self.assertEqual(deposit(state, "M", loads[0]), set())
        self.assertIsNone(refusal(state, loads[0]))

    def test_emigration_to_a_disputed_neutral_mine(self):
        # Les émigrants de M prennent la mine neutre N au poids 5 ; FK (K, en guerre) la dispute
        # à la capture : la base ne sait pas neutraliser la mine.
        emigrate = Order("m", "M", Action.EMIGRATE, "M0", "N", 3)
        state = setup(war("FM", "M", "N", 5), war("FK", "K", "N", 5), N={"mining_capacity": 2},
                      M0={"industries": 6, "population": 20})
        with parite_fuzz.before_p3(PROFILE):
            self.assertEqual(refusal(state, emigrate), "neutralisation_miniere_hors_tranche")
            self.assertEqual(deposit(state, "M", emigrate), {"capture_en_orbite_hors_tranche"})
        # NBL-D105 (lot P3) : la base neutralise la mine disputée ; la garde accepte, lot et tours suivants
        # sans ordre se résolvent.
        self.assertIsNone(refusal(state, emigrate))
        self.assertEqual(deposit(state, "M", emigrate), set())
        self.assertEqual(self.draws_raising(state, emigrate, idle=3), set())
        # Sans flotte d'un autre joueur, la mine est prise sans dispute : accepté.
        alone = setup(war("FM", "M", "N", 5), N={"mining_capacity": 2}, M0={"industries": 6, "population": 20})
        self.assertEqual(deposit(alone, "M", emigrate), set())
        self.assertIsNone(refusal(alone, emigrate))

    def test_emigration_to_a_full_foreign_mine(self):
        # FM, en paix, fait observer E0, mine pleine d'E (20 sur 20) : 2 arrivants de plus lèvent.
        emigrate = Order("m", "M", Action.EMIGRATE, "M0", "E0", 2)
        state = as_mine(setup(war("FM", "M", "E0", 3, peaceful=True), E0={"population": 20, "cap": 20, "industries": 4},
                              M0={"industries": 6, "population": 20}), "E0")
        self.assertEqual(refusal(state, emigrate), "surpopulation_et_mine_hors_tranche")
        self.assertEqual(deposit(state, "M", emigrate), {"surpopulation_et_mine_hors_tranche"})
        # Monde non minier : jusqu'à 10 arrivants au-delà du plafond, comme dans la base.
        plain = setup(war("FM", "M", "E0", 3, peaceful=True), E0={"population": 20, "cap": 20, "industries": 4},
                      M0={"industries": 6, "population": 20})
        self.assertEqual(deposit(plain, "M", emigrate), set())
        self.assertIsNone(refusal(plain, emigrate))

    def draws_raising(self, state, *orders, idle=1, seeds=40):
        """Codes de la base sur `seeds` tirages : le lot seul, puis `idle` tours sans ordre."""
        return {bad[1] for k in range(seeds) if (bad := chain(state, orders, k, idle))}

    def test_route_longer_than_the_dep_after_research(self):
        # B1 : DEP 3 de M, crédit 8 sur 10 UP par niveau. 1 UP de recherche ne suffit pas pour
        # 4 sauts : l'aperçu l'admet sous condition, la base lève `dep_insuffisant`.
        state = setup(war("FM", "M", "M0", 4, peaceful=True), war("FQ", "M", "N", 1, peaceful=True),
                      players={"M": {"dep_credit": 8}}, M0={"industries": 10, "population": 20, "mp": 30})
        route = RouteOrder("r", "M", Action.ROUTE, "FM", None, None, ("N", "M0", "N", "M0"))
        short = Order("d", "M", Action.RESEARCH_DEP, "M0", amount=1)
        self.assertEqual(refusal(state, route, short), "dep_insuffisant")
        self.assertEqual(deposit(state, "M", route, short), {"dep_insuffisant"})
        enough = replace(short, amount=2)
        self.assertEqual(deposit(state, "M", route, enough), set())
        self.assertIsNone(refusal(state, route, enough))

    def test_emigration_to_an_own_overcrowded_world(self):
        # B2 a : J0 à M, 28 habitants pour 20 places. Au pire, aucun excédentaire ne meurt à
        # l'ouverture : 28 + 5 > 30 lève selon le tirage ; 28 + 2 passe toujours.
        state = setup(M0={"industries": 10, "population": 20, "mp": 30},
                      J0={"owner": "M", "population": 28, "cap": 20})
        five = Order("e", "M", Action.EMIGRATE, "M0", "J0", 5)
        self.assertEqual(self.draws_raising(state, five), {"surpopulation_a_l_arrivee"})
        self.assertEqual(deposit(state, "M", five), {"surpopulation_a_l_arrivee"})
        two = replace(five, amount=2)
        self.assertEqual(deposit(state, "M", two), set())
        self.assertEqual(self.draws_raising(state, two), set())

    def test_budget_of_an_own_overcrowded_world(self):
        # B2 b : M0 à 28 habitants pour 20 places, 30 industries : au pire, 20 UP après l'ouverture.
        state = setup(M0={"industries": 30, "population": 28, "cap": 20, "mp": 60})
        build = Order("b", "M", Action.BUILD_VI, "M0", amount=23)
        with parite_fuzz.before_p7(PROFILE):
            self.assertEqual(self.draws_raising(state, build), {"budget_de_production_insuffisant"})
        # NBL-D160 (lot P7) : les 23 UP tiennent dans le budget d'ouverture (28) ; selon les pertes tirées, l'ordre
        # s'exécute ou est refusé (`budget_du_poids_1_insuffisant`), sans lever. La garde refuse toujours.
        self.assertEqual(self.draws_raising(state, build), set())
        reasons = {next(o.reason for o in finish(build, state=state, draws=seeded_draws(k)).outcomes)
                   for k in range(40)}
        self.assertEqual(reasons, {None, HIDDEN_BUDGET_REFUSAL})
        self.assertEqual(deposit(state, "M", build), {"budget_de_production_insuffisant"})
        fits = replace(build, amount=20)
        self.assertEqual(deposit(state, "M", fits), set())
        self.assertEqual(self.draws_raising(state, fits), set())

    def test_war_on_a_protected_industrial_mine(self):
        # B3 : E0, mine d'E (4 industries, 5 VP). Depuis NBL-D55, la base relève le blocage d'une
        # mine : la mise en guerre seule se résout ; depuis NBL-D103 (lot P2), la garde l'accepte, et
        # la base reprend le relevé quand les VC d'une flotte en guerre changent en cours de tour.
        mine = {"industries": 4, "vp": 5, "population": 20, "cap": 30}
        state = as_mine(setup(war("FM", "M", "E0", 10, peaceful=True), E0=mine), "E0")
        self.assertIsNone(chain(state, (), 0, 2))
        set_war = Order("w", "M", Action.SET_WAR, "FM")
        self.assertIsNone(refusal(state, set_war))
        self.assertEqual(deposit(state, "M", set_war), set())
        # Mêmes conséquences, autres chemins : VC versés à une flotte en guerre, arrivée en guerre.
        armed = as_mine(setup(war("FM", "M", "E0", 0, 3), war("FN", "M", "E0", 5, peaceful=True), E0=mine), "E0")
        give = Order("t", "M", Action.TRANSFER_VC, "FN", "FM", 2)
        coming = as_mine(setup(war("FM", "M", "N", 6), war("FN", "M", "E0", 5, peaceful=True), E0=mine), "E0")
        move = Order("m", "M", Action.MOVE, "FM", "E0")
        for lot, order in ((armed, give), (coming, move)):
            with self.subTest(order=order.action):
                with parite_fuzz.before_p2(PROFILE):
                    self.assertEqual(chain(lot, (order,), 0, 2), (0, "blocage_industriel_variable_hors_tranche"))
                self.assertIsNone(chain(lot, (order,), 0, 2))
                self.assertEqual(deposit(lot, "M", order), set())

    def test_fleet_emptied_by_its_own_lot_does_not_leave(self):
        # B4 : FM0 donne ses 2 VC à FM1 (poids 11) puis part (poids 14) : la base la laisse sur
        # P0, protégé par P, comme enveloppe vide d'un tiers.
        state = setup(war("FM0", "M", "P0", 2, peaceful=True), war("FM1", "M", "P0", 7, peaceful=True),
                      war("FP", "P", "E0", 1, peaceful=True), P0={"vi": 2, "population": 20})
        give = Order("t", "M", Action.TRANSFER_VC, "FM0", "FM1", 2)
        leave = Order("m", "M", Action.MOVE, "FM0", "E0")
        with parite_fuzz.before_p3(PROFILE):
            self.assertEqual(refusal(state, give, leave), "enveloppe_tierce_sur_monde_protege_hors_tranche")
        # NBL-D105 (lot P3) : seul camp en guerre (ses 2 VI), P prend l'enveloppe FM0, en guerre (D15).
        self.assertIsNone(refusal(state, give, leave))
        fm0 = next(f for f in finish(give, leave, state=state).final.fleets if f.id == "FM0")
        self.assertEqual((fm0.owner, fm0.world, fm0.peaceful), ("P", "P0", False))
        # Lot G (NBL-D194) : la garde ne refuse plus le départ d'une flotte que le lot vide ; elle reste sur place.
        self.assertEqual(deposit(state, "M", give, leave), set())
        self.assertIsNone(chain(state, (give, leave), 0, 3))
        # Sans le transfert, le départ est admis et résolu.
        self.assertEqual(deposit(state, "M", leave), set())
        self.assertIsNone(refusal(state, leave))

    def test_emigration_to_a_foreign_mine_short_of_workers(self):
        # E0, mine d'E (capacité 2) d'un seul habitant : avant NBL-D89, 2 arrivants de M comptaient
        # comme migrants à la mise au point et changeaient l'extraction (`emigration_et_mine_hors_tranche`).
        # Depuis NBL-D89 (lot P4), ils y travaillent dès ce tour (D13) : la base résout ; lot G (NBL-D196) :
        # la garde ne refuse plus.
        state = as_mine(setup(war("FM", "M", "E0", 3, peaceful=True), E0={"population": 1, "cap": 20},
                              M0={"industries": 6, "population": 20}), "E0")
        emigrate = Order("e", "M", Action.EMIGRATE, "M0", "E0", 2)
        self.assertEqual(self.draws_raising(state, emigrate, idle=2), set())
        self.assertEqual(deposit(state, "M", emigrate), set())

    def test_protection_on_a_world_that_may_turn_neutral(self):
        # N à M, 2 habitants pour 0 place : l'ouverture peut les tuer tous et rendre N neutre avant
        # le poids 11, où la base refuse de verser des VC aux protections d'un monde neutre.
        state = setup(war("FM", "M", "N", 5), N={"owner": "M", "population": 2, "cap": 0})
        self.assertEqual(self.draws_raising(state), set())
        protect = Order("t", "M", Action.TRANSFER_VC_TO_VP, "FM", amount=1)
        self.assertEqual(self.draws_raising(state, protect), {"protection_de_monde_neutre_hors_tranche"})
        self.assertEqual(deposit(state, "M", protect), {"protection_de_monde_neutre_hors_tranche"})

    def test_industry_on_an_own_mine_counts_for_the_next_turn(self):
        # M0, mine de M (capacité 5, palier au tour suivant), 6 industries, 12 habitants au plafond :
        # avant NBL-D89, une industrie de plus ne levait pas ce tour, mais le tour suivant sans ordre
        # (`industrie_et_main_d_oeuvre_miniere_hors_tranche`). Depuis NBL-D89 (lot P4), D13 limite
        # les industries actives et les deux tours se résolvent ; lot G (NBL-D196) : la garde ne refuse plus.
        state = as_mine(setup(M0={"industries": 6, "population": 12, "cap": 12, "vi": 12, "mp": 45}),
                        "M0", capacity=5, turns=5)
        self.assertEqual(self.draws_raising(state, idle=2), set())
        convert = Order("c", "M", Action.CONVERT_VI_TO_INDUSTRY, "M0", amount=1)
        self.assertEqual(self.draws_raising(state, convert, idle=2), set())
        self.assertEqual(deposit(state, "M", convert), set())

    def test_round_trip_route_stays_on_its_orbit(self):
        # B1 (3e revue) : un trajet M0 → N → M0 ramène FM sur M0 à l'étape de capture ; en guerre,
        # elle y attribuerait l'enveloppe neutre FX.
        state = setup(war("FM", "M", "M0", 4, peaceful=True), Fleet("FX", None, "M0", 0, 0, 0, False),
                      war("FN", "M", "N", 1, peaceful=True))
        trip = RouteOrder("r", "M", Action.ROUTE, "FM", None, None, ("N", "M0"))
        to_war = Order("w", "M", Action.SET_WAR, "FM")
        self.assertEqual(self.draws_raising(state), set())
        with parite_fuzz.before_p3(PROFILE):
            self.assertEqual(self.draws_raising(state, to_war, trip), {"posture_enveloppe_capturee_hors_tranche"})
            self.assertEqual(deposit(state, "M", to_war, trip), {"capture_en_orbite_hors_tranche"})
        # NBL-D105 (lot P3) : FM, revenue en guerre, prend FX selon D15 ; accepté et résolu.
        self.assertEqual(self.draws_raising(state, to_war, trip), set())
        self.assertEqual(deposit(state, "M", to_war, trip), set())
        self.assertEqual(deposit(state, "M", trip), set())
        self.assertEqual(self.draws_raising(state, trip), set())

    def test_zero_ceiling_world_may_turn_neutral_at_opening(self):
        # B2 (3e revue) : 1 habitant pour 0 place ; l'ouverture peut le tuer et rendre le monde neutre.
        # a) Tir sur les protections de E0 : la base refuse le tir sur un monde neutre.
        state = setup(war("FM", "M", "E0", 4, peaceful=True), E0={"population": 1, "cap": 0, "vi": 1})
        fire = Order("f", "M", PFIRE, "FM")
        self.assertEqual(self.draws_raising(state), set())
        self.assertEqual(self.draws_raising(state, fire), {"tir_protections_ou_orbite_invalide"})
        self.assertEqual(deposit(state, "M", fire), {"tir_protections_ou_orbite_invalide"})
        self.assertEqual(deposit(setup(war("FM", "M", "E0", 4, peaceful=True),
                                       E0={"population": 1, "cap": 1, "vi": 1}), "M", fire), set())
        # b) FA vidée par le lot sur M0 (à M, plafond 0) à côté de FB en guerre.
        state = setup(war("FA", "M", "M0", 2, peaceful=True), war("FB", "M", "M0", 3), M0={"population": 1, "cap": 0})
        give = Order("t", "M", Action.TRANSFER_VC, "FA", "FB", 2)
        self.assertEqual(self.draws_raising(state), set())
        with parite_fuzz.before_p3(PROFILE):
            self.assertEqual(self.draws_raising(state, give), {"enveloppe_monde_sans_population_hors_tranche"})
            self.assertEqual(deposit(state, "M", give), {"capture_en_orbite_hors_tranche"})
        # NBL-D105 (lot P3) : FB, seule en guerre, garde l'enveloppe FA (D15) même si M0 se vide.
        self.assertEqual(self.draws_raising(state, give), set())
        self.assertEqual(deposit(state, "M", give), set())
        # ... même si un émigrant du lot garde M0 ce tour : l'excédent peut mourir au tour suivant.
        state = setup(war("FA", "M", "N", 2, peaceful=True), war("FB", "M", "N", 3),
                      N={"owner": "M", "population": 1, "cap": 0}, M0={"population": 20, "industries": 5, "mp": 20})
        settle = Order("e", "M", Action.EMIGRATE, "M0", "N", 1)
        with parite_fuzz.before_p3(PROFILE):
            self.assertEqual(self.draws_raising(state, give, settle, idle=3),
                             {"enveloppe_monde_sans_population_hors_tranche"})
            self.assertEqual(deposit(state, "M", give, settle), {"capture_en_orbite_hors_tranche"})
        self.assertEqual(self.draws_raising(state, give, settle, idle=3), set())
        self.assertEqual(deposit(state, "M", give, settle), set())
        self.assertEqual(deposit(state, "M", settle), set())
        # c) Trajet par N (à M, protégé, plafond 0) : N peut être neutre et protégé au poids 14.
        state = setup(war("FM", "M", "M0", 4, peaceful=True), war("FQ", "M", "E0", 1, peaceful=True),
                      N={"owner": "M", "population": 1, "cap": 0, "vi": 1})
        route = RouteOrder("r", "M", Action.ROUTE, "FM", None, None, ("N", "E0"))
        self.assertEqual(self.draws_raising(state), set())
        self.assertEqual(self.draws_raising(state, route), {"interaction_en_trajet_hors_tranche"})
        self.assertEqual(deposit(state, "M", route), {"interaction_en_trajet_hors_tranche"})
        # d) Enveloppe laissée sur N protégé qui redevient neutre (`enveloppe_protection_neutre_hors_tranche`).
        state = setup(war("FA", "M", "N", 2, peaceful=True), war("FB", "M", "N", 3, peaceful=True),
                      N={"owner": "M", "population": 1, "cap": 0, "vi": 1})
        self.assertEqual(self.draws_raising(state), set())
        with parite_fuzz.before_p3(PROFILE):
            self.assertEqual(self.draws_raising(state, give), {"enveloppe_protection_neutre_hors_tranche"})
            self.assertEqual(deposit(state, "M", give), {"capture_en_orbite_hors_tranche"})
        # NBL-D105 (lot P3) : le VI du neutre compte comme un camp ; FA devient neutre, sans levée.
        self.assertEqual(self.draws_raising(state, give), set())
        self.assertEqual(deposit(state, "M", give), set())

    def test_taking_a_neutral_industrial_world(self):
        # I1 (3e revue) : FM prend N, neutre et industriel, sans flotte étrangère publiée : accepté,
        # résolu, et les tours suivants sans ordre passent.
        state = setup(war("FM", "M", "M0", 4), war("FN", "M", "N", 1, peaceful=True), N={"industries": 3})
        move = Order("m", "M", Action.MOVE, "FM", "N")
        self.assertEqual(deposit(state, "M", move), set())
        self.assertEqual(self.draws_raising(state, move, idle=3), set())
        # Avec une flotte d'E publiée sur N (attitude inconnue de M) : refusée avant le lot G (M2), acceptée depuis
        # (NBL-D195) ; la base relève le blocage IV.7 au tour suivant, quelle que soit l'attitude de FE.
        watched = setup(war("FM", "M", "M0", 4), war("FN", "M", "N", 1, peaceful=True),
                        war("FE", "E", "N", 2, peaceful=True), N={"industries": 3})
        self.assertEqual(deposit(watched, "M", move), set())
        self.assertEqual(self.draws_raising(watched, move, idle=3), set())
        hostile = replace(watched, fleets=tuple(replace(f, peaceful=False) if f.id == "FE" else f
                                                for f in watched.fleets))
        self.assertEqual(self.draws_raising(hostile, move, idle=3), set())

    def test_converting_vi_on_a_world_that_may_empty(self):
        # Revue finale : M0 (population 1, plafond 0) peut redevenir neutre à l'ouverture ; la conversion
        # de VI en industrie y lèverait `industrie_monde_non_possede`, même avec des émigrants du lot.
        conv = Order("c", "M", Action.CONVERT_VI_TO_INDUSTRY, "M0", amount=1)
        state = setup(war("FM", "M", "M0", 4, peaceful=True),
                      M0={"population": 1, "cap": 0, "industries": 4, "vi": 6, "vp": 3, "mp": 26})
        self.assertEqual(self.draws_raising(state), set())
        self.assertEqual(deposit(state, "M", conv), {"industrie_monde_non_possede"})
        fed = setup(war("FM", "M", "M0", 4, peaceful=True),
                    M0={"population": 1, "cap": 0, "industries": 4, "vi": 6, "vp": 3, "mp": 26},
                    N={"owner": "M", "population": 20, "cap": 30, "industries": 3, "mp": 10})
        emi = Order("e", "M", Action.EMIGRATE, "N", "M0", 3)
        self.assertEqual(deposit(fed, "M", conv, emi), {"industrie_monde_non_possede"})
        # Plafond 1 et population 3 : le monde ne se vide jamais ; la conversion est acceptée et tient.
        safe = setup(war("FM", "M", "M0", 4, peaceful=True),
                     M0={"population": 3, "cap": 1, "industries": 4, "vi": 6, "mp": 26})
        self.assertEqual(deposit(safe, "M", conv), set())
        self.assertEqual(self.draws_raising(safe, conv, idle=1), set())

    def test_capture_risk_is_incremental(self):
        # I2 (3e revue) : FE (E, attitude non publiée) et l'enveloppe neutre FX sur N vide. Si FE est en
        # guerre, la base lève déjà sans aucun ordre : le départ en paix de FM n'y change rien.
        state = setup(war("FM", "M", "N", 2, peaceful=True), war("FE", "E", "N", 3, peaceful=True),
                      Fleet("FX", None, "N", 0, 0, 0, False), N={"population": 0})
        move = Order("m", "M", Action.MOVE, "FM", "M0")
        self.assertEqual(deposit(state, "M", move), set())
        self.assertEqual(self.draws_raising(state, move, idle=3), set())
        hostile = replace(state, fleets=tuple(replace(f, peaceful=False) if f.id == "FE" else f for f in state.fleets))
        with parite_fuzz.before_p3(PROFILE):
            self.assertEqual(self.draws_raising(hostile), {"enveloppe_monde_sans_population_hors_tranche"})
        # Depuis NBL-D105 (lot P3), la base attribue FX à E (D15) : plus de levée sans ordre.
        self.assertEqual(self.draws_raising(hostile), set())

    def test_other_profiles_are_unchanged_at_deposit(self):
        # La garde ne vaut que pour `robotron-combat/1` : la base accepte le même tir au dépôt.
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 3))
        fire = Order("m", "M", FIRE, "FM", "FE")
        self.assertEqual(deposit(as_emperors(state), "M", fire), set())

    def test_guard_reads_only_the_published_report(self):
        state = setup(war("FM", "M", "E0", 6), war("FE", "E", "E0", 3))
        me = next(p for p in state.players if p.id == "M")
        fire = (Order("m", "M", FIRE, "FM", "FE"), Order("r", "M", Action.MOVE, "FM", "K0"))
        self.assertEqual(combat_guard(view("M", state), me, fire),
                         {"arrivee_en_guerre_monde_non_observe_hors_tranche": ("r",)})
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


# --- Tirage non biaisé, sur les vrais rapports publiés -------------------------------------------

MAXIMA = {"robotron": (10, 10), "empereur": (12, 10), "antiquaire": (10, 12)}
ROLES = (("R", "robotron"), ("S", "robotron"), ("E", "empereur"), ("A", "antiquaire"))
RESEARCH = (Action.RESEARCH_ATT, Action.RESEARCH_DEF, Action.RESEARCH_CAR, Action.RESEARCH_DEP,
            Action.RESEARCH_RAD, Action.RESEARCH_ALI)


def fuzz_state(rng, seed):
    """Petite galaxie : deux Robotrons, un Empereur, un Antiquaire ; ATT, DEF, DEP, RAD, ALI et crédits aléatoires.

    Mondes industriels, protections (souvent mixtes), stocks de MP, mondes possédés en surpopulation
    (jusqu'au plafond plus 10), mines possédées (protégées ou non, industrielles ou non) ou neutres ;
    chaîne de mondes (longs trajets) et raccourcis ; DEP de 3 à 7 avec crédit ; flottes de 1 à 25
    vaisseaux, VT souvent chargés, postures aléatoires, le plus souvent dans une à trois orbites
    communes (dont les mines).
    """
    from nebula.coloniser import ObservationResearchPlayer
    count = rng.randint(5, 8)
    ids = [f"W{i}" for i in range(count)]
    links = {w: set() for w in ids}
    for i in range(count - 1):
        links[ids[i]].add(ids[i + 1])
        links[ids[i + 1]].add(ids[i])
    for _ in range(rng.randint(0, count // 2)):
        a, b = rng.sample(ids, 2)
        links[a].add(b)
        links[b].add(a)
    owners = [p for p, _ in ROLES]
    rng.shuffle(owners)
    worlds = []
    for i, w in enumerate(ids):
        owner = owners[i] if i < 4 else (rng.choice(owners) if rng.random() < 0.4 else None)
        population = rng.randint(1, 40) if owner else rng.choice((0, 0, rng.randint(1, 15)))
        cap = rng.randint(population, population + 30)
        industries = rng.choice((0, rng.randint(1, 10), rng.randint(5, 25))) if owner else 0
        if owner and rng.random() < 0.25:
            cap = max(1, population - rng.randint(1, 10))  # Surpopulation d'ouverture.
            industries = rng.choice((industries, population))
        vi, vp = (rng.choice((0, 0, rng.randint(1, 8))), rng.choice((0, 0, rng.randint(1, 8)))) if owner else (0, 0)
        world = World(w, tuple(sorted(links[w])), (i, 3 * i), owner, population, cap, industries,
                      rng.randint(0, 30), 0, vp, vi)
        roll = rng.random()
        if owner and roll < 0.22:
            data = {f.name: getattr(world, f.name) for f in fields(World)}
            capacity = rng.randint(1, 4)
            industries = min(industries, 6)
            population = industries + capacity + rng.randint(1, 10)
            data.update(mining_capacity=capacity, industries=industries, population=population,
                        cap=max(cap, population))
            if rng.random() < 0.5:
                data.update(vi=0, vp=0)
            world = MiningWorld(**data, possession_turns=rng.randint(1, 5))
        elif not owner and roll < 0.15:
            world = replace(world, mining_capacity=rng.randint(1, 4))
        worlds.append(world)
    players = []
    for ident, role in ROLES:
        att, defence, dep = rng.randint(1, MAXIMA[role][0]), rng.randint(1, MAXIMA[role][1]), rng.randint(3, 7)
        players.append(ObservationResearchPlayer(
            ident, role, rng.choice((0, 1)), rng.randint(1, 3), dep, rng.randint(1, 3), 0, att, defence,
            dep_credit=rng.randint(0, 9) if dep < 7 else 0, car_credit=rng.randint(0, 7),
            att_credit=rng.randint(0, 3) if att < MAXIMA[role][0] else 0,
            def_credit=rng.randint(0, 3) if defence < MAXIMA[role][1] else 0))
    mines = [w.id for w in worlds if w.mining_capacity and w.owner]
    arenas = rng.sample(ids, rng.randint(1, 3)) + (mines[:1] if rng.random() < 0.5 else [])
    fleets = []
    for ident, _ in ROLES:
        mine = [w.id for w in worlds if w.owner == ident]
        for n in range(rng.randint(1, 4)):
            size = rng.randint(1, 25)
            vt = rng.choice((0, 0, rng.randint(0, size)))
            cargo = rng.randint(0, vt) if vt and rng.random() < 0.6 else 0
            roll = rng.random()
            where = rng.choice(arenas) if roll < 0.6 else rng.choice(mine) if roll < 0.8 else rng.choice(ids)
            fleets.append(Fleet(f"F{ident}{n}", ident, where, size - vt, vt, cargo, rng.random() < 0.3))
    return Snapshot(f"r2-{seed}", 1, "v1", PROFILE, 40, tuple(players), tuple(worlds),
                    tuple(sorted(fleets, key=lambda f: f.id)))


def fuzz_orders(rng, state, ident):
    """Lot d'un joueur seul, tiré sans regarder les autres lots ni les limites de la base.

    Toutes les familles d'ordres du profil, jusqu'à quatre par flotte et trois par monde : postures,
    tirs directs et conditionnels sur une flotte étrangère quelconque de l'orbite (donc souvent
    concentrés), tirs sur protections, déplacements et trajets jusqu'à DEP + 2 sauts, transferts VC
    et VT (dont ceux qui vident une flotte avant son départ), sondages multiples, VC vers VI ou VP,
    chargement et déchargement de MP (quantité explicite ou non), constructions VC, VT, VI et VP,
    industries construites et transformées, six recherches (DEP surtout de faible montant),
    agrandissement du plafond, émigration (souvent vers ses propres mondes, avec agrandissement du
    plafond d'arrivée), VI et VP échangés ou versés à une flotte.
    """
    worlds = {w.id: w for w in state.worlds}
    own = [f for f in state.fleets if f.owner == ident]
    dep = next(p.dep for p in state.players if p.id == ident)
    orders = []

    def new(action, subject, target=None, amount=None, path=None):
        oid = f"{ident.lower()}{len(orders) + 1}"
        orders.append(RouteOrder(oid, ident, action, subject, None, None, tuple(path)) if path
                      else Order(oid, ident, action, subject, target, amount))

    for f in own:
        site = worlds[f.world]
        foes = [g for g in state.fleets if g.world == f.world and g.owner != ident]
        mates = [g for g in own if g.world == f.world and g.id != f.id]
        steps = ("posture", "fire", "pfire", "move", "route", "give", "take", "probe", "vcvi", "cargo", "build", "feed")
        for step in rng.sample(steps, rng.choice((1, 1, 2, 3, 4))):
            if step == "posture" and site.mining_capacity and site.owner not in (None, ident) and f.peaceful:
                new(Action.SET_WAR, f.id)  # Mine d'un autre joueur, protégée ou non.
            elif step == "posture" and rng.random() < 0.5:
                new(rng.choice((Action.SET_WAR, Action.SET_PEACE)), f.id)
            elif step == "fire" and foes:
                new(rng.choice((FIRE, CFIRE)), f.id, rng.choice(foes).id)
            elif step == "pfire" and site.owner not in (None, ident):
                new(PFIRE, f.id)
            elif step == "move":
                new(Action.MOVE, f.id, rng.choice(site.links))
            elif step == "route":
                path = [rng.choice(site.links)]
                for _ in range(rng.randint(1, dep + 1)):
                    path.append(rng.choice(worlds[path[-1]].links))
                new(Action.ROUTE, f.id, path=path)
                homes = [w.id for w in state.worlds if w.owner == ident]
                if len(path) > dep and homes and rng.random() < 0.6:
                    new(Action.RESEARCH_DEP, rng.choice(homes), None, rng.randint(1, 3))
            elif step == "give" and mates:
                new(rng.choice((Action.TRANSFER_VC, Action.TRANSFER_VT)), f.id, rng.choice(mates).id,
                    rng.choice((rng.randint(1, 5), max(1, f.vc), max(1, f.vt))))
                if f.vc and not f.vt and rng.random() < 0.3:
                    # La flotte donne tout puis part : elle reste sur place, vide (poids 11 puis 14).
                    new(Action.TRANSFER_VC, f.id, rng.choice(mates).id, f.vc)
                    new(Action.MOVE, f.id, rng.choice(site.links))
            elif step == "take" and mates:
                new(rng.choice((Action.TRANSFER_VC, Action.TRANSFER_VT)), rng.choice(mates).id, f.id, rng.randint(1, 5))
            elif step == "probe":
                for _ in range(rng.randint(1, 3)):
                    new(Action.PROBE_VC, f.id, rng.choice(site.links))
            elif step == "vcvi" and site.owner == ident:
                new(rng.choice((Action.TRANSFER_VC_TO_VI, Action.TRANSFER_VC_TO_VP)), f.id, None, rng.randint(1, 4))
            elif step == "cargo":
                new(rng.choice((Action.LOAD_MP, Action.UNLOAD_MP)), f.id, None, rng.choice((None, rng.randint(1, 5))))
            elif step == "build" and site.owner == ident:
                new(rng.choice((Action.BUILD_VC, Action.BUILD_VT)), site.id, f.id, rng.randint(1, 4))
            elif step == "feed" and site.owner == ident and (site.vi or site.vp):
                new(rng.choice((Action.TRANSFER_VI_TO_FLEET, Action.TRANSFER_VP_TO_FLEET)), site.id, f.id,
                    rng.randint(1, 3))
    for w in state.worlds:
        if w.owner != ident:
            continue
        if w.population > w.cap and rng.random() < 0.5:
            # Monde propre en surpopulation : dépense entre le budget garanti et le budget publié.
            low, high = min(w.industries, w.cap, w.mp), min(w.industries, w.population, w.mp)
            if high:
                new(Action.BUILD_VI, w.id, None, rng.randint(max(1, low), high))
        for _ in range(rng.randint(0, 3)):
            roll = rng.random()
            if roll < 0.12:
                new(rng.choice((Action.BUILD_VI, Action.BUILD_VP)), w.id, None, rng.randint(1, 3))
            elif roll < 0.2:
                new(rng.choice((Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY)), w.id, None, 1)
            elif roll < 0.32:
                new(rng.choice(RESEARCH), w.id, None, rng.randint(1, 8))
            elif roll < 0.4:
                new(Action.RESEARCH_DEP, w.id, None, rng.randint(1, 3))
            elif roll < 0.47:
                new(Action.RAISE_POPULATION_CAP, w.id, None, rng.randint(1, 3))
            elif roll < 0.7 and w.population > 1:
                target = rng.choice(w.links)
                new(Action.EMIGRATE, w.id, target, rng.randint(1, max(1, min(w.population // 2, rng.choice((3, 6, 12))))))
                if worlds[target].owner == ident and rng.random() < 0.4:
                    new(Action.RAISE_POPULATION_CAP, target, None, rng.randint(1, 5))
            elif roll < 0.8 and (w.vi or w.vp):
                new(rng.choice((Action.VP_TO_VI, Action.VI_TO_VP)), w.id, None, rng.randint(1, 3))
    rng.shuffle(orders)
    return tuple(orders)


def chain(state, orders, seed, idle):
    """Résout `orders` puis `idle` tours sans ordre ; rend (rang du tour, code) au premier refus, sinon None."""
    for k in range(1 + idle):
        try:
            result = finish(*(orders if k == 0 else ()), state=state, draws=seeded_draws(seed + k))
        except (InvalidTurn, UnsupportedScenario) as error:
            return k, str(error)
        state = replace(state, turn=state.turn + 1, revision=f"v{state.turn + 1}", worlds=result.final.worlds,
                        fleets=result.final.fleets, players=tuple(result.players), robots=result.robots,
                        bombs=result.bombs, population_cargo=result.population_cargo,
                        population_loading_grants=result.population_loading_grants,
                        population_unloading_grants=result.population_unloading_grants,
                        robot_cargo=result.robot_cargo)
    return None


def unobserved_places(report, orders):
    """Ordres du lot qui font entrer une flotte ou des émigrants dans un monde non observé ce tour."""
    knowledge = report.knowledge
    fresh = {w.id for w in knowledge.worlds
             if getattr(w, "seen_turn", None) == knowledge.turn and getattr(w, "details", None) is not None}
    return {o.id for o in orders
            if any(place not in fresh for place in (o.path if o.action is Action.ROUTE else (o.target,)
                                                    if o.action in (Action.MOVE, Action.EMIGRATE) else ()))}


# Refus de la base que seuls les ordres d'autres joueurs (ou un monde non observé) peuvent provoquer.
HIDDEN = frozenset(("blocage_industriel_variable_hors_tranche", "emigration_et_blocage_hors_tranche",
                    "tirs_concentres_protections_hors_tranche", "fuite_combat_hors_tranche",
                    "fuite_combat_non_isole_hors_tranche", "fuite_flotte_detruite_hors_tranche",
                    "combat_flotte_detruite_hors_tranche", "combat_flotte_vide_hors_tranche",
                    "interaction_en_trajet_hors_tranche", "traversee_monde_vise_hors_tranche",
                    "repartition_protections_mixtes_hors_tranche", "neutralisation_miniere_hors_tranche",
                    "blocage_industriel_minier_hors_tranche", "posture_enveloppe_capturee_hors_tranche",
                    "enveloppe_plusieurs_camps_hors_tranche", "enveloppe_tierce_sur_monde_protege_hors_tranche",
                    "surpopulation_et_mine_hors_tranche", "surpopulation_a_l_arrivee",
                    "protections_absentes_hors_tranche",
                    "industrie_et_main_d_oeuvre_miniere_hors_tranche", "budget_de_production_insuffisant"))
# Refus propres à la garde (NBL-D70), pour le taux de refus par ordre.
GUARD_CODES = frozenset((
    "tir_destruction_complete_hors_tranche", "combat_flotte_vide_hors_tranche",
    "repartition_protections_mixtes_hors_tranche", "blocage_industriel_variable_hors_tranche",
    "emigration_et_blocage_hors_tranche", "budget_sous_blocage_hors_tranche", "capture_en_orbite_hors_tranche",
    "interaction_en_trajet_hors_tranche", "arrivee_en_guerre_monde_non_observe_hors_tranche",
    "main_d_oeuvre_miniere_hors_tranche", "up_au_dela_du_plafond", "niveau_ali_hors_tranche",
    "quantite_chargement_mp_hors_tranche", "conflit_chargement_mp_hors_tranche",
    "quantite_dechargement_mp_hors_tranche", "surpopulation_et_mine_hors_tranche", "surpopulation_a_l_arrivee",
    "dep_insuffisant", "budget_de_production_insuffisant", "blocage_industriel_minier_hors_tranche",
    "deplacement_flotte_videe_hors_tranche", "protection_de_monde_neutre_hors_tranche",
    "tir_protections_ou_orbite_invalide"))


def fuzz_game(rng, seed, with_orders, without, tally, make_state=None, check=None, make_orders=None, idle=2,
              hidden_orders=None):
    """Une partie : tour d'amorce sans ordre, `with_orders` tours avec ordres puis `without` sans ordre.

    Chaque tour passe par `GameTurns` : rapport publié, dépôt (second dépôt sans les ordres
    refusés), `close`, `resolve`, `publish`. Chaque lot accepté est aussi résolu seul (les autres
    joueurs sans ordre), suivi de deux tours sans ordre : c'est l'invariant de NBL-D70.
    Lot R3 : `make_state` tire le départ (mondes robotisés), `check(stats, state, result, app)` contrôle
    chaque tour publié. Lot R4 : `make_orders(rng, state, ident)` tire le lot (ordres de robots).
    Lot C1 : `hidden_orders(report, orders)` nomme les ordres qui dépendent d'une information que le rapport
    ne publie pas (cargaison d'autrui) ; un lot qui ne lève plus sans eux est classé `information_cachee`.
    """
    stats, alone, combined, stopped, deposits, actions = tally
    start = (make_state or fuzz_state)(rng, seed)
    if chain(start, (), seed, 0):
        stats["amorces_ecartees"] += 1  # La base lève déjà sans aucun ordre au premier tour (M4).
        return
    now = [H - TICK]
    app = GameTurns({"c-" + p.id: p.id for p in start.players}, tuple(view(p.id, start) for p in start.players),
                    clock=lambda: now[0], mode=Mode.AUTOMATED)
    state, deadline, roles = start, H, {p.id: p.role for p in start.players}
    for step in range(1 + with_orders + without):
        app.open(state, deadline)
        now[0] = deadline - TICK
        lots = {}
        for p in state.players:
            if not 1 <= step <= with_orders:
                break
            report, orders = app.report("c-" + p.id), (make_orders or fuzz_orders)(rng, state, p.id)
            first = app.submit("c-" + p.id, state.turn, orders)
            codes = {}
            for d in first.review.diagnostics:
                if d.severity == "erreur":
                    deposits[d.code] += 1
                    for i in d.orders:
                        codes.setdefault(i, set()).add(d.code)
            for o in orders:
                actions[o.action.name]["soumis"] += 1
                actions[o.action.name]["refus_garde" if codes.get(o.id, set()) & GUARD_CODES
                                        else "refus_autre" if o.id in codes else "acceptes"] += 1
            kept = orders if first.receipt is not None else tuple(o for o in orders if o.id not in codes)
            second = app.submit("c-" + p.id, state.turn, kept) if kept and kept is not orders else None
            if second is not None:
                # La garde ne tourne que sur un lot que l'aperçu accepte : au premier dépôt, elle ne
                # voit pas les lots refusés par ailleurs ; ses refus du second dépôt comptent aussi.
                guarded = {i for d in second.review.diagnostics
                           if d.severity == "erreur" and d.code in GUARD_CODES for i in d.orders}
                for o in kept:
                    if o.id in guarded:
                        actions[o.action.name]["refus_garde_second_depot"] += 1
            if kept is not orders and (second is None or second.receipt is None):
                kept = ()
                app.submit("c-" + p.id, state.turn, ())
            if kept:
                lots[p.id] = (kept, report)
        now[0] = deadline
        batch = app.close(state.turn)
        draws = seed * 1000 + step
        if lots and not chain(state, (), draws, idle):
            for ident, (orders, report) in lots.items():
                stats["lots_acceptes"] += 1
                stats["ordres_acceptes"] += len(orders)
                bad = chain(state, orders, draws, idle)
                if bad:
                    hidden = unobserved_places(report, orders)
                    label = "seul"
                    if hidden and not chain(state, tuple(o for o in orders if o.id not in hidden), draws, idle):
                        label = "monde_non_observe"
                    secret = hidden_orders(report, orders) if hidden_orders is not None and label == "seul" else ()
                    if secret and not chain(state, tuple(o for o in orders if o.id not in secret), draws, idle):
                        label = "information_cachee"
                    alone[(label, bad[1])] += 1
        elif lots:
            stats["base_sans_ordre_leve"] += 1
        kind = "avec" if lots else "sans"
        stats[f"tours_{kind}_ordres"] += 1
        try:
            app.resolve(state.turn, seeded_draws(draws))
        except (InvalidTurn, UnsupportedScenario) as error:
            if lots:
                combined[str(error)] += 1
            else:
                # Tour sans ordre : la base lève-t-elle aussi sans qu'aucun lot n'ait été joué ?
                natural = chain(start, (), seed * 1000, step) is not None
                stopped[(str(error), "base_seule_leve_aussi" if natural else "apres_lots")] += 1
            return
        app.publish(state.turn)
        result = app._publication._resolved[state.turn].result
        if resolve_turn(state, batch.engine_batch, seeded_draws(draws)) != result:
            stats["rejeu_different"] += 1
        stats[f"tours_{kind}_ordres_resolus"] += 1
        stats["tirs_du_robotron_acceptes"] += sum(roles[o.player] == "robotron" and o.action in (FIRE, CFIRE, PFIRE)
                                                   for o in batch.engine_batch.orders)
        for p in state.players:
            points = motives(result, p.id).get(MOTIVE, 0)
            published = repr(asdict(app.report("c-" + p.id)))
            if TRACE in published or (MOTIVE in published and roles[p.id] != "robotron"):
                stats["fuite"] += 1
            if roles[p.id] == "robotron":
                expected = 2 * sum(e.amount for e in result.events if e.kind == TRACE and e.player == p.id)
                stats["points_incoherents"] += points != expected
                stats["points_du_robotron"] += points
        if check is not None:
            check(stats, state, result, app)
        state = following(state, result, f"v{state.turn + 1}")
        deadline += timedelta(days=7)


def run_fuzz(base_seed, games, with_orders=3, without=2, make_state=None, check=None, make_orders=None, idle=2,
             hidden_orders=None):
    rng = random.Random(base_seed)
    tally = (Counter(), Counter(), Counter(), Counter(), Counter(), defaultdict(Counter))
    for seed in range(games):
        fuzz_game(rng, base_seed * 100000 + seed, with_orders, without, tally, make_state, check, make_orders, idle,
                  hidden_orders)
    return tally


class UnbiasedFuzzTests(unittest.TestCase):
    """NBL-D70 sur les vrais rapports publiés : graines 1 à 3, 200 parties de 3 tours avec ordres puis 2 sans.

    Les départs où la base lève déjà sans aucun ordre sont écartés (`amorces_ecartees`), et un tour
    avec ordres n'est mesuré que si la base le résout sans aucun lot (`base_sans_ordre_leve` sinon).
    """

    def test_no_accepted_lot_raises_on_its_own(self):
        accepted = Counter()
        totals = Counter()
        for base_seed in (1, 2, 3):
            stats, alone, combined, stopped, deposits, actions = run_fuzz(base_seed, 200)
            with self.subTest(graine=base_seed):
                # Invariant : un lot accepté, résolu seul puis suivi de deux tours sans ordre, ne lève
                # jamais, sauf par un monde qu'il n'observe pas (le même lot sans ces ordres passe).
                self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {})
                self.assertTrue(all(code in HIDDEN for _, code in alone), alone)
                # Lots combinés : seules restent les limites de la base sur les ordres des autres joueurs.
                self.assertTrue(all(code in HIDDEN for code in combined), combined)
                # Un tour sans ordre ne lève que si la base lève aussi sans aucun lot (M4 de la revue).
                self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
                self.assertEqual(stats["points_incoherents"] + stats["fuite"] + stats["rejeu_different"], 0, stats)
                self.assertGreater(stats["tours_avec_ordres_resolus"], 0.9 * stats["tours_avec_ordres"], stats)
                self.assertGreater(stats["tours_sans_ordres_resolus"], 0, stats)
            totals.update(stats)
            totals.update({f"depot:{code}": n for code, n in deposits.items()})
            accepted.update({name: c["acceptes"] for name, c in actions.items()})
        # Toutes les familles d'ordres du profil sont tirées et certaines passent le dépôt.
        families = {a.name for a in Action if action_supported(PROFILE, a)}
        self.assertEqual({name for name in families if not accepted[name]}, set(), accepted)
        for key in ("tirs_du_robotron_acceptes", "points_du_robotron", "lots_acceptes",
                    "depot:budget_de_production_insuffisant", "depot:surpopulation_a_l_arrivee"):
            self.assertGreater(totals[key], 0, (key, totals))
        # Lot G (NBL-D191 à NBL-D196) : la garde ne refuse plus la destruction complète, le changement de camp
        # d'un monde industriel ni le départ d'une flotte vidée par son lot.
        for code in ("tir_destruction_complete_hors_tranche", "capture_en_orbite_hors_tranche",
                     "deplacement_flotte_videe_hors_tranche", "combat_flotte_vide_hors_tranche",
                     "repartition_protections_mixtes_hors_tranche"):
            self.assertEqual(totals[f"depot:{code}"], 0, code)
        # `dep_insuffisant`, rare dans cet échantillon et absent depuis que NBL-D103 change le cours des
        # parties tirées, est couvert par `test_route_longer_than_the_dep_after_research`.
        # NBL-D103 (lot P2) : la base reprend le relevé du blocage ; la garde ne refuse plus à ce titre.
        for code in ("blocage_industriel_variable_hors_tranche", "emigration_et_blocage_hors_tranche",
                     "blocage_industriel_minier_hors_tranche"):
            self.assertEqual(totals[f"depot:{code}"], 0, code)



def turn_zero_game(home_vi, industries=10):
    """Vrai départ de `robotron-combat/1` (rapports du tour zéro sans classe jointe), au tour 1.

    R et S sont Robotrons (5 UP, 6 VI par industrie), E Empereur (4 UP, 4 VI), A Antiquaire (5 UP, 6 VI).
    Chaque départ a 10 habitants (plafond 20), `industries` industries, 20 MP et `home_vi` VI.
    """
    from galaxie_simple import generate_galaxy
    from nebula.galaxy import GalaxySpec
    from nebula.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
    roles = (("R", "robotron"), ("S", "robotron"), ("E", "empereur"), ("A", "antiquaire"))
    draft = generate_galaxy(GalaxySpec(18, 10, 50, 4), 99)
    settings = StartSettings("tour-zero-industries", Resources(10, 20, industries, 20, 0, 0, home_vi),
                             Resources(0, 5, 0, 3, 0), initial_rad=1, fleet_vc=1,
                             duration_min=40, duration_max=40, mode=Mode.AUTOMATED)
    entries = tuple(ChosenEntry("c-" + i, (EntryChoice(r, i, 40),), 0) for i, r in roles)
    start = freeze_start(draft, settings, entries, tuple(zip([i for i, _ in roles], draft.starts)))
    players = tuple(engine.ObservationResearchPlayer(p.id, p.role, p.ali, p.rad, p.dep, p.car, 0, 1, 1)
                    for p in start.players)
    state = Snapshot(settings.game, 1, "v1", PROFILE, 40, players, start.worlds, start.fleets)
    app = GameTurns({"c-" + i: i for i, _ in roles}, start.reports, clock=lambda: H - TICK, mode=Mode.AUTOMATED)
    app.open(state, H)
    homes = {w.owner: w.id for w in state.worlds if w.owner}
    return app, state, homes


class TurnZeroIndustryCostTests(unittest.TestCase):
    """NBL-D104 : au tour 1, le rapport du tour zéro ne publie pas la classe ; le dépôt la tient de la fiche.

    Avant NBL-D104, le contrôle prenait le coût le plus bas des classes (4 VI, 4 UP de l'Empereur) :
    « M_m C 2 VI » puis « VI M_m C 1 I » d'un Robotron à 2 VI était accepté, puis le tour gelé
    levait `vi_de_conversion_insuffisants` (R02 § IV.5 p. 20 : 6 VI pour le Robotron).
    """

    def lot(self, homes, player, *extra):
        home = homes[player]
        return (Order(f"{player.lower()}-vi", player, Action.BUILD_VI, home, amount=2),
                Order(f"{player.lower()}-conv", player, Action.CONVERT_VI_TO_INDUSTRY, home, amount=1)) + extra

    def submit(self, app, player, orders):
        result = app.submit("c-" + player, 1, orders)
        return result, {d.code for d in result.review.diagnostics if d.severity == "erreur"}

    def test_turn_zero_report_has_no_class(self):
        app, _, homes = turn_zero_game(2)
        details = next(w for w in app.report("c-R").knowledge.worlds if w.id == homes["R"]).details
        self.assertIs(type(details), WorldDetails)

    def test_robotron_conversion_short_of_six_vi_is_refused_at_deposit(self):
        app, state, homes = turn_zero_game(2)
        orders = self.lot(homes, "R")
        result, codes = self.submit(app, "R", orders)
        self.assertIsNone(result.receipt)
        self.assertEqual(codes, {"vi_de_conversion_insuffisants"})
        # Le même lot, gelé, faisait refuser le tour : 2 + 2 VI au poids 7 pour 6 VI.
        self.assertEqual(refusal(state, *orders), "vi_de_conversion_insuffisants")
        # L'aperçu, sans la fiche, garde la condition du coût non publié et le bas de la fourchette.
        view = app.report("c-R")
        shown = preview(view.knowledge, PROFILE, orders, foreign_fleets=view.foreign_fleets)
        self.assertIn("cout_classe_non_publie", {d.code for d in shown.review.diagnostics})
        self.assertTrue(shown.review.accepted)

    def test_robotron_with_six_vi_and_emperor_with_four_are_accepted_and_resolved(self):
        app, state, homes = turn_zero_game(4)
        robotron = self.lot(homes, "R")
        result, codes = self.submit(app, "R", robotron)
        self.assertIsNotNone(result.receipt, codes)
        after = record_world(finish(*robotron, state=state), homes["R"])
        self.assertEqual((after.vi, after.industries), (0, 11))
        app, state, homes = turn_zero_game(2)
        emperor = self.lot(homes, "E")
        result, codes = self.submit(app, "E", emperor)
        self.assertIsNotNone(result.receipt, codes)
        after = record_world(finish(*emperor, state=state), homes["E"])
        self.assertEqual((after.vi, after.industries), (0, 11))
        # L'Antiquaire paie 6 VI comme le Robotron : refusé à 4 VI, sans lever au tour gelé.
        _, codes = self.submit(app, "A", self.lot(homes, "A"))
        self.assertEqual(codes, {"vi_de_conversion_insuffisants"})

    def test_robotron_industry_budget_uses_five_up(self):
        # Budget de 8 UP (min(8 industries, 10 habitants, 20 MP)) : 2 industries coûtent 10 UP au
        # Robotron, 8 à l'Empereur.
        app, state, homes = turn_zero_game(0, industries=8)
        for player, accepted in (("R", False), ("E", True)):
            with self.subTest(player=player):
                build = (Order(f"{player.lower()}-ind", player, Action.BUILD_INDUSTRY, homes[player], amount=2),)
                result, codes = self.submit(app, player, build)
                self.assertEqual(result.receipt is not None, accepted, codes)
                if accepted:
                    self.assertIsNone(refusal(state, *build))
                else:
                    self.assertEqual(codes, {"budget_connu_insuffisant"})
                    self.assertEqual(refusal(state, *build), "budget_de_production_insuffisant")

    def test_vi_transfer_after_conversion_counts_six_vi(self):
        # 8 VI : la conversion en prend 6 au poids 7, il en reste 2 pour le poids 11. La résolution ne lève
        # pas (elle refuse l'ordre, `vi_insuffisants`) ; le dépôt le refuse désormais d'après le coût exact.
        app, state, homes = turn_zero_game(8)
        home = homes["R"]
        fleet = next(f.id for f in state.fleets if f.owner == "R" and f.world == home)
        convert = Order("r-conv", "R", Action.CONVERT_VI_TO_INDUSTRY, home, amount=1)
        for amount, accepted in ((3, False), (2, True)):
            with self.subTest(amount=amount):
                give = Order("r-don", "R", Action.TRANSFER_VI_TO_FLEET, home, fleet, amount)
                result, codes = self.submit(app, "R", (convert, give))
                self.assertEqual(result.receipt is not None, accepted, codes)
                outcome = next(o for o in finish(convert, give, state=state).outcomes if o.id == give.id)
                self.assertEqual(outcome.applied, accepted)
                if not accepted:
                    self.assertEqual(codes, {"vi_connus_insuffisants"})


def record_world(result, ident):
    return next(w for w in result.final.worlds if w.id == ident)


class MidGameFuzzTests(unittest.TestCase):
    """NBL-D70 en mi-partie (`tests/robotron_mi_partie.py`, troisième revue) : échantillon de la suite.

    Graine 12, 8 parties sur une vraie galaxie (5 à 10 tours d'amorce par des joueurs scriptés, puis 5 tours
    d'ordres tirés du seul rapport publié) ; les mesures de NBL-D70 jouent les graines 11 à 40, 250 parties.
    """

    def test_no_accepted_lot_raises_on_its_own(self):
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(12, 8)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {}, samples[:1])
        self.assertGreater(stats["lots_acceptes"], 100, stats)
        self.assertGreater(stats["tours_resolus:fuzz"], 0, stats)

    def test_turn_one_lots_do_not_raise_on_their_own(self):
        # NBL-D104 : tours 1 et 2 tirés du seul rapport publié, sans amorce (tour 1 sur le rapport du
        # tour zéro). Avant NBL-D104, 5 lots sur 400 levaient seuls (`vi_de_conversion_insuffisants`).
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(11, 100, 0, 1)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {}, samples[:1])
        self.assertGreater(stats["lots_acceptes"], 300, stats)


if __name__ == "__main__":
    unittest.main()
