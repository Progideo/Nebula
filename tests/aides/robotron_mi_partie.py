"""Partie jouable et ordres tirés au sort, pour les essais qui jouent des parties entières.

- `Game` joue une partie par le vrai dépôt et la vraie résolution ;
- `bot_raids` donne les ordres d'un robot prudent ;
- `gen_orders` tire des ordres au sort, à partir du seul rapport publié et jamais de l'état réel. Ses options ajoutent
  des ordres rares : robots, attaques, bombes, cargaisons, tirs sur les mondes ;
- `entering_unobserved` repère les trajets vers un monde que le joueur n'observe pas.

`partie_complete_mesure` les emploie. Pour lancer des parties : `tests/aides/parties_entieres_mesure.py`.
"""
from collections import defaultdict
from dataclasses import replace
from datetime import timedelta

from nebula.partie.known_fleets import carried_population, carried_robots, carries_bomb
from nebula.partie.known_worlds import BlackHoleIntel, robotized
from nebula.partie.turn_records import Mode
from nebula.partie.turns import GameTurns
from nebula.regles.errors import InvalidTurn, UnsupportedScenario
from nebula.regles.orders import Action, Order, RouteOrder
from nebula.regles.population import plan_capacity
from tests.aides.parties import avec, resoudre
from tests.partie.test_turns import H, TICK
from tests.regles.test_missionnaire_conversion import seeded_draws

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
    """État d'ouverture du tour suivant : tout ce que le résultat fait changer."""
    return avec(state, turn=state.turn + 1, revision=f"v{state.turn + 1}", worlds=result.final.worlds,
                   fleets=result.final.fleets, players=tuple(result.players), robots=result.robots,
                   bombs=result.bombs, population_cargo=result.population_cargo,
                   population_loading_grants=result.population_loading_grants,
                   population_unloading_grants=result.population_unloading_grants,
                   robot_cargo=result.robot_cargo)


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
    """Ordres de robots sur les mondes robotisés propres publiés (le Robotron surtout).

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
    """Attaques de robots des flottes propres, tirées du rapport publié (refus compris).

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
    """Émigrations de robots des mondes robotisés propres publiés (toute classe), refus compris.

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
    """Bombes des flottes propres, tirées du rapport publié (refus compris).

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
    """Sur son monde robotisé, une flotte avec de la place charge des robots deux fois sur cinq ; une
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
    """Une flotte en orbite d'un monde d'autrui vu au tour tire sur ses populations ou ses industries une
    fois sur trois. En fuzz, quelques tirs sur son monde, un monde neutre ou non vu (refus attendus au dépôt)."""
    for f in own:
        here = fresh.get(f.world)
        target = here is not None and here.owner not in (None, me)
        if (target or fuzz and rng.random() < 0.05) and rng.random() < 0.35:
            add(rng.choice((Action.FIRE_POPULATIONS, Action.FIRE_POPULATIONS, Action.FIRE_INDUSTRIES)), f.id)


def cargo_orders(rng, fresh, own, me, add, fuzz, rights=False, encounters=(), capture=False):
    """Non-convertis chargés et déchargés par des flottes propres, tirés du rapport publié.

    Sur un monde propre, une flotte charge deux fois sur cinq (quantité absente une fois sur deux) ; une flotte
    chargée décharge une fois sur deux (parfois plus qu'elle ne porte). En fuzz, quelques ordres sur des mondes
    d'autrui ou neutres, sur des mines ou des mondes robotisés (refus attendus au dépôt).
    """
    if rights:
        # Déclarations vers les joueurs rencontrés (« CP », « DP » surtout), parfois un retrait.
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
        # Une flotte chargée en orbite d'un monde neutre vu sans population y décharge souvent.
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
    """`known_black_holes` (NBL-D306 ; défaut inchangé) : un trou noir que la vue du joueur connaît (`BlackHoleIntel`,
    sans `details` par nature) n'est pas un monde non observé."""
    k = report.knowledge
    fresh = {w.id for w in k.worlds if getattr(w, "seen_turn", None) == k.turn and getattr(w, "details", None) is not None}
    if known_black_holes:
        fresh |= {w.id for w in k.worlds if getattr(w, "kind", None) == "trou_noir"}
    return {o.id for o in orders if any(p not in fresh for p in (
        o.path if o.action is Action.ROUTE else (o.target,) if o.action in (Action.MOVE, Action.EMIGRATE) else ()))}
