"""Lot R2 du Robotron : refus au dépôt de ce que la base ne sait pas résoudre (NBL-D70).

La base `mines-conventions/1` refuse à la résolution, pour toutes les classes,
plusieurs situations de combat, de blocage, de capture, de population et de
trajet qu'elle ne qualifie pas. Dans `robotron-combat/1`, un lot accepté au
dépôt ne doit jamais, résolu seul, les provoquer, ni ce tour ni aux tours
suivants sans ordre : la garde refuse, pour chaque joueur, les ordres qui
pourraient lever d'après ce que le joueur sait déjà (son rapport publié, sa
propre fiche et ses propres ordres), au pire cas pour ce qu'il ignore (DEF et
ATT des autres joueurs, attitude et composition des flottes étrangères,
cargaison, tirage des pertes de surpopulation : un monde observé peut tomber à son
plafond à l'ouverture et redevenir neutre s'il se vide). Le contrôle de capture est
incrémental : sous une hypothèse où la base lève déjà sans le lot, le lot n'est pas
refusé pour cette hypothèse. Les refus que la base porte
déjà sous un code précis (recherche au-delà du plafond, DEP insuffisant, budget
de production, quantités de MP, surpopulation à l'arrivée, protections d'un
monde neutre, tir sur les protections d'un monde qui peut redevenir neutre) gardent ce
code au dépôt.

Ce que le joueur ne peut pas prévoir reste une limite de la base, mesurée par la
recette : ordres des autres joueurs (tirs concentrés de plusieurs joueurs, fuite
de la cible, transferts du poids 11, constructions de protections, déplacements)
et état des mondes qu'il n'observe pas ce tour.

Entrées : le rapport publié du joueur et sa fiche de joueur, tirée de
l'instantané par le dépôt ; la fiche ne porte que des données propres au joueur
(rôle, niveaux, crédits de recherche, CAR). La garde ne lit ni l'état des mondes
et des flottes de l'instantané, ni les rapports des autres joueurs. Un refus
fondé sur un crédit de recherche (`up_au_dela_du_plafond`, `dep_insuffisant`)
révèle au joueur une part de son propre crédit, non publié (NBL-D70).

Depuis R3 et R4, la garde couvre aussi les mondes robotisés (NBL-D76) et les
ordres de robots de `robotron-construction/1` (NBL-D81) : VC transformés comptés
dans la flotte, VI et VP transformés comme protections, « T x R I » comme
industries construites, population changée pour le blocage, la capture et la
main-d'œuvre minière. Depuis R5, elle couvre l'attaque de robots de
`robotron-attaque/1` (NBL-D88) : VC du poids 14 au plus bas, flotte vidée,
cargaison, blocage d'un monde industriel exposé et enveloppes en orbite du monde
attaqué, pour toute population du monde au poids 14. Depuis R6, elle couvre
l'émigration de robots de `robotron-emigration/1` (NBL-D95) : dépense du budget et
des MP, population changée au départ et au renfort (blocage, capture), et, vers
un monde neutre, aucune flotte étrangère publiée ni enveloppe propre en orbite. Depuis R7,
elle couvre la bombe de `robotron-bombe/1` (NBL-D102) : largage sur un monde où une enveloppe
vide et une flotte armée resteraient (capture d'un monde sans population) ; construction au
poids 15 avec moins de 25 VC connus, flotte vidée ou cargaison.

Depuis le lot P2 de la parité (NBL-D103), la base reprend le relevé du blocage IV.7 après chaque
phase : la garde ne refuse plus les ordres qui changent le relevé d'un monde exposé (arrivée,
départ, tir, construction, sondage, transfert, émigration, mise en guerre, attaque de robots, bombe).
Elle garde le budget du poids 1 sous blocage et le contrôle de capture.

Depuis le lot P3 (NBL-D105), la base applique à la capture les règles complètes (enveloppes selon D15,
protections du neutre, mine disputée neutralisée) là où elle refusait : le contrôle de capture ne signale
plus que le changement de camp d'un monde industriel, et l'attaque de robots, la bombe et l'émigration
de robots vers un monde neutre ne sont plus refusées au titre des enveloppes ou des flottes en orbite.

Depuis le lot G, « gardes relâchées » (NBL-D191 à NBL-D197), la garde ne refuse plus ce que la base résout depuis les
lots P1 à P8 : tir qui peut vider sa cible, tir sur une enveloppe publiée et répartition mixte des protections
(NBL-D191, règles complètes du combat de P8) ; dépense sous blocage, sauf si un autre ordre du lot dépend de ce
qu'elle produit (NBL-D193, budget du poids 1 de P7) ; départ d'une flotte vidée par son propre lot, comptée sur son
orbite (NBL-D194) ; prise ou neutralisation d'un monde industriel (NBL-D195) : le contrôle de capture ne signale plus
qu'une levée de la capture ; main-d'œuvre d'une mine humaine (NBL-D196) : seule une mine robotisée, ou touchée par
un ordre de robots du lot, reste contrôlée (invariant NBL-D76). Chaque relâchement a été mesuré par
`tests/gardes_mesure.py` (refus contournés, lot seul puis 3 tours sans ordre, aucune levée).
"""

from dataclasses import replace
from itertools import combinations
from collections import Counter, defaultdict

from ._capture_turn import CaptureOutsideSlice, classify_with_fallback
from ._combat_turn import _ATTACK, _DEFENCE, fire_may_deplete
from ._industry_turn import industry_cost
from . import coloniser as _engine
from .coloniser import (
    ALL_RESEARCH_ACTIONS, BUILD_ACTIONS, COMBAT_ACTIONS, CONDITIONAL_WORLD_FIRES, PROTECTION_FIRES, EMIGRATIONS, FLEET_BUILD_TYPES, INDUSTRY_ACTIONS,
    POSTURES, ROBOT_ACTIONS, ROBOT_TRANSFORMS, ROBOTRON_COMBAT_PROFILE, VESSEL_TRANSFERS, WORLD_BUILD_TYPES,
    WORLD_FIRE_ACTIONS, WORLD_PROBES, Action,
)
from .duel import NavalForce, resolve_exchange
from .industry_blockade import industry_blockade
from .knowledge import (BlackHoleIntel, DetailedFleet, _unload_pool, carried_people, humans_left_by_robots, robotized,
                        shield_transit_tolerated, transit_fleet_armed)
from .ordinary_capture import CaptureSite, OrbitFleet
from .population import MAX_ARRIVAL_EXCESS, plan_capacity
from ._research_turn import _allocate
from .research import ResearchCredit, ResearchOutsideSlice, Technology, allocate_research, standard_terms

DEPLETION = "tir_destruction_complete_hors_tranche"
EMPTY_TARGET = "combat_flotte_vide_hors_tranche"
MIXED = "repartition_protections_mixtes_hors_tranche"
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
DEP_SHORT = "dep_insuffisant"
OVERCROWDED_BUDGET = "budget_de_production_insuffisant"
EMPTIED_MOVE = "deplacement_flotte_videe_hors_tranche"
NEUTRAL_PROTECTION = "protection_de_monde_neutre_hors_tranche"
PROTECTION_FIRE = "tir_protections_ou_orbite_invalide"
# Refus sans objet dans `complet/1` : la résolution y traite ces cas (NBL-D346 à NBL-D351), et un ordre qui tomberait
# malgré tout sur un cas non prévu reste seul sans effet (NBL-D339).
RESOLVED_IN_COMPLETE = frozenset((
    TRANSIT, UNSEEN, MINE_WORKFORCE, MINE_CROWDING, PROTECTION_FIRE, NEUTRAL_PROTECTION,  # NBL-D392 pour le dernier.
    "attaque_robots_flotte_videe_hors_tranche", "attaque_robots_cargaison_hors_tranche",
    "bombe_flotte_videe_hors_tranche", "bombe_cargaison_hors_tranche",
))


def _openings(details) -> list[tuple[int, object]]:
    """Population et propriétaire d'un monde observé après l'ouverture : publiés, et au pire cas.

    Les pertes de surpopulation sont tirées au sort : au pire, tout l'excédent meurt et la
    population tombe au plafond ; un monde sans population redevient neutre (VII.4), même protégé.
    """
    cases = [(details.population, details.owner)]
    low = _lowest(details)
    if low < details.population:
        cases.append((low, details.owner if low else None))
    return cases


def _lowest(details) -> int:
    """Population au plus bas après l'ouverture : le plafond au pire, sauf pour des robots.

    Lot R3 (NBL-D76) : les robots ne meurent pas de surpopulation ; un monde robotisé garde sa
    population publiée, même au-delà de son plafond.
    """
    return details.population if robotized(details) else min(details.population, details.cap)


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


def budget_dependents_narrowed() -> bool:
    """Lot Q, bloc E (Q31, NBL-D261) : critère de dépendance resserré (`parite_fuzz.before_e` le rend faux)."""
    return True


def _budget_dependents(ident, items, orders, own) -> bool:
    """Lot G (NBL-D193) : un ordre du lot peut dépendre d'une dépense que le poids 1 refuserait sous blocage.

    Depuis P7 (NBL-D160), la base refuse d'un motif d'issue les dépenses que le budget du poids 1 ne couvre plus, sans
    lever ; mais un ordre qui consomme ce qu'elles produisent (conversion ou transfert des VI et VP construits,
    transformation des robots construits, ordre d'une flotte qui reçoit des VC ou VT, trajet après une recherche DEP,
    émigration) lèverait (`vi_de_conversion_insuffisants`, `monde_vide_apres_transformation_hors_tranche`). Pire cas :
    tout autre ordre sur ce monde, sur une flotte de son orbite ou sur une flotte qu'une dépense renforce, et toute
    émigration ou recherche payée par ce monde, gardent le refus `budget_sous_blocage_hors_tranche`.
    """
    spent = {o.id for o, _ in items}
    if any(o.action in EMIGRATIONS or o.action is Action.EMIGRATE_ROBOTS or o.action in ALL_RESEARCH_ACTIONS
           for o, _ in items):
        return True
    if not budget_dependents_narrowed():
        fleets = {o.target for o, _ in items if o.target in own} | {k for k, f in own.items() if f.world == ident}
        for o in orders:
            if o.id in spent:
                continue
            if o.subject == ident or o.target == ident or o.subject in fleets or o.target in fleets:
                return True
        return False
    # Lot Q, bloc E (Q31, NBL-D261) : seuls dépendent d'une dépense refusée au poids 1 les ordres qui consomment ce
    # qu'elle produit ou ce qu'elle rend possible : ordres sur le monde lui-même (conversion des VI, transferts et
    # sondages de ses VI et VP, robots), arrivées sur ce monde (plafond relevé), et tout ordre sur une flotte qu'une
    # dépense renforce ou qui y reçoit des vaisseaux. Les ordres des autres flottes de l'orbite (posture, tir,
    # déplacement, MP) ne lisent ni les VI, VP, robots ou industries construits, ni les VC et VT des flottes
    # renforcées : ils ne dépendent plus de la dépense.
    reinforced = {o.target for o, _ in items if o.target in own}
    for o in orders:
        if o.id in spent:
            continue
        if o.subject == ident or o.target == ident or o.subject in reinforced or o.target in reinforced:
            return True
    return False


def loads_share_stock(group, stock, rooms) -> bool:
    """Lot Q, bloc E (Q27, NBL-D260) : plusieurs chargements de MP du lot sur un même monde, sans partage
    (`plan_mp` lève `conflit_chargement_mp_hors_tranche` si leur total dépasse le stock du poids 13).

    Sous-cas sûr : quantités toutes explicites et positives, chacune dans la place au plus bas de sa flotte (`rooms`),
    et leur total dans le stock au plus bas du monde (`stock` : MP publiées moins toutes les dépenses du lot sur ce
    monde ; une dépense refusée au poids 1 ne fait qu'en laisser plus). Un ordre sans quantité prend tout ce qu'il
    peut : refusé comme avant."""
    if stock is None:
        return False
    amounts = [o.amount for o in group]
    if any(type(a) is not int or a <= 0 for a in amounts):
        return False
    return sum(amounts) <= stock and all(o.amount <= rooms[o.id] for o in group)


def bomb_build_idle(fleet, gained) -> bool:
    """Lot Q, bloc E (Q30, NBL-D258) : construction de bombe certaine d'échouer au poids 15, sans levée.

    VC au plus haut : publiés, plus tous les VC que le lot apporte à la flotte (constructions et transformations du
    poids 3, transferts et transformations du poids 11), sans retirer sondages, transferts sortants, attaque de robots
    ni pertes au combat. En dessous de 25, `_build_bombs` refuse d'un motif d'issue (`vc_insuffisants_au_poids_15`) ;
    les levées de la flotte vidée et de la cargaison ne peuvent pas jouer."""
    return fleet.vc + gained[fleet.id]["vc"] < 25


def combat_guard(published, me, orders, profile=ROBOTRON_COMBAT_PROFILE) -> dict[str, tuple[str, ...]]:
    """Ordres refusés au dépôt, par code. `published` : rapport du tour précédent ; `me` : fiche de l'auteur.

    `profile` : profil de la partie ; il fixe les règles de la base que la garde suit : capture complète
    (NBL-D105, et NBL-D194, NBL-D195 du lot G), combat complet (NBL-D191) et budget du poids 1 (NBL-D193).
    """
    # NBL-D105 (lot P3) : la base tranche par les règles complètes de capture un monde qu'elle refusait
    # (enveloppes selon D15, protections du neutre, mine disputée neutralisée). Lu au moment de l'appel.
    fallback = _engine.capture_fallback_supported(profile)
    # Lot G (NBL-D191) : depuis P8 (NBL-D163 à NBL-D168), la base résout au poids 14 la destruction complète, le tir
    # sur une flotte vide et la répartition mixte des protections ; la garde ne les refuse plus.
    combat_fallback = _engine.combat_fallback_supported(profile)
    # Lot G (NBL-D193) : depuis P7 (NBL-D160), la base exécute par poids les dépenses que le budget du poids 1 couvre
    # encore et refuse les autres d'un motif d'issue ; la garde ne refuse plus le budget sous blocage.
    hidden_budget = _engine.hidden_budget_supported(profile)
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
        elif o.action in ROBOT_TRANSFORMS and o.action is not Action.ROBOTS_TO_INDUSTRY:
            # Lot R4 : x robots donnent x/2 VC à une flotte propre, ou x/2 VI ou VP au monde, au poids 3.
            ship, divisor = ROBOT_TRANSFORMS[o.action]
            if o.action is Action.ROBOTS_TO_VC:
                if o.target in own:
                    gained[o.target]["vc"] += amount // divisor
            else:
                world_gain[o.subject][ship] += amount // divisor
        elif o.action is Action.PROBE_VC and o.subject in own:
            lost[o.subject]["vc"] += 1
        elif o.action is Action.CONVERT_VI_TO_INDUSTRY:
            # Poids 7 : la conversion consomme des VI du monde (coût de la classe). Avant NBL-D103, le refus
            # du blocage variable couvrait le monde exposé ; la capture doit désormais compter ces VI perdus.
            try:
                world_loss[o.subject]["vi"] += industry_cost(me.role, amount, conversion=True)
            except (ValueError, TypeError):
                pass  # Montant invalide : refusé par l'aperçu.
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

    # Flotte vidée par son propre lot (sondages du poids 2, transferts du poids 11) : au poids 14,
    # la base la laisse sur son orbite comme enveloppe vide, même si elle a un ordre de départ.
    # La flotte est comptée sur place (capture, blocage) ; hors de la capture complète, le départ est refusé.
    empty = {k for k, f in own.items() if not size(f, "vc") + size(f, "vt")}
    emptied = {k for k in empty if gained[k] or lost[k]}
    destination, steps = {}, {}
    for o in orders:
        if o.action in (Action.MOVE, Action.ROUTE) and o.subject in emptied and not fallback:
            refused[EMPTIED_MOVE].add(o.id)
        elif o.action in (Action.MOVE, Action.ROUTE) and o.subject in empty:
            # Déjà vide, ou vidée par le lot : la base la laisse sur son orbite (`flotte_vide`), sans levée. Lot G
            # (NBL-D194) : la flotte vidée par son propre lot n'est plus refusée ; elle reste comptée sur place.
            continue
        elif o.action is Action.MOVE and o.subject in own:
            destination[o.subject] = o.target
        elif o.action is Action.ROUTE and o.subject in own and o.path:
            destination[o.subject], steps[o.subject] = o.path[-1], tuple(o.path[:-1])
    emigrations = [o for o in orders if o.action in EMIGRATIONS]
    # Lot C4 (NBL-D126) : non-convertis déchargés au poids 5 par les flottes propres, par monde d'orbite. Sur un
    # monde neutre sans population à ce poids, ils prennent le monde comme des émigrés ; ailleurs (monde propre,
    # monde d'autrui, monde neutre peuplé), la possession ne change pas.
    # NBL-D396 : dans `complet/1`, les convertis aussi.
    landings = ((Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS)
                if _engine.complete_supported(profile) else (Action.UNLOAD_POPULATION,))
    landing = Counter()
    if _engine.population_capture_supported(profile):
        for o in orders:
            if o.action in landings and o.subject in own:
                f = own[o.subject]
                landing[f.world] += _unload_pool(o.action, f) if o.amount is None else (o.amount or 0)
    # Lot R6 : robots émigrés au poids 5 (l'aperçu n'admet qu'un monde robotisé propre ou neutre à l'arrivée).
    robot_emigrations = [o for o in orders if o.action is Action.EMIGRATE_ROBOTS and isinstance(o.amount, int)]
    robots_out, robots_in = Counter(), Counter()
    for o in robot_emigrations:
        robots_out[o.subject] += o.amount
        details = fresh(o.target)
        if details is not None and details.owner == player:
            robots_in[o.target] += o.amount
    built_industries = Counter(o.subject for o in orders if o.action in INDUSTRY_ACTIONS for _ in range(o.amount or 0))
    # Lot R4 : robots construits (arrivés au poids 5) et transformés (poids 3 et 6), par monde ;
    # « M_m T x R I » donne x/12 industries.
    built_robots, spent_robots = Counter(), Counter()
    for o in orders:
        if o.action is Action.BUILD_ROBOTS:
            built_robots[o.subject] += o.amount or 0
        elif o.action in ROBOT_TRANSFORMS:
            spent_robots[o.subject] += o.amount or 0
            if o.action is Action.ROBOTS_TO_INDUSTRY:
                built_industries[o.subject] += (o.amount or 0) // 12
    protection_fire = defaultdict(list)
    # Lot R9 (NBL-D152) : mondes d'orbite des tirs du lot sur les populations ou les industries, par cible.
    world_fire = defaultdict(set)
    for o in orders:
        if o.action in PROTECTION_FIRES and o.subject in own:
            protection_fire[own[o.subject].world].append(o)
        elif o.action in WORLD_FIRE_ACTIONS and o.subject in own:
            world_fire[own[o.subject].world].add(CONDITIONAL_WORLD_FIRES.get(o.action, o.action))

    def fleets_at(ident, *, final):
        """Flottes propres sur l'orbite : au départ, ou à l'étape de capture (départs et arrivées)."""
        # Un trajet qui revient à son monde de départ (A→B→A) y laisse la flotte à la capture.
        here = [f for f in own.values()
                if f.world == ident and (not final or destination.get(f.id, ident) == ident)]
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
        if combat_fallback:
            continue  # NBL-D191 : destruction complète (NBL-D163) et cible vide (NBL-D164) résolues par la base.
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
        if details is not None and any(owner is None for _, owner in _openings(details)):
            # Monde d'autrui de plafond insuffisant : l'ouverture peut le vider et le rendre neutre ;
            # la base refuse alors le tir sur ses protections (`tir_protections_ou_orbite_invalide`).
            refused[PROTECTION_FIRE].update(o.id for o in group)
            continue
        if details is None or combat_fallback:
            continue  # NBL-D191 : répartition D12 des protections mixtes résolue par la base (NBL-D163).
        # NBL-D155 : les VI et VP que le lot verse à ce monde (poids 3 à 11) précèdent le tir du poids 14.
        vi = max(0, details.vi + world_gain[ident]["vi"] - world_loss[ident]["vi"])
        vp = max(0, details.vp + world_gain[ident]["vp"] - world_loss[ident]["vp"])
        if not (vi and vp):
            continue
        total = vi + vp
        for o in group:
            f = own[o.subject]
            shooter = (max(0, f.vc - lost[f.id]["vc"]), max(0, f.vt - lost[f.id]["vt"]))
            defence = known_defence.get(details.owner, len(_DEFENCE) - 1)
            if _protection_loss(shooter, me.att, total, defence) < total:
                refused[MIXED].add(o.id)

    # -- Blocage industriel (IV.7) : depuis NBL-D103 (lot P2), la base reprend le relevé après chaque
    #    phase pour l'activité de la mise au point et garde le budget du poids 1 ; un ordre qui change
    #    l'orbite, la défense ou la population d'un monde exposé n'est plus refusé
    #    (`blocage_industriel_variable_hors_tranche`, `emigration_et_blocage_hors_tranche`). Depuis
    #    NBL-D55 (lot P1), une mine assiégée est relevée comme un monde ordinaire et la capture reprend
    #    le relevé : une mise en guerre n'est plus refusée (`blocage_industriel_minier_hors_tranche`).
    #    Restent le budget du poids 1 (ci-dessous) et la capture (plus loin).
    def touches(o) -> set:
        """Mondes dont l'ordre change l'orbite, les protections ou la population avant la capture."""
        a = o.action
        if a in (Action.MOVE, Action.ROUTE):
            f = own.get(o.subject)
            return {f.world, destination[o.subject]} if f is not None and o.subject in destination else set()
        if a in COMBAT_ACTIONS or a in PROTECTION_FIRES or a in WORLD_FIRE_ACTIONS or a is Action.PROBE_VC:
            return {own[o.subject].world} if o.subject in own else set()
        if a in VESSEL_TRANSFERS:
            if VESSEL_TRANSFERS[a].source_world:
                return {o.subject}
            return {own[o.subject].world} if o.subject in own else set()
        if (a in BUILD_ACTIONS or a in INDUSTRY_ACTIONS or a in WORLD_PROBES or a is Action.RAISE_POPULATION_CAP
                or a in ROBOT_ACTIONS):
            # Lot R4 : construire ou transformer des robots change la population (et les VI, VP, industries).
            return {o.subject}
        return set()

    # -- Budget du poids 1 sous blocage : flottes étrangères supposées en guerre, en VC.
    expenses = defaultdict(list)
    for o in orders:
        if (o.action in BUILD_ACTIONS or o.action in ALL_RESEARCH_ACTIONS or o.action in EMIGRATIONS
                or o.action in (Action.BUILD_ROBOTS, Action.EMIGRATE_ROBOTS, Action.SPY)):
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
        if hidden_budget and not _budget_dependents(ident, items, orders, own):
            continue
        orbit = tuple(OrbitFleet(f.id, player, f.vc, f.vt, peaceful[f.id]) for f in fleets_at(ident, final=False))
        orbit += tuple(OrbitFleet(k, o, vc, 0, False) for k, o, vc, _ in foreign[ident] if o is not None)
        available = industry_blockade(player, details.industries, _lowest(details),
                                      details.mp, details.vi, details.vp, orbit).available
        if sum(amount for _, amount in items) > available:
            refused[BUDGET].update(o.id for o, _ in items)

    # -- Budget du poids 1 d'un monde propre en surpopulation : les pertes d'ouverture sont tirées
    #    au sort ; au pire, tout l'excédent meurt et la population tombe au plafond. La base lève
    #    (`budget_de_production_insuffisant`) si les dépenses dépassent le budget de ce pire cas.
    for ident, items in expenses.items():
        details = fresh(ident)
        if (details is None or details.owner != player or details.population <= details.cap
                or robotized(details)):
            continue
        guaranteed = min(details.industries, details.cap, details.mp)
        active = getattr(details, "active", None)
        if details.mining_capacity and active is not None:
            guaranteed = min(guaranteed, active)
        if sum(amount for _, amount in items) > guaranteed:
            refused[OVERCROWDED_BUDGET].update(o.id for o, _ in items)

    # -- Transfert vers les protections du monde d'orbite (poids 11) : la base lève
    #    (`protection_de_monde_neutre_hors_tranche`) si le monde est neutre à ce poids. Un monde propre
    #    de plafond nul peut perdre toute sa population à l'ouverture et redevenir neutre ; seuls les
    #    émigrants du lot qui y arrivent le gardent au pire cas. Un monde neutre vu au tour (un monde bombé
    #    l'est toujours), ou d'autrui et qui peut redevenir neutre à l'ouverture, le reste au poids 11 sauf
    #    si des émigrants du lot le prennent au poids 5 (NBL-D102 ; défaut antérieur à R7, corrigé sur place).
    for o in orders:
        rule = VESSEL_TRANSFERS.get(o.action)
        if rule is None or not rule.destination_world or rule.source_world or o.subject not in own:
            continue
        ident = own[o.subject].world
        details = fresh(ident)
        if details is None:
            continue
        # Lot C4 : un déchargement prend le monde s'il est neutre et vide dans chaque cas d'ouverture où il est
        # neutre ; un monde neutre peuplé refuse le déchargement et reste neutre.
        settled = landing[ident] > 0 and all(not population for population, owner in _openings(details)
                                              if owner is None)
        if details.owner != player:
            if (any(owner is None for _, owner in _openings(details))
                    and not any((e.amount or 0) > 0 for e in emigrations if e.target == ident) and not settled):
                refused[NEUTRAL_PROTECTION].add(o.id)
            continue
        kept = (_lowest(details)
                - sum(e.amount or 0 for e in emigrations if e.subject == ident)
                + sum(e.amount or 0 for e in emigrations if e.target == ident)
                + landing[ident])
        if kept <= 0:
            refused[NEUTRAL_PROTECTION].add(o.id)

    # -- Conversion de VI en industrie : sur un monde propre que l'ouverture
    #    peut vider (plafond insuffisant), la base lève `industrie_monde_non_possede` (ou
    #    `capture_et_industrie_hors_tranche` si des émigrants du lot le reprennent au poids 5).
    #    Les arrivées ne comptent pas : la base lève aussi dans ce cas.
    for o in orders:
        if o.action is not Action.CONVERT_VI_TO_INDUSTRY:
            continue
        details = fresh(o.subject)
        if details is None or details.owner != player:
            continue
        if _lowest(details) - sum(e.amount or 0 for e in emigrations if e.subject == o.subject) <= 0:
            refused["industrie_monde_non_possede"].add(o.id)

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
            if technology is Technology.ALI and progress.level > 1 and not _engine.ali_intelligence_supported(profile):
                refused[ALI_LEVEL].update(o.id for o in group)

    # -- Trajets (poids 14) : la base vérifie le DEP après la recherche du poids 3. DEP au plus haut
    #    ce tour : niveau et crédit de la fiche, plus la recherche DEP du lot.
    try:
        dep = _allocate(me, Technology.DEP, sum(o.amount or 0 for o in research.get(Technology.DEP, ()))).level
    except (ResearchOutsideSlice, ValueError, AttributeError):
        dep = me.dep
    for o in orders:
        if o.action is Action.ROUTE and o.subject in own and len(o.path or ()) > dep:
            refused[DEP_SHORT].add(o.id)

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
    meva = Counter()
    if _engine.complete_supported(profile):
        # Lot S1-c (NBL-D295) : dans `complet/1`, les VC des MEVA du lot (poids 12) quittent la flotte avant le
        # chargement du poids 13.
        for o in orders:
            if o.action is Action.MEVA and o.subject in own and type(o.amount) is int and o.amount > 0:
                meva[o.subject] += o.amount

    def load_room(f):
        # Lot C1 (NBL-D109) : les non-convertis transportés occupent aussi la place. Limite connue : ceux que
        # le lot décharge au poids 5 restent comptés (refus par excès de prudence). Le déchargement peut
        # échouer (monde perdu à l'ouverture, `possession_au_poids_5_requise`) et laisser la cargaison à
        # bord ; les retirer pourrait accepter un chargement que la résolution lève (NBL-D70).
        return (max(0, f.vc - lost[f.id]["vc"] - meva[f.id]) + max(0, f.vt - lost[f.id]["vt"]) * me.car
                - getattr(f, "cargo_mp", 0) - carried_people(f))

    shared_stock = _engine.complete_supported(profile)
    for ident, group in loads.items():
        details = fresh(ident)
        stock = None if details is None else details.mp - sum(amount for _, amount in expenses.get(ident, ()))
        if shared_stock:
            # Lot S1-c (NBL-D300, relâchement NBL-D250) : dans `complet/1`, le poids 13 partage le stock entre les
            # chargements (`allocate`, Q27) au lieu de lever `conflit_chargement_mp_hors_tranche` ; seule une quantité
            # explicite au-delà de la place de la flotte lève (`quantite_chargement_mp_hors_tranche`). La place au
            # plus bas suffit donc, quel que soit le stock du monde et le nombre de chargements.
            for o in group:
                if o.amount is not None and o.amount > load_room(own[o.subject]):
                    refused[LOAD_QUANTITY].add(o.id)
            continue
        if len(group) > 1:
            if not loads_share_stock(group, stock, {o.id: load_room(own[o.subject]) for o in group}):
                refused[LOAD_CONFLICT].update(o.id for o in group)
            continue
        o = group[0]
        if o.amount is None:
            continue
        if stock is None or o.amount > min(stock, load_room(own[o.subject])):
            refused[LOAD_QUANTITY].add(o.id)
    for o in orders:
        if o.action is Action.UNLOAD_MP and o.amount is not None and o.subject in own and probes[o.subject]:
            f = own[o.subject]
            # D10 : un sondage du poids 2 réduit la cargaison à la place restante.
            kept = min(f.cargo_mp, max(0, f.vc - probes[o.subject]) + f.vt * me.car)
            if o.amount > kept:
                refused[UNLOAD_QUANTITY].add(o.id)

    # -- Émigration vers un monde observé (poids 5) : l'aperçu n'en confirme pas toujours la place
    #    (`place_a_verifier_au_poids_5`) ; la base lève si les arrivants dépassent le plafond d'une
    #    mine, ou le plafond plus 10 d'un autre monde. Population au plus haut : publiée, sans perte
    #    d'ouverture (aucun excédentaire ne meurt au pire) ni départ d'un autre joueur, moins les
    #    départs du lot et avec l'agrandissement du lot sur un monde propre.
    arrivals = defaultdict(list)
    for o in emigrations:
        arrivals[o.target].append(o)
    for o in orders:
        if o.action in landings and o.subject in own:
            # Lot C1 (NBL-D110) : les non-convertis déchargés au poids 5 comptent comme des émigrés.
            f = own[o.subject]
            arrivals[f.world].append(replace(o, amount=_unload_pool(o.action, f) if o.amount is None else o.amount))
    raised = Counter()
    for o in orders:
        if o.action is Action.RAISE_POPULATION_CAP:
            raised[o.subject] += o.amount or 0
    for ident, group in arrivals.items():
        details = fresh(ident)
        if details is None:
            continue
        owned = details.owner == player
        total = details.population + sum(o.amount or 0 for o in group)
        if details.owner is None and _engine.population_capture_supported(profile):
            # Lot C4 (NBL-D129) : sur un monde neutre, les déchargés n'arrivent que si l'ouverture l'a vidé
            # (sinon refus motivé `dechargement_sur_monde_neutre_peuple`) : jamais avec ses habitants.
            unloaded = sum(o.amount or 0 for o in group if o.action in landings)
            migrants = total - details.population - unloaded
            total = details.population + migrants if _lowest(details) else max(
                details.population, unloaded) + migrants
        if owned:
            total -= sum(o.amount or 0 for o in emigrations if o.subject == ident)
        if _engine.complete_supported(profile) and robotized(details):  # NBL-D401
            total = humans_left_by_robots(details, ident, sum(o.amount or 0 for o in group), orders)
        cap = details.cap + (raised[ident] if owned else 0)
        if _engine.complete_supported(profile):
            continue  # NBL-D461
        if details.mining_capacity and total > cap:
            refused[MINE_CROWDING].update(o.id for o in group)
        elif total > cap + MAX_ARRIVAL_EXCESS:
            refused[CROWDING].update(o.id for o in group)

    # -- Mine propre (mise au point) : avant NBL-D89, la base ne séparait pas la main-d'œuvre de la
    #    mine de celle des industries et refusait un tour où l'emploi du poids 3 à 6 ou l'émigration
    #    changerait l'une ou l'autre. Depuis, elle applique D13 ; cette garde reste, par prudence.
    #    Condition suffisante : industries, extraction maximale, ouvriers et migrants tiennent dans
    #    la population, sans compter la croissance. Les industries construites ou transformées par
    #    le lot comptent dès ce tour : sans elles, avant NBL-D89, le tour suivant sans ordre levait
    #    (`industrie_et_main_d_oeuvre_miniere_hors_tranche`).
    mines = {o.subject for o in orders if o.action in INDUSTRY_ACTIONS or o.action in ROBOT_ACTIONS} | set(
        expenses) | {o.target for o in emigrations}
    # Lot G (NBL-D196) : depuis P4 et P5 (NBL-D89, NBL-D106), la base applique D13 à toute mine humaine ; seule une
    # mine robotisée (ou qu'un ordre de robots du lot touche) garde l'invariant NBL-D76 de l'instantané, que la base
    # vérifie (`mine_robotisee_main_d_oeuvre_hors_tranche`).
    robot_touched = {o.subject for o in orders if o.action in ROBOT_ACTIONS} | {o.target for o in robot_emigrations}
    for ident in sorted(mines):
        details = fresh(ident)
        if (details is None or details.owner != player or not details.mining_capacity
                or not (robotized(details) or ident in robot_touched)):
            continue
        items = expenses.get(ident, ())
        workers = sum(amount for o, amount in items if o.action not in EMIGRATIONS)
        leaving = sum(amount for o, amount in items if o.action in EMIGRATIONS)
        incoming = [o for o in emigrations if o.target == ident]
        arriving = sum(o.amount or 0 for o in incoming)
        need = (details.industries + built_industries[ident] + min(10, details.mining_capacity + 1)
                + workers + 2 * leaving + arriving)
        # Lot R4 (NBL-D79) : les robots transformés quittent la mine ce tour ; les robots construits,
        # comptés comme émigrés, n'y travaillent qu'au tour suivant.
        short = need > details.population - spent_robots[ident]
        if robotized(details) and details.industries + built_industries[ident]:
            # Lot R3 (NBL-D76) : des robots ne croissent pas ; aux tours suivants sans ordre, la capacité
            # peut monter jusqu'à 10. Invariant de l'instantané, que le lot doit préserver (robots
            # construits compris, lot R4).
            short = short or (details.industries + built_industries[ident] + 10
                              > details.population - spent_robots[ident] + built_robots[ident])
        if short:
            refused[MINE_WORKFORCE].update(o.id for o, _ in items)
            refused[MINE_WORKFORCE].update(o.id for o in incoming)
            refused[MINE_WORKFORCE].update(o.id for o in orders
                                           if (o.action in INDUSTRY_ACTIONS or o.action in ROBOT_ACTIONS)
                                           and o.subject == ident)
    # Lot G (NBL-D196) : l'émigration humaine vers une mine neutre industrielle ou vers la mine d'un autre joueur
    # n'est plus refusée (`main_d_oeuvre_miniere_hors_tranche`) : la base applique D13 à la mise au point.

    # -- Capture (étape automatique) : enveloppes vides, mines disputées, monde industriel pris.
    touched = defaultdict(set)
    for o in orders:
        if o.action in (Action.MOVE, Action.ROUTE) or o.action in POSTURES or o.action in PROTECTION_FIRES:
            for ident in touches(o) or ({own[o.subject].world} if o.subject in own else set()):
                touched[ident].add(o.id)
        elif o.action in EMIGRATIONS:
            touched[o.subject].add(o.id)
            touched[o.target].add(o.id)
        elif o.action is Action.EMIGRATE_ROBOTS:
            # Lot R6 : population changée au départ et sur un monde robotisé propre ; un monde neutre d'arrivée
            # a sa propre règle ci-dessous.
            touched[o.subject].add(o.id)
            if o.target in robots_in:
                touched[o.target].add(o.id)
        elif o.action in landings and o.subject in own and landing[own[o.subject].world]:
            # Lot C4 : population et possession changées au poids 5 sur un monde neutre sans population.
            touched[own[o.subject].world].add(o.id)
        else:
            for ident in touches(o):
                touched[ident].add(o.id)

    def capture(site, fleets, owner, industrial, mine, robots=False, fallback=fallback):
        """(levée, issue, signalée) : la base lève à la capture ; issue (possession avant et après,
        enveloppes) ; signalée : la possession d'un monde industriel ou minier, ou une enveloppe, change de camp.

        Lot R3 (NBL-D76) : un monde robotisé n'est ni pris ni neutralisé (comme un monde entièrement converti,
        NBL-D48) ; ses enveloppes suivent D15, qui peut les attribuer ou les rendre neutres.

        Depuis le lot P3 (NBL-D105), la base tranche les enveloppes et la mine disputée qu'elle refusait :
        seul le changement de camp d'un monde industriel reste signalé.
        """
        try:
            decision, _ = classify_with_fallback(site, tuple(sorted(fleets, key=lambda f: f.id)),
                                                 complete_envelopes=robots, fallback=fallback)
        except CaptureOutsideSlice:
            return True, None, True
        if robots:
            decision = replace(decision, world_owner=owner)
        owners = {f.id: f.owner for f in fleets}
        if fallback:
            # Lot G (NBL-D195) : depuis P1 et P2 (NBL-D55, NBL-D103), la base résout le changement de camp d'un monde
            # industriel (relevé IV.7 repris, mine relevée comme un monde ordinaire) : seule une levée compte.
            flagged = False
        else:
            flagged = (decision.world_owner != owner and (mine and decision.world_owner is None or industrial)
                       or any((robots or e.owner is not None) and e.owner != owners[e.id]
                              for e in decision.empty_fleets))
        outcome = (owner, decision.world_owner, tuple((e.id, e.owner) for e in decision.empty_fleets))
        return False, outcome, flagged

    for ident, ids in touched.items():
        details = fresh(ident)
        if details is None or ids <= set().union(set(), *refused.values()):
            continue
        arriving = sum(o.amount or 0 for o in emigrations if o.target == ident and o.amount)
        leaving = sum(o.amount or 0 for o in emigrations if o.subject == ident and o.amount)
        vi = max(0, details.vi + world_gain[ident]["vi"] - world_loss[ident]["vi"])
        vp = max(0, details.vp + world_gain[ident]["vp"] - world_loss[ident]["vp"])
        protections = [(vi, vp)] + ([(0, 0)] if protection_fire.get(ident) else [])
        # Lot R9 (NBL-D152) : au pire, un tir sur les populations détruit tous les VP, un tir sur les industries
        # tous les VI, avant la capture.
        fired = world_fire.get(ident, set())
        if Action.FIRE_POPULATIONS in fired:
            protections.append((vi, 0))
        if Action.FIRE_INDUSTRIES in fired:
            protections.append((0, vp))
        if len(fired) == 2:
            protections.append((0, 0))
        mine = bool(details.mining_capacity)
        robots = robotized(details)
        # Industries : la prise d'un monde ordinaire neutre et industriel n'est un risque que si une
        # flotte étrangère est publiée sur l'orbite (blocage au tour suivant) ; d'un monde possédé ou
        # d'une mine (main-d'œuvre minière au tour suivant), toujours.
        foreign_here = bool(foreign.get(ident))

        def industrial(owner):
            return bool(details.industries) and (owner is not None or foreign_here or mine)

        own_orbit = tuple(OrbitFleet(f.id, player, size(f, "vc"), size(f, "vt"), peaceful[f.id])
                          for f in fleets_at(ident, final=True))
        # Même orbite sans le lot : flottes propres publiées, à leur place et dans leur attitude.
        idle_orbit = tuple(OrbitFleet(f.id, player, f.vc, f.vt, bool(getattr(f, "peaceful", False)))
                           for f in fleets_at(ident, final=False))
        # Hypothèses (population et propriétaire à la capture, jumeau sans le lot) : ouverture publiée
        # et au pire, puis émigrations du lot ; aux tours suivants sans ordre, l'excédent sur le
        # plafond peut encore mourir. Ce dernier cas n'a de jumeau que si le lot ne change pas la population.
        cases = []
        # Lot R4 : robots construits et transformés sur un monde robotisé propre (jamais pris, NBL-D76).
        robot_change = built_robots[ident] - spent_robots[ident] - robots_out[ident] + robots_in[ident]
        for start_population, start_owner in _openings(details):
            # Lot C4 : les non-convertis déchargés n'arrivent que sur un monde neutre sans population (ou propre).
            landed = landing[ident] if start_owner is None and not start_population else 0
            population = max(0, start_population + arriving + landed - leaving + robot_change)
            # Poids 5 : des émigrants de l'auteur, seuls arrivants de son lot, prennent un monde neutre.
            owner = player if start_owner is None and (arriving or landed) else start_owner
            # Un monde propre perdu à l'ouverture ne reçoit ni ne cède plus de protections : le lot
            # n'y change rien (constructions et transferts du monde sans effet).
            shields = protections + ([(details.vi, details.vp)] if start_owner != details.owner else [])
            cases.append((population, owner, (start_population, start_owner), shields))
            low = population if robots else min(population, details.cap)
            if low < population:
                later = (low, owner if low else None)
                cases.append((*later, None if arriving or landed or leaving or robot_change else later, shields))
        if Action.FIRE_POPULATIONS in fired:
            # Lot R9 (NBL-D149) : un tir sur les populations peut vider un monde d'autrui, qui devient neutre.
            cases += [(0, None, twin, shields) for _, owner, twin, shields in list(cases) if owner is not None]
        # Attitude des flottes étrangères, inconnue : chaque partie des autres joueurs présents en guerre.
        others = sorted({o for _, o, _, _ in foreign.get(ident, ()) if o is not None})
        # La capture ne dépend des attitudes que par le camp armé : aucun, un, ou au moins deux autres
        # joueurs en guerre ; les parties d'au plus deux joueurs suffisent (O(k²) au lieu de 2^k).
        stances = [set(c) for r in range(min(2, len(others)) + 1) for c in combinations(others, r)]
        risky = False
        for (population, owner, twin, shields), hostile in ((c, h) for c in cases for h in stances):
            alien = tuple(OrbitFleet(k, o, 0 if o is None else total, 0, o is not None and o not in hostile)
                          for k, o, _, total in foreign.get(ident, ()))
            # Contrôle incrémental (NBL-D70) : sous la même hypothèse (même ouverture, mêmes attitudes
            # étrangères), si la base lève déjà sans le lot, la levée relève de la base sans ordre ; sinon
            # le lot n'est un risque que s'il lève ou change l'issue signalée.
            idle = None
            if twin is not None:
                raised, idle, _ = capture(CaptureSite(twin[1], twin[0], details.vi, details.vp),
                                          idle_orbit + alien, twin[1], industrial(twin[1]), mine, robots,
                                          fallback=False)
                if raised:
                    continue
            for v_i, v_p in shields:
                raised, outcome, flagged = capture(CaptureSite(owner, population, v_i, v_p), own_orbit + alien,
                                                   owner, industrial(owner), mine, robots)
                if raised or flagged and outcome != idle:
                    risky = True
                    break
            if risky:
                break
        if risky:
            refused[CAPTURE].update(ids)

    # -- Attaques de robots (poids 14, lot R5, NBL-D88). La population du monde au poids 14 n'est pas
    #    connue exactement (pertes d'ouverture tirées au sort, émigrations) ; toutes les issues (monde
    #    robotisé et pris, humains survivants, monde vidé et neutre) se résolvent, sauf si une enveloppe
    #    vide s'y trouve (le relevé IV.7 est repris, NBL-D103). VC du poids 14 au plus bas : publiés, plus
    #    constructions, robots transformés et VC reçus d'une flotte propre, moins sondages et retraits.
    floor_vc = Counter()
    for o in orders:
        amount = o.amount or 0
        if o.action is Action.BUILD_VC and o.target in own:
            floor_vc[o.target] += amount
        elif o.action is Action.ROBOTS_TO_VC and o.target in own:
            floor_vc[o.target] += amount // 2
        elif o.action is Action.TRANSFER_VC and o.subject in own and o.target in own:
            floor_vc[o.target] += amount
    for o in orders:
        if o.action is not Action.ROBOT_ATTACK or o.subject not in own:
            continue
        f = own[o.subject]
        if me.role != "robotron":
            refused["attaque_robots_reservee_au_robotron"].add(o.id)
            continue
        details = fresh(f.world)
        if details is None or not isinstance(o.amount, int) or o.amount <= 0 or o.amount % 2:
            continue  # Déjà refusé par l'aperçu.
        vc = f.vc + floor_vc[f.id] - lost[f.id]["vc"]
        vt = f.vt - lost[f.id]["vt"]
        spent = o.amount // 2
        if spent > vc:
            refused["vc_d_attaque_insuffisants"].add(o.id)
        elif spent == vc and vt <= 0:
            refused["attaque_robots_flotte_videe_hors_tranche"].add(o.id)
        elif getattr(f, "cargo_mp", 0) or any(c.action is Action.LOAD_MP and c.subject == f.id for c in orders):
            refused["attaque_robots_cargaison_hors_tranche"].add(o.id)
        # Le relevé du blocage (IV.7) d'un monde industriel exposé change au poids 14 (population,
        # propriétaire, VC de la flotte) : la base le reprend depuis NBL-D103, sans refus.
        envelopes = any(not total for _, _, _, total in foreign.get(f.world, ())) or any(
            not size(g, "vc") + size(g, "vt") for g in fleets_at(f.world, final=True))
        if envelopes and not fallback:
            # Une enveloppe vide sur un monde robotisé ou vidé changerait de camp (D15) ou ferait lever la
            # capture de la base (`enveloppe_monde_sans_population_hors_tranche`). Depuis NBL-D105, la base
            # applique D15 à toutes les issues (monde robotisé, humains restants, monde vidé).
            refused[CAPTURE].add(o.id)

    # -- Bombe (lot R7, NBL-D102). Largage au poids 14 : le monde d'orbite perd population, propriétaire,
    #    industries et protections ; le relevé IV.7 est repris (NBL-D103). Sur le monde vidé, une enveloppe
    #    vide et une flotte armée en orbite font lever la capture de la base
    #    (`enveloppe_monde_sans_population_hors_tranche`), ce tour et aux tours suivants sans ordre.
    #    Construction au poids 15 : VC du poids 15 au plus bas (comme l'attaque de robots), flotte vidée
    #    et cargaison.
    attack_spent = Counter()
    for o in orders:
        if o.action is Action.ROBOT_ATTACK and o.subject in own and isinstance(o.amount, int):
            attack_spent[o.subject] += max(0, o.amount) // 2
    for o in orders:
        if o.action is Action.DROP_BOMB and o.subject in own:
            ident = own[o.subject].world
            details = fresh(ident)
            if details is None:
                continue  # Déjà refusé par l'aperçu.
            here = fleets_at(ident, final=True)
            envelopes = any(not total for _, _, _, total in foreign.get(ident, ())) or any(
                not size(g, "vc") + size(g, "vt") for g in here)
            armed = any(total for _, _, _, total in foreign.get(ident, ())) or any(
                not peaceful[g.id] and size(g, "vc") + size(g, "vt") for g in here)
            # Depuis NBL-D105, la base attribue l'enveloppe d'un monde vidé selon D15, sans lever.
            if envelopes and armed and not fallback:
                refused[CAPTURE].add(o.id)
        elif o.action is Action.BUILD_BOMB and o.subject in own:
            f = own[o.subject]
            vc = f.vc + floor_vc[f.id] - lost[f.id]["vc"] - attack_spent[f.id]
            vt = f.vt - lost[f.id]["vt"]
            if bomb_build_idle(f, gained):
                # Lot Q, bloc E (Q30, NBL-D258) : même au plus haut (VC publiés et tous les apports propres du lot,
                # sans aucun retrait), la flotte n'a pas 25 VC au poids 15 ; la base refuse la construction d'un motif
                # d'issue (`vc_insuffisants_au_poids_15`), sans lever : l'ordre est sans effet, plus refusé au dépôt.
                continue
            if vc < 25:
                refused["vc_de_bombe_insuffisants"].add(o.id)
            elif vc - 25 + vt <= 0:
                refused["bombe_flotte_videe_hors_tranche"].add(o.id)
            elif getattr(f, "cargo_mp", 0) or any(c.action is Action.LOAD_MP and c.subject == f.id for c in orders):
                refused["bombe_cargaison_hors_tranche"].add(o.id)

    # -- Émigration de robots vers un monde neutre (poids 5, lot R6, NBL-D95). Selon la population au poids 5,
    #    les robots prennent le monde (robotisé, jamais repris par une capture ordinaire, NBL-D76), ou il reste
    #    neutre, peuplé ou vide. Une flotte étrangère publiée sur l'orbite (blocage IV.7 d'un monde qui change
    #    de camp, enveloppe D15) ou une flotte propre vidée au pire y rendraient l'issue non qualifiée : refus.
    #    Depuis NBL-D103 (relevé repris) et NBL-D105 (enveloppes selon D15 là où la base refusait), la base
    #    résout chacune de ces issues : plus de refus.
    for o in robot_emigrations:
        details = fresh(o.target)
        if details is None or details.owner is not None or fallback:
            continue  # Déjà refusé par l'aperçu, ou monde robotisé propre (contrôle de capture ci-dessus).
        if foreign.get(o.target) or any(not size(g, "vc") + size(g, "vt")
                                        for g in fleets_at(o.target, final=False) + fleets_at(o.target, final=True)):
            refused[CAPTURE].add(o.id)

    # -- Trajets (poids 14) : la base n'admet aucune interaction aux mondes traversés.
    #    Lot Q, bloc E (NBL-D251) : depuis le lot Q, bloc D (NBL-D244, NBL-D246), les VI et VP d'un autre joueur non
    #    neutre embusquent (sous-cas de `shield_transit_tolerated`), et une flotte publiée vide, que le lot ne vise
    #    pas, n'interagit pas. Une flotte armée d'un autre camp (posture non publiée) fait toujours refuser.
    for o in orders:
        if o.action is not Action.ROUTE or o.subject not in steps:
            continue
        for ident in steps[o.subject]:
            details = fresh(ident)
            if details is None:
                continue  # Monde non observé ce tour : information cachée.
            # Un monde propre protégé qui peut redevenir neutre à l'ouverture compte comme tiers.
            shielded = (any(owner != player for _, owner in _openings(details)) and (details.vi or details.vp)
                        and not shield_transit_tolerated(profile, ident, details, o, own[o.subject], orders, own))
            armed = any(transit_fleet_armed(f, orders) for f in published.foreign_fleets if f.world == ident)
            if shielded or armed:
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

    resolved = RESOLVED_IN_COMPLETE if _engine.complete_supported(profile) else ()
    return {code: tuple(sorted(ids)) for code, ids in sorted(refused.items()) if ids and code not in resolved}


def fiche_research_refusals(me, orders, profile) -> dict[str, tuple[str, ...]]:
    """Lot Q, bloc E (Q33, Q34, NBL-D252, NBL-D253) : refus de recherche fondés sur la fiche, hors garde.

    Mêmes règles et mêmes codes que la garde (plus haut) et que la base (`_research_turn.advance_research`), pour les
    profils sans garde : total investi par technologie au-delà du plafond, compte tenu du niveau et du crédit de la
    fiche (`up_au_dela_du_plafond`, toutes technologies raccordées, DEP compris : `knowledge.validate` ne lit que le
    niveau publié) ; ALI au-delà du niveau 1 sans renseignements militaires (`niveau_ali_hors_tranche`, profils sans
    `ali_intelligence_supported`) ; trajet plus long que le DEP atteint après la recherche du lot, comptée comme
    exécutée (`dep_insuffisant`). La recherche est supposée exécutée en entier : une dépense refusée au poids 1 ne
    peut que rendre le refus excessif. Révèle au joueur une part de son propre crédit, non publié (NBL-D70, NBL-D255).
    """
    refused = defaultdict(set)
    research = defaultdict(list)
    for o in orders:
        if o.action in ALL_RESEARCH_ACTIONS and _engine.action_supported(profile, o.action):
            research[ALL_RESEARCH_ACTIONS[o.action]].append(o)
    for technology, group in research.items():
        amounts = [o.amount for o in group]
        if any(type(a) is not int or a < 0 for a in amounts):
            continue  # Montant invalide : refusé par l'aperçu.
        try:
            progress = _allocate(me, technology, sum(amounts))
        except ResearchOutsideSlice:
            refused[RESEARCH_CAP].update(o.id for o in group)
        except (ValueError, AttributeError, TypeError):
            continue  # Fiche sans cette technologie : refusé ailleurs.
        else:
            if (technology is Technology.ALI and progress.level > 1
                    and not _engine.ali_intelligence_supported(profile)):
                refused[ALI_LEVEL].update(o.id for o in group)
    if research.get(Technology.DEP) and not refused.get(RESEARCH_CAP, set()) & {o.id for o in research[Technology.DEP]}:
        try:
            dep = _allocate(me, Technology.DEP, sum(o.amount for o in research[Technology.DEP])).level
        except (ResearchOutsideSlice, ValueError, AttributeError, TypeError):
            dep = None
        if dep is not None:
            for o in orders:
                if o.action is Action.ROUTE and isinstance(getattr(o, "path", None), tuple) and len(o.path) > dep:
                    refused[DEP_SHORT].add(o.id)
    return {code: tuple(sorted(ids)) for code, ids in sorted(refused.items()) if ids}
