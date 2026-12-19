"""Mesure des tours combinés (lot H, NBL-D198 et suivantes).

Outil de recette hors de la découverte de `unittest` (nom sans préfixe `test`) ; la suite n'en joue qu'un
échantillon (`test_tours_combines`). NBL-D70 garantit qu'un lot accepté au dépôt ne fait pas lever la résolution s'il
est résolu seul ; ce module mesure ce qui lève quand on résout ENSEMBLE les lots acceptés de plusieurs joueurs.

Trois familles de tours :

- `scenes` : une orbite disputée tirée au hasard (flottes chargées de robots, flottes en paix, tirs, attaques de
  robots, tirs sur un monde, déchargements, émigrations ; générateur repris du fuzz de la revue du lot G). Pour
  chaque scène, deux ou trois joueurs présents sur l'orbite déposent chacun un lot ; le dépôt réel
  (`GameTurns.submit`) est rejoué sans les ordres refusés jusqu'à l'acceptation. Un lot qui lève seul (ou dans les 3
  tours sans ordre qui suivent) est écarté (NBL-D70, compté à part). Le tour combiné de chaque paire et du triplet
  est alors résolu : levée (code) ou empreinte du résultat. Les tours sont indépendants : la même graine donne les
  mêmes lots sur deux moteurs dont le dépôt ne diffère pas, d'où le différentiel `--traces` / `--comparer`.
- `parties` : parties de mi-partie de `robotron_mi_partie.py` (onze modes du Robotron) ; à chaque tour mesuré,
  les lots acceptés de tous les joueurs sont résolus ensemble, puis chaque paire. La partie avance avec les lots
  qui se résolvent ensemble (on retire des lots tant que l'ensemble lève), comme `gardes_mesure.py`.

- `martyrs` : `missionnaire-tirs/1`, galaxies de `test_missionnaire_tirs.fire_state` (convertis sur des mondes
  d'autrui) ; sur chaque monde d'autrui où deux joueurs ont une flotte armée, un tir sur les protections de l'un et un
  tir sur les populations ou les industries de l'autre, chacun accepté et résolu seul.

Reprise : chaque tour combiné résolu où joue une règle du lot H (attaque de robots `flotte_vide`, tir sur un monde
dont les protections sont aussi visées) passe par un cycle réel (dépôts, clôture, résolution, publication), puis par
le point de reprise (`_checkpoint.capture` puis `restore`) : `reprise_ok` ou `REPRISE_*`.

Usage :

    PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes <graine> <scènes> [profil…]
    PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py parties <graine> <parties> [mode…] [--reprise]
    PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py parties <graine> <parties> --traces > trace.json
    PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py martyrs <graine> <galaxies> [--traces]
    PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py scenes <graine> <scènes> --traces > trace.json
    PYTHONPATH=src:tests python3 tests/tours_combines_mesure.py --comparer reference.json candidat.json

Profils des scènes : `combat` (robotron-combat/1), `attaque` (robotron-attaque/1), `cargaison`
(robotron-cargaison/1), `tirs` (robotron-tirs/1), `c1`, `c3`, `c4` (cargaison-populations/1 à /3) ; défaut :
les sept. `--comparer` exige que tout tour combiné
résolu dans la référence ait la même empreinte dans le candidat, et que tout tour qui change levait dans la
référence un code de `CODES_H`, de `CODES_I` (lot I, NBL-D201 : attaques de robots concurrentes) ou de `CODES_J`
(lot J, NBL-D203 et NBL-D204 : robots de plusieurs joueurs, ou robots et populations, arrivés sur un même monde au
poids 5) ; ces tours jouent aussi la reprise. Lot K (NBL-D206, `CODES_K`) : `parties … --traces` écrit l'empreinte de
chaque tour combiné mesuré, la partie avançant comme avant K ; la référence se lance avec le `src` de `main` et ces
outils (`PYTHONPATH=<main>/src:tests`), et `--comparer` admet qu'un tour qui levait `interaction_en_trajet_hors_tranche`
soit nouvellement résolu. `parties … --reprise` passe chaque tour combiné où joue la règle de K par un cycle réel
ouvert sur les rapports publiés du tour précédent, puis par le point de reprise. Lot Q, bloc B : `scenes … --reprise-tous`
et `parties … --reprise-tous` passent chaque tour combiné résolu (et non seulement ceux d'une règle) par le cycle réel
et le point de reprise.
"""

from collections import Counter
from dataclasses import replace
from hashlib import sha256
from itertools import combinations
import json
import random
import sys

from nebula.coloniser import (
    POPULATION_CAPTURE_PROFILE, POPULATION_CARGO_PROFILE, POPULATION_RIGHTS_PROFILE, ROBOT_CARGO_PROFILE,
    ROBOTRON_ATTACK_PROFILE, WORLD_FIRE_ACTIONS, WORLD_FIRE_PROFILE, Action, InvalidTurn, Order, UnsupportedScenario,
)

# Codes de levée combinée que le lot H fait résoudre par la base (NBL-D198, NBL-D199).
CODES_H = frozenset(("attaque_robots_flotte_videe_hors_tranche", "tir_monde_et_protections_hors_tranche"))
# Lot I (NBL-D201) : attaques de robots de plusieurs joueurs sur un même monde au même tour.
CODES_I = frozenset(("attaques_robots_concurrentes_hors_tranche",))
# Lot J (NBL-D203, NBL-D204) : robots de plusieurs joueurs, ou robots et populations, arrivés sur un même monde au
# poids 5.
CODES_J = frozenset(("emigrations_robots_concurrentes_hors_tranche", "emigration_robots_et_populations_hors_tranche"))
# Lot K (NBL-D206) : trajet par un monde où arrive, ou que traverse aussi, la flotte d'un autre joueur.
CODES_K = frozenset(("interaction_en_trajet_hors_tranche",))
# Lot Q, bloc D (NBL-D242 à NBL-D248) : embuscades multiples et protections, ordre exclusif, `Z m`, flottes présentes,
# protections absentes, porteur de trésor.
CODES_D = frozenset(("embuscade_multiple_ou_neutre_hors_tranche", "protections_absentes_hors_tranche",
                     "contenant_de_tresor_non_statique")) | CODES_K


def _bases():
    import test_robotron_cargaison as r8
    import test_robotron_combat as r2
    return {"combat": r2.STATE, "attaque": replace(r2.STATE, profile=ROBOTRON_ATTACK_PROFILE, robots=()),
            "cargaison": replace(r8.STATE, profile=ROBOT_CARGO_PROFILE),
            "tirs": replace(r8.STATE, profile=WORLD_FIRE_PROFILE),
            "c1": replace(r8.STATE, profile=POPULATION_CARGO_PROFILE, robot_cargo=None,
                          population_loading_grants=None, population_unloading_grants=None),
            "c3": replace(r8.STATE, profile=POPULATION_RIGHTS_PROFILE, robot_cargo=None),
            "c4": replace(r8.STATE, profile=POPULATION_CAPTURE_PROFILE, robot_cargo=None)}


PROFILS = ("combat", "attaque", "cargaison", "tirs", "c1", "c3", "c4")


# --------------------------------------------------------------------------- Scènes

def scene(rng, base):
    """Orbite disputée : 2 à 5 flottes de joueurs tirés au hasard, chargées parfois de robots ou de populations."""
    import test_robotron_cargaison as r8
    import test_robotron_combat as r2
    from test_missionnaire_conversion import war
    worlds = {w.id: w for w in base.worlds}
    players = [p.id for p in base.players]
    site = rng.choice(["E0", "J0", "K0", "M0", "P0", "N", "E0", "J0"])
    fleets, robots, cargo = [], [], []
    for i in range(rng.randint(2, 5)):
        owner = rng.choice(players)
        vc, vt = rng.choice((0, 1, 1, 2, 3, 4, 6, 10, 20)), rng.choice((0, 0, 1, 2, 4))
        if vc + vt == 0 and rng.random() < 0.7:
            vc = 1
        f = war(f"F{owner}{i}", owner, site, vc, vt)
        if rng.random() < 0.25:
            f = replace(f, peaceful=True)
        fleets.append(f)
        if vt and rng.random() < 0.4:
            robots.append((f.id, rng.randint(1, max(1, vt))))
        elif vt and rng.random() < 0.3:
            cargo.append((f.id, rng.randint(1, max(1, vt))))
    links = worlds[site].links
    if links and rng.random() < 0.5:
        owner = rng.choice(players)
        fleets.append(war(f"G{owner}", owner, rng.choice(links), rng.randint(1, 8), rng.randint(0, 2)))
    wd = {}
    if rng.random() < 0.6:
        wd[site] = dict(vi=rng.choice((0, 0, 1, 3)), vp=rng.choice((0, 0, 1, 3)))
        if worlds[site].owner is not None and site not in (base.robots or ()):
            wd[site].update(industries=rng.choice((0, 0, 1, 3)), population=rng.choice((1, 2, 5, 10)))
    try:
        if base.robot_cargo is None:
            return r2.setup(*fleets, state=base, **wd), site
        return r8.setup(*fleets, robots=tuple(robots), cargo=tuple(cargo), state=base, **wd), site
    except Exception:
        return None, None


def orders_for(rng, st, pid, site):
    """Lot tiré pour `pid` : tirs, tirs conditionnels, tirs sur un monde, attaques de robots, cargaison, sauts."""
    own = [f for f in st.fleets if f.owner == pid]
    foes = [f for f in st.fleets if f.owner != pid and f.world == site]
    worlds = {w.id: w for w in st.worlds}
    rcargo = dict((c.fleet, c.count) for c in (st.robot_cargo or ()))
    out = []

    def add(action, subject, target=None, amount=None):
        out.append(Order(f"{pid.lower()}{len(out):02d}", pid, action, subject, target, amount))

    for f in own:
        if rng.random() < 0.15:
            continue
        here = worlds[f.world]
        choices = []
        if foes and f.world == site and f.vc:
            choices += ["fire"] * 4 + ["cfire"]
        if f.vc and here.owner not in (None, pid):
            choices += ["pfire", "fp", "fi", "attack", "attack"]
        if f.id in rcargo:
            choices += ["unload_r"] * 2
        if f.vt:
            choices += ["load_r", "load_p", "unload_p"]
        choices += ["move", "war", "transfer"]
        c = rng.choice(choices)
        if c == "fire":
            add(Action.FIRE, f.id, rng.choice(foes).id)
        elif c == "cfire":
            add(Action.CONDITIONAL_FIRE, f.id, rng.choice(foes).id)
        elif c == "pfire":
            add(Action.FIRE_PROTECTIONS, f.id)
        elif c == "fp":
            add(Action.FIRE_POPULATIONS, f.id)
        elif c == "fi":
            add(Action.FIRE_INDUSTRIES, f.id)
        elif c == "attack":
            add(Action.ROBOT_ATTACK, f.id, None, 2 * rng.randint(1, max(1, f.vc)))
        elif c == "unload_r":
            add(Action.UNLOAD_ROBOTS, f.id, None, None if rng.random() < 0.6 else rng.randint(1, rcargo[f.id]))
        elif c == "load_r":
            add(Action.LOAD_ROBOTS, f.id, None, None)
        elif c == "load_p":
            add(Action.LOAD_POPULATION, f.id, None, rng.randint(1, 3))
        elif c == "unload_p":
            add(Action.UNLOAD_POPULATION, f.id, None, None)
        elif c == "move" and here.links:
            add(Action.MOVE, f.id, rng.choice(here.links))
        elif c == "war":
            add(rng.choice((Action.SET_WAR, Action.SET_PEACE)), f.id)
        elif c == "transfer":
            others = [g for g in own if g.world == f.world and g.id != f.id]
            if others and f.vc:
                add(Action.TRANSFER_VC, f.id, rng.choice(others).id, rng.randint(1, f.vc))
        if rng.random() < 0.15 and foes and f.vc:
            add(Action.FIRE, f.id, rng.choice(foes).id)
    for w in st.worlds:
        if w.owner != pid:
            continue
        if site in w.links and rng.random() < 0.4:
            act = Action.EMIGRATE_ROBOTS if w.id in (st.robots or ()) else Action.EMIGRATE
            add(act, w.id, site, rng.randint(1, 4))
        if rng.random() < 0.2:
            here = [f for f in own if f.world == w.id]
            if here:
                add(Action.BUILD_VC, w.id, rng.choice(here).id, rng.randint(1, 3))
    return tuple(out)


def accepted_lot(state, pid, orders):
    """Dépôt réel rejoué sans les ordres refusés ; rend le lot accepté (vide si aucun)."""
    import test_cargaison_declarations as c3
    for _ in range(4):
        if not orders:
            return ()
        review = c3.submitted(state, pid, *orders)
        if review.accepted:
            return orders
        bad = {i for d in review.diagnostics if d.severity == "erreur" for i in d.orders}
        if not bad:
            return ()
        orders = tuple(o for o in orders if o.id not in bad)
    return ()


def combined(state, orders, seed):
    """Tour combiné : (résultat, None) ou (None, code de la levée)."""
    import test_robotron_combat as r2
    from test_missionnaire_conversion import seeded_draws
    try:
        return r2.finish(*orders, state=state, draws=seeded_draws(seed)), None
    except (InvalidTurn, UnsupportedScenario) as error:
        return None, str(error)


def h_rule_played(orders, result) -> bool:
    """Une règle du lot H joue dans ce tour résolu (attaque de robots `flotte_vide`, tir sur un monde et sur ses
    protections au même tour)."""
    attacks = {o.id for o in orders if o.action is Action.ROBOT_ATTACK}
    if any(o.id in attacks and getattr(o, "reason", None) == "flotte_vide" for o in result.outcomes):
        return True
    # Lot I (NBL-D201) : attaques de robots de plusieurs joueurs lancées sur un même monde.
    launched = {}
    for e in result.events:
        if e.kind == "attaque_robots":
            launched.setdefault(e.target, set()).add(e.player)
    if any(len(players) > 1 for players in launched.values()):
        return True
    # Lot J (NBL-D203, NBL-D204) : robots de plusieurs joueurs, ou robots et populations, arrivés sur un même monde.
    arrived = {}
    for e in result.events:
        if e.phase == "5" and e.kind in ("emigration_robots", "dechargement_robots"):
            arrived.setdefault(e.target, set()).add(e.player)
    humans = {e.target for e in result.events
              if e.phase == "5" and e.kind in ("emigration", "dechargement_populations")}
    if any(len(players) > 1 or ident in humans for ident, players in arrived.items()):
        return True
    if k_rule_played(orders, result):
        return True
    fleets = {f.id: f.world for f in result.phases[0].fleets} if result.phases else {}
    shot = {fleets.get(o.subject) for o in orders if o.action in WORLD_FIRE_ACTIONS}
    return bool(shot & {fleets.get(o.subject) for o in orders if o.action is Action.FIRE_PROTECTIONS})


def k_rule_played(orders, result) -> bool:
    """Lot K (NBL-D206) : un trajet publié traverse un monde où la flotte d'un autre joueur arrive ou passe aussi."""
    hops = [e for e in result.events if e.phase == "14" and e.kind in ("saut_trajet", "deplacement", "sortie_trou_noir")]
    reached = {}
    for e in hops:
        reached.setdefault(e.target, set()).add(e.player)
    routes = {o.subject: o for o in orders if o.action is Action.ROUTE}
    for ident, route in routes.items():
        trail = [e.target for e in hops if e.subject == ident and e.kind == "saut_trajet"]
        if any(reached.get(step, set()) - {route.player} for step in trail[:-1]):
            return True
    return False


def cycle_restore(state, lots, seed, open_game=None):
    """Cycle réel à plusieurs joueurs (dépôts, clôture, résolution, publication), puis point de reprise : rend None
    si la reprise redonne le même instantané, sinon le motif."""
    import test_cargaison_declarations as c3
    from nebula import _checkpoint
    from test_missionnaire_conversion import seeded_draws
    from test_turns import H, TICK
    now = [H - TICK]
    app = (open_game or c3.open_game)(state, clock=lambda: now[0])
    for pid, orders in lots:
        if app.submit("compte-" + pid.lower(), state.turn, orders).receipt is None:
            return "depot_refuse_au_cycle"
    now[0] = H
    batch = app.close(state.turn)
    app.resolve(state.turn, seeded_draws(seed))
    result = app._publication._resolved[state.turn].result
    plan = _checkpoint.DrawPlan(batch.reference, _checkpoint.DRAW_VERSION, tuple(
        _checkpoint.PlannedDraw(d.key, d.bound, d.value) for d in sorted(result.draws, key=lambda d: d.key)))
    app.publish(state.turn)
    payload = _checkpoint.capture(app, {state.turn: plan})
    try:
        app2, plans2 = _checkpoint.restore(payload, lambda: H)
    except ValueError as error:
        return str(error)[:40]
    if _checkpoint.capture(app2, plans2) != payload:
        return "reprise_differente"
    return None


def scenes(seed0, count, profils=PROFILS, stats=None, traces=None, restore_all=False):
    """Mesure sur `count` scènes par profil ; rend les compteurs (et remplit `traces` : clé -> code ou empreinte)."""
    import test_robotron_combat as r2
    stats = Counter() if stats is None else stats
    bases = _bases()
    for name in profils:
        rng = random.Random(f"{seed0}:{name}")
        for i in range(count):
            state, site = scene(rng, bases[name])
            if state is None:
                stats["scene_invalide"] += 1
                continue
            seed = seed0 * 100000 + i
            if r2.chain(state, (), seed, 3) is not None:
                stats["base_leve_sans_ordre"] += 1
                continue
            pids = sorted({f.owner for f in state.fleets if f.world == site})
            if len(pids) < 2:
                continue
            chosen = rng.sample(pids, min(3, len(pids)))
            lots = []
            for pid in chosen:
                lot = accepted_lot(state, pid, orders_for(rng, state, pid, site))
                if not lot:
                    continue
                if r2.chain(state, lot, seed, 3) is not None:
                    stats["lot_seul_leve"] += 1  # NBL-D70 : doit rester nul.
                    continue
                lots.append((pid, lot))
            for size in (2, 3):
                for group in combinations(lots, size):
                    orders = tuple(o for _, lot in group for o in lot)
                    result, code = combined(state, orders, seed)
                    kind = "paires" if size == 2 else "triplets"
                    stats[kind] += 1
                    key = f"{name}:{seed0}:{i}:{'+'.join(pid for pid, _ in group)}"
                    if code is not None:
                        stats[f"{kind}_levees"] += 1
                        stats["combine:" + code] += 1
                        if traces is not None:
                            traces[key] = "leve:" + code
                        continue
                    if traces is not None:
                        traces[key] = sha256(repr(result).encode()).hexdigest()[:16]
                    if h_rule_played(orders, result) or restore_all:
                        stats["regle_h"] += h_rule_played(orders, result)
                        try:
                            why = cycle_restore(state, group, seed)
                        except Exception as error:  # noqa: BLE001 — mesure : toute exception est un échec.
                            why = "exception:" + type(error).__name__
                        stats["reprise_ok" if why is None else "REPRISE_" + why] += 1
    return stats


# --------------------------------------------------------------------------- Chaîne du Missionnaire (martyrs)

def martyrs(seed0, count, stats=None, traces=None):
    """`missionnaire-tirs/1` (NBL-D199) : sur les galaxies de `test_missionnaire_tirs.fire_state`, chaque monde
    d'autrui où deux joueurs ont une flotte armée reçoit un tir sur ses protections de l'un et un tir sur ses
    populations ou ses industries de l'autre ; chaque lot accepté et résolu seul, puis le tour combiné et sa reprise."""
    import test_missionnaire_cargaison as c5
    import test_missionnaire_tirs as mt
    from test_missionnaire_conversion import seeded_draws
    stats = Counter() if stats is None else stats
    rng = random.Random(seed0)

    def run(state, orders, seed):
        try:
            return c5.finish(*orders, state=state, draws=seeded_draws(seed)), None
        except (InvalidTurn, UnsupportedScenario) as error:
            return None, str(error)

    for i in range(count):
        seed = seed0 * 10000 + i
        state = mt.fire_state(rng, seed)
        if run(state, (), seed)[1]:
            continue
        app = c5.open_game(state)
        worlds = {w.id: w for w in state.worlds}
        for ident, world in sorted(worlds.items()):
            armed = {}
            for f in state.fleets:
                if f.world == ident and f.vc and f.owner not in (None, world.owner):
                    armed.setdefault(f.owner, f)
            if world.owner is None or len(armed) < 2:
                continue
            (a, fa), (b, fb) = rng.sample(sorted(armed.items()), 2)
            lots = ((a, (Order(f"{a.lower()}-h", a, Action.FIRE_PROTECTIONS, fa.id),)),
                    (b, (Order(f"{b.lower()}-h", b, rng.choice((Action.FIRE_POPULATIONS, Action.FIRE_INDUSTRIES)),
                               fb.id),)))
            if any(app.submit("compte-" + pid.lower(), state.turn, lot).receipt is None for pid, lot in lots):
                stats["lot_refuse"] += 1
                continue
            if any(run(state, lot, seed)[1] for _, lot in lots):
                stats["lot_seul_leve"] += 1
                continue
            stats["paires"] += 1
            result, code = run(state, lots[0][1] + lots[1][1], seed)
            key = f"martyrs:{seed0}:{i}:{ident}"
            if code is not None:
                stats["combine:" + code] += 1
                if traces is not None:
                    traces[key] = "leve:" + code
                continue
            if traces is not None:
                traces[key] = sha256(repr(result).encode()).hexdigest()[:16]
            try:
                why = cycle_restore(state, lots, seed, open_game=c5.open_game)
            except Exception as error:  # noqa: BLE001 — mesure : toute exception est un échec.
                why = "exception:" + type(error).__name__
            stats["reprise_ok" if why is None else "REPRISE_" + why] += 1
    return stats


# --------------------------------------------------------------------------- Parties de mi-partie

def g_open(g, state, clock):
    """Lot K : partie ouverte au tour mesuré de `g`, avec les rapports publiés du tour précédent (cycle réel)."""
    from nebula.turns import GameTurns, Mode
    from test_turns import H
    published = g.app._publication._published[state.turn - 1]
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players},
                    tuple(published[p.id] for p in state.players), clock=clock, mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


def parties(seed0, count, modes=None, stats=None, restore=False, traces=None, restore_all=False):
    """Parties de `robotron_mi_partie.py` : à chaque tour mesuré, tour combiné de tous les lots acceptés, et de
    chaque paire ; la partie avance avec les lots qui se résolvent ensemble. `restore` (lot K) : chaque tour combiné
    résolu où joue la règle de K (trajet croisé, NBL-D206) passe aussi par un cycle réel et le point de reprise.
    `traces` (lot K) : clé -> code ou empreinte de chaque tour combiné mesuré ; la partie avance alors comme avant K
    (un tour où joue la règle de K est traité comme une levée), pour que les parties de la référence et du candidat
    restent les mêmes et se comparent tour par tour (`--comparer`). `restore_all` (lot Q, bloc B, `--reprise-tous`) :
    chaque tour combiné résolu passe par le cycle réel et le point de reprise, que la règle de K joue ou non."""

    import robotron_mi_partie as rm
    from gardes_mesure import ROBOTRON_MODES
    stats = Counter() if stats is None else stats
    if traces is not None:
        # Lot Q, bloc D : la partie avance comme avant le bloc (`before_d`), seuls les tours mesurés suivent les
        # règles du bloc, pour que les parties de la référence et du candidat restent les mêmes.
        import parite_fuzz as pf
        flow = pf.before_d()
        try:
            return _parties(rm, ROBOTRON_MODES, seed0, count, modes, stats, restore, traces, restore_all, flow)
        finally:
            flow.close()
    return _parties(rm, ROBOTRON_MODES, seed0, count, modes, stats, restore, traces, restore_all, None)


def _measured(rm, state, orders, seed, flow):
    """Tour mesuré : hors de `before_d` quand la partie avance sous lui (traces du bloc D)."""
    if flow is None:
        return rm.run(state, orders, seed)
    flow.close()
    try:
        return rm.run(state, orders, seed)
    finally:
        import parite_fuzz as pf
        flow.push(pf.before_d().pop_all())


def _parties(rm, ROBOTRON_MODES, seed0, count, modes, stats, restore, traces, restore_all, flow):
    def blocked(state, orders, seed):
        res, err = rm.run(state, orders, seed)
        return bool(err) or traces is not None and k_rule_played(orders, res)

    for mode in (ROBOTRON_MODES if modes is None else modes):
        f = {k: mode == v for k, v in (("robots", "robots"), ("construction", "construction"),
                                       ("attack", "attaque"), ("emigration", "emigration"), ("bomb", "bombe"),
                                       ("cargo", "cargaison"), ("rights", "cargaison-c3"),
                                       ("capture", "cargaison-c4"), ("robot_cargo", "robotron-cargaison"),
                                       ("world_fire", "robotron-tirs"))}
        for a, b in (("robot_cargo", "world_fire"), ("capture", "robot_cargo"), ("rights", "capture"),
                     ("cargo", "rights"), ("bomb", "cargo"), ("emigration", "bomb"), ("attack", "emigration"),
                     ("construction", "attack")):
            f[a] = f[a] or f[b]
        rng = random.Random(f"{seed0}:{mode}")
        for i in range(count):
            seed = seed0 * 10000 + i
            try:
                state, reports = rm.make_start(rng, seed, f["robots"] or f["construction"], f["construction"],
                                               f["attack"], f["emigration"], f["bomb"], f["cargo"], f["rights"],
                                               f["capture"], f["robot_cargo"], f["world_fire"])
                if rm.chain(state, (), seed, 1):
                    continue
                g = rm.Game(state, reports)
            except Exception:  # noqa: BLE001 — départ refusé par le générateur.
                continue
            warm = rng.randint(5, 10)
            for step in range(warm + 4):
                fuzz = step >= warm
                seedk = seed * 100 + step
                measured = fuzz and rm.chain(g.state, (), seedk, 3) is None
                lots = {}
                for p in g.state.players:
                    report = g.report(p.id)
                    orders = rm.gen_orders(rng, report, p.id, "fuzz" if fuzz else "bot", f["construction"],
                                           f["attack"], f["emigration"], f["bomb"], f["cargo"], f["rights"],
                                           f["capture"], f["robot_cargo"], f["world_fire"])
                    if not fuzz:
                        orders = rm.bot_raids(rng, g.state, p.id, orders, p.dep)
                    kept = g.deposit(p.id, orders)
                    alone = rm.chain(g.state, kept, seedk) if kept and measured else None
                    if alone is not None:
                        # Information cachée de NBL-D70 (monde non observé, classée par `robotron_mi_partie.py`).
                        stats["lot_seul_leve"] += 1
                        stats["lot_seul_leve:" + alone[1].split(":", 1)[-1]] += 1
                        g.submit(p.id, ())
                        continue
                    if kept:
                        lots[p.id] = kept
                if measured and len(lots) >= 2:
                    groups = [tuple(sorted(lots))] + ([] if len(lots) == 2 else list(combinations(sorted(lots), 2)))
                    for group in groups:
                        kind = "parties_tous" if group == tuple(sorted(lots)) else "parties_paires"
                        stats[kind] += 1
                        orders = [o for pid in group for o in lots[pid]]
                        res, err = _measured(rm, g.state, orders, seedk, flow)
                        if traces is not None:
                            key = f"{mode}:{seed0}:{i}:{step}:{'+'.join(group)}"
                            traces[key] = ("leve:" + err.split(":", 1)[1] if err
                                           else sha256(repr(res).encode()).hexdigest()[:16])
                        if err:
                            stats[kind + "_levees"] += 1
                            stats["combine:" + err.split(":", 1)[1]] += 1
                        elif restore_all or k_rule_played(orders, res):
                            stats["regle_k"] += k_rule_played(orders, res)
                            if restore or restore_all:
                                try:
                                    why = cycle_restore(g.state, [(pid, lots[pid]) for pid in group], seedk,
                                                        open_game=lambda st, clock, g=g: g_open(g, st, clock))
                                except Exception as error:  # noqa: BLE001 — mesure : toute exception est un échec.
                                    why = "exception:" + type(error).__name__
                                stats["reprise_ok" if why is None else "REPRISE_" + why] += 1
                everything = [o for pid in sorted(lots) for o in lots[pid]]
                if lots and blocked(g.state, everything, seedk):
                    for pid in sorted(lots):
                        g.submit(pid, ())
                        del lots[pid]
                        if not blocked(g.state, [o for q in sorted(lots) for o in lots[q]], seedk):
                            break
                err, _ = g.advance(seedk)
                if err:
                    stats["partie_arretee"] += 1
                    break
    return stats


# --------------------------------------------------------------------------- Comparaison

def compare(reference, candidate):
    """Différentiel : rend le compte des tours inchangés, nouvellement résolus, et les écarts interdits."""
    out = Counter()
    bad = []
    for key, ref in reference.items():
        cand = candidate.get(key)
        if cand == ref:
            out["identiques"] += 1
        elif cand is None:
            bad.append((key, ref, None))
        elif ref.startswith("leve:") and ref[5:] in CODES_H | CODES_I | CODES_J | CODES_K | CODES_D:
            out["nouvellement_resolus" if not cand.startswith("leve:") else "autre_levee_apres_H"] += 1
        else:
            bad.append((key, ref, cand))
    if set(candidate) - set(reference):
        bad.append(("cles_en_plus", len(set(candidate) - set(reference)), None))
    out["ecarts_interdits"] = len(bad)
    return out, bad


def main(argv):
    flags = {a for a in argv[1:] if a.startswith("--")}
    args = [a for a in argv[1:] if not a.startswith("--")]
    if "--comparer" in flags:
        counts, bad = compare(json.load(open(args[0])), json.load(open(args[1])))
        print(dict(counts))
        for row in bad[:20]:
            print("  ECART", row)
        return 1 if bad else 0
    family, seed0, count, rest = args[0], int(args[1]), int(args[2]), tuple(args[3:])
    if family == "scenes":
        traces = {} if "--traces" in flags else None
        stats = scenes(seed0, count, rest or PROFILS, traces=traces, restore_all="--reprise-tous" in flags)
        if traces is not None:
            json.dump(traces, sys.stdout, sort_keys=True)
            return 0
    elif family == "martyrs":
        traces = {} if "--traces" in flags else None
        stats = martyrs(seed0, count, traces=traces)
        if traces is not None:
            json.dump(traces, sys.stdout, sort_keys=True)
            return 0
    else:
        traces = {} if "--traces" in flags else None
        stats = parties(seed0, count, rest or None, restore="--reprise" in flags, traces=traces,
                        restore_all="--reprise-tous" in flags)
        if traces is not None:
            json.dump(traces, sys.stdout, sort_keys=True)
            for key, value in sorted(stats.items()):  # Compteurs sur la sortie d'erreur.
                print(f"   {key:60s} {value:6d}", file=sys.stderr)
            return 0
    print(f"{family} {seed0} {count} {' '.join(rest)}")
    for key, value in sorted(stats.items()):
        print(f"   {key:60s} {value:6d}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
