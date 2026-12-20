"""Septième lot du Robotron : profil `robotron-bombe/1`, la Bombe « F_f C BOMBE » et « F_f L BOMBE ».

R02 § VII.1.4 p. 39 (« La Bombe est l'arme ultime. C'est une spécialité des robotrons mais tout le monde peut la
fabriquer et l'utiliser. Attention : tout joueur non robotron utilisant la bombe se verra pénalisé de 100
points » ; « Pour construire la bombe, il faut transformer 25 VC se trouvant sur une flotte en bombe » ;
« Lorsque la bombe est larguée sur un monde, celui-ci est entièrement détruit » ; « L'ordre de largage de
bombe est exclusif. Cet ordre peut être donné à une flotte vide »), § VI.5 p. 31 (200 points par bombe
larguée, 2 par population, industrie ou vaisseau détruits), § VIII.1 p. 47 (poids 14 et 15), notations
p. 49 (`F#102`, `M#28`). NBL-D96 à NBL-D102. Base `robotron-emigration/1` (NBL-D90 à NBL-D95).
"""

from collections import Counter, defaultdict
from dataclasses import asdict, replace
from datetime import timedelta
import unittest

import nebula.coloniser as engine
from nebula import _checkpoint
from nebula.coloniser import (
    CATALOGUE, ROBOTRON_BOMB_PROFILE, ROBOTRON_EMIGRATION_PROFILE, Action, BombLedger, Fleet, Order, Profile,
    action_supported, resolve_turn,
)
from nebula.knowledge import (
    BombedWorldIntel, BombTotalFleet, OwnBombFleet, bombs_report_matches, carries_bomb, preview, validate,
)
from nebula.turns import TurnFlowError
import parite_fuzz
import test_robotron_combat as r2
import test_robotron_robots as r3
import test_robotron_attaque as r5
import test_robotron_emigration as r6
from test_missionnaire_conversion import seeded_draws, war
from test_turns import H, TICK


PROFILE = ROBOTRON_BOMB_PROFILE
BASE = ROBOTRON_EMIGRATION_PROFILE
DROP, BUILD = Action.DROP_BOMB, Action.BUILD_BOMB
MOTIVE, INDUSTRY_MOTIVE = "bombes_larguees", "industries_detruites"
# Carte de R6 : M0 (Robotron M, 10 robots, 10 industries) et P0 (Empereur P, 10 robots, 10 industries)
# robotisés ; E0 (Empereur E), J0 et K0 (Robotrons J et K) humains, 10 habitants ; N neutre (8 humains).
# Liaisons : M0–E0, M0–J0, M0–N, E0–N, E0–P0, N–K0.
STATE = replace(r6.STATE, game="robotrons-bombe", profile=PROFILE, bombs=BombLedger())


def setup(*fleets, bombs=(), bombed=(), robots=None, **worlds):
    state = r3.setup(*fleets, state=STATE, robots=robots, **worlds)
    return replace(state, bombs=BombLedger(tuple(sorted(bombs)), tuple(sorted(bombed))))


def finish(*orders, state=STATE, draws=None):
    return r2.finish(*orders, state=state, draws=draws)


def refusal(state, *orders):
    return r2.refusal(state, *orders)


def deposit(state, player, *orders):
    return r2.deposit(state, player, *orders)


def world(result, ident):
    return r3.world(result, ident)


def drop(ident, player, fleet):
    return Order(ident, player, DROP, fleet)


def build(ident, player, fleet):
    return Order(ident, player, BUILD, fleet)


def points(result, ident):
    return dict(result.score(ident).motives)


def kinds(result, kind):
    return [(e.subject, e.player, e.target, e.amount) for e in result.events if e.kind == kind]


def razed(w):
    return (w.owner, w.population, w.cap, w.industries, w.vi, w.vp, w.mp) == (None, 0, 0, 0, 0, 0, 0)


# --- Tirage : bombes ajoutées aux générateurs de R2 à R6 ------------------------------------------------------


def bomb_state(rng, seed):
    """Départ de `emigration_state` (R6), avec des bombes et des flottes assez grandes pour en construire.

    Une flotte sur quatre transporte une bombe (`F#`), toute classe et neutres compris ; trois fois sur dix,
    une flotte reçoit 20 à 35 VC, parfois sans aucun VT (une bombe la viderait). Une fois sur cinq, un monde
    ordinaire est déjà marqué bombé.
    """
    state = r6.emigration_state(rng, seed)
    fleets = [replace(f, vc=f.vc + rng.randint(20, 35), vt=f.vt if rng.random() < 0.7 else 0)
              if rng.random() < 0.3 else f for f in state.fleets]
    carriers = sorted(f.id for f in fleets if rng.random() < 0.25)
    marked = sorted(w.id for w in state.worlds if w.kind == "ordinaire" and rng.random() < 0.05)
    return replace(state, game=f"r7-{seed}", profile=PROFILE, fleets=tuple(fleets),
                   bombs=BombLedger(tuple(carriers), tuple(marked)))


def bomb_orders(rng, state, ident):
    """Lot de R6 puis bombes, tirées de l'instantané sans filtre de tranche (refus compris).

    Une flotte porteuse largue sa bombe une fois sur deux (ses autres ordres exclusifs retirés quatre fois
    sur cinq) ; une flotte d'au moins 25 VC en construit une deux fois sur cinq, une autre parfois (refus).
    Rarement : largage sans bombe, construction en double. Une fois sur deux, seuls quelques ordres de R6.
    """
    orders = list(r6.emigration_orders(rng, state, ident))
    if rng.random() < 0.5:
        orders = rng.sample(orders, min(len(orders), rng.randint(0, 3)))
    carriers = set(state.bombs.fleets)
    out = []

    def new(action, fleet):
        out.append(Order(f"{ident.lower()}-b{len(out)}", ident, action, fleet))

    for f in state.fleets:
        if f.owner != ident:
            continue
        if f.id in carriers and rng.random() < 0.5 or rng.random() < 0.02:
            if rng.random() < 0.8:
                orders = [o for o in orders if not (o.subject == f.id and CATALOGUE[o.action].exclusive)]
            new(DROP, f.id)
        if rng.random() < (0.4 if f.vc >= 25 else 0.03):
            new(BUILD, f.id)
            if rng.random() < 0.03:
                new(BUILD, f.id)
    orders += out
    rng.shuffle(orders)
    return tuple(replace(o, id=f"{ident.lower()}{n}") for n, o in enumerate(orders))


def check_turn(stats, state, result, app):
    """Contrôles de R7 sur un tour publié : mondes rasés, registre des bombes, VC des constructions, points,
    visibilité ; sans bombe larguée, ceux de R6 (robots, points des populations tuées)."""
    hit = {e.subject: e.player for e in result.events if e.kind == "monde_bombe"}
    dropped = Counter(e.player for e in result.events if e.kind == "largage_bombe")
    carriers_out = {e.subject for e in result.events if e.kind == "largage_bombe"}
    built = {e.subject for e in result.events if e.kind == "construction_bombe"}
    stats["bombes_larguees"] += sum(dropped.values())
    stats["mondes_bombes"] += len(hit)
    stats["bombes_construites"] += len(built)
    if not hit:
        r6.check_turn(stats, state, result, app)
    opening = state.bombs or BombLedger()
    stats["registre_incoherent"] += result.bombs != BombLedger(
        tuple(sorted(set(opening.fleets) - carriers_out | built)), tuple(sorted(set(opening.worlds) | set(hit))))
    landed = defaultdict(set)  # Lot Q, bloc C (Q19, NBL-D239) : robots lancés sur le monde bombé au même tour.
    for e in result.events:
        if e.kind == "attaque_robots" and e.target in hit:
            landed[e.target].add(e.player)
    for ident in hit:
        w = world(result, ident)
        if ident in landed:
            # La bombe d'abord, puis les robots prennent le monde rasé (ou le laissent neutre et vide, A4).
            stats["bombe_et_robots"] += 1
            stats["monde_bombe_incoherent"] += (
                (w.cap, w.industries, w.vi, w.vp, w.mp) != (0, 0, 0, 0, 0)
                or (ident in result.robots) != (w.owner is not None)
                or w.owner not in landed[ident] | {None} or bool(w.population) != (w.owner is not None))
            continue
        stats["monde_bombe_incoherent"] += not razed(w) or ident in result.robots
    before = {f.id: f for f in result.phase("14").fleets}
    after = {f.id: f for f in result.phase("capture").fleets}
    roles = {p.id: p.role for p in state.players}
    for ident in built:
        stats["vc_de_bombe_incoherents"] += after[ident].vc != before[ident].vc - 25 or not after[ident].vc + after[ident].vt
    killed, humans = Counter(), Counter()
    for e in result.events:
        if e.kind == "industries_detruites_par_bombe":
            killed[e.player] += e.amount
        elif e.kind == "populations_tuees_par_bombe":
            humans[e.player] += e.amount
        elif (e.kind == "populations_tuees" and e.phase == "5" and roles[e.player] != "robotron"
              and result.robot_cargo is None):
            # Lot Q (NBL-D219) : −1 par humain tué par les robots émigrés d'un Empereur ou d'un Antiquaire. Dès R8,
            # `test_robotron_cargaison.without_landing_kills` retire ces points avant ce contrôle.
            humans[e.player] += e.amount
    for p in state.players:
        got = points(result, p.id)
        if roles[p.id] == "robotron":
            stats["points_de_bombe_incoherents"] += (got.get(MOTIVE), got.get(INDUSTRY_MOTIVE)) != (
                200 * dropped[p.id], 2 * killed[p.id])
        else:
            stats["points_de_bombe_incoherents"] += (got.get(MOTIVE), got.get(r5.MOTIVE)) != (
                -100 * dropped[p.id] or None, -humans[p.id] or None)
            stats["motif_a_tort"] += INDUSTRY_MOTIVE in got
        report = app.report("c-" + p.id)
        stats["bombes_publiees_incoherentes"] += not bombs_report_matches(report, result.bombs)
        published = repr(asdict(report))
        stats["fuite_bombe"] += "largage_bombe" in published or "monde_bombe" in published


class ProfileTests(unittest.TestCase):
    def test_profile_is_r6_plus_the_bomb(self):
        self.assertEqual(r2.enabled(PROFILE), r2.enabled(BASE) | {"robotron_bomb_supported"})
        self.assertEqual({a for a in Action if action_supported(PROFILE, a)},
                         {a for a in Action if action_supported(BASE, a)} | {DROP, BUILD})
        for action in (Action.PLUNDER_WORLD, Action.EMIGRATE_CONVERTS, Action.GIFT_FLEET):
            self.assertFalse(action_supported(PROFILE, action))
        profiles = [getattr(engine, n) for n in dir(engine) if n.endswith("_PROFILE")
                    and n != "COMPLETE_PROFILE"] + [Profile()]
        self.assertGreater(len(profiles), 94)
        for profile in profiles:
            # Le lot C1 (`cargaison-populations/1`) prolonge la chaîne et reprend ce prédicat.
            if profile not in (PROFILE, engine.POPULATION_CARGO_PROFILE, engine.POPULATION_RIGHTS_PROFILE,
                               engine.POPULATION_CAPTURE_PROFILE, engine.ROBOT_CARGO_PROFILE, engine.WORLD_FIRE_PROFILE):
                with self.subTest(profile=profile.slice):
                    self.assertFalse(engine.robotron_bomb_supported(profile))
                    self.assertFalse(action_supported(profile, DROP))
                    self.assertFalse(action_supported(profile, BUILD))
        self.assertTrue(engine.robotron_emigration_supported(PROFILE))
        self.assertEqual((CATALOGUE[DROP].phase, CATALOGUE[DROP].historical, CATALOGUE[DROP].exclusive),
                         ("14", "F_f L BOMBE", True))
        self.assertEqual((CATALOGUE[BUILD].phase, CATALOGUE[BUILD].historical, CATALOGUE[BUILD].exclusive),
                         ("15", "F_f C BOMBE", False))

    def test_bomb_is_refused_before_r7(self):
        state = replace(setup(war("FM", "M", "E0", 30, 1)), profile=BASE, bombs=None)
        for o in (drop("d", "M", "FM"), build("b", "M", "FM")):
            self.assertEqual(refusal(state, o), "ordre_hors_tranche")
            self.assertIn("ordre_hors_tranche", deposit(state, "M", o))
        self.assertEqual(refusal(replace(state, bombs=BombLedger())), "bombes_hors_tranche")
        # Le profil exige un registre, même vide.
        self.assertEqual(refusal(replace(setup(), bombs=None)), "bombes_invalides")
        self.assertEqual(refusal(setup(bombs=("FX",))), "bombe_flotte_inconnue")
        self.assertEqual(refusal(replace(setup(war("FM", "M", "E0", 1)), bombs=BombLedger(("FM", "FM")))),
                         "bombes_non_triees_ou_plusieurs_fois")


class RulesTests(unittest.TestCase):
    def test_drop_razes_the_world(self):
        # NBL-D98 : « Toute vie qui s'y trouvait est entièrement et instantanément tuée, les industries retombent à
        # zéro, les VP et VI disparaissent et la limite de population devient 0. Seuls les éventuels trésors […]
        # restent. Comme il n'y a plus de population, le monde devient forcément neutre. » MP comprises.
        state = setup(war("FM", "M", "E0", 2, 1, peaceful=True), war("GM", "M", "E0", 4, peaceful=True),
                      bombs=("FM",), E0={"industries": 3, "vi": 2, "vp": 1, "mp": 7})
        o = drop("d", "M", "FM")
        self.assertEqual(deposit(state, "M", o), set())
        result = finish(o, state=state)
        self.assertTrue(razed(world(result, "E0")))
        self.assertEqual(result.bombs, BombLedger((), ("E0",)))
        # « Les flottes qui se trouvent sur un monde qui se fait bomber ne prennent pas de dégâts. »
        fleets = {f.id: (f.vc, f.vt, f.owner) for f in result.final.fleets}
        self.assertEqual(fleets, {"FM": (2, 1, "M"), "GM": (4, 0, "M")})
        self.assertEqual(kinds(result, "monde_bombe"), [("E0", "M", "E", 10)])
        self.assertEqual(kinds(result, "mp_detruites_par_bombe"), [("E0", "M", "E", 7)])
        # Robotron : 200 par bombe, 2 par population humaine, par industrie et par VI ou VP (§ VI.5 p. 31).
        got = points(result, "M")
        self.assertEqual((got[MOTIVE], got[r5.MOTIVE], got[INDUSTRY_MOTIVE], got[r2.MOTIVE]), (200, 20, 6, 6))
        self.assertEqual(points(result, "E")["populations"], 0)
        # Lecture alternative écartée (seuls les 200 points de la bombe) : M aurait 200, sans les 32 autres.

    def test_empty_fleet_drops_and_is_not_an_aggression(self):
        # NBL-D97 : « Cet ordre peut être donné à une flotte vide (sans vaisseaux). Autrement dit, il n'est pas
        # possible d'empêcher une flotte de larguer sa bombe même en tirant dessus. »
        state = setup(Fleet("FM", "M", "N", 0, 0, 0, True), bombs=("FM",))
        result = finish(drop("d", "M", "FM"), state=state)
        self.assertTrue(razed(world(result, "N")))
        self.assertEqual(points(result, "M")[r5.MOTIVE], 16)
        # Le tir sur la flotte porteuse au même tour ne l'empêche pas de larguer.
        fired = setup(war("FM", "M", "N", 20), war("FK", "K", "N", 2), bombs=("FM",))
        orders = (drop("d", "M", "FM"), Order("t", "K", Action.FIRE, "FK", "FM"))
        result = finish(*orders, state=fired)
        self.assertTrue(razed(world(result, "N")))
        # § VII.1.3 : l'agression est « tout tir ou une attaque de robots » ; le largage n'en est pas une.
        conditional = setup(war("FM", "M", "N", 1), war("FK", "K", "N", 6), bombs=("FM",))
        orders = (drop("d", "M", "FM"), Order("t", "K", Action.CONDITIONAL_FIRE, "FK", "FM"))
        result = finish(*orders, state=conditional)
        self.assertEqual({f.id: f.vc for f in result.final.fleets}["FM"], 1)

    def test_robotized_world(self):
        # « Toute vie » : les robots aussi. Points : 2 par industrie, aucun pour les robots (NBL-D84, NBL-D99).
        state = setup(war("FJ", "J", "P0", 1, peaceful=True), bombs=("FJ",))
        result = finish(drop("d", "J", "FJ"), state=state)
        self.assertTrue(razed(world(result, "P0")))
        self.assertNotIn("P0", result.robots)
        self.assertEqual(kinds(result, "robots_detruits_par_bombe"), [("P0", "J", "P", 10)])
        got = points(result, "J")
        self.assertEqual((got[MOTIVE], got[r5.MOTIVE], got[INDUSTRY_MOTIVE]), (200, 0, 20))
        # Son propre monde robotisé : M perd M0 et ses 20 points de monde robotisé.
        own = setup(war("FM", "M", "M0", 1, peaceful=True), bombs=("FM",))
        result = finish(drop("d", "M", "FM"), state=own)
        self.assertEqual((points(result, "M")[r3.MOTIVE], points(result, "M")[INDUSTRY_MOTIVE]), (0, 20))

    def test_penalty_for_other_classes(self):
        # « tout joueur non robotron utilisant la bombe se verra pénalisé de 100 points », sans gain de
        # destruction ; l'Empereur « perd un point par population […] détruite » (§ VI.1), ici les 8 humains
        # de N : −108.
        state = setup(war("FE", "E", "N", 1, peaceful=True), bombs=("FE",))
        result = finish(drop("d", "E", "FE"), state=state)
        got = points(result, "E")
        self.assertEqual((got[MOTIVE], got[r5.MOTIVE]), (-100, -8))
        self.assertNotIn(INDUSTRY_MOTIVE, got)
        self.assertNotIn(r2.MOTIVE, got)
        # Son propre monde E0 (10 humains) : −110 ; lecture active, la victime ne perd rien pour sa population.
        own = setup(war("FE", "E", "E0", 1, peaceful=True), bombs=("FE",))
        got = points(finish(drop("d", "E", "FE"), state=own), "E")
        self.assertEqual((got[MOTIVE], got[r5.MOTIVE]), (-100, -10))
        robotron = setup(war("FM", "M", "E0", 1, peaceful=True), bombs=("FM",))
        self.assertNotIn(r5.MOTIVE, points(finish(drop("d", "M", "FM"), state=robotron), "E"))
        # Sans bombe, l'Empereur garde le score de R6 (motif absent) ; le Robotron publie ses motifs à zéro.
        quiet = finish(state=state)
        self.assertNotIn(MOTIVE, points(quiet, "E"))
        self.assertEqual((points(quiet, "M")[MOTIVE], points(quiet, "M")[INDUSTRY_MOTIVE]), (0, 0))

    def test_two_bombs_on_one_world(self):
        # NBL-D99 : chaque bombe compte (200 points chacune) ; le monde n'est détruit qu'une fois.
        state = setup(war("FM", "M", "E0", 1, peaceful=True), war("GM", "M", "E0", 1, peaceful=True),
                      bombs=("FM", "GM"), E0={"industries": 2})
        orders = (drop("d", "M", "FM"), drop("e", "M", "GM"))
        self.assertEqual(deposit(state, "M", *orders), set())
        got = points(finish(*orders, state=state), "M")
        self.assertEqual((got[MOTIVE], got[r5.MOTIVE], got[INDUSTRY_MOTIVE]), (400, 20, 4))

    def test_build_then_drop_next_turn(self):
        # NBL-D96 : 25 VC du poids 15 deviennent une bombe ; la flotte la transporte et la largue plus tard.
        state = setup(war("FE", "E", "N", 30, peaceful=True))
        o = build("b", "E", "FE")
        self.assertEqual(deposit(state, "E", o), set())
        result = finish(o, state=state)
        self.assertEqual(result.bombs, BombLedger(("FE",), ()))
        self.assertEqual({f.id: f.vc for f in result.final.fleets}["FE"], 5)
        self.assertEqual(kinds(result, "construction_bombe"), [("FE", "E", "N", None)])
        # Pas de largage au tour de la construction : la bombe n'existe qu'au poids 15.
        self.assertEqual(refusal(state, o, drop("d", "E", "FE")), "bombe_absente")
        self.assertIn("bombe_absente", deposit(state, "E", o, drop("d", "E", "FE")))
        nxt = r2.following(state, result, "v5")
        self.assertIn("bombe_deja_transportee", deposit(nxt, "E", build("c", "E", "FE")))
        self.assertEqual(refusal(nxt, build("c", "E", "FE")), "bombe_deja_transportee")
        # Largage et nouvelle construction au même tour : la première bombe est partie au poids 14.
        both = setup(war("FE", "E", "N", 30, peaceful=True), bombs=("FE",))
        orders = (drop("d", "E", "FE"), build("c", "E", "FE"))
        self.assertEqual(deposit(both, "E", *orders), set())
        self.assertEqual(finish(*orders, state=both).bombs, BombLedger(("FE",), ("N",)))

    def test_build_needs_25_vc_and_a_remaining_ship(self):
        short = setup(war("FE", "E", "N", 24, 3, peaceful=True))
        from parite_fuzz import before_e
        with before_e():
            self.assertIn("vc_de_bombe_insuffisants", deposit(short, "E", build("b", "E", "FE")))
        # Lot Q, bloc E (Q30, NBL-D258) : même au plus haut, 24 VC : ordre sans effet, plus refusé au dépôt.
        self.assertNotIn("vc_de_bombe_insuffisants", deposit(short, "E", build("b", "E", "FE")))
        # À la résolution, moins de 25 VC au poids 15 (pertes au combat) : ordre sans effet, sans levée.
        result = finish(build("b", "E", "FE"), state=short)
        self.assertEqual([(o.id, o.applied, o.reason) for o in result.outcomes if o.id == "b"],
                         [("b", False, "vc_insuffisants_au_poids_15")])
        self.assertEqual(result.bombs, BombLedger())
        # Les VC construits au poids 1 comptent ; ceux qui partent au poids 11 non.
        built = setup(war("FM", "M", "M0", 20, 1, peaceful=True))
        orders = (Order("v", "M", Action.BUILD_VC, "M0", "FM", 5), build("b", "M", "FM"))
        self.assertEqual(deposit(built, "M", *orders), set())
        self.assertEqual(finish(*orders, state=built).bombs, BombLedger(("FM",), ()))
        # Une flotte de 25 VC sans VT serait vidée (enveloppe D15) : hors tranche (NBL-D96).
        bare = setup(war("FE", "E", "N", 25, peaceful=True))
        self.assertEqual(refusal(bare, build("b", "E", "FE")), "bombe_flotte_videe_hors_tranche")
        self.assertIn("bombe_flotte_videe_hors_tranche", deposit(bare, "E", build("b", "E", "FE")))
        cargo = setup(Fleet("FE", "E", "N", 25, 1, 3, True))
        self.assertIn("bombe_cargaison_hors_tranche", deposit(cargo, "E", build("b", "E", "FE")))

    def test_captured_carrier_keeps_its_bomb(self):
        # « Si une flotte transportant la bombe se fait capturer, le nouveau propriétaire peut disposer de la
        # bombe. » Le registre suit l'identifiant de la flotte (NBL-D97) : FE, vide, prise par M (D15).
        state = setup(Fleet("FE", "E", "M0", 0, 0, 0, False), war("FM", "M", "M0", 3), bombs=("FE",))
        result = finish(state=state)
        self.assertEqual({f.id: f.owner for f in result.final.fleets}["FE"], "M")
        self.assertEqual(result.bombs, BombLedger(("FE",), ()))
        nxt = r2.following(state, result, "v5")
        self.assertTrue(carries_bomb(next(f for f in r3.report_of(state, result, "M").knowledge.own_fleets
                                          if f.id == "FE")))
        self.assertEqual(points(finish(drop("d", "M", "FE"), state=replace(nxt, fleets=tuple(
            f for f in nxt.fleets if f.id != "FM"))), "M")[MOTIVE], 200)

    def test_bombed_world_is_recolonised(self):
        # NBL-D98 : le monde bombé reste un monde ordinaire, neutre et vide, de plafond 0 ; une émigration le
        # reprend (au plus plafond + 10), il garde sa marque.
        state = setup(war("FM", "M", "N", 1, peaceful=True), bombs=("FM",), E0={"industries": 5})
        result = finish(drop("d", "M", "FM"), state=state)
        nxt = r2.following(state, result, "v5")
        o = Order("e", "E", Action.EMIGRATE, "E0", "N", 4)
        later = finish(o, state=nxt)
        self.assertEqual((world(later, "N").owner, world(later, "N").population, world(later, "N").cap),
                         ("E", 4, 0))
        self.assertEqual(later.bombs.worlds, ("N",))

    def test_out_of_slice(self):
        # NBL-D101 : mines, bombes de plusieurs joueurs, bombe et attaque de robots sur un même monde.
        neutral = setup(war("FM", "M", "N", 1, peaceful=True), bombs=("FM",), N={"mining_capacity": 2})
        owned = r2.as_mine(setup(war("FJ", "J", "J0", 1, peaceful=True), bombs=("FJ",)), "J0")
        for mine, o in ((neutral, drop("d", "M", "FM")), (owned, drop("d", "J", "FJ"))):
            self.assertEqual(refusal(mine, o), "bombe_mine_hors_tranche")
            self.assertIn("bombe_mine_hors_tranche", deposit(mine, o.player, o))
        two = setup(war("FM", "M", "N", 1, peaceful=True), war("FK", "K", "N", 1, peaceful=True),
                    bombs=("FK", "FM"))
        # Lot Q, bloc C (Q19, NBL-D239) : bombes de plusieurs joueurs, destructions partagées
        # (`tests/test_lot_q_robots.py`).
        self.assertIsNone(refusal(two, drop("d", "M", "FM"), drop("e", "K", "FK")))
        robots = setup(war("FM", "M", "N", 1, peaceful=True), war("GM", "M", "N", 3, peaceful=True), bombs=("FM",))
        orders = (drop("d", "M", "FM"), r5.attack("a", "M", "GM", 2))
        self.assertEqual(refusal(robots, *orders), "bombe_et_attaque_robots_hors_tranche")
        self.assertIn("bombe_et_attaque_robots_hors_tranche", deposit(robots, "M", *orders))
        # Une bombe d'un joueur et l'attaque de robots d'un autre : information cachée ; levée à la résolution
        # jusqu'au lot Q, bloc C (Q19, NBL-D239) : la bombe d'abord, puis les robots prennent le monde rasé.
        other = setup(war("FM", "M", "N", 1, peaceful=True), war("FK", "K", "N", 3, peaceful=True), bombs=("FM",))
        self.assertIsNone(refusal(other, drop("d", "M", "FM"), r5.attack("a", "K", "FK", 2)))

    def test_replay_and_input_order(self):
        state = setup(war("FM", "M", "E0", 1, peaceful=True), war("FE", "E", "N", 30, 2, peaceful=True),
                      bombs=("FM",))
        orders = (drop("d", "M", "FM"), build("b", "E", "FE"))
        first = finish(*orders, state=state)
        self.assertEqual(finish(*reversed(orders), state=state), first)
        self.assertEqual(finish(*orders, state=state, draws=seeded_draws(0)), first)


class GuardTests(unittest.TestCase):
    def test_blockade(self):
        # NBL-D102 : un monde industriel exposé au blocage IV.7 changerait de relevé au poids 14 ; la base
        # levait. Depuis NBL-D103 (lot P2), elle reprend le relevé ; la garde ne refuse plus.
        import parite_fuzz
        exposed = setup(war("FM", "M", "E0", 1, peaceful=True), war("FK", "K", "E0", 2), bombs=("FM",),
                        E0={"industries": 3})
        o = drop("d", "M", "FM")
        # La construction change les VC d'une flotte en guerre sur un monde industriel d'autrui, protégé.
        war_fleet = setup(war("FM", "M", "E0", 30, 1), E0={"industries": 3, "vi": 2})
        for state, order in ((exposed, o), (war_fleet, build("b", "M", "FM"))):
            with self.subTest(order=order.action):
                with parite_fuzz.before_p2(PROFILE):
                    self.assertEqual(refusal(state, order), "blocage_industriel_variable_hors_tranche")
                self.assertIsNone(refusal(state, order))
                self.assertEqual(deposit(state, "M", order), set())

    def test_envelope_on_the_razed_world(self):
        # Une enveloppe vide et une flotte armée sur le monde vidé : la capture de la base lève, ce tour
        # (`enveloppe_monde_sans_population_hors_tranche`) ; refusé au dépôt.
        state = setup(Fleet("FM", "M", "N", 0, 0, 0, False), war("GM", "M", "N", 2), bombs=("FM",))
        o = drop("d", "M", "FM")
        foreign = setup(war("FM", "M", "N", 1, peaceful=True), war("FK", "K", "N", 0), war("GK", "K", "N", 2),
                        bombs=("FM",))
        with parite_fuzz.before_p3(PROFILE):
            self.assertEqual(refusal(state, o), "enveloppe_monde_sans_population_hors_tranche")
            self.assertIn("capture_en_orbite_hors_tranche", deposit(state, "M", o))
            self.assertIn("capture_en_orbite_hors_tranche", deposit(foreign, "M", o))
        # NBL-D105 (lot P3) : sur le monde vidé, GM, seule en guerre, prend l'enveloppe FM (D15) ; N reste
        # neutre. Accepté, résolu, et les tours suivants sans ordre aussi.
        result = finish(o, state=state)
        self.assertEqual((world(result, "N").owner, world(result, "N").population), (None, 0))
        fm = next(f for f in result.final.fleets if f.id == "FM")
        self.assertEqual((fm.owner, fm.vc, fm.peaceful), ("M", 0, False))
        self.assertEqual(deposit(state, "M", o), set())
        self.assertEqual(deposit(foreign, "M", o), set())
        for lot in (state, foreign):
            self.assertEqual({r2.chain(lot, (o,), seed, 3) for seed in range(5)}, {None})
        # Flotte porteuse vide seule, ou flottes en paix : rien à capturer.
        self.assertEqual(deposit(setup(Fleet("FM", "M", "N", 0, 0, 0, False), bombs=("FM",)), "M", o), set())

    def test_envelope_already_empty_with_a_move(self):
        # Une flotte propre déjà vide au rapport ne part pas (`flotte_vide`, poids 14) : son ordre de départ ne
        # la retire pas de l'orbite bombée. FE (3 VC, en guerre) largue sur E0 où restent GE, vide, et FK.
        state = setup(war("FE", "E", "E0", 3), Fleet("GE", "E", "E0", 0, 0, 0, False),
                      war("FK", "K", "E0", 2, peaceful=True), bombs=("FE",))
        d, m = drop("d", "E", "FE"), Order("m", "E", Action.MOVE, "GE", "N")
        with parite_fuzz.before_p3(PROFILE):
            self.assertEqual(refusal(state, d, m), "enveloppe_monde_sans_population_hors_tranche")
            self.assertIn("capture_en_orbite_hors_tranche", deposit(state, "E", d, m))
        # NBL-D105 (lot P3) : GE, restée sur E0 vidé, revient à E, seul camp en guerre (D15).
        self.assertIsNone(refusal(state, d, m))
        self.assertNotIn("capture_en_orbite_hors_tranche", deposit(state, "E", d, m))
        result = finish(m, state=state)
        self.assertEqual(next(f.world for f in result.final.fleets if f.id == "GE"), "E0")
        self.assertIn("flotte_vide", {o.reason for o in result.outcomes if o.id == "m"})
        # Même garde pour l'attaque de robots (NBL-D88) : l'enveloppe reste comptée sur l'orbite.
        robots = setup(war("FM", "M", "E0", 6), Fleet("GM", "M", "E0", 0, 0, 0, False))
        lot = (r5.attack("a", "M", "FM", 4), Order("m", "M", Action.MOVE, "GM", "M0"))
        with parite_fuzz.before_p3(PROFILE):
            review = r2.open_game(robots).submit("compte-m", robots.turn, lot).review
            self.assertIn("a", {i for x in review.diagnostics if x.code == "capture_en_orbite_hors_tranche"
                                for i in x.orders})
        # Depuis NBL-D105, l'enveloppe GM, restée sur l'orbite, suit D15 : la garde ne refuse plus l'attaque.
        review = r2.open_game(robots).submit("compte-m", robots.turn, lot).review
        self.assertNotIn("a", {i for x in review.diagnostics if x.code == "capture_en_orbite_hors_tranche"
                               for i in x.orders})

    def test_transfer_to_the_protections_of_a_neutral_world(self):
        # Défaut antérieur à R7, rendu fréquent par les mondes bombés : « F_f T x VC VP » en orbite d'un monde
        # neutre vu au tour lève au poids 11 ; refusé au dépôt, aussi dans R2, sauf si une émigration du lot
        # prend le monde au poids 5 (NBL-D102).
        t = Order("t", "E", Action.TRANSFER_VC_TO_VP, "FE", None, 2)
        e = Order("e", "E", Action.EMIGRATE, "E0", "N", 3)
        for make in (r2.setup, setup):
            state = make(war("FE", "E", "N", 5, peaceful=True), E0={"industries": 10, "population": 20, "cap": 30})
            self.assertEqual(refusal(state, t), "protection_de_monde_neutre_hors_tranche")
            self.assertIn("protection_de_monde_neutre_hors_tranche", deposit(state, "E", t))
            self.assertEqual(deposit(state, "E", t, e), set())
            self.assertIsNone(refusal(state, t, e))
        # Monde bombé (neutre) ; monde d'autrui que l'ouverture peut vider (plafond nul) ; sinon accepté.
        bombed = setup(war("FE", "E", "N", 5, peaceful=True), bombed=("N",), N={"population": 0, "cap": 0})
        self.assertIn("protection_de_monde_neutre_hors_tranche", deposit(bombed, "E", t))
        for cap, expected in ((0, {"protection_de_monde_neutre_hors_tranche"}), (10, set())):
            other = setup(war("FE", "E", "J0", 5, peaceful=True), J0={"cap": cap})
            self.assertEqual(deposit(other, "E", t), expected)


class VisibilityTests(unittest.TestCase):
    def test_who_learns_about_the_bomb(self):
        # NBL-D100 : `F#` à qui voit la flotte ; `M#` à qui voit le monde au tour ; l'ancien propriétaire, sans
        # flotte sur place, l'apprend à sa prochaine observation (comme NBL-D87). Points privés.
        state = setup(war("FM", "M", "E0", 1, peaceful=True), war("FK", "K", "E0", 1, peaceful=True),
                      war("GM", "M", "M0", 30, 1, peaceful=True), bombs=("FM",))
        seen = r2.view("K", state)
        self.assertIsInstance(next(f for f in seen.foreign_fleets if f.id == "FM"), BombTotalFleet)
        self.assertIsInstance(next(f for f in r2.view("M", state).knowledge.own_fleets if f.id == "FM"), OwnBombFleet)
        result = finish(drop("d", "M", "FM"), build("b", "M", "GM"), state=state)
        for ident in ("M", "K"):
            e0 = r3.seen_worlds(state, result, ident)["E0"]
            self.assertIsInstance(e0, BombedWorldIntel)
            self.assertEqual((e0.seen_turn, e0.details.owner, e0.details.population), (result.turn, None, 0))
        former = r3.seen_worlds(state, result, "E")["E0"]
        self.assertNotIsInstance(former, BombedWorldIntel)
        self.assertLess(former.seen_turn, result.turn)
        report = r3.report_of(state, result, "M")
        self.assertTrue(bombs_report_matches(report, result.bombs))
        self.assertTrue(carries_bomb(next(f for f in report.knowledge.own_fleets if f.id == "GM")))
        self.assertFalse(carries_bomb(next(f for f in report.knowledge.own_fleets if f.id == "FM")))
        for ident in ("E", "K"):
            published = repr(asdict(r3.report_of(state, result, ident)))
            self.assertNotIn("largage_bombe", published)
            self.assertNotIn("monde_bombe", published)
        # K, Robotron, publie ses propres motifs à zéro ; E, Empereur, n'en a pas.
        self.assertNotIn(MOTIVE, repr(asdict(r3.report_of(state, result, "E"))))
        self.assertEqual(points(result, "K")[MOTIVE], 0)


class DraftTests(unittest.TestCase):
    def test_choices_forms_and_preview(self):
        from nebula._draft_html import _CONDITIONS, _DIAGNOSTICS, _form, _label
        from nebula._draft_web import _order
        from nebula._report_html import _MOTIVES
        from nebula.drafts import Draft, choices
        state = setup(war("FM", "M", "N", 1, peaceful=True), war("GM", "M", "N", 30, 1, peaceful=True),
                      bombs=("FM",))
        view = r2.view("M", state).knowledge
        actions = {(c.action, c.subject) for c in choices(view, "N", PROFILE, own_role="robotron")}
        self.assertIn((DROP, "FM"), actions)
        self.assertNotIn((DROP, "GM"), actions)
        self.assertIn((BUILD, "GM"), actions)
        self.assertNotIn((BUILD, "FM"), actions)
        # Non proposée à une flotte porteuse ou que la construction viderait (25 VC, aucun VT).
        crowded = r2.view("M", setup(war("FM", "M", "N", 30, 1, peaceful=True), war("GM", "M", "N", 25, peaceful=True),
                                     war("HM", "M", "N", 25, 1, peaceful=True), bombs=("FM",))).knowledge
        built = {c.subject for c in choices(crowded, "N", PROFILE, own_role="robotron") if c.action is BUILD}
        self.assertEqual(built, {"HM"})
        self.assertFalse({c.action for c in choices(view, "N", BASE, own_role="robotron")} & {DROP, BUILD})
        # Toute classe admise construit et largue (NBL-D96).
        emperor = r2.view("E", setup(war("FE", "E", "N", 30, 1, peaceful=True))).knowledge
        self.assertIn((BUILD, "FE"), {(c.action, c.subject) for c in choices(emperor, "N", PROFILE,
                                                                            own_role="empereur")})
        choice = next(c for c in choices(view, "N", PROFILE, own_role="robotron") if c.action is DROP)
        page = _form("/ordres", view, PROFILE, Draft(1, (), None, "jeton", 1), choice, None)
        self.assertIn("Larguer la bombe FM", page)
        self.assertNotIn('name="quantite"', page)
        self.assertEqual(_label(view, drop("d", "M", "FM")), "Larguer la bombe · flotte FM sur N")
        self.assertEqual(_label(view, build("b", "M", "GM")), "Construire la bombe · flotte GM")
        orders = (drop("d", "M", "FM"), build("b", "M", "GM"))
        effects = {e.order: e.conditions for e in preview(view, PROFILE, orders).conditional}
        for ident in ("d", "b"):
            for condition in effects[ident]:
                self.assertIn(condition, _CONDITIONS)
        for code in ("bombe_ordre_invalide", "bombe_flotte_invalide", "constructions_de_bombe_multiples",
                     "bombe_deja_transportee", "bombe_absente", "bombe_flotte_ou_orbite_non_autorisee",
                     "bombe_mine_hors_tranche", "bombe_et_attaque_robots_hors_tranche", "vc_de_bombe_insuffisants",
                     "bombe_flotte_videe_hors_tranche", "bombe_cargaison_hors_tranche"):
            self.assertIn(code, _DIAGNOSTICS)
        for motive in (MOTIVE, INDUSTRY_MOTIVE, r5.MOTIVE):
            self.assertIn(motive, _MOTIVES)
        self.assertEqual(_order(view, PROFILE, {"action": DROP.value, "sujet": "FM"}, (), (), None, False, "robotron"),
                         Order("en-attente", "M", DROP, "FM"))
        self.assertEqual({d.code for d in validate(view, PROFILE, orders).diagnostics if d.severity == "erreur"},
                         set())
        self.assertIn("bombe_ordre_invalide", {d.code for d in validate(
            view, PROFILE, (Order("d", "M", DROP, "FM", None, 3),)).diagnostics})

    def test_report_page_marks_the_bomb(self):
        from nebula._report_html import _world_details
        state = setup(war("FM", "M", "E0", 1, peaceful=True), war("GM", "M", "E0", 30, 1, peaceful=True),
                      bombs=("FM", "GM"))
        result = finish(drop("d", "M", "FM"), state=state)
        report = r3.report_of(state, result, "M")
        e0 = next(w for w in report.knowledge.worlds if w.id == "E0")
        page = _world_details(report, e0, (), lambda ident: f"/monde/{ident}")
        self.assertIn("Monde bombé", page)
        self.assertIn("GM · 30 VC + 1 VT · 0 MP en cargaison · En paix · Transporte la bombe", page)


class FlowTests(unittest.TestCase):
    def test_checkpoint_and_next_turn(self):
        state = setup(war("FM", "M", "N", 1, peaceful=True), war("GM", "M", "N", 30, 1, peaceful=True),
                      bombs=("FM",))
        now = [H - TICK]
        app = r2.open_game(state, clock=lambda: now[0])
        self.assertIsNotNone(app.submit("compte-m", 4, (drop("d", "M", "FM"), build("b", "M", "GM"))).receipt)
        now[0] = H
        batch = app.close(4)
        app.resolve(4, seeded_draws(4))
        result = app._publication._resolved[4].result
        self.assertEqual(result.bombs, BombLedger(("GM",), ("N",)))
        plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
            _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
        app.publish(4)
        payload = _checkpoint.capture(app, {4: plan})
        restored, plans = _checkpoint.restore(payload, lambda: H)
        self.assertEqual(_checkpoint.capture(restored, plans), payload)
        self.assertEqual(restored._publication._resolved[4].result, result)
        self.assertEqual(resolve_turn(state, batch.engine_batch, seeded_draws(4)), result)
        # Le point de reprise n'admet que les bombes du lot gelé : larguées, construites, mondes rasés.
        text = payload if isinstance(payload, str) else payload.decode()
        original = '"bombs":{"fleets":["GM"],"worlds":["N"]}'
        self.assertIn(original, text)
        for changed in ('"bombs":{"fleets":["FM","GM"],"worlds":["N"]}', '"bombs":{"fleets":["GM"],"worlds":[]}',
                        '"bombs":{"fleets":[],"worlds":["N"]}'):
            forged = text.replace(original, changed, 1)
            with self.assertRaises(ValueError):
                _checkpoint.restore(forged if isinstance(payload, str) else forged.encode(), lambda: H)
        nxt = r2.following(state, result, "v5")
        with self.assertRaisesRegex(TurnFlowError, "bombes_differentes_du_resultat"):
            restored.open(replace(nxt, bombs=BombLedger()), H + timedelta(days=7))
        restored.open(nxt, H + timedelta(days=7))
        knowledge = restored.report("compte-m").knowledge
        self.assertIsInstance(next(w for w in knowledge.worlds if w.id == "N"), BombedWorldIntel)
        self.assertTrue(carries_bomb(next(f for f in knowledge.own_fleets if f.id == "GM")))

    def test_older_profiles_have_no_bomb_field(self):
        # Les points de reprise d'avant R7 restent identiques : `bombs` absent quand il vaut None.
        state = r6.setup(r6.WATCH)
        app = r2.open_game(state)
        app.submit("compte-m", 4, ())
        self.assertNotIn('"bombs"', str(_checkpoint.capture(app, {})))


class FuzzTests(unittest.TestCase):
    """NBL-D70 étendue à la bombe (NBL-D102) : générateurs de R2 à R6 avec bombes.

    Échantillon de la suite : recette, graine 1, 40 parties (chaque lot accepté rejoué seul puis trois tours
    sans ordre) ; mi-partie, graine 17, 2 parties. Les mesures de `docs/robotron.md` jouent plus loin.
    """

    def test_no_accepted_lot_raises_on_its_own(self):
        stats, alone, combined, stopped, deposits, actions = r2.run_fuzz(
            1, 40, make_state=bomb_state, check=check_turn, make_orders=bomb_orders, idle=3)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {})
        self.assertEqual({k: n for k, n in stopped.items() if k[1] != "base_seule_leve_aussi"}, {})
        hidden = r2.HIDDEN | {"emigration_vers_monde_robotise_hors_tranche", "attaques_robots_concurrentes_hors_tranche",
                              "attaque_robots_flotte_videe_hors_tranche", "emigrations_robots_concurrentes_hors_tranche",
                              "bombes_concurrentes_hors_tranche", "bombe_et_attaque_robots_hors_tranche",
                              "bombe_flotte_videe_hors_tranche", "enveloppe_monde_sans_population_hors_tranche"}
        self.assertTrue(all(code in hidden for code in combined), combined)
        for key in ("fuite", "fuite_bombe", "rejeu_different", "registre_incoherent", "monde_bombe_incoherent",
                    "vc_de_bombe_incoherents", "points_de_bombe_incoherents", "bombes_publiees_incoherentes",
                    "motif_a_tort", "points_incoherents"):
            self.assertEqual(stats[key], 0, (key, stats))
        for key in ("lots_acceptes", "bombes_larguees", "bombes_construites", "tours_sans_ordres_resolus"):
            self.assertGreater(stats[key], 0, (key, stats))
        for action in (DROP, BUILD):
            self.assertGreater(actions[action.name]["acceptes"], 0, action)

    def test_mid_game_sample(self):
        from robotron_mi_partie import play
        stats, alone, samples, _ = play(17, 2, bomb=True)
        self.assertEqual({k: n for k, n in alone.items() if k[0] != "monde_non_observe"}, {}, samples[:1])
        self.assertGreater(stats["lots_acceptes"], 10, stats)
        for key in ("registre_incoherent", "points_de_bombe_incoherents", "bombes_publiees_incoherentes",
                    "rejeu_different", "monde_bombe_incoherent"):
            self.assertEqual(stats[key], 0, (key, stats))


if __name__ == "__main__":
    unittest.main()
