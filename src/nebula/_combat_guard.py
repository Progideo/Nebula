"""Lot R2 du Robotron : refus au dépôt de ce que la base ne sait pas résoudre (NBL-D70).

La base `mines-conventions/1` refuse à la résolution, pour toutes les classes,
plusieurs situations de combat, de blocage et de capture qu'elle ne qualifie
pas. Dans `robotron-combat/1`, un lot accepté au dépôt ne doit pas les provoquer :
la garde refuse, pour chaque joueur, les ordres qui pourraient lever à la
résolution d'après ce que le joueur sait déjà (son rapport publié, ses propres
niveaux et ses propres ordres), au pire cas pour ce qu'il ignore (DEF et ATT des
autres joueurs, attitude et composition des flottes étrangères, cargaison).
Les refus que la base porte déjà sous un code précis (recherche au-delà du
plafond, quantités de MP, surpopulation d'une mine) gardent ce code au dépôt.

Ce que le joueur ne peut pas prévoir reste une limite de la base, mesurée par la
recette : ordres des autres joueurs (tirs concentrés de plusieurs joueurs, fuite
de la cible, transferts du poids 11, constructions de protections, déplacements)
et état des mondes qu'il n'observe pas ce tour.

Ce module ne lit jamais l'instantané : le dépôt lui passe le rapport publié du
joueur et sa seule fiche de joueur.
"""

from collections import Counter, defaultdict

from ._capture_turn import CaptureOutsideSlice
from ._combat_turn import _ATTACK, _DEFENCE, fire_may_deplete
from ._industry_turn import industry_cost
from .coloniser import (
    ALL_RESEARCH_ACTIONS, BUILD_ACTIONS, COMBAT_ACTIONS, EMIGRATIONS, FLEET_BUILD_TYPES, INDUSTRY_ACTIONS,
    POSTURES, VESSEL_TRANSFERS, WORLD_BUILD_TYPES, WORLD_PROBES, Action,
)
from .duel import NavalForce, resolve_exchange
from .industry_blockade import industry_blockade
from .knowledge import BlackHoleIntel, DetailedFleet
from .ordinary_capture import CaptureSite, OrbitFleet, classify_ordinary_capture
from .population import MAX_ARRIVAL_EXCESS, plan_capacity
from ._research_turn import _allocate
from .research import ResearchCredit, ResearchOutsideSlice, Technology, allocate_research, standard_terms

DEPLETION = "tir_destruction_complete_hors_tranche"
EMPTY_TARGET = "combat_flotte_vide_hors_tranche"
MIXED = "repartition_protections_mixtes_hors_tranche"
BLOCKADE = "blocage_industriel_variable_hors_tranche"
EMIGRATION = "emigration_et_blocage_hors_tranche"
BUDGET = "budget_sous_blocage_hors_tranche"
CAPTURE = "capture_en_orbite_hors_tranche"
TRANSIT = "interaction_en_trajet_hors_tranche"
UNSEEN = "arrivee_en_guerre_monde_non_observe_hors_tranche"
MINE_WORKFORCE = "main_d_oeuvre_miniere_hors_tranche"
# Codes de la base, repris tels quels : le refus du dépôt annonce celui de la résolution.
RESEARCH_CAP = "up_au_dela_du_plafond"
ALI_LEVEL = "niveau_ali_hors_tranche"
LOAD_QUANTITY = "quantite_chargement_mp_hors_tranche"
LOAD_CONFLICT = "conflit_chargement_mp_hors_tranche"
UNLOAD_QUANTITY = "quantite_dechargement_mp_hors_tranche"
MINE_CROWDING = "surpopulation_et_mine_hors_tranche"
CROWDING = "surpopulation_a_l_arrivee"


def _attack_level(me, orders) -> int:
    """ATT de l'auteur au plus haut ce tour : recherche ATT du lot comptée comme acquise (comme NBL-D63)."""
    terms = standard_terms(me.role, Technology.ATT)
    invested = sum(o.amount for o in orders if o.action is Action.RESEARCH_ATT and o.amount)
    try:
        return allocate_research(terms, ResearchCredit(me.att, getattr(me, "att_credit", 0)), invested).level
    except (ValueError, ResearchOutsideSlice):
        return terms.maximum


def _protection_loss(shooter: tuple[int, int], level: int, total: int, defence: int) -> int:
    """Pertes au mieux pour la cible : ses protections ont les caractéristiques d'un VC (III.5.1)."""
    vc, vt = shooter
    force = NavalForce(vc, vt, 0, _ATTACK[level], 100, 1)
    target = NavalForce(total, 0, 0, 0, _DEFENCE[defence], 1)
    return resolve_exchange(force, target, a_fires=True, b_fires=False).at_b.vc_lost


def combat_guard(published, me, orders) -> dict[str, tuple[str, ...]]:
    """Ordres refusés au dépôt, par code. `published` : rapport du tour précédent ; `me` : fiche de l'auteur."""
    view = published.knowledge
    player = view.player
    worlds = {w.id: w for w in view.worlds}

    def fresh(ident):
        w = worlds.get(ident)
        if w is None or isinstance(w, BlackHoleIntel) or w.seen_turn != view.turn:
            return None
        return w.details

    own = {f.id: f for f in view.own_fleets}
    foreign = defaultdict(list)  # monde -> [(id, propriétaire, VC au plus, taille publiée)]
    for f in published.foreign_fleets:
        total = f.vc + f.vt if isinstance(f, DetailedFleet) else f.total
        foreign[f.world].append((f.id, f.owner, f.vc if isinstance(f, DetailedFleet) else total, total))
    known_defence = {k.player: k.defence for k in published.known_military}
    refused = defaultdict(set)

    # Postures finales (poids 1), apports et retraits de vaisseaux des flottes propres (poids 2 à 11).
    peaceful = {f.id: bool(getattr(f, "peaceful", False)) for f in own.values()}
    for o in orders:
        if o.action in POSTURES and o.subject in own:
            peaceful[o.subject] = POSTURES[o.action]
    gained, lost = defaultdict(Counter), defaultdict(Counter)
    world_gain, world_loss = defaultdict(Counter), defaultdict(Counter)
    for o in orders:
        amount = o.amount or 0
        if o.action in FLEET_BUILD_TYPES and o.target in own:
            gained[o.target][FLEET_BUILD_TYPES[o.action]] += amount
        elif o.action in WORLD_BUILD_TYPES:
            world_gain[o.subject][WORLD_BUILD_TYPES[o.action]] += amount
        elif o.action is Action.PROBE_VC and o.subject in own:
            lost[o.subject]["vc"] += 1
        elif o.action in WORLD_PROBES:
            world_loss[o.subject][WORLD_PROBES[o.action]] += 1
        elif o.action in VESSEL_TRANSFERS:
            rule = VESSEL_TRANSFERS[o.action]
            if rule.source_world:
                world_loss[o.subject][rule.source_ship] += amount
            elif o.subject in own:
                lost[o.subject][rule.source_ship] += amount
            if rule.same_fleet:
                gained[o.subject][rule.destination_ship] += amount
            elif rule.destination_world:
                site = own[o.subject].world if o.subject in own else o.subject
                world_gain[site][rule.destination_ship] += amount
            elif o.target in own:
                gained[o.target][rule.destination_ship] += amount

    def size(f, ship):
        return max(0, getattr(f, ship) + gained[f.id][ship] - lost[f.id][ship])

    destination, steps = {}, {}
    for o in orders:
        if o.action is Action.MOVE and o.subject in own:
            destination[o.subject] = o.target
        elif o.action is Action.ROUTE and o.subject in own and o.path:
            destination[o.subject], steps[o.subject] = o.path[-1], tuple(o.path[:-1])
    emigrations = [o for o in orders if o.action in EMIGRATIONS]
    built_industries = Counter(o.subject for o in orders if o.action in INDUSTRY_ACTIONS for _ in range(o.amount or 0))
    protection_fire = defaultdict(list)
    for o in orders:
        if o.action is Action.FIRE_PROTECTIONS and o.subject in own:
            protection_fire[own[o.subject].world].append(o)

    def fleets_at(ident, *, final):
        """Flottes propres sur l'orbite : au départ, ou à l'étape de capture (départs et arrivées)."""
        here = [f for f in own.values() if f.world == ident and (not final or f.id not in destination)]
        if final:
            here += [own[k] for k, target in destination.items() if target == ident and own[k].world != ident]
        return here

    # -- Tirs de flotte (poids 14) : pire cas de destruction complète (D11, comme NBL-D63).
    level = _attack_level(me, orders)
    by_target = defaultdict(list)
    for o in orders:
        if o.action in COMBAT_ACTIONS and o.subject in own:
            by_target[o.target].append(o)
    sizes = {ident: (total, owner) for items in foreign.values() for ident, owner, _, total in items}
    for target, group in by_target.items():
        if target not in sizes:
            continue  # Déjà refusé par l'aperçu (cible inconnue ou hors orbite).
        total, owner = sizes[target]
        if not total:
            refused[EMPTY_TARGET].update(o.id for o in group)
            continue
        shooters = tuple((own[o.subject].vc + gained[o.subject]["vc"] + gained[o.subject]["vt"], own[o.subject].vt)
                         for o in group)
        if fire_may_deplete(shooters, level, total, known_defence.get(owner)):
            refused[DEPLETION].update(o.id for o in group)

    # -- Tirs sur protections : répartition mixte non qualifiée (R-J04 hors de la base).
    for ident, group in protection_fire.items():
        details = fresh(ident)
        if details is None or not (details.vi and details.vp):
            continue
        total = details.vi + details.vp
        for o in group:
            f = own[o.subject]
            shooter = (max(0, f.vc - lost[f.id]["vc"]), max(0, f.vt - lost[f.id]["vt"]))
            defence = known_defence.get(details.owner, len(_DEFENCE) - 1)
            if _protection_loss(shooter, me.att, total, defence) < total:
                refused[MIXED].add(o.id)

    # -- Blocage industriel (IV.7) : la base exige un relevé stable du poids 1 à la capture.
    emigrants_to = defaultdict(set)
    for o in emigrations:
        emigrants_to[o.target].add(o.id)

    def exposed(ident) -> bool:
        details = fresh(ident)
        if details is None:
            return False
        industries = details.industries + (built_industries[ident] if details.owner == player else 0)
        if not industries:
            return False
        owners = {details.owner} if details.owner is not None else (
            {player} if emigrants_to.get(ident) else set())
        for owner in owners:
            if any(o not in (None, owner) and vc for _, o, vc, _ in foreign.get(ident, ())):
                return True
            if owner != player and any(not peaceful[f.id] and f.vc + gained[f.id]["vc"]
                                       for f in fleets_at(ident, final=False) + fleets_at(ident, final=True)):
                return True
        return False

    def touches(o) -> set:
        """Mondes dont l'ordre change le relevé de blocage entre le poids 1 et la capture."""
        a = o.action
        if a in (Action.MOVE, Action.ROUTE):
            f = own.get(o.subject)
            return {f.world, destination[o.subject]} if f is not None and o.subject in destination else set()
        if a in COMBAT_ACTIONS or a is Action.FIRE_PROTECTIONS or a is Action.PROBE_VC:
            return {own[o.subject].world} if o.subject in own else set()
        if a in VESSEL_TRANSFERS:
            if VESSEL_TRANSFERS[a].source_world:
                return {o.subject}
            return {own[o.subject].world} if o.subject in own else set()
        if a in BUILD_ACTIONS or a in INDUSTRY_ACTIONS or a in WORLD_PROBES or a is Action.RAISE_POPULATION_CAP:
            return {o.subject}
        return set()

    exposure = {ident: exposed(ident) for ident in worlds}
    for o in orders:
        if o.action in EMIGRATIONS:
            if exposure.get(o.subject) or exposure.get(o.target):
                refused[EMIGRATION].add(o.id)
        elif any(exposure.get(ident) for ident in touches(o)):
            refused[BLOCKADE].add(o.id)
        elif o.action is Action.SET_WAR and o.subject in own:
            # Une flotte qui entre en guerre sur un monde industriel exposé sans protections le prend.
            ident = own[o.subject].world
            details = fresh(ident)
            if exposure.get(ident) and details is not None and not (details.vi or details.vp):
                refused[BLOCKADE].add(o.id)

    # -- Budget du poids 1 sous blocage : flottes étrangères supposées en guerre, en VC.
    expenses = defaultdict(list)
    for o in orders:
        if o.action in BUILD_ACTIONS or o.action in ALL_RESEARCH_ACTIONS or o.action in EMIGRATIONS:
            expenses[o.subject].append((o, o.amount or 0))
        elif o.action is Action.BUILD_INDUSTRY:
            expenses[o.subject].append((o, industry_cost(me.role, o.amount or 0, conversion=False)))
        elif o.action is Action.RAISE_POPULATION_CAP:
            details = fresh(o.subject)
            if details is not None:
                expenses[o.subject].append((o, plan_capacity(details.cap, o.amount or 0).production_units))
    for ident, items in expenses.items():
        details = fresh(ident)
        if details is None or details.owner != player or not foreign.get(ident):
            continue
        orbit = tuple(OrbitFleet(f.id, player, f.vc, f.vt, peaceful[f.id]) for f in fleets_at(ident, final=False))
        orbit += tuple(OrbitFleet(k, o, vc, 0, False) for k, o, vc, _ in foreign[ident] if o is not None)
        available = industry_blockade(player, details.industries, details.population, details.mp,
                                      details.vi, details.vp, orbit).available
        if sum(amount for _, amount in items) > available:
            refused[BUDGET].update(o.id for o, _ in items)

    # -- Recherche (poids 3) : la base lève au-delà du plafond d'une technologie (`up_au_dela_du_plafond`)
    #    et au-delà d'ALI 1 sans renseignements militaires (inactifs dans ce profil). Niveau et crédit
    #    viennent de la fiche de l'auteur, donnée propre et exacte.
    research = defaultdict(list)
    for o in orders:
        if o.action in ALL_RESEARCH_ACTIONS:
            research[ALL_RESEARCH_ACTIONS[o.action]].append(o)
    for technology, group in research.items():
        try:
            progress = _allocate(me, technology, sum(o.amount or 0 for o in group))
        except ResearchOutsideSlice:
            refused[RESEARCH_CAP].update(o.id for o in group)
        except (ValueError, AttributeError):
            continue  # Fiche ou montant invalides : refusés ailleurs.
        else:
            if technology is Technology.ALI and progress.level > 1:
                refused[ALI_LEVEL].update(o.id for o in group)

    # -- MP (poids 8 et 13) : la base lève sur une quantité explicite qu'elle ne peut pas transférer
    #    et sur des chargements qui dépassent ensemble le stock du monde. Stock au poids 13 au plus bas :
    #    MP publiées moins les dépenses du lot sur ce monde (constructions, recherche, plafond, émigration,
    #    industries au coût de la classe) ; les déchargements, qui ne font qu'ajouter, sont ignorés.
    #    Place au plus bas : VC et VT après sondages et transferts sortants, CAR de la fiche (avant recherche).
    loads = defaultdict(list)
    for o in orders:
        if o.action is Action.LOAD_MP and o.subject in own:
            loads[own[o.subject].world].append(o)
    probes = Counter(o.subject for o in orders if o.action is Action.PROBE_VC)
    for ident, group in loads.items():
        if len(group) > 1:
            refused[LOAD_CONFLICT].update(o.id for o in group)
            continue
        o = group[0]
        if o.amount is None:
            continue
        details = fresh(ident)
        f = own[o.subject]
        room = (max(0, f.vc - lost[f.id]["vc"]) + max(0, f.vt - lost[f.id]["vt"]) * me.car
                - getattr(f, "cargo_mp", 0))
        stock = None if details is None else details.mp - sum(amount for _, amount in expenses.get(ident, ()))
        if stock is None or o.amount > min(stock, room):
            refused[LOAD_QUANTITY].add(o.id)
    for o in orders:
        if o.action is Action.UNLOAD_MP and o.amount is not None and o.subject in own and probes[o.subject]:
            f = own[o.subject]
            # D10 : un sondage du poids 2 réduit la cargaison à la place restante.
            kept = min(f.cargo_mp, max(0, f.vc - probes[o.subject]) + f.vt * me.car)
            if o.amount > kept:
                refused[UNLOAD_QUANTITY].add(o.id)

    # -- Émigration vers un monde observé d'un autre joueur (poids 5) : l'aperçu ne le vérifie pas
    #    (place « à vérifier ») ; la base lève si les arrivants dépassent le plafond d'une mine, ou
    #    le plafond plus 10 d'un autre monde. Population publiée au plus haut (sans départ).
    arrivals = defaultdict(list)
    for o in emigrations:
        arrivals[o.target].append(o)
    for ident, group in arrivals.items():
        details = fresh(ident)
        if details is None or details.owner in (None, player):
            continue
        total = details.population + sum(o.amount or 0 for o in group)
        if details.mining_capacity and total > details.cap:
            refused[MINE_CROWDING].update(o.id for o in group)
        elif total > details.cap + MAX_ARRIVAL_EXCESS:
            refused[CROWDING].update(o.id for o in group)

    # -- Mine propre (mise au point) : la base ne sépare pas la main-d'œuvre de la mine de celle
    #    des industries (D13 hors de la base) ; elle refuse un tour où l'emploi du poids 3 à 6 ou
    #    l'émigration changerait l'une ou l'autre. Condition suffisante : industries, extraction
    #    maximale, ouvriers et migrants tiennent dans la population, sans compter la croissance.
    for ident, items in expenses.items():
        details = fresh(ident)
        if details is None or details.owner != player or not details.mining_capacity:
            continue
        workers = sum(amount for o, amount in items if o.action not in EMIGRATIONS)
        leaving = sum(amount for o, amount in items if o.action in EMIGRATIONS)
        arriving = sum(o.amount or 0 for o in emigrations if o.target == ident)
        need = details.industries + min(10, details.mining_capacity + 1) + workers + 2 * leaving + arriving
        if need > details.population:
            refused[MINE_WORKFORCE].update(o.id for o, _ in items)
    for o in emigrations:
        details = fresh(o.target)
        if (details is not None and details.owner == player and details.mining_capacity
                and o.target not in expenses):
            need = details.industries + min(10, details.mining_capacity + 1) + sum(
                e.amount or 0 for e in emigrations if e.target == o.target)
            if need > details.population:
                refused[MINE_WORKFORCE].add(o.id)

    # -- Capture (étape automatique) : enveloppes vides, mines disputées, monde industriel pris.
    touched = defaultdict(set)
    for o in orders:
        if o.action in (Action.MOVE, Action.ROUTE) or o.action in POSTURES or o.action is Action.FIRE_PROTECTIONS:
            for ident in touches(o) or ({own[o.subject].world} if o.subject in own else set()):
                touched[ident].add(o.id)
        elif o.action in EMIGRATIONS:
            touched[o.subject].add(o.id)
            touched[o.target].add(o.id)
        else:
            for ident in touches(o):
                touched[ident].add(o.id)
    for ident, ids in touched.items():
        details = fresh(ident)
        if details is None or ids <= set().union(set(), *refused.values()):
            continue
        population = details.population + sum(o.amount or 0 for o in emigrations if o.target == ident and o.amount)
        population -= sum(o.amount or 0 for o in emigrations if o.subject == ident and o.amount)
        vi = max(0, details.vi + world_gain[ident]["vi"] - world_loss[ident]["vi"])
        vp = max(0, details.vp + world_gain[ident]["vp"] - world_loss[ident]["vp"])
        protections = [(vi, vp)] + ([(0, 0)] if protection_fire.get(ident) else [])
        mine = bool(details.mining_capacity)
        # Poids 5 : des émigrants de l'auteur, seuls arrivants de son lot, prennent un monde neutre.
        owner = details.owner
        if owner is None and any(o.amount for o in emigrations if o.target == ident):
            owner = player
        own_orbit = tuple(OrbitFleet(f.id, player, size(f, "vc"), size(f, "vt"), peaceful[f.id])
                          for f in fleets_at(ident, final=True))
        risky = False
        for stance in (False, True):
            alien = tuple(OrbitFleet(k, o, 0 if o is None else total, 0, False if o is None else stance)
                          for k, o, _, total in foreign.get(ident, ()))
            for v_i, v_p in protections:
                try:
                    decision = classify_ordinary_capture(CaptureSite(owner, max(0, population), v_i, v_p),
                                                         tuple(sorted(own_orbit + alien, key=lambda f: f.id)))
                except CaptureOutsideSlice:
                    risky = True
                    break
                owners = {f.id: f.owner for f in own_orbit + alien}
                if (decision.world_owner != owner and (mine and decision.world_owner is None
                                                        or details.industries)
                        or any(e.owner is not None and e.owner != owners[e.id] for e in decision.empty_fleets)):
                    risky = True
                    break
            if risky:
                break
        if risky:
            refused[CAPTURE].update(ids)

    # -- Trajets (poids 14) : la base n'admet aucune interaction aux mondes traversés.
    for o in orders:
        if o.action is not Action.ROUTE or o.subject not in steps:
            continue
        for ident in steps[o.subject]:
            details = fresh(ident)
            if details is None:
                continue  # Monde non observé ce tour : information cachée.
            if (details.owner != player and (details.vi or details.vp)) or foreign.get(ident):
                refused[TRANSIT].add(o.id)
                break

    # -- Arrivée d'une flotte en guerre non vide (VC ou VT, armée au sens de VII.4) dans un monde que le joueur n'observe pas ce tour :
    #    elle y créerait un blocage (monde industriel d'un autre joueur, mine) ou une capture disputée
    #    que la base refuse. Une flotte en paix peut toujours explorer (NBL-D70).
    for o in orders:
        if o.action in (Action.MOVE, Action.ROUTE) and o.subject in destination:
            f = own[o.subject]
            if (not peaceful[f.id] and f.vc + f.vt + gained[f.id]["vc"] + gained[f.id]["vt"]
                    and fresh(destination[o.subject]) is None):
                refused[UNSEEN].add(o.id)

    return {code: tuple(sorted(ids)) for code, ids in sorted(refused.items()) if ids}
