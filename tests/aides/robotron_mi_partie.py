"""Générateur de mi-partie pour `robotron-combat/1` (NBL-D70), repris du troisième réviseur (`gen3.py`).

Outil de recette hors de la découverte de `unittest` (nom sans préfixe `test`) ; la suite n'en joue
qu'un échantillon (`test_robotron_combat.MidGameFuzzTests`). Usage :

    PYTHONPATH=src python3 -m tests.aides.robotron_mi_partie <graine> <parties> [tours_amorce] [tours_fuzz]

(`tours_amorce` -1 : 5 à 10 tirés au sort ; mesures de NBL-D70 : `<graine> 250 -1 5`, graines 11 à 40).
Un cinquième argument `robots` joue le profil `robotron-robots/1` (lot R3) avec des mondes robotisés
au départ (mesures de NBL-D76) ; `construction` joue le profil `robotron-construction/1` (lot R4) sur les
mêmes départs, avec des ordres de robots tirés du rapport publié (mesures de NBL-D81) ; `attaque` joue le
profil `robotron-attaque/1` (lot R5) avec, en plus, des attaques de robots tirées du rapport publié
(mesures de NBL-D88) ; `emigration` joue le profil `robotron-emigration/1` (lot R6) avec, en plus, des
émigrations de robots tirées du rapport publié (mesures de NBL-D95) ; `bombe` joue le profil `robotron-bombe/1`
(lot R7) avec, en plus, des constructions et largages de bombes tirés du rapport publié, sur des départs où
certaines flottes de départ reçoivent 25 à 35 VC (mesures de NBL-D102) ; `cargaison` joue le profil
`cargaison-populations/1` (lot C1) sur les départs de `bombe`, avec en plus des chargements et déchargements
de non-convertis tirés du rapport publié, sur des mondes propres et parfois d'autrui (mesures de NBL-D113) ;
`cargaison-c3` joue `cargaison-populations/2` (lot C3) : en plus, déclarations « CP », « DP », « NCP »,
« NDP » vers les rencontres publiées, chargements et déchargements sur les mondes d'autrui (mesures de NBL-D124) ;
`cargaison-c4` joue `cargaison-populations/3` (lot C4) : en plus, déchargements sur les mondes neutres vus sans
population, qui les prennent (mesures de NBL-D126) ; `robotron-cargaison` joue `robotron-cargaison/1` (lot R8) : en
plus, chargements de robots sur ses mondes robotisés et déchargements de robots tirés du rapport publié (mesures de
NBL-D141) ; `robotron-tirs` joue `robotron-tirs/1` (lot R9) : en plus, tirs sur les populations et les industries
des mondes d'autrui vus au tour (mesures de NBL-D152).

Structure (différente de `fuzz_state` / `fuzz_orders` de la recette et de `fuzz2.py` de la deuxième revue) :
- départ réel : galaxie générée (trous noirs possibles), dossier de départ gelé, rapports du tour zéro ;
  mondes non possédés retouchés (population, plafond, MP, mines neutres, parfois industries) ;
- 5 à 10 tours d'amorce joués par un joueur scripté par classe (expansion par émigration, construction
  de VC/VT, chargement/déchargement, exploration en paix, mise en guerre et tirs quand une cible est vue),
  chaque lot passant par le dépôt réel (garde comprise) ;
- puis tours « fuzz » : les ordres sont tirés du SEUL rapport publié (pas de l'instantané) : chaînes de
  transferts entre plusieurs flottes d'une orbite, VT construits puis chargés, déchargements sur mondes
  étrangers, sondages vers mondes non propres, recherches RAD/ALI, plafonds, VC→VI/VP puis VI→flotte,
  émigrations multiples, trajets, tirs multiples ;
- chaque lot accepté est rejoué seul puis 3 tours sans ordre ; une levée est classée « monde_non_observe »
  si retirer les entrées en monde non observé la fait disparaître, ou si le lot réduit (ddmin) ne tient
  qu'à ces entrées ; sinon « SEUL ». Un tour n'est mesuré que si la base le résout sans aucun lot.

Lot Q, bloc B : avec `--reprise` (sixième argument ou n'importe où après le cinquième), chaque tour publié de chaque
partie passe par le point de reprise (`checkpoint.capture` de toute la partie, puis `restore`) : compteurs
`reprise_ok` (reprise exacte, même capture) et `REPRISE_<motif>`.
"""
import random
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, replace
from datetime import timedelta

from nebula.creation.galaxy import GalaxySpec
from nebula.creation.start_setup import ChosenEntry, EntryChoice, Resources, StartSettings, freeze_start
from nebula.partie.checkpoint import capture, restore
from nebula.partie.draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw
from nebula.partie.known_fleets import TotalFleet, carried_population, carried_robots, carries_bomb
from nebula.partie.known_worlds import BlackHoleIntel, robotized
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.orders import COMPLETE_PROFILE, ROBOT_ACTIONS, Action, Order, RouteOrder
from nebula.regles.population import plan_capacity
from nebula.regles.state import BombLedger, FrozenOrders, MiningWorld, ObservationResearchPlayer as P, World
from tests.aides.galaxie_simple import generate_galaxy
from tests.aides.parties import avec, etat, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles.test_missionnaire_conversion import seeded_draws

ROLES = (("R", "robotron"), ("S", "robotron"), ("E", "empereur"), ("A", "antiquaire"))
RESEARCH = (Action.RESEARCH_ATT, Action.RESEARCH_DEF, Action.RESEARCH_CAR, Action.RESEARCH_DEP,
            Action.RESEARCH_RAD, Action.RESEARCH_ALI)
GUARD = frozenset((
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


def nxt(state, result):
    # Lot R5 : les mondes robotisés suivent le résultat (inchangés dans R3 et R4).
    return avec(state, turn=state.turn + 1, revision=f"v{state.turn + 1}", worlds=result.final.worlds,
                   fleets=result.final.fleets, players=tuple(result.players), robots=result.robots,
                   bombs=result.bombs, population_cargo=result.population_cargo,
                   population_loading_grants=result.population_loading_grants,
                   population_unloading_grants=result.population_unloading_grants,
                   robot_cargo=result.robot_cargo)


def run(state, orders, seed):
    try:
        return resoudre(state, FrozenOrders(state.game, state.turn, state.revision, tuple(orders)),
                            seeded_draws(seed)), None
    except (InvalidTurn, UnsupportedScenario) as e:
        return None, f"{type(e).__name__}:{e}"


def chain(state, orders, seed, idle=3):
    for k in range(1 + idle):
        res, err = run(state, orders if k == 0 else (), seed + k)
        if err:
            return k, err
        state = nxt(state, res)
    return None


def robotize(rng, worlds, reports):
    """Lot R3 : mondes robotisés au départ, publiés comme `project_report` les publierait (NBL-D75).

    Le monde de départ de chaque Robotron une fois sur deux (robots parfois au-delà du plafond), puis un
    à trois mondes ordinaires peuplés non possédés, donnés surtout aux Robotrons, mais aussi à l'Empereur
    ou à l'Antiquaire (NBL-D74) ; une mine robotisée industrielle a assez de robots pour ses industries et l'extraction
    maximale de 10 (NBL-D76).
    """
    from tests.regles.test_robotron_combat import robot_details
    homes = {w.owner: w.id for w in worlds if w.owner}
    chosen = {}
    for ident, role in ROLES:
        if role == "robotron" and rng.random() < 0.5:
            chosen[homes[ident]] = ident
    spare = [w.id for w in worlds if w.kind == "ordinaire" and not w.owner and w.population]
    for ident in rng.sample(spare, min(len(spare), rng.randint(1, 3))):
        chosen[ident] = rng.choice(("R", "S", "R", "S", "E", "A"))
    out = []
    for w in worlds:
        if w.id in chosen:
            count = ((w.industries + 10 if w.industries else w.mining_capacity + 1) + rng.randint(0, 15) if w.mining_capacity
                     else w.cap + rng.randint(1, 20) if rng.random() < 0.3 else rng.randint(1, max(1, w.cap)))
            data = dict(owner=chosen[w.id], population=count)
            if w.mining_capacity and not isinstance(w, MiningWorld):
                w = MiningWorld(**{f: getattr(w, f) for f in World.__dataclass_fields__}, possession_turns=rng.randint(0, 5))
            w = replace(w, **data)
        out.append(w)
    index = {w.id: w for w in out}
    patched = []
    for report in reports:
        intel = []
        for wi in report.knowledge.worlds:
            if wi.id in chosen and wi.details is not None:
                w = index[wi.id]
                wi = replace(wi, details=robot_details(replace(wi.details, owner=w.owner, population=w.population)))
            intel.append(wi)
        patched.append(replace(report, knowledge=avec(report.knowledge, worlds=tuple(intel))))
    return tuple(out), tuple(patched), tuple(sorted(chosen))


def make_start(rng, seed, robots=False, construction=False, attack=False, emigration=False, bomb=False,
               cargo=False, rights=False, capture=False, robot_cargo=False, world_fire=False):
    for attempt in range(60):
        n = rng.randint(16, 28)
        w = rng.randint(5, 7)
        h = max(4, -(-n // w) + rng.randint(0, 2))
        spec = GalaxySpec(w, h, n, 4, black_holes=rng.choice((0, 0, 1)), density=rng.choice((5, 10, 25, 40)))
        try:
            draft = generate_galaxy(spec, seed + attempt)
            break
        except Exception:
            continue
    else:
        raise RuntimeError("galaxie")
    pop = rng.randint(8, 25)
    home = Resources(pop, pop + rng.randint(0, 15), rng.randint(3, 12), rng.randint(5, 30), 0,
                     rng.choice((0, rng.randint(1, 5))), rng.choice((0, rng.randint(1, 5))))
    other = Resources(0, rng.randint(0, 20), 0, rng.randint(0, 10), 0)
    settings = StartSettings(f"g3-{seed}", home, other, initial_rad=rng.randint(1, 3),
                             fleet_vc=rng.randint(1, 6), fleet_vt=rng.randint(0, 2),
                             duration_min=40, duration_max=40, mode=Mode.AUTOMATED)
    entries = tuple(ChosenEntry("c-" + i, (EntryChoice(r, i, 40),), 0) for i, r in ROLES)
    start = freeze_start(draft, settings, entries, tuple(zip([i for i, _ in ROLES], draft.starts)))
    homes = {wd.id for wd in start.worlds if wd.owner}
    worlds = []
    for wd in start.worlds:
        if wd.kind != "ordinaire" or wd.id in homes:
            worlds.append(wd)
            continue
        cap = rng.randint(0, 30)
        popn = rng.choice((0, 0, rng.randint(0, cap)))
        mine = rng.randint(1, 4) if rng.random() < 0.25 else 0
        ind = rng.randint(1, 4) if rng.random() < 0.08 else 0
        worlds.append(replace(wd, population=popn, cap=cap, mp=rng.randint(0, 25), mining_capacity=mine,
                              industries=ind if popn else 0))
    players = []
    for (ident, role), p in zip(ROLES, start.players):
        assert p.id == ident
        players.append(P(ident, role, p.ali, p.rad, p.dep, p.car, 0, rng.randint(1, 3), rng.randint(1, 3)))
    state = etat(settings.game, 1, "v1", COMPLETE_PROFILE, 40, tuple(players), tuple(worlds), start.fleets)
    reports = tuple(next(r for r in start.reports if r.knowledge.player == ident) for ident, _ in ROLES)
    if robots:
        worlds, reports, chosen = robotize(rng, state.worlds, reports)
        profile = (COMPLETE_PROFILE if bomb else COMPLETE_PROFILE if emigration
                   else COMPLETE_PROFILE if attack
                   else COMPLETE_PROFILE if construction else COMPLETE_PROFILE)
        state = avec(state, profile=profile, worlds=worlds, robots=chosen)
    if bomb:
        # Lot R7 : une flotte de départ sur deux reçoit 25 à 35 VC (dans l'instantané et dans les rapports
        # du tour zéro), pour que des bombes se construisent pendant l'amorce.
        extra = {f.id: rng.randint(25, 35) for f in state.fleets if rng.random() < 0.5}

        def grown(f):
            if f.id not in extra:
                return f
            if isinstance(f, TotalFleet):
                return replace(f, total=f.total + extra[f.id])
            return replace(f, vc=f.vc + extra[f.id])

        state = avec(state, fleets=tuple(grown(f) for f in state.fleets), bombs=BombLedger())
        if cargo:
            # Lot C1 : `robotron-bombe/1` et la cargaison de non-convertis, vide au départ.
            state = replace(state, profile=COMPLETE_PROFILE, population_cargo=())
        if rights:
            # Lot C3 : `cargaison-populations/2`, sans droit déclaré au départ.
            state = replace(state, profile=COMPLETE_PROFILE if capture else COMPLETE_PROFILE,
                            population_loading_grants=(), population_unloading_grants=())
        if robot_cargo:
            # Lot R8 : `robotron-cargaison/1`, sans robot à bord au départ.
            state = replace(state, profile=COMPLETE_PROFILE, robot_cargo=())
        if world_fire:
            # Lot R9 : `robotron-tirs/1`, sur R8.
            state = replace(state, profile=COMPLETE_PROFILE)
        reports = tuple(replace(r, knowledge=replace(r.knowledge, own_fleets=tuple(
            grown(f) for f in r.knowledge.own_fleets)), foreign_fleets=tuple(grown(f) for f in r.foreign_fleets))
            for r in reports)
    return state, reports


RESTORE = None  # Lot Q, bloc B (`--reprise`) : compteurs des reprises, sinon aucune reprise.


class Game:
    def __init__(self, state, reports):
        self.now = [H - TICK]
        self.app = GameTurns({"c-" + p.id: p.id for p in state.players}, reports,
                             clock=lambda: self.now[0], mode=Mode.AUTOMATED)
        self.state, self.deadline = state, H
        self.app.open(state, self.deadline)
        self.now[0] = self.deadline - TICK

    def report(self, pid):
        return self.app.report("c-" + pid)

    def submit(self, pid, orders):
        res = self.app.submit("c-" + pid, self.state.turn, tuple(orders))
        errs = defaultdict(set)
        for d in res.review.diagnostics:
            if d.severity == "erreur":
                for i in d.orders:
                    errs[i].add(d.code)
                if not d.orders:
                    errs["*"].add(d.code)
        return res.receipt is not None, errs

    def deposit(self, pid, orders, tally=None):
        """Dépôts successifs sans les ordres refusés ; rend le lot accepté."""
        for attempt in range(4):
            if not orders:
                self.submit(pid, ())
                return ()
            ok, errs = self.submit(pid, orders)
            if tally is not None:
                for o in orders:
                    key = o.action.name
                    tally[key]["soumis_%d" % attempt] += 1
                    if errs.get(o.id, set()) & GUARD:
                        tally[key]["garde_%d" % attempt] += 1
                    elif o.id in errs:
                        tally[key]["autre_%d" % attempt] += 1
                        for c in errs[o.id]:
                            tally["CODES"][c] += 1
            if ok:
                return tuple(orders)
            orders = tuple(o for o in orders if o.id not in errs)
            if "*" in errs:
                orders = ()
        self.submit(pid, ())
        return ()

    def advance(self, seed):
        self.now[0] = self.deadline
        batch = self.app.close(self.state.turn)
        try:
            self.app.resolve(self.state.turn, seeded_draws(seed))
        except (InvalidTurn, UnsupportedScenario) as e:
            return f"{type(e).__name__}:{e}", None
        self.app.publish(self.state.turn)
        result = self.app._publication._resolved[self.state.turn].result
        if RESTORE is not None:
            # Lot Q, bloc B : toute la partie passe par le point de reprise après chaque tour publié.
            plans = self.__dict__.setdefault("plans", {})
            plans[self.state.turn] = DrawPlan(batch.reference, DRAW_VERSION, tuple(
                PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
            payload = capture(self.app, plans)
            try:
                app2, plans2 = restore(payload, lambda: self.deadline)
                RESTORE["reprise_ok" if capture(app2, plans2) == payload else "REPRISE_differente"] += 1
            except ValueError as error:
                RESTORE["REPRISE_" + str(error)] += 1
        replay = resoudre(self.state, batch.engine_batch, seeded_draws(seed))
        self.state = nxt(self.state, result)
        self.deadline += timedelta(days=7)
        self.app.open(self.state, self.deadline)
        self.now[0] = self.deadline - TICK
        return None, (replay == result, result)


def bfs_path(state, src, dst):
    links = {w.id: w.links for w in state.worlds if w.kind == "ordinaire"}
    prev, todo = {src: None}, [src]
    for here in todo:
        if here == dst:
            break
        for nb in links.get(here, ()):
            if nb in links and nb not in prev:
                prev[nb] = here
                todo.append(nb)
    if dst not in prev:
        return None
    path = []
    while dst != src:
        path.append(dst)
        dst = prev[dst]
    return path[::-1]


def bot_raids(rng, state, me, orders, dep):
    """Amorce seulement : quelques flottes partent en paix vers le départ d'un autre joueur."""
    homes = [w.id for w in state.worlds if w.owner and w.owner != me]
    used = {o.subject for o in orders}
    out = []
    for f in state.fleets:
        if f.owner != me or f.id in used or rng.random() > 0.35 or not homes:
            continue
        path = bfs_path(state, f.world, rng.choice(homes))
        if not path:
            continue
        path = path[:max(1, dep)]
        n = len(orders) + len(out)
        out.append(Order(f"{me.lower()}{n + 1:02d}", me, Action.SET_PEACE, f.id))
        if len(path) == 1:
            out.append(Order(f"{me.lower()}{n + 2:02d}", me, Action.MOVE, f.id, path[0]))
        else:
            out.append(RouteOrder(f"{me.lower()}{n + 2:02d}", me, Action.ROUTE, f.id, None, None, tuple(path)))
    return tuple(orders) + tuple(out)


def robot_orders(rng, fresh, own, me, add):
    """Lot R4 : ordres de robots sur les mondes robotisés propres publiés (le Robotron surtout).

    Constructions dans le budget publié (parfois au-delà), transformations en VC (flotte propre en
    orbite), VI, VP et industries ; quantités paires ou multiples de 12, parfois non ; parfois tous les
    robots ; parfois un monde humain propre ou un monde robotisé d'un autre que le Robotron (refus).
    """
    for wid, d in fresh.items():
        if d.owner != me:
            continue
        mine = robotized(d) and getattr(d, "own_role", None) == "robotron"
        if not mine and rng.random() < 0.9:
            continue
        budget = min(d.industries, d.population, d.mp)
        here = [f for f in own if f.world == wid]
        for _ in range(rng.randint(1, 3)):
            r = rng.random()
            odd = rng.random() < 0.08
            if r < 0.35 and (budget or rng.random() < 0.2):
                add(Action.BUILD_ROBOTS, wid, None, rng.randint(1, budget) if budget and rng.random() < 0.85
                    else budget + 1)
            elif r < 0.8:
                action = rng.choice((Action.ROBOTS_TO_VC, Action.ROBOTS_TO_VI, Action.ROBOTS_TO_VP))
                if action is Action.ROBOTS_TO_VC and not here:
                    action = Action.ROBOTS_TO_VP
                amount = (d.population if rng.random() < 0.05
                          else 2 * rng.randint(1, max(1, d.population // 4)) + odd)
                add(action, wid, rng.choice(here).id if action is Action.ROBOTS_TO_VC else None, amount)
            else:
                add(Action.ROBOTS_TO_INDUSTRY, wid, None,
                    12 * rng.randint(1, max(1, d.population // 12)) + (rng.randint(1, 11) if odd else 0))


def attack_orders(rng, fresh, own, me, add, orders):
    """Lot R5 : attaques de robots des flottes propres, tirées du rapport publié (refus compris).

    Une flotte avec des VC attaque son monde d'orbite une fois sur trois (en mode fuzz) : x pair jusqu'à
    tous ses VC, parfois impair ou au-delà ; mise en paix une fois sur trois ; ses ordres exclusifs sont
    le plus souvent retirés. Les autres classes en déposent rarement (refus attendu).
    """
    for f in own:
        if not f.vc or rng.random() > 0.35:
            continue
        if rng.random() < 0.85:
            orders[:] = [o for o in orders if o.subject != f.id or o.action not in (
                Action.MOVE, Action.ROUTE, Action.FIRE, Action.CONDITIONAL_FIRE, Action.FIRE_PROTECTIONS)]
        r = rng.random()
        amount = (2 * rng.randint(1, f.vc) + 1 if r < 0.08 else 2 * (f.vc + 1) if r < 0.14 else 2 * f.vc if r < 0.25
                  else 2 * rng.randint(1, max(1, f.vc // rng.choice((1, 2, 3)))))
        if rng.random() < 0.35:
            add(Action.SET_PEACE, f.id)
        add(Action.ROBOT_ATTACK, f.id, None, amount)


def robot_emigration_orders(rng, fresh, known_links, me, orders):
    """Lot R6 : émigrations de robots des mondes robotisés propres publiés (toute classe), refus compris.

    Sept fois sur dix par monde (trois fois sur dix seulement s'il n'a aucun voisin vu au tour, neutre ou
    robotisé propre, non minier) : vers un voisin connu (quatre fois sur cinq un tel voisin), de 1 robot au
    budget publié, parfois tous les robots ou au-delà du budget ; parfois une seconde. Trois fois sur quatre,
    les autres dépenses du monde et les « E x N » vers la même destination sont retirés du lot ; parfois un
    « E x N » du même monde (refus attendu).
    """
    spend = {Action.EMIGRATE, Action.RAISE_POPULATION_CAP, Action.BUILD_VI, Action.BUILD_VP, Action.BUILD_VC,
             Action.BUILD_VT, Action.BUILD_INDUSTRY, Action.BUILD_ROBOTS, *RESEARCH}
    count = [0]

    def add(action, subject, target, amount):
        # Identifiants propres : le lot a pu perdre des ordres, et `len(orders)` se répéter.
        count[0] += 1
        orders.append(Order(f"{me.lower()}e{count[0]:02d}", me, action, subject, target, amount))

    for wid, d in fresh.items():
        if d.owner != me or not robotized(d):
            continue
        links = known_links.get(wid, ())
        if not links or rng.random() > 0.7:
            continue
        open_targets = [l for l in links if l in fresh and not fresh[l].mining_capacity
                        and (fresh[l].owner is None or fresh[l].owner == me and robotized(fresh[l]))]
        budget = min(d.industries, d.population, d.mp)
        if not open_targets and rng.random() < 0.7:
            continue
        for _ in range(1 if rng.random() < 0.8 else 2):
            target = rng.choice(open_targets) if open_targets and rng.random() < 0.8 else rng.choice(links)
            if rng.random() < 0.75:
                orders[:] = [o for o in orders if not (o.action in spend and o.subject == wid
                                                       or o.action is Action.EMIGRATE and o.target == target)]
            r = rng.random()
            amount = (d.population if r < 0.08 else budget + 1 if r < 0.15
                      else rng.randint(1, max(1, min(budget, d.population - 1))))
            add(Action.EMIGRATE_ROBOTS, wid, target, amount)
            if rng.random() < 0.05:
                add(Action.EMIGRATE, wid, target, 1)


def bomb_orders(rng, fresh, own, me, add, orders):
    """Lot R7 : bombes des flottes propres, tirées du rapport publié (refus compris).

    Une flotte porteuse (`F#`) largue sa bombe deux fois sur cinq, ses autres ordres exclusifs le plus souvent
    retirés ; une flotte d'au moins 25 VC publiés en construit une une fois sur trois, une autre rarement.
    """
    for f in own:
        if carries_bomb(f) and rng.random() < 0.4 or rng.random() < 0.02:
            if rng.random() < 0.85:
                orders[:] = [o for o in orders if o.subject != f.id or o.action not in (
                    Action.MOVE, Action.ROUTE, Action.FIRE, Action.CONDITIONAL_FIRE, Action.FIRE_PROTECTIONS,
                    Action.ROBOT_ATTACK)]
            add(Action.DROP_BOMB, f.id)
        if rng.random() < (0.35 if f.vc >= 25 else 0.03):
            add(Action.BUILD_BOMB, f.id)


def robot_cargo_orders(rng, fresh, own, me, add, fuzz):
    """Lot R8 : sur son monde robotisé, une flotte avec de la place charge des robots deux fois sur cinq ; une
    flotte qui porte des robots les décharge une fois sur deux (souvent sur un monde neutre vu sans population, sur
    son monde ou chez autrui). En fuzz, quelques ordres hors de ces cas (refus attendus au dépôt)."""
    for f in own:
        here = fresh.get(f.world)
        mine = here is not None and here.owner == me and robotized(here)
        if (mine or fuzz and rng.random() < 0.1) and not carries_bomb(f) and rng.random() < 0.4:
            add(Action.LOAD_ROBOTS, f.id, None, None if rng.random() < 0.5 else rng.randint(1, 8))
        aboard = carried_robots(f)
        vacant = here is not None and here.owner is None and not here.population
        if (aboard or fuzz and rng.random() < 0.05) and rng.random() < (0.8 if vacant else 0.5):
            add(Action.UNLOAD_ROBOTS, f.id, None,
                None if rng.random() < 0.5 else rng.randint(1, max(1, aboard + (1 if fuzz else 0))))


def world_fire_orders(rng, fresh, own, me, add, fuzz):
    """Lot R9 : une flotte en orbite d'un monde d'autrui vu au tour tire sur ses populations ou ses industries une
    fois sur trois. En fuzz, quelques tirs sur son monde, un monde neutre ou non vu (refus attendus au dépôt)."""
    for f in own:
        here = fresh.get(f.world)
        target = here is not None and here.owner not in (None, me)
        if (target or fuzz and rng.random() < 0.05) and rng.random() < 0.35:
            add(rng.choice((Action.FIRE_POPULATIONS, Action.FIRE_POPULATIONS, Action.FIRE_INDUSTRIES)), f.id)


def cargo_orders(rng, fresh, own, me, add, fuzz, rights=False, encounters=(), capture=False):
    """Lot C1 : non-convertis chargés et déchargés par des flottes propres, tirés du rapport publié.

    Sur un monde propre, une flotte charge deux fois sur cinq (quantité absente une fois sur deux) ; une flotte
    chargée décharge une fois sur deux (parfois plus qu'elle ne porte). En fuzz, quelques ordres sur des mondes
    d'autrui ou neutres, sur des mines ou des mondes robotisés (refus attendus au dépôt).
    """
    if rights:
        # Lot C3 : déclarations vers les joueurs rencontrés (« CP », « DP » surtout), parfois un retrait.
        for target in encounters:
            if rng.random() < 0.6:
                action = rng.choice((Action.GRANT_LOAD_POPULATION, Action.GRANT_UNLOAD_POPULATION,
                                     Action.GRANT_LOAD_POPULATION, Action.GRANT_UNLOAD_POPULATION,
                                     Action.REVOKE_LOAD_POPULATION, Action.REVOKE_UNLOAD_POPULATION))
                add(action, me, target)
    for f in own:
        here = fresh.get(f.world)
        carried = carried_population(f)
        owned = here is not None and (here.owner == me or rights and here.owner is not None)
        if (owned or fuzz and rng.random() < 0.15) and rng.random() < 0.4:
            add(Action.LOAD_POPULATION, f.id, None, None if rng.random() < 0.5 else rng.randint(1, 12))
        # Lot C4 : une flotte chargée en orbite d'un monde neutre vu sans population y décharge souvent.
        vacant = capture and here is not None and here.owner is None and not here.population
        if (carried or fuzz and rng.random() < 0.05) and rng.random() < (0.9 if vacant else 0.5):
            add(Action.UNLOAD_POPULATION, f.id, None,
                None if rng.random() < 0.5 else rng.randint(1, max(1, carried + (2 if fuzz else 0))))


def gen_orders(rng, report, me, mode, construction=False, attack=False, emigration=False, bomb=False, cargo=False,
               rights=False, capture=False, robot_cargo=False, world_fire=False):
    """Lot tiré du seul rapport publié. mode='bot' : sobre ; mode='fuzz' : combinaisons rares."""
    k = report.knowledge
    intel = {w.id: w for w in k.worlds}
    fresh = {i: w.details for i, w in intel.items()
             if not isinstance(w, BlackHoleIntel) and w.seen_turn == k.turn and w.details is not None}
    known_links = {i: w.links for i, w in intel.items() if w.links}
    own = list(k.own_fleets)
    foreign = defaultdict(list)
    for f in report.foreign_fleets:
        foreign[f.world].append(f)
    orders = []
    fuzz = mode == "fuzz"

    def add(action, subject, target=None, amount=None, path=None):
        oid = f"{me.lower()}{len(orders) + 1:02d}"
        if path is not None:
            orders.append(RouteOrder(oid, me, action, subject, None, None, tuple(path)))
        else:
            orders.append(Order(oid, me, action, subject, target, amount))

    def walk(start, length):
        path, here = [], start
        for _ in range(length):
            nb = known_links.get(here)
            if not nb:
                break
            here = rng.choice(nb)
            path.append(here)
        return path

    by_world = defaultdict(list)
    for f in own:
        by_world[f.world].append(f)
    # Orbites : chaînes de transferts entre flottes propres.
    for wid, group in by_world.items():
        if len(group) >= 2 and rng.random() < (0.6 if fuzz else 0.3):
            rng.shuffle(group)
            chain_len = rng.randint(2, len(group))
            for a, b in zip(group[:chain_len], group[1:chain_len]):
                kind = rng.choice((Action.TRANSFER_VC, Action.TRANSFER_VC, Action.TRANSFER_VT))
                have = a.vc if kind is Action.TRANSFER_VC else a.vt
                amt = rng.choice((have, max(1, have // 2), rng.randint(1, 6))) if fuzz else max(1, have)
                if amt:
                    add(kind, a.id, b.id, amt)
    for f in own:
        here = fresh.get(f.world)
        links = known_links.get(f.world, ())
        foes = foreign.get(f.world, [])
        r = rng.random()
        steps = rng.sample(("posture", "fire", "pfire", "probe", "move", "route", "load", "unload", "vcw",
                            "build", "feedw"), rng.randint(1, 4 if fuzz else 2))
        for st in steps:
            if st == "posture" and (fuzz or foes):
                add(Action.SET_WAR if rng.random() < 0.6 else Action.SET_PEACE, f.id)
            elif st == "fire" and foes:
                for _ in range(rng.randint(1, 2 if fuzz else 1)):
                    add(rng.choice((Action.FIRE, Action.CONDITIONAL_FIRE)), f.id, rng.choice(foes).id)
            elif st == "pfire" and here is not None and here.owner not in (None, me) and (here.vi or here.vp or fuzz):
                add(Action.FIRE_PROTECTIONS, f.id)
            elif st == "probe" and links and f.vc:
                targets = [l for l in links if (fresh.get(l) is None or fresh[l].owner != me)] or list(links)
                for _ in range(rng.randint(1, min(3, f.vc) if fuzz else 1)):
                    add(Action.PROBE_VC, f.id, rng.choice(targets))
            elif st == "move" and links:
                if fuzz and rng.random() < 0.3:
                    add(Action.SET_PEACE, f.id)
                add(Action.MOVE, f.id, rng.choice(links))
            elif st == "route" and links:
                p = walk(f.world, rng.randint(2, max(2, k.dep + (1 if fuzz else 0))))
                if len(p) >= 2:
                    add(Action.ROUTE, f.id, path=p)
            elif st == "load" and here is not None and here.mp:
                amt = None if rng.random() < 0.5 else rng.randint(1, max(1, here.mp))
                add(Action.LOAD_MP, f.id, None, amt)
            elif st == "unload" and (f.cargo_mp or fuzz):
                amt = None if rng.random() < 0.5 else rng.randint(1, max(1, f.cargo_mp or 3))
                add(Action.UNLOAD_MP, f.id, None, amt)
            elif st == "vcw" and here is not None and here.owner == me and f.vc:
                add(rng.choice((Action.TRANSFER_VC_TO_VI, Action.TRANSFER_VC_TO_VP)), f.id, None,
                    rng.randint(1, f.vc))
            elif st == "build" and here is not None and here.owner == me:
                kind = rng.choice((Action.BUILD_VC, Action.BUILD_VT))
                add(kind, f.world, f.id, rng.randint(1, max(1, min(here.mp, here.industries, 6))))
                if kind is Action.BUILD_VT and rng.random() < 0.6:
                    add(Action.LOAD_MP, f.id, None, None if rng.random() < 0.5 else rng.randint(1, 4))
            elif st == "feedw" and here is not None and here.owner == me and (here.vi or here.vp):
                kind = Action.TRANSFER_VI_TO_FLEET if here.vi else Action.TRANSFER_VP_TO_FLEET
                add(kind, f.world, f.id, rng.randint(1, max(here.vi, here.vp)))
                if foes and rng.random() < 0.5:
                    add(Action.FIRE, f.id, rng.choice(foes).id)
    if construction and (fuzz or rng.random() < 0.3):
        robot_orders(rng, fresh, own, me, add)
    robotron = any(getattr(d, "own_role", None) == "robotron" for d in fresh.values())
    if attack and (fuzz or rng.random() < 0.3) and (robotron or rng.random() < 0.05):
        attack_orders(rng, fresh, own, me, add, orders)
    for wid, d in fresh.items():
        if d.owner != me:
            continue
        budget = max(1, min(d.industries, d.population, d.mp))
        links = known_links.get(wid, ())
        spent0 = len(orders)
        for _ in range(rng.randint(1, 4 if fuzz else 2)):
            r = rng.random()
            if r < 0.25 and d.population > 2 and links:
                tgt = rng.choice(links)
                amt = rng.randint(1, max(1, min(d.population // 2, 8)))
                add(Action.EMIGRATE, wid, tgt, amt)
                if fuzz and rng.random() < 0.3 and fresh.get(tgt) is not None and fresh[tgt].owner == me:
                    add(Action.RAISE_POPULATION_CAP, tgt, None, rng.randint(1, 4))
            elif r < 0.45:
                tech = rng.choice(RESEARCH) if fuzz else rng.choice((Action.RESEARCH_ATT, Action.RESEARCH_DEF,
                                                                     Action.RESEARCH_DEP, Action.RESEARCH_CAR))
                add(tech, wid, None, rng.randint(1, budget if not fuzz else rng.choice((2, budget, 12))))
            elif r < 0.55:
                add(rng.choice((Action.BUILD_VI, Action.BUILD_VP)), wid, None, rng.randint(1, max(1, budget // 2)))
            elif r < 0.62:
                add(rng.choice((Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY)), wid, None, 1)
            elif r < 0.72:
                add(Action.RAISE_POPULATION_CAP, wid, None, rng.randint(1, max(1, budget)))
            elif r < 0.8 and (d.vi or d.vp):
                add(rng.choice((Action.VP_TO_VI, Action.VI_TO_VP)), wid, None, rng.randint(1, max(d.vi, d.vp)))
            elif r < 0.9 and fuzz and (d.vi or d.vp) and by_world.get(wid):
                f = rng.choice(by_world[wid])
                add(rng.choice((Action.TRANSFER_VI_TO_FLEET, Action.TRANSFER_VP_TO_FLEET)), wid, f.id,
                    rng.randint(1, max(d.vi, d.vp)))
        if rng.random() < 0.7:
            # Dépenses du monde ramenées au budget publié (sinon l'aperçu refuse tout).
            spend = (Action.EMIGRATE, Action.RAISE_POPULATION_CAP, Action.BUILD_VI, Action.BUILD_VP,
                     Action.BUILD_INDUSTRY) + RESEARCH
            total = 0
            for i in range(spent0, len(orders)):
                o = orders[i]
                if o.subject == wid and o.action in spend and o.amount:
                    cost = o.amount * (5 if o.action is Action.BUILD_INDUSTRY else 1)
                    if total + cost > budget:
                        orders[i] = replace(o, amount=max(1, (budget - total) // (5 if o.action is Action.BUILD_INDUSTRY else 1)))
                        cost = orders[i].amount * (5 if o.action is Action.BUILD_INDUSTRY else 1)
                    total += cost
    if emigration and (fuzz or rng.random() < 0.4):
        robot_emigration_orders(rng, fresh, known_links, me, orders)
    if bomb and (fuzz or rng.random() < 0.3):
        bomb_orders(rng, fresh, own, me, add, orders)
    if cargo:
        cargo_orders(rng, fresh, own, me, add, fuzz, rights, k.encounters, capture)
    if robot_cargo:
        robot_cargo_orders(rng, fresh, own, me, add, fuzz)
    if world_fire:
        world_fire_orders(rng, fresh, own, me, add, fuzz)
    # Budget publié : on retire au hasard des dépenses tant qu'elles dépassent (75 % des lots).
    if rng.random() < 0.75:
        spend = {Action.EMIGRATE, Action.RAISE_POPULATION_CAP, Action.BUILD_VI, Action.BUILD_VP, Action.BUILD_VC,
                 Action.BUILD_VT, Action.BUILD_INDUSTRY, Action.BUILD_ROBOTS, Action.EMIGRATE_ROBOTS, *RESEARCH}
        def cost(o):
            if o.action is Action.BUILD_INDUSTRY:
                return 5 * (o.amount or 0)
            if o.action is Action.RAISE_POPULATION_CAP:
                d = fresh.get(o.subject)
                return plan_capacity(d.cap, o.amount).production_units if d else 0
            return o.amount or 0
        for wid, d in fresh.items():
            if d.owner != me:
                continue
            budget = min(d.industries, d.population, d.mp)
            mine = [o for o in orders if o.action in spend and o.subject == wid]
            rng.shuffle(mine)
            while mine and sum(cost(o) for o in mine) > budget:
                drop = mine.pop()
                orders.remove(drop)
                if drop.action in (Action.BUILD_VT,):
                    pass
    rng.shuffle(orders)
    return tuple(orders)


def entering_unobserved(report, orders, known_black_holes=False):
    """`known_black_holes` (revue de S1, NBL-D306 ; défaut inchangé) : un trou noir que la vue du joueur connaît
    (`BlackHoleIntel`, sans `details` par nature) n'est pas un monde non observé."""
    k = report.knowledge
    fresh = {w.id for w in k.worlds if getattr(w, "seen_turn", None) == k.turn and getattr(w, "details", None) is not None}
    if known_black_holes:
        fresh |= {w.id for w in k.worlds if getattr(w, "kind", None) == "trou_noir"}
    return {o.id for o in orders if any(p not in fresh for p in (
        o.path if o.action is Action.ROUTE else (o.target,) if o.action in (Action.MOVE, Action.EMIGRATE) else ()))}


def ddmin(state, orders, seed, code):
    """Sous-lot minimal qui lève encore avec le même message."""
    cur = list(orders)
    changed = True
    while changed and len(cur) > 1:
        changed = False
        for i in range(len(cur)):
            trial = cur[:i] + cur[i + 1:]
            bad = chain(state, trial, seed)
            if bad and bad[1] == code:
                cur = trial
                changed = True
                break
    return tuple(cur)


def game(seed, rng, warm, fuzz_turns, stats, alone, samples, tally, robots=False, construction=False, attack=False,
         emigration=False, bomb=False, cargo=False, rights=False, capture=False, robot_cargo=False, world_fire=False):
    robot_cargo = robot_cargo or world_fire
    capture = capture or robot_cargo
    rights = rights or capture
    cargo = cargo or rights
    bomb = bomb or cargo
    emigration = emigration or bomb
    attack = attack or emigration
    construction = construction or attack
    try:
        state, reports = make_start(rng, seed, robots or construction, construction, attack, emigration, bomb,
                                    cargo, rights, capture, robot_cargo, world_fire)
    except Exception as e:
        stats["depart_refuse:" + type(e).__name__ + ":" + str(e)[:40]] += 1
        return
    if chain(state, (), seed, 1):
        stats["amorces_ecartees"] += 1
        return
    try:
        g = Game(state, reports)
    except Exception as e:
        stats["ouverture_refusee:" + type(e).__name__ + ":" + str(e)[:60]] += 1
        return
    stats["parties"] += 1
    for step in range(warm + fuzz_turns):
        mode = "bot" if step < warm else "fuzz"
        lots = {}
        for p in g.state.players:
            report = g.report(p.id)
            orders = gen_orders(rng, report, p.id, mode, construction, attack, emigration, bomb, cargo, rights,
                                capture, robot_cargo, world_fire)
            if mode == "bot":
                orders = bot_raids(rng, g.state, p.id, orders, p.dep)
            kept = g.deposit(p.id, orders, tally if mode == "fuzz" else None)
            if kept:
                lots[p.id] = (kept, report)
        seedk = seed * 100 + step
        base_ok = chain(g.state, (), seedk, 3) is None
        if mode == "fuzz" and lots:
            if not base_ok:
                stats["base_sans_ordre_leve"] += 1
            else:
                for pid, (orders, report) in lots.items():
                    stats["lots_acceptes"] += 1
                    stats["ordres_acceptes"] += len(orders)
                    robot_orders_count = sum(o.action in ROBOT_ACTIONS for o in orders)
                    stats["attaques_acceptees"] += sum(o.action is Action.ROBOT_ATTACK for o in orders)
                    if rights:
                        stats["declarations_populations_acceptees"] += sum(
                            o.action.value.endswith("population") for o in orders)
                    if world_fire:
                        stats["tirs_monde_acceptes"] += sum(o.action in (Action.FIRE_POPULATIONS,
                                                                         Action.FIRE_INDUSTRIES) for o in orders)
                    if robot_cargo:
                        stats["chargements_robots_acceptes"] += sum(o.action is Action.LOAD_ROBOTS for o in orders)
                        stats["dechargements_robots_acceptes"] += sum(o.action is Action.UNLOAD_ROBOTS
                                                                      for o in orders)
                    if cargo:
                        stats["chargements_populations_acceptes"] += sum(
                            o.action is Action.LOAD_POPULATION for o in orders)
                        stats["dechargements_populations_acceptes"] += sum(
                            o.action is Action.UNLOAD_POPULATION for o in orders)
                    if bomb:
                        stats["largages_acceptes"] += sum(o.action is Action.DROP_BOMB for o in orders)
                        stats["constructions_de_bombe_acceptees"] += sum(o.action is Action.BUILD_BOMB for o in orders)
                    if emigration:
                        stats["emigrations_de_robots_acceptees"] += sum(o.action is Action.EMIGRATE_ROBOTS
                                                                         for o in orders)
                    if robot_orders_count:
                        stats["ordres_de_robots_acceptes"] += robot_orders_count
                    bad = chain(g.state, orders, seedk)
                    if not bad:
                        continue
                    hidden = entering_unobserved(report, orders)
                    label = "SEUL"
                    holes = {w.id for w in report.knowledge.worlds if isinstance(w, BlackHoleIntel)}
                    if any(set(o.path if o.action is Action.ROUTE else (o.target,)) & holes for o in orders
                           if o.action in (Action.MOVE, Action.ROUTE, Action.EMIGRATE)):
                        stats["lot_vers_trou_noir_connu_accepte"] += 1
                    if hidden and not chain(g.state, tuple(o for o in orders if o.id not in hidden), seedk):
                        label = "monde_non_observe"
                    elif hidden and {o.id for o in ddmin(g.state, orders, seedk, bad[1])} <= hidden:
                        # Le lot réduit ne tient qu'aux ordres vers des mondes non observés : retirer
                        # ceux-ci du lot entier peut révéler une autre levée, d'un lot jamais déposé.
                        label = "monde_non_observe"
                    if cargo and label == "SEUL":
                        # Lot C1 : un tir sur une flotte d'autrui dont la cargaison n'est pas publiée (`[?]`) ;
                        # lot R8 : aussi un déchargement vers un monde où un autre joueur a une flotte.
                        if robot_cargo:
                            from tests.regles.test_robotron_cargaison import foreign_info as foreign_fire
                        else:
                            from tests.regles.test_cargaison_populations import foreign_fire
                        secret = foreign_fire(report, orders)
                        if secret and not chain(g.state, tuple(o for o in orders if o.id not in secret), seedk):
                            label = "information_cachee"
                    alone[(label, bad[0], bad[1])] += 1
                    if label == "SEUL":
                        samples.append((seed, step, pid, g.state, orders, bad, report, seedk))
        elif mode == "bot":
            stats["lots_amorce"] += len(lots)
        # Combinaison : on retire des lots tant que l'ensemble lève (information cachée entre joueurs).
        combined = [o for pid in sorted(lots) for o in lots[pid][0]]
        if lots and run(g.state, combined, seedk)[1]:
            stats["tour_combine_leve:" + mode] += 1
            for pid in sorted(lots, key=lambda _: rng.random()):
                g.submit(pid, ())
                del lots[pid]
                combined = [o for q in sorted(lots) for o in lots[q][0]]
                if not run(g.state, combined, seedk)[1]:
                    break
        opening_robots, opening_bombs, opening_cargo = g.state.robots, g.state.bombs, g.state.population_cargo
        opening_robot_cargo = g.state.robot_cargo
        opening_grants = (g.state.population_loading_grants, g.state.population_unloading_grants)
        err, info = g.advance(seedk)
        if err:
            stats[f"partie_arretee:{mode}:{'avec' if lots else 'sans'}:{err}"] += 1
            return
        same, result = info
        if not same:
            stats["rejeu_different"] += 1
        if robots or construction:
            # Lot R3 : mêmes contrôles que la recette (robots inchangés, points, populations, visibilité) ;
            # lot R4 : robots changés par les seuls ordres du tour.
            if world_fire:
                from tests.regles.test_robotron_tirs import check_turn
            elif robot_cargo:
                from tests.regles.test_robotron_cargaison import check_turn
            elif capture:
                from tests.regles.test_cargaison_capture import check_turn
            elif rights:
                from tests.regles.test_cargaison_declarations import check_turn
            elif cargo:
                from tests.regles.test_cargaison_populations import check_turn
            elif bomb:
                from tests.regles.test_robotron_bombe import check_turn
            elif emigration:
                from tests.regles.test_robotron_emigration import check_turn
            elif attack:
                from tests.regles.test_robotron_attaque import check_turn
            elif construction:
                from tests.regles.test_robotron_construction import check_turn
            else:
                from tests.regles.test_robotron_robots import check_turn
            previous = avec(g.state, turn=g.state.turn - 1, worlds=result.phase("initialisation").worlds,
                               robots=opening_robots, bombs=opening_bombs, population_cargo=opening_cargo,
                               population_loading_grants=opening_grants[0],
                               population_unloading_grants=opening_grants[1], robot_cargo=opening_robot_cargo)
            check_turn(stats, previous, result, g.app)
        for p in g.state.players:
            pub = repr(asdict(g.report(p.id)))
            if "destruction_du_robotron" in pub or ("vaisseaux_detruits" in pub and p.role != "robotron"):
                stats["fuite"] += 1
        stats["tours_resolus:" + mode] += 1
        if mode == "fuzz":
            stats["flottes_moy_x100"] += 0
            stats["mondes_possedes"] += sum(1 for w in g.state.worlds if w.owner)
            stats["flottes"] += len(g.state.fleets)
            stats["orbites_multi"] += sum(1 for c in Counter((f.owner, f.world) for f in g.state.fleets).values() if c > 1)


def play(base, count, warm=-1, fuzz_turns=5, robots=False, construction=False, attack=False, emigration=False,
         bomb=False, cargo=False, rights=False, capture=False, robot_cargo=False, world_fire=False):
    """(statistiques, levées des lots seuls, échantillons SEUL, refus par action) de `count` parties."""
    rng = random.Random(base)
    stats, alone, samples, tally = Counter(), Counter(), [], defaultdict(Counter)
    for i in range(count):
        w = warm if warm >= 0 else rng.randint(5, 10)
        game(base * 10000 + i, rng, w, fuzz_turns, stats, alone, samples, tally, robots, construction, attack,
             emigration, bomb, cargo, rights, capture, robot_cargo, world_fire)
    return stats, alone, samples, tally


if __name__ == "__main__":
    if "--reprise" in sys.argv:
        sys.argv.remove("--reprise")
        RESTORE = Counter()
    base, count = int(sys.argv[1]), int(sys.argv[2])
    warm = int(sys.argv[3]) if len(sys.argv) > 3 else 7
    fz = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    extra = sys.argv[5] if len(sys.argv) > 5 else ""
    stats, alone, samples, tally = play(base, count, warm, fz, robots=extra == "robots",
                                        construction=extra == "construction", attack=extra == "attaque",
                                        emigration=extra == "emigration", bomb=extra == "bombe",
                                        cargo=extra == "cargaison", rights=extra == "cargaison-c3",
                                        capture=extra == "cargaison-c4",
                                        robot_cargo=extra == "robotron-cargaison",
                                        world_fire=extra == "robotron-tirs")
    print("STATS", dict(sorted(stats.items())))
    if RESTORE is not None:
        print("REPRISES", dict(sorted(RESTORE.items())))
    print("ALONE", dict(alone))
    print("TALLY", {k: dict(v) for k, v in sorted(tally.items())})
    for seed, step, pid, state, orders, bad, report, seedk in samples[:5]:
        print("--- ECHANTILLON", seed, step, pid, bad, "seedk", seedk)
        print("  minimal", ddmin(state, orders, seedk, bad[1]))
