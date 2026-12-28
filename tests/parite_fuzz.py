"""Fuzz de parité entre le dépôt et la résolution, profil par profil.

Invariant du projet : un lot accepté au dépôt (`knowledge.validate`, cœur de
`GameTurns.submit`) ne doit jamais faire lever `InvalidTurn` ou
`UnsupportedScenario` à la résolution. Ce module tire de petites galaxies
d'Empereurs, des ordres variés filtrés par le contrôle du dépôt, et résout les
tours 4 et 6 avec ces ordres, 5 et 7 sans ordre. Il compte les codes
de refus de résolution, en séparant les refus automatiques (l'état seul fait
échouer un tour sans ordre) des refus causés par un lot accepté.

Usage d'analyse (docs/archives/parite-depot-resolution.md) :

    PYTHONPATH=src:tests python3 tests/parite_fuzz.py [graines] \
        [--avant | --avant-p4 | --avant-p2 | --avant-p3 | --avant-p5 | --avant-p6 | --avant-p7 | --avant-p8] [--pirates]
        [--traces]
        [--profils=a/1,b/1]
    PYTHONPATH=src:tests python3 tests/parite_fuzz.py --comparer reference.json candidat.json

`--avant` mesure le comportement antérieur au lot P1 (NBL-D55), donc aussi à P4 et P2 ;
`--avant-p4` celui d'après P1 et avant le lot P4 (NBL-D89), donc aussi avant P2 ;
`--avant-p2` celui d'après P4 et avant le lot P2 (NBL-D103), donc aussi avant P3 ;
`--avant-p3` celui d'après P2 et avant le lot P3 (NBL-D105), donc aussi avant P5 ;
`--avant-p5` celui d'après P3 et avant le lot P5 (NBL-D106, NBL-D107), donc aussi avant P6 ;
`--avant-p6` celui d'après P5 et avant le lot P6 (NBL-D156 à NBL-D159, refus au dépôt), donc aussi avant P7 ;
`--avant-p7` celui d'après P6 et avant le lot P7 (NBL-D160 à NBL-D162, budget du poids 1), donc aussi avant P8 ;
`--avant-p8` celui d'après P7 et avant le lot P8 (NBL-D163 à NBL-D168, combat). `--pirates`
tire les profils du piratage automatique avec un Pirate (`PIRATE_PROFILES`).
`--profils=a/1,b/1` tire les profils nommés (par leur tranche) au lieu de `PROFILES`.
`--sans-ordre=N` ajoute N tours sans ordre après le tour 7 (tours 8 à 7 + N).
`--traces` écrit, au lieu des compteurs, la trace JSON de chaque galaxie ;
`--comparer reference.json candidat.json` compare deux de ces fichiers ; avec `--seul-p7`, seul un refus
`budget_de_production_insuffisant` de la référence peut changer (lot P7), avec `--seul-p8`, seul un refus de
`P8_CODES` (lot P8), avec `--seul-l`, seul un refus `interaction_en_trajet_hors_tranche` (lot L, NBL-D208) ;
`--reprise-l` passe chaque tour avec ordres où joue la règle de L par un cycle réel et le point de reprise ;
`--seul-m` et `--reprise-m` font de même pour la règle de M (NBL-D211), `--seul-o` et `--reprise-o` pour celle
de O (NBL-D214), `--seul-d` et `--reprise-d` pour celles du lot Q, bloc D (NBL-D242 à NBL-D248) ; lot Q, bloc B : `--reprise-embuscades` fait de même pour chaque tour avec ordres qui publie une
embuscade, `--reprise-tous` pour chaque tour avec ordres qui se résout ; `--base=<graine>` change la graine de base
(20261213 par défaut) des galaxies tirées ; avec `--expliquer-p6`, un autre refus
dû aux ordres qui change est rejoué (`deposit_changes`) : il est admis si chaque lot refusé par le dépôt de P6
levait seul. Le fuzz
différentiel compare ainsi deux moteurs lancés dans des processus séparés
(`PYTHONPATH=<src d'une autre version>:tests`).

Le module n'est pas un test : `test_parite_depot_resolution.py` s'en sert.
"""

from collections import Counter
from dataclasses import fields, replace
from hashlib import sha256
from itertools import permutations
import random
import sys

from nebula.coloniser import (
    ALLIANCES_PROFILE, alliances_supported,
    CAPTURE_PROFILE, COMBAT_PILOT_PROFILE, COMPLETION_PROFILE, EXTENDED_PILOT_PROFILE, MINING_CONVENTIONS_PROFILE,
    MINING_PILOT_PROFILE, MINING_WORKFORCE_PROFILE, MP_LOAD_REPORT_PROFILE, NEUTRAL_MINES_PROFILE,
    PIRACY_PROFILE, PROBE_CAPTURE_PILOT_PROFILE, ROUTE_PROFILE, TRADE_PILOT_PROFILE, TREASURE_FAMILIES_PROFILE, Action, Fleet, FrozenOrders,
    FrozenOrdersWithNames, InvalidTurn, MiningWorld, Order, Player, RouteOrder, Snapshot, UnsupportedScenario,
    World, _combat_player_type, action_supported, capture_supported, construction_supported, duel_supported,
    frozen_names_supported, industry_supported, mining_supported,
    mining_workforce_supported, missionary_conversion_supported, mp_loading_rights_supported, piracy_supported,
    plunder_declarations_supported, population_supported, resolve_turn, static_treasures_supported,
)
from nebula.knowledge import (
    ActiveIndustryMineDetails, DetailedFleet, IndustryMineDetails, IndustryWorldDetails, Knowledge, MiningWorldDetails,
    OwnFleet, OwnPosturedFleet, WorldDetails, WorldIntel, validate,
)
from nebula.published_names import NamesFreeze, PublishedNames


# Profils mesurés : demandés par le lot, lançables par `examples/recette_multirole.py`
# (v1, v6, v7, rapport-chargements-mp) et maillons intermédiaires de la chaîne.
PROFILES = (
    ("trajet-ordinaire/1", ROUTE_PROFILE),
    ("fin-pilote-sans-tresors/1", COMPLETION_PROFILE),
    ("capture-ordinaire/1", CAPTURE_PROFILE),
    ("pilote-ordinaire/3", EXTENDED_PILOT_PROFILE),
    ("mines-conventions/1", MINING_CONVENTIONS_PROFILE),
    ("pilote-ordinaire/4", MINING_PILOT_PROFILE),
    ("pilote-ordinaire/5", COMBAT_PILOT_PROFILE),
    ("mines-population-locale/1", MINING_WORKFORCE_PROFILE),
    ("pilote-ordinaire/6", TRADE_PILOT_PROFILE),
    ("pilote-ordinaire/7", PROBE_CAPTURE_PILOT_PROFILE),
    ("neutralisation-mines/1", NEUTRAL_MINES_PROFILE),
    ("rapport-chargements-mp/1", MP_LOAD_REPORT_PROFILE),
)
PLAYER_IDS = ("A", "E", "P")
# Variante à Pirate (`--pirates`) : P est Pirate dans les profils du piratage automatique
# (R02 § VI.2.2), qui ont tous le blocage industriel.
PIRATE = "P"
PIRATE_PROFILES = (
    ("piratage-automatique/1", PIRACY_PROFILE),
    ("neutralisation-mines/1", NEUTRAL_MINES_PROFILE),
    ("rapport-chargements-mp/1", MP_LOAD_REPORT_PROFILE),
    ("tresors-statiques/3", TREASURE_FAMILIES_PROFILE),
)


def make_player(profile, ident, role="empereur"):
    kind = _combat_player_type(profile) if duel_supported(profile) else Player
    return kind(ident, role, 1, 1, 3, 1, 0)


def roles(profile, pirates=False):
    """Rôle de chaque joueur : des Empereurs, et le Pirate P dans la variante à Pirate."""
    pirate = pirates and piracy_supported(profile)
    return {p: "pirate" if pirate and p == PIRATE else "empereur" for p in PLAYER_IDS}


def random_state(rng, profile, seed, turn=4, pirates=False):
    """Petite galaxie valide pour `profile` (anneau et corde).

    Sans `pirates`, trois Empereurs. Avec `pirates`, dans un profil du piratage,
    P est Pirate et reçoit en plus une flotte en guerre de 8 à 20 VC : le
    piratage automatique prend alors souvent les flottes d'une orbite.
    """
    ids = [f"W{i}" for i in range(rng.randint(3, 5))]
    links = {ident: set() for ident in ids}
    for i, ident in enumerate(ids):
        other = ids[(i + 1) % len(ids)]
        links[ident].add(other), links[other].add(ident)
    a, b = rng.sample(ids, 2)
    links[a].add(b), links[b].add(a)
    mines = mining_supported(profile)
    worlds = []
    for ident in ids:
        owner = rng.choice((None,) + PLAYER_IDS)
        population = rng.randint(1, 12) if owner else rng.randint(0, 12)
        cap = population + rng.randint(0, 6)
        capacity = rng.choice((0, 0, 1, 3)) if mines else 0
        if population_supported(profile) and not capacity and rng.random() < 0.1:
            cap = max(1, population - rng.randint(1, 3))
        world = World(ident, tuple(sorted(links[ident])), (1, 2), owner, population, cap,
                      rng.choice((0, 0, 3, 10)), rng.randint(0, 15), capacity,
                      rng.choice((0, 0, 1, 3)), rng.choice((0, 0, 1)))
        if owner and capacity:
            world = MiningWorld(*(getattr(world, f.name) for f in fields(World)),
                                possession_turns=rng.randint(0, 8))
        worlds.append(world)
    war = capture_supported(profile)
    empty = construction_supported(profile)
    fleets = []
    for n in range(rng.randint(1, 6)):
        owner = rng.choice(PLAYER_IDS)
        vc, vt = rng.choice((1, 1, 2, 4, 8, 12, 20)), rng.randint(0, 2)
        if empty and rng.random() < 0.08:
            vc = vt = 0
        cargo = rng.randint(0, vc + vt) if rng.random() < 0.3 else 0
        fleets.append(Fleet(f"F{n}", owner, rng.choice(ids), vc, vt, cargo,
                            not war or rng.random() < 0.5))
    role = roles(profile, pirates)
    if role[PIRATE] == "pirate":
        fleets.append(Fleet("FX", PIRATE, rng.choice(ids), rng.choice((8, 12, 20)), 0, 0, False))
    players = tuple(make_player(profile, p, role[p]) for p in PLAYER_IDS)
    return Snapshot(f"parite-{seed}", turn, f"v{turn}", profile, 12, players, tuple(worlds), tuple(fleets),
                    plunder_grants=() if plunder_declarations_supported(profile) else None,
                    mp_loading_grants=() if mp_loading_rights_supported(profile) else None,
                    treasures=() if static_treasures_supported(profile) else None,
                    # Lot « Alliances » (NBL-D177) : registre tiré, dans `alliances/1` seulement (aucun tirage ailleurs).
                    alliance_grants=(tuple(sorted(pair for pair in permutations(PLAYER_IDS, 2) if rng.random() < 0.3))
                                     if alliances_supported(profile) else None),
                    **_class_ledgers(profile, worlds))


def _class_ledgers(profile, worlds):
    """Registres vides des profils Missionnaire et Robotron : ni convertis, ni robots, ni bombe (Empereurs seuls)."""
    import nebula.coloniser as engine
    from nebula._jihad_turn import seed_jihad_ledger
    ledgers = {}
    if engine.missionary_converts_supported(profile):
        ledgers["converts"] = ()
    if engine.missionary_jihad_supported(profile):
        ledgers["jihad"] = seed_jihad_ledger(worlds)
    if engine.robotron_robots_supported(profile):
        ledgers["robots"] = ()
    if engine.robotron_bomb_supported(profile):
        ledgers["bombs"] = engine.BombLedger()
    return ledgers


def _details(profile, world, viewer, role="empereur"):
    base = (world.owner, world.population, world.cap, world.industries, world.mp, world.mining_capacity,
            world.vp, world.vi)
    industrial = industry_supported(profile) and world.owner == viewer
    if isinstance(world, MiningWorld):
        if industrial and (mining_workforce_supported(profile) or missionary_conversion_supported(profile)):
            active = world.active if world.active is not None else min(world.industries, world.population, world.mp)
            return ActiveIndustryMineDetails(*base, world.possession_turns, role, active)
        if industrial:
            return IndustryMineDetails(*base, world.possession_turns, role)
        return MiningWorldDetails(*base, world.possession_turns)
    return IndustryWorldDetails(*base, role) if industrial else WorldDetails(*base)


def view_of(state, ident):
    """Rapport publié du tour précédent, cohérent avec l'instantané (comme `project_report`)."""
    profile = state.profile
    role = next(p.role for p in state.players if p.id == ident)
    seen = {w.id for w in state.worlds if w.owner == ident} | {f.world for f in state.fleets if f.owner == ident}
    intel = {}
    for w in state.worlds:
        if w.id in seen:
            intel[w.id] = WorldIntel(w.id, state.turn - 1, w.links, (1, 2), _details(profile, w, ident, role))
    for w in state.worlds:
        if w.id in seen:
            for link in w.links:
                intel.setdefault(link, WorldIntel(link))
    own = tuple((OwnPosturedFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, f.peaceful) if capture_supported(profile)
                 else OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp))
                for f in state.fleets if f.owner == ident)
    view = Knowledge(state.game, ident, state.turn - 1, 3, tuple(intel[k] for k in sorted(intel)), own)
    foreign = tuple(DetailedFleet(f.id, f.owner, f.world, f.vc, f.vt)
                    for f in state.fleets if f.owner != ident and f.world in seen)
    return view, foreign


def random_orders(rng, state, ident):
    """Ordres variés d'un joueur, limités aux actions raccordées du profil."""
    profile = state.profile
    worlds = {w.id: w for w in state.worlds}
    orders = []

    def add(action, *args, kind=Order, **kwargs):
        if action_supported(profile, action):
            orders.append(kind(f"{ident.lower()}-{len(orders)}", ident, action, *args, **kwargs))

    for f in state.fleets:
        if f.owner != ident:
            continue
        here = worlds[f.world]
        roll = rng.random()
        if roll < 0.15:
            add(Action.SET_WAR if f.peaceful else Action.SET_PEACE, f.id)
        if roll < 0.45:
            add(Action.MOVE, f.id, rng.choice(here.links))
        elif roll < 0.55:
            first = rng.choice(here.links)
            add(Action.ROUTE, f.id, kind=RouteOrder, path=(first, rng.choice(worlds[first].links)))
        elif roll < 0.68:
            targets = [g.id for g in state.fleets if g.world == f.world and g.owner not in (ident, None)]
            if targets:
                add(rng.choice((Action.FIRE, Action.CONDITIONAL_FIRE)), f.id, rng.choice(targets))
        elif roll < 0.73:
            add(Action.FIRE_PROTECTIONS, f.id)
        elif roll < 0.78 and f.vc:
            add(Action.PROBE_VC, f.id, rng.choice(here.links))
        elif roll < 0.88 and f.vc:
            mates = [g.id for g in state.fleets if g.world == f.world and g.owner == ident and g.id != f.id]
            if here.owner == ident and rng.random() < 0.5:
                add(rng.choice((Action.TRANSFER_VC_TO_VP, Action.TRANSFER_VC_TO_VI)), f.id,
                    amount=rng.randint(1, f.vc))
            elif mates:
                add(Action.TRANSFER_VC, f.id, rng.choice(mates), rng.randint(1, f.vc))
        elif roll < 0.94:
            if f.cargo_mp:
                add(Action.UNLOAD_MP, f.id, amount=rng.randint(1, f.cargo_mp))
            elif here.owner == ident and here.mp:
                add(Action.LOAD_MP, f.id, amount=1)
    for w in state.worlds:
        if w.owner != ident:
            continue
        if rng.random() < 0.3:
            add(Action.EMIGRATE, w.id, rng.choice(w.links), rng.randint(1, 3))
        if rng.random() < 0.25:
            add(Action.RESEARCH_DEP, w.id, amount=rng.randint(1, 3))
        if rng.random() < 0.15:
            add(rng.choice((Action.BUILD_VI, Action.BUILD_VP)), w.id, amount=rng.randint(1, 2))
        if rng.random() < 0.15:
            own_here = [f.id for f in state.fleets if f.owner == ident and f.world == w.id]
            if own_here:
                add(Action.BUILD_VC, w.id, rng.choice(own_here), rng.randint(1, 2))
        if rng.random() < 0.15:
            add(Action.BUILD_INDUSTRY, w.id, amount=rng.randint(1, 2))
        if rng.random() < 0.1:
            add(Action.RAISE_POPULATION_CAP, w.id, amount=1)
    if alliances_supported(profile) and rng.random() < 0.5:
        # Lot « Alliances » (NBL-D177) : une déclaration « A : j » ou « E : j » vers un autre joueur.
        add(rng.choice((Action.DECLARE_ALLY, Action.DECLARE_ENEMY)), ident,
            rng.choice([p for p in PLAYER_IDS if p != ident]))
    return tuple(orders)


def accepted_orders(state, ident, orders):
    """Lot du joueur après correction : on retire les ordres en erreur, comme un joueur."""
    view, foreign = view_of(state, ident)
    # NBL-D157 : le dépôt lit la CAR de la fiche, comme `GameTurns.submit`.
    car = next(p.car for p in state.players if p.id == ident)
    for _ in range(4):
        review = validate(view, state.profile, orders, foreign_fleets=foreign, own_car=car)
        if review.accepted:
            return orders, True
        cited = {i for d in review.diagnostics if d.severity == "erreur" for i in d.orders}
        if not cited:
            return (), False
        orders = tuple(o for o in orders if o.id not in cited)
    return (), False


def seeded_draws(seed):
    def source(key, bound):
        digest = sha256(repr((seed, key)).encode()).digest()
        return int.from_bytes(digest[:8], "big") % bound
    return source


def frozen(state, orders):
    if frozen_names_supported(state.profile):
        # Lot « Alliances » : dans `alliances/1`, chacun connaît de nom les autres joueurs (§ VII.3 p. 41-42).
        known = alliances_supported(state.profile)
        reports = tuple(PublishedNames(state.game, state.turn - 1, p.id,
                                       tuple(q.id for q in state.players if q.id != p.id) if known else ())
                        for p in state.players)
        binding = NamesFreeze.bind("0" * 64, reports, [p.id for p in state.players],
                                   game=state.game, turn=state.turn)
        return FrozenOrdersWithNames(state.game, state.turn, state.revision, orders, binding)
    return FrozenOrders(state.game, state.turn, state.revision, orders)


def outcome_of(state, orders, seed):
    try:
        return resolve_turn(state, frozen(state, orders), seeded_draws(seed)), None
    except (UnsupportedScenario, InvalidTurn) as error:
        return None, str(error).split(":", 1)[0]


def following(state, result, turn):
    return replace(state, turn=turn, revision=f"v{turn}", worlds=result.final.worlds, fleets=result.final.fleets,
                   players=tuple(replace(p, score=result.score(p.id).total) for p in result.players),
                   plunder_grants=result.plunder_grants, mp_loading_grants=result.mp_loading_grants,
                   treasures=result.treasures, converts=result.converts, jihad=result.jihad, robots=result.robots,
                   bombs=result.bombs, alliance_grants=result.alliance_grants)


# Tours joués : 4 et 6 avec ordres, 5 et 7 sans ordre.
TURNS = ((4, True), (5, False), (6, True), (7, False))


def run_galaxy(profile, seed, *, base_seed=20261213, turns=TURNS, pirates=False):
    """Trace d'une galaxie : un triplet (tour, issue, code ou empreinte) par tour tenté.

    L'issue vaut `resolu`, `ouverture` (l'instantané tiré refuse déjà le tour 4
    sans ordre), `automatique` (après au moins un tour résolu, l'état refuse un
    tour sans ordre) ou `ordres` (le tour sans ordre passerait, le lot accepté
    au dépôt le fait refuser). La trace s'arrête au premier refus.
    """
    # Une graine par galaxie : un refus levé ne décale pas le tirage des suivantes.
    rng = random.Random(f"{base_seed}-{profile.slice}-{'pirates-' if pirates else ''}{seed}")
    current, result, trace, accepted = random_state(rng, profile, seed, pirates=pirates), None, [], Counter()
    for turn, with_orders in turns:
        if turn != current.turn:
            current = following(current, result, turn)
        result, refusal = outcome_of(current, (), seed)
        if refusal is not None:
            trace.append((turn, "ouverture" if turn == turns[0][0] else "automatique", refusal))
            break
        if with_orders:
            batch = []
            for p in PLAYER_IDS:
                orders, ok = accepted_orders(current, p, random_orders(rng, current, p))
                batch.extend(orders)
                accepted[ok] += 1
            result, refusal = outcome_of(current, tuple(batch), seed)
            if refusal is not None:
                trace.append((turn, "ordres", refusal))
                break
        # Empreinte du résultat officiel : un tour déjà résolu doit le rester à l'identique.
        trace.append((turn, "resolu", sha256(_stable_repr(result).encode()).hexdigest()[:16]))
    return tuple(trace), accepted


def _stable_repr(result):
    """`repr` du résultat sans le champ `robot_cargo` quand il est absent (`None` hors `robotron-cargaison/1`, lot
    R8, NBL-D136) : comme l'empreinte du lot gelé, l'empreinte d'un tour des profils antérieurs ne change pas, et la
    trace se compare à celle d'un moteur qui n'a pas ce champ."""
    # Lot « Alliances » : de même pour `alliance_grants`, absent (`None`) hors de `alliances/1`.
    return repr(result).replace(", robot_cargo=None", "").replace(", alliance_grants=None", "")


def run_profile(profile, seeds, **kwargs):
    """Compteurs par issue et par code sur `seeds` galaxies."""
    stats, codes = Counter(), {"ouverture": Counter(), "automatique": Counter(), "ordres": Counter()}
    for seed in range(seeds):
        trace, accepted = run_galaxy(profile, seed, **kwargs)
        stats["lots_acceptes"] += accepted[True]
        stats["lots_refuses"] += accepted[False]
        for turn, kind, code in trace:
            stats["tours"] += 1
            stats[kind] += 1
            stats["tours_avec_ordres"] += dict(kwargs.get("turns", TURNS))[turn] and kind in ("resolu", "ordres")
            if kind != "resolu":
                codes[kind][code] += 1
    return stats, codes["ouverture"], codes["automatique"], codes["ordres"]


def before_l(profile=None):
    """Rétablit la résolution antérieure au lot L (NBL-D208) le temps d'une mesure : les trajets croisés ne jouent que
    dans les profils de la garde NBL-D70 (lot K). `profile` est ignoré."""
    from unittest import mock
    import nebula.coloniser as engine
    return mock.patch.object(engine, "crossed_routes_supported", engine.robotron_combat_supported)


def before_m(profile=None):
    """Rétablit la résolution antérieure au lot M (NBL-D211, NBL-D213) le temps d'une mesure : une flotte d'un autre
    camp qui reste sur un monde traversé par un trajet croisé fait lever, même en paix, alliée ou auteure d'une
    embuscade. `profile` est ignoré."""
    from unittest import mock
    import nebula._ambush_turn as ambush
    return mock.patch.object(ambush, "_tolerated", lambda fleet, defender, victim_owner, alliances: False)


def before_o(profile=None):
    """Rétablit la résolution antérieure au lot O (NBL-D214) le temps d'une mesure : un mouvement croisant pris en
    embuscade fait lever. `profile` est ignoré."""
    from unittest import mock
    import nebula._ambush_turn as ambush
    return mock.patch.object(ambush, "_crossing_clear", lambda *args: False)


def before_d(profile=None):
    """Rétablit la résolution antérieure au lot Q, bloc D (NBL-D242 à NBL-D248) le temps d'une mesure : embuscades
    multiples (Q21), protections (Q22), ordre exclusif (Q20) et `Z m` (Q24) d'un trajet croisé, flottes présentes
    sans embuscade (Q25), tir sur des protections absentes (Q23) et porteur de trésor pris en embuscade (Q26) lèvent
    comme avant. `profile` est ignoré."""
    from contextlib import ExitStack
    from unittest import mock
    import nebula.coloniser as engine
    plan, transit, shots = engine.plan_fleet_ambushes, engine.transit_outside_slice, engine.plan_protection_shots

    def old_plan(*args, **kwargs):
        kwargs.pop("extended", None)
        return plan(*args, **kwargs)

    def old_transit(*args, **kwargs):
        kwargs.pop("exclusive", None)
        return transit(*args, **kwargs)

    def old_shots(*args, **kwargs):
        kwargs.pop("idle", None)
        return shots(*args, **kwargs)
    stack = ExitStack()
    stack.enter_context(mock.patch.object(engine, "plan_fleet_ambushes", old_plan))
    stack.enter_context(mock.patch.object(engine, "transit_outside_slice", old_transit))
    stack.enter_context(mock.patch.object(engine, "plan_shield_ambushes", lambda *args, **kwargs: {}))
    stack.enter_context(mock.patch.object(engine, "plan_protection_shots", old_shots))
    stack.enter_context(mock.patch.object(engine, "treasure_ambush_supported", lambda profile: False))
    return stack


def before_e(profile=None):
    """Rétablit le dépôt antérieur au lot Q, bloc E (NBL-D250 à NBL-D261) le temps d'une mesure : trajets par un monde
    protégé d'autrui ou une flotte publiée vide (NBL-D251), MEVA avant un trajet (Q38), tirs concentrés sur des
    protections (Q29), transferts sur un monde pris par un « D x R » (Q28), bombe impossible (Q30), conflits de
    chargement (Q27) et budget sous blocage (Q31) refusés comme avant ; émigration bloquable vers un monde neutre
    traversé, monde propre protégé que l'ouverture peut vider et refus de recherche fondés sur la fiche hors garde
    (Q33, Q34) acceptés, comme avant. Seul le dépôt change. `profile` est ignoré."""
    from contextlib import ExitStack
    from unittest import mock
    import nebula._combat_guard as guard
    import nebula.knowledge as knowledge
    import nebula.turns as turns
    from nebula.coloniser import (combat_fallback_supported, missionary_jihad_supported,
                                  robotron_combat_supported)
    stack = ExitStack()
    for module in (knowledge, guard):
        stack.enter_context(mock.patch.object(module, "shield_transit_tolerated", lambda *a, **k: False))
        stack.enter_context(mock.patch.object(module, "transit_fleet_armed", lambda *a, **k: True))
    stack.enter_context(mock.patch.object(knowledge, "meva_before_route", lambda *a, **k: 0))
    stack.enter_context(mock.patch.object(knowledge, "own_shield_may_turn_neutral", lambda *a, **k: False))
    stack.enter_context(mock.patch.object(knowledge, "emigration_may_be_blocked", lambda *a, **k: False))
    stack.enter_context(mock.patch.object(
        knowledge, "concentrated_protection_fire_refused",
        lambda profile: not (combat_fallback_supported(profile)
                             and (robotron_combat_supported(profile) or missionary_jihad_supported(profile)))))
    stack.enter_context(mock.patch.object(turns, "fiche_research_refusals", lambda *a, **k: {}))
    stack.enter_context(mock.patch.object(guard, "bomb_build_idle", lambda *a, **k: False))
    stack.enter_context(mock.patch.object(knowledge, "robot_landing_certain", lambda *a, **k: frozenset()))
    stack.enter_context(mock.patch.object(guard, "loads_share_stock", lambda *a, **k: False))
    stack.enter_context(mock.patch.object(guard, "budget_dependents_narrowed", lambda: False))
    return stack


def before_p8(profile):
    """Rétablit la résolution antérieure au lot P8 (NBL-D163 à NBL-D168) le temps d'une mesure.

    Avant P8, le poids 14 refusait, selon le profil, les tirs d'une flotte vide ou sur une flotte vide, les chaînes et
    les tirs concentrés (sur une flotte ou sur des protections), la flotte vidée par un tir, en fuite ou par une
    embuscade, la fuite d'une cible (par un trajet, ou hors d'un duel isolé), la répartition mixte des protections et
    le trajet par un monde dont les protections sont visées (`P8_CODES`). Le lot Q, bloc D (NBL-D242 à NBL-D248),
    postérieur, est retiré aussi (`before_d`), comme le dépôt du lot Q, bloc E (`before_e`). `profile` est ignoré.
    """
    from contextlib import ExitStack
    from unittest import mock
    import nebula.coloniser as engine
    import nebula.knowledge as knowledge

    off = lambda profile: False  # noqa: E731
    stack = ExitStack()
    stack.enter_context(before_d(profile))
    stack.enter_context(before_e(profile))
    stack.enter_context(mock.patch.object(engine, "combat_fallback_supported", off))
    # Le dépôt lit le même prédicat (conditions de l'aperçu).
    stack.enter_context(mock.patch.object(knowledge, "combat_fallback_supported", off))
    return stack


def before_p7(profile):
    """Rétablit la résolution antérieure au lot P7 (NBL-D160 à NBL-D162) le temps d'une mesure.

    Avant P7, un monde dont les dépenses dépassaient le budget du poids 1 (blocage industriel, surpopulation
    d'ouverture) faisait refuser tout le tour (`budget_de_production_insuffisant`), même quand elles tenaient
    dans le budget que l'instantané décrit. P8 (NBL-D163), postérieur, est retiré aussi (`before_p8`). `profile`
    est ignoré.
    """
    from contextlib import ExitStack
    from unittest import mock
    import nebula.coloniser as engine

    stack = ExitStack()
    stack.enter_context(before_p8(profile))
    stack.enter_context(mock.patch.object(engine, "hidden_budget_supported", lambda profile: False))
    return stack


def before_p6(profile):
    """Rétablit le dépôt antérieur au lot P6 (NBL-D156 à NBL-D159) le temps d'une mesure.

    Avant P6, le dépôt acceptait un trajet par un monde protégé observé d'un autre camp, ou par une flotte
    publiée d'un autre camp sans embuscade (`interaction_en_trajet_hors_tranche`), un chargement de MP au-delà
    de la place connue (`quantite_chargement_mp_hors_tranche`) et une émigration qui surpeuple à coup sûr un
    monde observé hors des cas déjà contrôlés (`surpopulation_a_l_arrivee`, `surpopulation_et_mine_hors_tranche`).
    La résolution n'est pas touchée par P6. P7 (NBL-D160), postérieur, est retiré aussi (`before_p7`). `profile`
    est ignoré.
    """
    from contextlib import ExitStack
    from unittest import mock
    import nebula.knowledge as knowledge

    stack = ExitStack()
    stack.enter_context(before_p7(profile))
    stack.enter_context(mock.patch.object(knowledge, "author_parity_supported", lambda profile: False))
    return stack


def before_p5(profile):
    """Rétablit le comportement de résolution antérieur au lot P5 (NBL-D106, NBL-D107) le temps d'une mesure.

    Avant P5, la prise d'une mine sans D09 (`capture_ordinaire_de_mine_hors_tranche`,
    `compteur_capture_miniere_hors_tranche`), le blocage industriel hors des profils du blocage
    (`blocage_production_hors_tranche`), la main-d'œuvre minière hors blocage et sans D13
    (`industrie_et_main_d_oeuvre_miniere_hors_tranche`, `emigration_et_mine_hors_tranche`,
    `croissance_et_main_d_oeuvre_miniere_hors_tranche`) et une enveloppe sur un monde protégé hors
    capture (`capture_de_flotte_vide_sur_monde_protege`) faisaient refuser le tour. P6 (dépôt), postérieur, est
    retiré aussi (`before_p6`). `profile` est ignoré.
    """
    from contextlib import ExitStack
    from unittest import mock
    import nebula.coloniser as engine

    off = lambda profile: False  # noqa: E731
    stack = ExitStack()
    stack.enter_context(before_p6(profile))
    stack.enter_context(mock.patch.multiple(
        engine, mine_capture_fallback_supported=off, mine_workforce_fallback_supported=off,
        blockade_fallback_supported=off, empty_fleet_fallback_supported=off))
    return stack


def before_p3(profile):
    """Rétablit le comportement de résolution antérieur au lot P3 (NBL-D105) le temps d'une mesure.

    Avant P3, la capture refusait les enveloppes vides hors des règles du profil
    (`enveloppe_*_hors_tranche`, `posture_enveloppe_capturee_hors_tranche`) et la
    neutralisation d'une mine disputée (`neutralisation_miniere_hors_tranche`)
    dans les profils qui ne portaient pas D15, les protections du neutre ou
    `neutralisation-mines/1`. La garde du dépôt du Robotron lit le même prédicat.
    P5 (NBL-D106, NBL-D107), postérieur, est retiré aussi (`before_p5`). `profile` est ignoré.
    """
    from contextlib import ExitStack
    from unittest import mock
    import nebula.coloniser as engine

    stack = ExitStack()
    stack.enter_context(before_p5(profile))
    stack.enter_context(mock.patch.object(engine, "capture_fallback_supported", lambda profile: False))
    return stack


def before_p2(profile):
    """Rétablit le comportement de résolution antérieur au lot P2 (NBL-D103) le temps d'une mesure.

    Avant P2, tout changement du relevé de blocage après le poids 1, hors des
    étapes de capture et de piratage (NBL-D55), faisait refuser le tour
    (`blocage_industriel_variable_hors_tranche`), et toute émigration depuis ou
    vers un monde relevé aussi (`emigration_et_blocage_hors_tranche`).
    P3 (NBL-D105), postérieur, est retiré aussi (`before_p3`). `profile` est ignoré.
    """
    from contextlib import ExitStack
    from unittest import mock
    import nebula.coloniser as engine

    stack = ExitStack()
    stack.enter_context(before_p3(profile))
    stack.enter_context(mock.patch.object(engine, "blockade_follow_supported", lambda profile: False))
    return stack


def before_p4(profile):
    """Rétablit le comportement de résolution antérieur au lot P4 (NBL-D89), P1 compris, le temps d'une mesure.

    P2 (NBL-D103), postérieur, est retiré aussi (`before_p2`).

    Le contrôle d'instantané de `main` (`settled_activity`) n'est pas rétabli : l'activité n'est lue
    en résolution que dans les profils dotés de D13, ce qui est sans effet sur les traces.

    Avant P4, seuls les profils dotés de D13 comptaient la main-d'œuvre de la mine
    à la mise au point ; les autres profils du blocage refusaient le tour où elle
    change l'extraction ou les industries actives (`emigration_et_mine_hors_tranche`,
    `industrie_et_main_d_oeuvre_miniere_hors_tranche`). `profile` est ignoré.
    """
    from unittest import mock
    import nebula.coloniser as engine

    from contextlib import ExitStack

    stack = ExitStack()
    stack.enter_context(before_p2(profile))
    stack.enter_context(mock.patch.object(engine, "mine_workforce_settlement_supported",
                                          engine.local_mining_workforce_supported))
    return stack


def before_p1(profile):
    """Rétablit, pour `profile`, le comportement antérieur au lot P1 (NBL-D55) le temps d'une mesure.

    Avant P1, seul `missionnaire-conversion/1` relevait une mine bloquée et
    reprenait le relevé à la capture. Ailleurs, une mine industrielle d'un
    joueur sous des VC adverses en guerre faisait refuser le tour
    (`blocage_industriel_minier_hors_tranche`) au poids 1 comme à chaque
    contrôle du relevé, et l'activité d'une mine devait égaler son maximum.
    P4 (NBL-D89), postérieur, est retiré aussi (`before_p4`).
    """
    from contextlib import ExitStack
    from unittest import mock
    import nebula.coloniser as engine
    from nebula import _blockade_turn
    from nebula.industry_blockade import BlockadeOutsideSlice

    stack = ExitStack()
    stack.enter_context(before_p4(profile))
    stack.enter_context(mock.patch.multiple(
        engine, mine_blockade_supported=engine.missionary_conversion_supported,
        blockade_retake_supported=engine.missionary_conversion_supported))
    if engine.missionary_conversion_supported(profile):
        return stack

    def refuse_mines(worlds, fleets):
        if any(w.mining_capacity and _blockade_turn._site(w, by_world) is not None
               for by_world in (_blockade_turn._orbits(fleets),) for w in worlds.values()):
            raise BlockadeOutsideSlice("blocage_industriel_minier_hors_tranche")

    class MinesRefused(_blockade_turn.BlockadeWindow):
        def __init__(self, worlds, fleets):
            refuse_mines(worlds, fleets)
            super().__init__(worlds, fleets)

        def require_stable(self, worlds, fleets):
            refuse_mines(worlds, fleets)
            super().require_stable(worlds, fleets)

    stack.enter_context(mock.patch.object(engine, "BlockadeWindow", MinesRefused))
    return stack


def _profile_scope(profile, before):
    from contextlib import nullcontext
    scopes = {"p1": before_p1, "p4": before_p4, "p2": before_p2, "p3": before_p3, "p5": before_p5, "p6": before_p6,
              "p7": before_p7, "p8": before_p8}
    return scopes[before](profile) if before else nullcontext()


# Codes que P1 (NBL-D55) peut lever : un tour refusé ainsi par le moteur de
# référence peut se résoudre, ou s'arrêter plus loin sur un autre refus.
P1_CODES = frozenset(("blocage_industriel_minier_hors_tranche", "blocage_industriel_variable_hors_tranche",
                      "industrie_active_miniere_initiale_hors_tranche"))
# Codes que P4 (NBL-D89) peut lever : main-d'œuvre de la mine sans D13.
P4_CODES = frozenset(("industrie_et_main_d_oeuvre_miniere_hors_tranche", "emigration_et_mine_hors_tranche",
                      "croissance_et_main_d_oeuvre_miniere_hors_tranche"))
# Codes que P2 (NBL-D103) peut lever : relevé changé en cours de tour, émigration sur un site relevé.
# Le premier est aussi dans `P1_CODES` ; depuis P1, il ne naît plus qu'en cours de tour.
P2_CODES = frozenset(("blocage_industriel_variable_hors_tranche", "emigration_et_blocage_hors_tranche"))
# Codes que P3 (NBL-D105) peut lever : enveloppes vides et neutralisation d'une mine disputée à la capture.
P3_CODES = frozenset(("enveloppe_tierce_sur_monde_protege_hors_tranche", "enveloppe_plusieurs_camps_hors_tranche",
                      "posture_enveloppe_capturee_hors_tranche", "enveloppe_monde_sans_population_hors_tranche",
                      "enveloppe_protection_neutre_hors_tranche", "neutralisation_miniere_hors_tranche"))


# Codes que P5 (NBL-D106, NBL-D107) peut lever : D09, blocage IV.7 hors des profils du blocage, enveloppe sur
# un monde protégé hors capture. P5 lève aussi les codes de `P4_CODES` hors blocage (`capture-ordinaire/1`,
# `fuite-directe/1`) : `compare_traces` les compte sous P4.
P5_CODES = frozenset(("capture_ordinaire_de_mine_hors_tranche", "compteur_capture_miniere_hors_tranche",
                      "blocage_production_hors_tranche", "capture_de_flotte_vide_sur_monde_protege"))


# Codes que P6 (NBL-D156 à NBL-D159) peut changer : un lot accepté qui levait ainsi peut être refusé au dépôt ;
# le joueur retire l'ordre cité, et le tour se résout ou s'arrête plus loin. La résolution n'est pas touchée.
P6_CODES = frozenset(("interaction_en_trajet_hors_tranche", "quantite_chargement_mp_hors_tranche",
                      "surpopulation_a_l_arrivee", "surpopulation_et_mine_hors_tranche"))


# Code que P7 (NBL-D160) peut changer : le monde exécute ce que le budget du poids 1 couvre, refuse le reste (motif
# `budget_du_poids_1_insuffisant`), et le tour se résout ou s'arrête plus loin.
P7_CODES = frozenset(("budget_de_production_insuffisant",))


# Codes que P8 (NBL-D163 à NBL-D168) peut changer : le poids 14 suit la règle complète là où le profil refusait, et
# le tour se résout ou s'arrête plus loin.
P8_CODES = frozenset(("combat_flotte_vide_hors_tranche", "combat_multilateral_hors_tranche",
                      "tirs_concentres_hors_tranche", "combat_flotte_detruite_hors_tranche",
                      "fuite_flotte_detruite_hors_tranche", "fuite_combat_hors_tranche",
                      "fuite_combat_non_isole_hors_tranche", "repartition_protections_mixtes_hors_tranche",
                      "traversee_monde_vise_hors_tranche", "embuscade_flotte_detruite_hors_tranche",
                      "tirs_concentres_protections_hors_tranche"))


# Code que L (NBL-D208) peut changer : le mouvement d'un autre joueur vers un monde traversé, ou à travers lui (et,
# avec embuscade, le départ d'une flotte qui s'y trouvait), n'est plus une interaction ; le tour se résout ou
# s'arrête plus loin. Contre une référence qui contient P6, seul ce refus peut changer (`--seul-l`).
L_CODES = frozenset(("interaction_en_trajet_hors_tranche",))


def l_rule_played(state, orders, seed):
    """Lot L (NBL-D208) : le tour se résout, et lèverait `interaction_en_trajet_hors_tranche` sans les trajets croisés
    des profils lançables (`crossed_routes_supported` ramené au seul périmètre de K)."""
    if outcome_of(state, orders, seed)[1] is not None:
        return False
    with before_l():
        return outcome_of(state, orders, seed)[1] in L_CODES


# Code que M (NBL-D211, NBL-D213) peut changer : une flotte en paix, alliée, ou auteure d'une embuscade ordinaire,
# restée sur un monde d'un trajet croisé ne fait plus lever. Contre une référence qui contient L, seul ce refus peut changer (`--seul-m`).
M_CODES = L_CODES


def m_rule_played(state, orders, seed):
    """Lot M (NBL-D211) : le tour se résout, et lèverait `interaction_en_trajet_hors_tranche` sans la règle de M."""
    if outcome_of(state, orders, seed)[1] is not None:
        return False
    with before_m():
        return outcome_of(state, orders, seed)[1] in M_CODES


# Code que O (NBL-D214) peut changer : un mouvement croisant pris en embuscade ne fait plus lever (`--seul-o`).
O_CODES = L_CODES


def o_rule_played(state, orders, seed):
    """Lot O (NBL-D214) : le tour se résout, et lèverait `interaction_en_trajet_hors_tranche` sans la règle de O."""
    if outcome_of(state, orders, seed)[1] is not None:
        return False
    with before_o():
        return outcome_of(state, orders, seed)[1] in O_CODES


# Codes que le lot Q, bloc D (NBL-D242 à NBL-D248) peut changer (`--seul-d`).
D_CODES = frozenset(("interaction_en_trajet_hors_tranche", "embuscade_multiple_ou_neutre_hors_tranche",
                     "protections_absentes_hors_tranche", "contenant_de_tresor_non_statique"))


def d_rule_played(state, orders, seed):
    """Lot Q, bloc D : le tour se résout, et lèverait un code de `D_CODES` sans les règles du bloc (`before_d`)."""
    if outcome_of(state, orders, seed)[1] is not None:
        return False
    with before_d():
        return outcome_of(state, orders, seed)[1] in D_CODES


def ambush_played(state, orders, seed):
    """Lot Q, bloc B (`--reprise-embuscades`) : le tour se résout et publie une embuscade."""
    result, refusal = outcome_of(state, orders, seed)
    return refusal is None and any(e.kind == "embuscade" for e in result.events)


def resolved_played(state, orders, seed):
    """Lot Q, bloc B (`--reprise-tous`) : le tour avec ordres se résout."""
    return outcome_of(state, orders, seed)[1] is None


def _open_game(state, clock):
    """Partie ouverte sur l'instantané tiré : rapports de `test_cargaison_declarations`, avec la rubrique des noms
    publiés (profils des noms gelés) et l'amorce des trésors (profils de la toile)."""
    import test_cargaison_declarations as c3
    from nebula.publication import seed_treasure_reports
    from nebula.turns import GameTurns, Mode
    from test_turns import H
    reports = tuple(c3.report(p.id, state) for p in state.players)
    if frozen_names_supported(state.profile):
        reports = tuple(replace(r, known_names=PublishedNames(state.game, state.turn - 1, r.knowledge.player, ()))
                        for r in reports)
    reports = seed_treasure_reports(state, reports)
    app = GameTurns({"compte-" + p.id.lower(): p.id for p in state.players}, reports, clock=clock,
                    mode=Mode.AUTOMATED)
    app.open(state, H)
    return app


def l_cases(profile, seeds, *, base_seed=20261213, turns=TURNS, pirates=False, played=None):
    """Lot L : `(graine, instantané, lots par joueur)` de chaque tour avec ordres où joue la règle de L, sur les
    galaxies de `run_galaxy` (tests et reprises). `played` (lot M : `m_rule_played`) remplace `l_rule_played`."""
    played = played or l_rule_played
    for seed in seeds:
        rng = random.Random(f"{base_seed}-{profile.slice}-{'pirates-' if pirates else ''}{seed}")
        current, result = random_state(rng, profile, seed, pirates=pirates), None
        for turn, with_orders in turns:
            if turn != current.turn:
                current = following(current, result, turn)
            result, refusal = outcome_of(current, (), seed)
            if refusal is not None:
                break
            if with_orders:
                lots = tuple((p, tuple(accepted_orders(current, p, random_orders(rng, current, p))[0]))
                             for p in PLAYER_IDS)
                batch = tuple(o for _, lot in lots for o in lot)
                if played(current, batch, seed):
                    yield seed, current, tuple(lot for lot in lots if lot[1])
                result, refusal = outcome_of(current, batch, seed)
                if refusal is not None:
                    break


def restore_l(profile, seed, *, base_seed=20261213, turns=TURNS, pirates=False, played=None):
    """Lot L : chaque tour avec ordres où joue la règle de L (`l_cases`) passe par un cycle réel (dépôts, clôture,
    résolution, publication) puis par le point de reprise (`tours_combines_mesure.cycle_restore`). Rend la liste des
    motifs (None : reprise exacte). `played` : comme pour `l_cases` (`--reprise-m`)."""
    from tours_combines_mesure import cycle_restore
    found = []
    for seed, state, lots in l_cases(profile, (seed,), base_seed=base_seed, turns=turns, pirates=pirates,
                                     played=played):
        try:
            found.append(cycle_restore(state, list(lots), seed, open_game=_open_game))
        except Exception as error:  # noqa: BLE001 — mesure : toute exception est un échec.
            found.append("exception:" + type(error).__name__)
    return found


def lot_of(code):
    """Lot qui peut lever un refus de la référence : P8, P7, P6, P5, P3, P2 (référence postérieure à P1), puis P1
    et P4."""
    return ("p8" if code in P8_CODES else "p7" if code in P7_CODES else "p6" if code in P6_CODES else "p5" if code in P5_CODES else "p3" if code in P3_CODES else "p2" if code in P2_CODES
            else "p1" if code in P1_CODES else "p4" if code in P4_CODES else None)


def deposit_changes(profile, seed, *, before="p6", base_seed=20261213, turns=TURNS, pirates=False):
    """Lots dont l'acceptation diffère entre le dépôt antérieur (`before`) et le dépôt actuel.

    Rejoue la galaxie de `run_galaxy` avec le dépôt antérieur, jusqu'à son premier refus, et rend pour chaque lot
    changé `(tour, joueur, refus du lot antérieur résolu seul, refus du tour avec les lots antérieurs)` ; un refus
    vaut `None` quand le tour se résout. Le tirage des ordres ne dépend pas du dépôt : les deux lots partent des
    mêmes ordres.
    """
    rng = random.Random(f"{base_seed}-{profile.slice}-{'pirates-' if pirates else ''}{seed}")
    current, result, changes = random_state(rng, profile, seed, pirates=pirates), None, []
    for turn, with_orders in turns:
        if turn != current.turn:
            current = following(current, result, turn)
        result, refusal = outcome_of(current, (), seed)
        if refusal is not None:
            break
        if with_orders:
            batch, changed = [], []
            for p in PLAYER_IDS:
                orders = random_orders(rng, current, p)
                with _profile_scope(profile, before):
                    old, _ = accepted_orders(current, p, orders)
                new, _ = accepted_orders(current, p, orders)
                batch.extend(old)
                if new != old:
                    changed.append((p, old))
            result, refusal = outcome_of(current, tuple(batch), seed)
            changes.extend((turn, p, outcome_of(current, old, seed)[1], refusal) for p, old in changed)
            if refusal is not None:
                break
    return changes


def compare_traces(reference, candidate, explain=None, only=None):
    """Fuzz différentiel : compteurs, et galaxies où un tour déjà résolu change.

    Chaque tour résolu par la référence doit l'être à l'identique (même
    empreinte). Un refus de la référence hors de `P1_CODES` à `P8_CODES` doit
    rester le même ; un refus de ces codes peut se résoudre, ou s'arrêter plus
    loin sur un autre refus. `only` (ensemble de lots, par exemple `{"p7"}`) restreint les codes qui peuvent changer
    à ceux de ces lots : contre une référence qui contient déjà P1 à P6, seul un refus P7 peut changer.

    `explain(nom, graine)` (lot P6, dépôt seul) : rend les lots dont l'acceptation a changé (`deposit_changes`).
    Un autre refus de la référence, dû aux ordres, peut alors changer si chaque lot changé levait seul : le lot,
    refusé au dépôt, levait de toute façon. Il est compté sous `refus_autres_changes_par_p6`. Un refus de
    `P6_CODES` qui change doit s'expliquer de même (`refus_p6_changes_par_p6`).
    """
    counts, broken = Counter(), []

    def explained(changes):
        return bool(changes) and all(alone is not None and full is not None for _, _, alone, full in changes)

    for name in reference:
        for seed, (before, after) in enumerate(zip(reference[name], candidate[name])):
            before, after = [tuple(e) for e in before], [tuple(e) for e in after]
            counts["galaxies"] += 1
            counts["tours_resolus_reference"] += sum(e[1] == "resolu" for e in before)
            counts["tours_resolus_candidat"] += sum(e[1] == "resolu" for e in after)
            resolved = next((i for i, e in enumerate(before) if e[1] != "resolu"), len(before))
            if after[:resolved] != before[:resolved]:
                broken.append((name, seed, "tour_resolu_change"))
            elif resolved < len(before):
                refusal = before[resolved]
                lot = ("l" if only is not None and "l" in only and refusal[2] in L_CODES
                       else "m" if only is not None and "m" in only and refusal[2] in M_CODES
                       else "o" if only is not None and "o" in only and refusal[2] in O_CODES
                       else "d" if only is not None and "d" in only and refusal[2] in D_CODES else lot_of(refusal[2]))
                if only is not None and lot not in only:
                    lot = None
                if lot is not None:
                    counts[f"refus_{lot}_reference"] += 1
                    counts[f"refus_{lot}_changes"] += after[resolved] != refusal
                    counts[f"refus_{lot}_resolus"] += after[resolved][1] == "resolu"
                    if lot == "p6" and explain is not None and after[resolved] != refusal:
                        if explained(explain(name, seed)):
                            counts["refus_p6_changes_par_p6"] += 1
                        else:
                            broken.append((name, seed, "refus_p6_change_sans_lot_levant"))
                elif after[resolved:] != before[resolved:]:
                    if explain is not None and refusal[1] == "ordres" and explained(explain(name, seed)):
                        counts["refus_autres_changes_par_p6"] += 1
                    else:
                        broken.append((name, seed, "autre_refus_change"))
            counts["identiques"] += after == before
    return counts, broken


def compare_files(reference, candidate, explain=False, pirates=False, only=None):
    import json
    with open(reference) as a, open(candidate) as b:
        reference, candidate = json.load(a), json.load(b)
    if not explain:
        return compare_traces(reference, candidate, only=only)
    import nebula.coloniser as engine
    known = {v.slice: v for v in vars(engine).values() if isinstance(v, engine.Profile)}
    return compare_traces(reference, candidate,
                          lambda name, seed: deposit_changes(known[name], seed, pirates=pirates))


def main(argv):
    flags = {a for a in argv if a.startswith("--")}
    argv = [a for a in argv if not a.startswith("--")]
    before = ("p1" if "--avant" in flags else "p4" if "--avant-p4" in flags
              else "p2" if "--avant-p2" in flags else "p3" if "--avant-p3" in flags
              else "p5" if "--avant-p5" in flags else "p6" if "--avant-p6" in flags
              else "p7" if "--avant-p7" in flags else "p8" if "--avant-p8" in flags else None)
    pirates = "--pirates" in flags
    profiles = PIRATE_PROFILES if pirates else PROFILES
    extra = int(next((a.split("=", 1)[1] for a in flags if a.startswith("--sans-ordre=")), 0))
    turns = TURNS + tuple((8 + i, False) for i in range(extra))
    named = next((a.split("=", 1)[1] for a in flags if a.startswith("--profils=")), None)
    if named:
        import nebula.coloniser as engine
        known = {v.slice: v for v in vars(engine).values() if isinstance(v, engine.Profile)}
        profiles = tuple((name, known[name]) for name in named.split(","))
    if "--comparer" in flags:
        only = ({"p7"} if "--seul-p7" in flags else {"p8"} if "--seul-p8" in flags
                else {"l"} if "--seul-l" in flags else {"m"} if "--seul-m" in flags
                else {"o"} if "--seul-o" in flags else {"d"} if "--seul-d" in flags else None)
        return print(compare_files(*argv[1:3], explain="--expliquer-p6" in flags, pirates=pirates, only=only))
    seeds = int(argv[1]) if len(argv) > 1 else 400
    base = next((int(a.split("=", 1)[1]) for a in flags if a.startswith("--base=")), 20261213)
    if {"--reprise-l", "--reprise-m", "--reprise-o", "--reprise-d", "--reprise-embuscades", "--reprise-tous"} & flags:
        played = (o_rule_played if "--reprise-o" in flags else m_rule_played if "--reprise-m" in flags
                  else d_rule_played if "--reprise-d" in flags
                  else ambush_played if "--reprise-embuscades" in flags
                  else resolved_played if "--reprise-tous" in flags else l_rule_played)
        total = Counter()
        for name, profile in profiles:
            with _profile_scope(profile, before):
                found = Counter(why or "reprise_ok" for seed in range(seeds)
                                for why in restore_l(profile, seed, pirates=pirates, turns=turns, base_seed=base,
                                                     played=played))
            total.update(found)
            print(f"## {name} — " + ", ".join(f"{k}={v}" for k, v in sorted(found.items())))
        print("TOTAL " + ", ".join(f"{k}={v}" for k, v in sorted(total.items())))
        return
    if "--traces" in flags:
        import json
        traces = {}
        for name, profile in profiles:
            with _profile_scope(profile, before):
                traces[name] = [run_galaxy(profile, seed, pirates=pirates, turns=turns, base_seed=base)[0]
                                for seed in range(seeds)]
        json.dump(traces, sys.stdout)
        return
    for name, profile in profiles:
        with _profile_scope(profile, before):
            stats, opening, automatic, ordered = run_profile(profile, seeds, pirates=pirates, turns=turns,
                                                             base_seed=base)
        print(f"\n## {name} — {seeds} galaxies, {stats['tours']} tours tentés, {stats['resolu']} résolus, "
              f"lots refusés au dépôt {stats['lots_refuses']}/{stats['lots_refuses'] + stats['lots_acceptes']}")
        print(f"   ouverture refusée : {stats['ouverture']}/{seeds} ; automatiques après un tour : "
              f"{stats['automatique']} ; dus aux ordres : {stats['ordres']}/{stats['tours_avec_ordres']}")
        codes = sorted(set(opening) | set(automatic) | set(ordered),
                       key=lambda c: -(opening[c] + automatic[c] + ordered[c]))
        for code in codes:
            print(f"   {code:52s} ouverture={opening[code]:4d} auto={automatic[code]:4d} ordres={ordered[code]:4d}")


if __name__ == "__main__":
    main(sys.argv)
