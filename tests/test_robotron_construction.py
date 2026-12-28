"""Quatrième lot du Robotron : profil `robotron-construction/1`, construction et transformation de robots.

R02 § VI.5.1 p. 32 (`M_m C x R` : 1 UP par robot ; `M_m T x R I` : x/12 industries ; `M_m T x R F_f`,
`VI`, `VP` : x/2 vaisseaux ; « le robotron est le seul à pouvoir à l'inverse construire des VC à partir
de ses robots »), § III.1.5 pp. 7–8 (seul un Robotron construit des robots, après avoir détruit toutes
les populations humaines du monde : robots et humains ne coexistent pas), § VII.4 p. 44 (un monde sans
population est neutre), § VIII.1 pp. 46–47 (robots construits et transformés au poids 3, « également
comptés comme étant émigrés » au poids 5, industries au poids 6). NBL-D77 à NBL-D81. Base
`robotron-robots/1` (NBL-D72 à NBL-D76).
"""

from collections import Counter
from dataclasses import asdict, replace
from datetime import timedelta
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula.coloniser import (
    ROBOT_ACTIONS, ROBOTRON_CONSTRUCTION_PROFILE, ROBOTRON_ROBOTS_PROFILE, Action, InvalidTurn, MiningWorld, Order,
    Profile, UnsupportedScenario, action_supported, resolve_turn,
)
from nebula.knowledge import preview, robotized
from nebula.turns import TurnFlowError
import test_robotron_combat as r2
import test_robotron_robots as r3
from test_missionnaire_conversion import seeded_draws, war
from test_turns import H, TICK


PROFILE = ROBOTRON_CONSTRUCTION_PROFILE
BASE = ROBOTRON_ROBOTS_PROFILE
C, VC, VI, VP, IND = (Action.BUILD_ROBOTS, Action.ROBOTS_TO_VC, Action.ROBOTS_TO_VI, Action.ROBOTS_TO_VP,
                      Action.ROBOTS_TO_INDUSTRY)
# Carte de R3 : M0 (Robotron M, 10 robots) et P0 (Empereur P, 10 robots) robotisés ; J0 et K0 sont les
# mondes humains des Robotrons J et K ; E0 celui de l'Empereur E ; N neutre.
STATE = replace(r3.STATE, game="robotrons-construction", profile=PROFILE)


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


def order(ident, player, action, subject, target=None, amount=None):
    return Order(ident, player, action, subject, target, amount)


def m(ident, action, amount, target=None, subject="M0"):
    return order(ident, "M", action, subject, target, amount)


def in_r3(state):
    """Le même instantané dans le profil R3, sans ordre de robots."""
    return replace(state, profile=BASE)


# --- Tirage : ordres de robots ajoutés aux générateurs de R2 et R3 ---------------------------------


def construction_state(rng, seed):
    """Départ de `robot_state` (R3), Robotrons plus souvent propriétaires de mondes robotisés industriels.

    Une fois sur deux, un monde robotisé d'un Robotron reçoit des robots en plus (jusqu'à 40), des
    industries et des MP, pour que les transformations en industries (12 robots) et les constructions
    aient lieu ; la réserve des mines robotisées industrielles (NBL-D76) est préservée.
    """
    state = r3.robot_state(rng, seed)
    roles = {p.id: p.role for p in state.players}
    robots = set(state.robots)
    worlds = []
    for w in state.worlds:
        if w.id in robots and roles[w.owner] == "robotron" and rng.random() < 0.5:
            industries = w.industries if isinstance(w, MiningWorld) else max(w.industries, rng.randint(0, 12))
            population = w.population + rng.randint(0, 40)
            if isinstance(w, MiningWorld) and industries:
                population = max(population, industries + 10)
            w = replace(w, industries=industries, population=population, mp=w.mp + rng.randint(0, 20))
        worlds.append(w)
    return replace(state, game=f"r4-{seed}", profile=PROFILE, worlds=tuple(worlds))


def robot_orders(rng, state, ident, orders=()):
    """Ordres de robots d'un joueur, tirés de l'instantané sans filtre (refus de l'aperçu compris).

    Mondes robotisés propres (Robotron ou non), parfois un monde humain propre ; constructions jusqu'au
    budget publié plus deux ; transformations en VC (flotte propre en orbite), VI, VP, industries ;
    quantités paires ou multiples de 12, parfois impaires, parfois tous les robots du monde ; une
    construction au-delà du budget publié une fois sur sept.
    """
    out = list(orders)
    robots = set(state.robots or ())
    own_fleets = [f for f in state.fleets if f.owner == ident]

    def new(action, subject, target=None, amount=None):
        out.append(Order(f"{ident.lower()}r{len(out) + 1}", ident, action, subject, target, amount))

    robotron = next(p.role for p in state.players if p.id == ident) == "robotron"
    for w in state.worlds:
        # Refus attendus : monde humain, ou monde robotisé d'un autre que le Robotron (une fois sur dix).
        if w.owner != ident or (w.id not in robots or not robotron) and rng.random() < 0.9:
            continue
        budget = min(w.industries, w.population, w.mp)
        for _ in range(rng.randint(1, 3)):
            roll = rng.random()
            odd = rng.random() < 0.1
            if roll < 0.3 and (budget or rng.random() < 0.2):
                new(C, w.id, None, rng.randint(1, budget) if budget and rng.random() < 0.85 else budget + 1)
            elif roll < 0.75:
                action = rng.choice((VC, VI, VP))
                here = [f for f in own_fleets if f.world == w.id]
                if action is VC and not here:
                    action = VI
                pairs = rng.randint(1, max(1, w.population // 4))
                amount = w.population if rng.random() < 0.05 else 2 * pairs + odd
                new(action, w.id, rng.choice(here).id if action is VC else None, amount)
            else:
                dozens = rng.randint(1, max(1, w.population // 12))
                new(IND, w.id, None, 12 * dozens + (rng.randint(1, 11) if odd else 0))
    rng.shuffle(out)
    return tuple(out)


def construction_orders(rng, state, ident):
    """Lot de R2 (toutes familles) puis ordres de robots du même joueur ; une fois sur trois, quelques
    ordres de R2 seulement avec les ordres de robots."""
    orders = r2.fuzz_orders(rng, state, ident)
    if rng.random() < 0.35:
        orders = tuple(rng.sample(orders, min(len(orders), rng.randint(0, 2))))
    return robot_orders(rng, state, ident, orders)


def check_turn(stats, state, result, app):
    """Contrôles de R4 : ceux de R3, où les robots d'un monde suivent les ordres du tour."""
    robots = set(state.robots)
    change = Counter()
    for e in result.events:
        if e.kind == "arrivee_robots_construits":
            change[e.subject] += e.amount
        elif e.kind in {a.value for a in engine.ROBOT_TRANSFORMS}:
            change[e.subject] -= e.amount
            stats["robots_transformes"] += e.amount
        elif e.kind == Action.BUILD_ROBOTS.value:
            stats["robots_construits"] += e.amount
    before = {w.id: w for w in state.worlds}
    for ident in robots:
        w = world(result, ident)
        stats["robots_incoherents"] += (w.population, w.owner) != (before[ident].population + change[ident],
                                                                    before[ident].owner)
    stats["robots_hors_monde_robotise"] += any(ident not in robots for ident in change)
    stats["ensemble_robotise_modifie"] += result.robots != state.robots
    unchanged = replace(state, worlds=tuple(
        replace(w, population=world(result, w.id).population) if w.id in robots else w for w in state.worlds))
    inner = Counter()
    r3.check_turn(inner, unchanged, result, app)
    for key in ("points_robotises_incoherents", "motif_robotise_a_tort", "populations_incoherentes",
                "visibilite_incoherente", "robots_publies_hors_population"):
        stats[key] += inner[key]
    stats["points_robotises"] += inner["points_robotises"]
    stats["mondes_robotises_vus"] += inner["mondes_robotises_vus"]


class ProfileTests(unittest.TestCase):
    def test_profile_is_r3_plus_the_robot_orders(self):
        self.assertEqual(r2.enabled(PROFILE), r2.enabled(BASE) | {"robotron_construction_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)} | ROBOT_ACTIONS)
        for action in (Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.PLUNDER_WORLD):
            self.assertFalse(action_supported(PROFILE, action))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n not in ("COMPLETE_PROFILE", "CRUEL_PROFILE")] + [Profile()]
        self.assertGreater(len(profiles), 91)
        for profile in profiles:
            # Les lots R5 (`robotron-attaque/1`), R6 (`robotron-emigration/1`) et R7 (`robotron-bombe/1`)
            # prolongent la chaîne, avec le lot C1 (`cargaison-populations/1`) et reprennent ce prédicat.
            if profile not in (PROFILE, engine.ROBOTRON_ATTACK_PROFILE, engine.ROBOTRON_EMIGRATION_PROFILE,
                               engine.ROBOTRON_BOMB_PROFILE,
                               engine.POPULATION_CARGO_PROFILE, engine.POPULATION_RIGHTS_PROFILE,
                               engine.POPULATION_CAPTURE_PROFILE, engine.ROBOT_CARGO_PROFILE, engine.WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.robotron_construction_supported(profile))
                    self.assertFalse(any(action_supported(profile, a) for a in ROBOT_ACTIONS))
        self.assertTrue(engine.robotron_robots_supported(PROFILE))
        self.assertNotIn("robotron_construction_supported", r2.enabled(BASE))

    def test_robot_orders_are_refused_in_r3(self):
        state = in_r3(setup(war("FM", "M", "M0", 1), M0={"industries": 5}))
        for o in (m("a", C, 2), m("b", VC, 2, "FM"), m("c", VI, 2), m("d", VP, 2), m("e", IND, 12)):
            with self.subTest(action=o.action):
                self.assertEqual(refusal(state, o), "ordre_hors_tranche")
                self.assertIn("ordre_hors_tranche", deposit(state, "M", o))


class RulesTests(unittest.TestCase):
    def test_construction_costs_one_up_and_robots_arrive_at_weight_5(self):
        # § VI.5.1 p. 32 : 1 UP par robot ; § VIII.1 p. 46 : construits au poids 3, comptés émigrés au poids 5.
        state = setup(M0={"industries": 6, "mp": 20, "cap": 12})
        result = finish(m("a", C, 4), state=state)
        self.assertEqual((result.phase("3").worlds[3].population, result.phase("3").worlds[3].mp), (10, 16))
        self.assertEqual(next(w for w in result.phase("5").worlds if w.id == "M0").population, 14)
        self.assertEqual((world(result, "M0").population, world(result, "M0").mp), (14, 16))
        self.assertIn(("3", "construire_robots", "M0", 4), [(e.phase, e.kind, e.subject, e.amount)
                                                           for e in result.events])
        self.assertIn(("5", "arrivee_robots_construits", "M0", 4), [(e.phase, e.kind, e.subject, e.amount)
                                                                    for e in result.events])
        # Au-delà du plafond (12), sans surpopulation (NBL-D76) ; au tour suivant, ils travaillent.
        nxt = r2.following(state, result, "v5")
        self.assertEqual(world(finish(state=nxt), "M0").population, 14)
        self.assertIsNone(refusal(nxt, m("b", Action.BUILD_VI, 6)))

    def test_shared_budget(self):
        state = setup(M0={"industries": 6, "mp": 20})
        self.assertIsNone(refusal(state, m("a", C, 3), m("b", Action.BUILD_VI, 3)))
        self.assertEqual(refusal(state, m("a", C, 4), m("b", Action.BUILD_VI, 3)), "budget_de_production_insuffisant")
        self.assertIn("budget_connu_insuffisant", deposit(state, "M", m("a", C, 7)))
        self.assertEqual(deposit(state, "M", m("a", C, 6)), set())

    def test_only_the_robotron_on_its_robotized_world(self):
        # NBL-D77 (§ III.1.5 p. 8) : J, Robotron, ne robotise pas J0 (humain) par construction ; P, Empereur
        # propriétaire du monde robotisé P0, ne construit ni ne transforme de robots.
        state = setup(J0={"industries": 5}, P0={"industries": 5})
        cases = (("J", "J0", "robots_monde_humain"), ("P", "P0", "robots_reserves_au_robotron"),
                 ("M", "E0", "robots_monde_non_possede"))
        for player, ident, code in cases:
            for action, amount in ((C, 2), (VI, 2), (IND, 12)):
                o = order("x", player, action, ident, None, amount)
                with self.subTest(player=player, action=action):
                    self.assertEqual(refusal(state, o), code)
                    self.assertIn(code, deposit(state, player, o))
        # Lecture alternative écartée : les robots construits, « comptés comme émigrés », combattraient
        # les 10 humains de J0 (§ VI.5.1 : 1 robot tue 4 populations).

    def test_transformations(self):
        # § VI.5.1 p. 32 : x robots donnent x/2 VC, VI ou VP au poids 3, x/12 industries au poids 6.
        state = setup(war("FM", "M", "M0", 1), M0={"population": 40, "industries": 2, "mp": 3})
        result = finish(m("a", VC, 4, "FM"), m("b", VI, 2), m("c", VP, 6), m("d", IND, 24), state=state)
        m0 = world(result, "M0")
        self.assertEqual((m0.population, m0.vi, m0.vp, m0.industries, m0.mp), (4, 1, 3, 4, 3))
        self.assertEqual(fleet(result, "FM").vc, 3)
        three = next(w for w in result.phase("3").worlds if w.id == "M0")
        self.assertEqual((three.population, three.industries), (28, 2))
        self.assertEqual(next(w for w in result.phase("6").worlds if w.id == "M0").industries, 4)
        self.assertEqual(deposit(state, "M", m("a", VC, 4, "FM"), m("b", VI, 2), m("c", VP, 6), m("d", IND, 24)),
                         set())
        # Flotte d'un autre monde : refusée comme une construction de VC.
        away = setup(war("FM", "M", "E0", 1), M0={"population": 40})
        self.assertEqual(refusal(away, m("a", VC, 4, "FM")), "construction_source_ou_flotte_invalide")
        self.assertIn("construction_source_ou_flotte_non_autorisee", deposit(away, "M", m("a", VC, 4, "FM")))

    def test_quantities(self):
        # NBL-D78 : x pair pour VC, VI, VP ; multiple de 12 pour les industries. Lecture alternative écartée :
        # « T 13 R I » donnerait 1 industrie (13 robots ou 12 consommés).
        state = setup(M0={"population": 40})
        for o in (m("a", VI, 3), m("b", VP, 1), m("c", IND, 13), m("d", IND, 6)):
            with self.subTest(order=o):
                self.assertEqual(refusal(state, o), "robots_quantite_non_multiple")
                self.assertIn("robots_quantite_non_multiple", deposit(state, "M", o))

    def test_available_robots_and_emptying(self):
        # NBL-D80 : poids 3 sur les robots de l'ouverture, poids 6 après les construits ; au moins un robot.
        state = setup(M0={"industries": 5, "mp": 20})  # 10 robots
        cases = ((("a", VI, 12),), "robots_insuffisants"), ((("a", VI, 10),), "monde_vide_apres_transformation_hors_tranche"), \
            ((("a", VI, 10), ("b", C, 2)), "monde_vide_apres_transformation_hors_tranche"), \
            ((("a", IND, 12),), "robots_insuffisants")
        for spec, code in cases:
            orders = tuple(m(i, a, n) for i, a, n in spec)
            with self.subTest(orders=spec):
                self.assertEqual(refusal(state, *orders), code)
                self.assertIn(code, deposit(state, "M", *orders))
        # 10 robots + 3 construits au poids 5 : 12 transformés en une industrie au poids 6, 1 robot reste.
        result = finish(m("a", IND, 12), m("b", C, 3), state=state)
        self.assertEqual((world(result, "M0").population, world(result, "M0").industries), (1, 6))
        self.assertEqual(deposit(state, "M", m("a", IND, 12), m("b", C, 3)), set())

    def test_transformations_do_not_reduce_the_budget(self):
        # NBL-D79 : budget fixé à l'ouverture (poids 3 simultané) ; lecture alternative : min(10, 2, 30) = 2.
        state = setup(war("FM", "M", "M0", 1), M0={"industries": 10, "mp": 30})
        result = finish(m("a", Action.BUILD_VC, 10, "FM"), m("b", VI, 8), state=state)
        self.assertEqual((fleet(result, "FM").vc, world(result, "M0").vi, world(result, "M0").population), (11, 4, 2))
        self.assertEqual(world(result, "M0").active, 2)

    def test_construction_lets_a_robotized_mine_grow(self):
        # R3 : « C x I » d'une industrie sur cette mine (8 industries, 18 robots) est refusé (il faudrait 19
        # robots aux tours suivants). R4 : avec un robot construit, la réserve tient (NBL-D76, NBL-D79).
        mine = r2.as_mine(setup(war("FM", "M", "M0", 1), M0={"industries": 8, "population": 18, "mp": 30}),
                          "M0", capacity=2)
        build = m("i", Action.BUILD_INDUSTRY, 1)
        self.assertIn("main_d_oeuvre_miniere_hors_tranche", deposit(mine, "M", build))
        self.assertEqual(deposit(mine, "M", build, m("r", C, 1)), set())
        result = finish(build, m("r", C, 1), state=mine)
        self.assertEqual((world(result, "M0").population, world(result, "M0").industries), (19, 9))
        self.assertIsNone(r2.chain(r2.following(mine, result, "v5"), (), 7, 3))
        # Les robots construits ne travaillent pas ce tour : une dépense de plus prive la mine de main-d'œuvre.
        # Depuis NBL-D89 (lot P4), la base compte cette main-d'œuvre selon D13, robot construit exclu :
        # 8 industries actives au lieu de 9 et le tour se résout ; la garde, prudente, refuse encore.
        heavy = (build, m("r", C, 1), m("v", Action.BUILD_VI, 2))
        self.assertIsNone(refusal(mine, *heavy))
        self.assertEqual(world(finish(*heavy, state=mine), "M0").active, 8)
        self.assertEqual(world(result, "M0").active, 9)
        self.assertIn("main_d_oeuvre_miniere_hors_tranche", deposit(mine, "M", *heavy))
        # Transformer des robots d'une mine industrielle sous sa réserve : refusé au dépôt et à la résolution.
        self.assertEqual(refusal(mine, m("t", VI, 2)), "mine_robotisee_main_d_oeuvre_hors_tranche")
        self.assertIn("main_d_oeuvre_miniere_hors_tranche", deposit(mine, "M", m("t", VI, 2)))

    def test_points_are_unchanged(self):
        # NBL-D74 : 20 points par monde robotisé ; aucun point pour un robot construit ou transformé.
        state = setup(war("FM", "M", "M0", 1), M0={"industries": 5, "population": 30})
        result = finish(m("a", C, 5), m("b", VC, 4, "FM"), state=state)
        self.assertEqual(dict(result.score("M").motives), {"vaisseaux_detruits": 0, r3.MOTIVE: 20})
        self.assertEqual(result.robots, ("M0", "P0"))

    def test_replay_and_input_order(self):
        state = setup(war("FM", "M", "M0", 1), M0={"industries": 5, "population": 30})
        orders = (m("a", C, 5), m("b", VC, 4, "FM"), m("c", IND, 12), m("d", VP, 2))
        first = finish(*orders, state=state)
        self.assertEqual(finish(*reversed(orders), state=state), first)
        self.assertEqual(finish(*orders, state=state), first)


class GuardTests(unittest.TestCase):
    def test_blockade(self):
        # NBL-D70 : construire ou transformer des robots change la population d'un monde industriel sous la
        # menace d'une flotte étrangère ; la base levait (relevé IV.7 variable). Depuis NBL-D103 (lot P2),
        # elle reprend le relevé ; la garde ne refuse plus.
        import parite_fuzz
        state = setup(war("FE", "E", "M0", 3), war("FM", "M", "M0", 1), M0={"industries": 5, "vi": 0})
        for o in (m("a", C, 1), m("b", VI, 2), m("c", VC, 2, "FM")):
            with self.subTest(order=o.action):
                with parite_fuzz.before_p2(PROFILE):
                    self.assertEqual(refusal(state, o), "blocage_industriel_variable_hors_tranche")
                self.assertIsNone(refusal(state, o))
                self.assertEqual(deposit(state, "M", o), set())
        self.assertIsNone(refusal(state))

    def test_transformed_vc_count_for_the_fire(self):
        # Les VC transformés au poids 3 tirent au poids 14 : la garde du tir (NBL-D70) les compte.
        state = setup(war("FM", "M", "M0", 1), war("FE", "E", "M0", 4), M0={"population": 30})
        fire = order("f", "M", Action.FIRE, "FM", "FE")
        self.assertEqual(deposit(state, "M", fire) & {"tir_destruction_complete_hors_tranche"}, set())
        boosted = (fire, m("t", VC, 20, "FM"))
        import parite_fuzz
        with parite_fuzz.before_p8(PROFILE):
            self.assertIsNotNone(refusal(state, *boosted))
        self.assertIsNone(refusal(state, *boosted))  # Lot P8 (NBL-D163) : flotte vidée.
        # Lot G (NBL-D191) : la garde ne refuse plus la destruction complète, que la base résout.
        self.assertEqual(deposit(state, "M", *boosted) & {"tir_destruction_complete_hors_tranche"}, set())


class VisibilityTests(unittest.TestCase):
    def test_robots_built_are_published_with_the_population(self):
        state = setup(war("FE", "E", "M0", 1, peaceful=True), M0={"industries": 5})
        result = finish(m("a", C, 4), state=state)
        own = r3.seen_worlds(state, result, "M")["M0"]
        seen = r3.seen_worlds(state, result, "E")["M0"]
        self.assertEqual((own.details.robots, seen.details.robots, seen.details.population), (14, 14, 14))
        self.assertTrue(robotized(seen.details))
        other = repr(asdict(r3.report_of(state, result, "E")))
        self.assertNotIn("construire_robots", other)
        self.assertNotIn("arrivee_robots_construits", other)


class DraftTests(unittest.TestCase):
    def test_robot_choices_and_forms(self):
        from nebula._draft_html import _form, _label
        from nebula.drafts import Draft, choices
        state = setup(war("FM", "M", "M0", 1), J0={"industries": 3}, M0={"industries": 3})
        view = r2.view("M", state).knowledge
        offered = {c.action: c for c in choices(view, "M0", PROFILE, own_role="robotron")}
        self.assertTrue(ROBOT_ACTIONS <= set(offered))
        self.assertEqual(offered[VC].targets, ("FM",))
        self.assertFalse(ROBOT_ACTIONS & {c.action for c in choices(view, "M0", BASE, own_role="robotron")})
        self.assertFalse(ROBOT_ACTIONS & {c.action for c in choices(view, "M0", PROFILE)})
        j = r2.view("J", state).knowledge
        self.assertFalse(ROBOT_ACTIONS & {c.action for c in choices(j, "J0", PROFILE, own_role="robotron")})
        draft = Draft(1, (), None, "jeton", 1)
        page = _form("/ordres", view, PROFILE, draft, offered[VC], None)
        self.assertIn("Nombre de robots", page)
        self.assertIn("Deux robots par VC", page)
        self.assertEqual(_label(view, m("a", VC, 4, "FM")),
                         "Transformer des robots en VC de M0 vers la flotte FM · 4 robots")
        effects = {e.order: e.conditions for e in preview(view, PROFILE, (m("a", C, 2),)).conditional}
        self.assertIn("robots_comptes_au_poids_5", effects["a"])
        # Saisie web : le formulaire produit l'ordre structuré, seulement pour le Robotron.
        from nebula._draft_web import _order
        from nebula.drafts import DraftUnavailable
        values = {"action": VC.value, "sujet": "M0", "cible": "FM", "quantite": "4"}
        self.assertEqual(_order(view, PROFILE, values, (), (), None, False, "robotron"),
                         Order("en-attente", "M", VC, "M0", "FM", 4))
        with self.assertRaises(DraftUnavailable):
            _order(view, PROFILE, values, (), (), None, False, None)


class FlowTests(unittest.TestCase):
    def test_checkpoint_and_next_turn(self):
        state = setup(war("FM", "M", "M0", 2), M0={"industries": 3, "population": 20})
        now = [H - TICK]
        app = r2.open_game(state, clock=lambda: now[0])
        orders = (m("a", C, 3), m("b", VC, 4, "FM"))
        self.assertIsNotNone(app.submit("compte-m", 4, orders).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual((result.robots, world(result, "M0").population), (("M0", "P0"), 19))
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        nxt = r2.following(state, result, "v5")
        with self.assertRaisesRegex(TurnFlowError, "robots_differents_du_resultat"):
            restored.open(replace(nxt, robots=("M0",)), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))
        self.assertEqual(restored.player_turn("compte-m").own_role, "robotron")


class FuzzTests(unittest.TestCase):
    """NBL-D70 étendue aux ordres de robots (NBL-D81) : générateurs de R2 et R3 avec ordres de robots.

    Échantillon de la suite : recette, graine 1, 90 parties (chaque lot accepté rejoué seul puis trois tours
    sans ordre) ; mi-partie, graine 12, 4 parties. Les mesures de `docs/archives/robotron.md` jouent plus loin.
    """

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, stopped, deposits, actions = r2.run_fuzz(
            1, 90, make_state=construction_state, check=check_turn, make_orders=construction_orders, idle=3)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {})
        self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
        hidden = r2.HIDDEN | {"emigration_vers_monde_robotise_hors_tranche"}
        self.assertTrue(all(code in hidden for code in combined), combined)
        for key in ("points_incoherents", "fuite", "rejeu_different", "robots_incoherents", "ensemble_robotise_modifie",
                    "robots_hors_monde_robotise", "points_robotises_incoherents", "motif_robotise_a_tort",
                    "populations_incoherentes", "visibilite_incoherente", "robots_publies_hors_population"):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_acceptes", "robots_construits", "robots_transformes", "tours_sans_ordres_resolus"):
            self.assertGreater(stats[key], 0, (key, stats))
        self.assertEqual({a.name for a in ROBOT_ACTIONS} - {k for k, c in actions.items() if c["acceptes"]}, set())
        for code in ("robots_monde_humain", "robots_reserves_au_robotron", "robots_quantite_non_multiple",
                     "robots_insuffisants"):
            self.assertGreater(deposits[code], 0, code)

    def test_mid_game_sample(self):
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(12, 4, construction=True)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {}, samples[:1])
        self.assertGreater(stats["lots_acceptes"], 30, stats)
        for key in ("robots_incoherents", "ensemble_robotise_modifie", "points_robotises_incoherents",
                    "populations_incoherentes", "visibilite_incoherente", "rejeu_different"):
            self.assertEqual(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
