"""Contrôles du dépôt qui ont besoin de la fiche du joueur : refuse un ordre qui ne pourra pas s'exécuter.

`order_review` contrôle déjà un lot d'après le seul rapport publié. Cette garde ajoute ce que disent les données
propres du joueur (sa classe, ses niveaux, ses crédits de recherche, la capacité de ses transports) et le pire cas de ce
qu'il ignore : attitude des flottes étrangères, pertes d'une surpopulation à l'ouverture. Elle ne lit ni l'instantané
de la partie ni les rapports des autres joueurs, donc un refus n'apprend au joueur que ce qu'il a le droit de savoir.

Le code d'un refus est celui que la résolution donnerait. Les cas que la résolution règle elle-même (tir sur une flotte
vide, embuscade, capture d'une enveloppe, mine sans assez de main-d'œuvre) ne sont pas refusés ici : l'ordre reste au
lot et le compte rendu dit ce qu'il est devenu (NBL-D339).
"""

from collections import Counter, defaultdict

from nebula.regles.industry_blockade import industry_blockade
from nebula.regles.industry_turn import industry_cost
from nebula.regles.orders import (
    ALL_RESEARCH_ACTIONS, BUILD_ACTIONS, EMIGRATIONS, FLEET_BUILD_TYPES, POSTURES, VESSEL_TRANSFERS, Action,
)
from nebula.regles.ordinary_capture import OrbitFleet
from nebula.regles.population import plan_capacity
from nebula.regles.research import ResearchOutsideSlice, Technology
from nebula.regles.research_turn import _allocate
from .known_fleets import DetailedFleet, carried_people
from .known_worlds import BlackHoleIntel, robotized

BLOCKED_BUDGET = "budget_sous_blocage_hors_tranche"
OVERCROWDED_BUDGET = "budget_de_production_insuffisant"
RESEARCH_CAP = "up_au_dela_du_plafond"
DEP_SHORT = "dep_insuffisant"
LOAD_QUANTITY = "quantite_chargement_mp_hors_tranche"
UNLOAD_QUANTITY = "quantite_dechargement_mp_hors_tranche"
LOST_WORLD_CONVERSION = "industrie_monde_non_possede"
ROBOTRON_ONLY = "attaque_robots_reservee_au_robotron"
ATTACK_VC = "vc_d_attaque_insuffisants"
BOMB_VC = "vc_de_bombe_insuffisants"
BOMB_COST = 25  # VC d'une bombe, § VII.1.4.


def combat_guard(published, me, orders) -> dict[str, tuple[str, ...]]:
    """Ordres refusés au dépôt, par code. `published` : rapport du tour précédent ; `me` : fiche de l'auteur."""
    batch = _Batch(published, me, orders)
    refused = defaultdict(set)
    for rule in (_blocked_budget, _overcrowded_budget, _conversion_on_a_lost_world, _research, _route_length,
                 _mp_loads, _mp_unloads, _robot_attacks, _bombs):
        for code, ident in rule(batch):
            refused[code].add(ident)
    return {code: tuple(sorted(ids)) for code, ids in sorted(refused.items())}


class _Batch:
    """Le lot d'un joueur, avec ce que ses ordres changent à ses flottes et prennent à ses mondes."""

    def __init__(self, published, me, orders):
        self.me, self.orders = me, orders
        self.view = view = published.knowledge
        self.worlds = {w.id: w for w in view.worlds}
        self.own = {f.id: f for f in view.own_fleets}
        self.foreign = defaultdict(list)  # Monde → flottes étrangères : (numéro, propriétaire, VC au plus).
        for f in published.foreign_fleets:
            self.foreign[f.world].append((f.id, f.owner, f.vc if isinstance(f, DetailedFleet) else f.total))
        self.gained, self.lost = self._vessels()
        self.expenses = self._expenses()

    def seen(self, ident):
        """Renseignements du tour sur un monde ; `None` s'il n'est pas observé ce tour ou si c'est un trou noir."""
        world = self.worlds.get(ident)
        if world is None or isinstance(world, BlackHoleIntel) or world.seen_turn != self.view.turn:
            return None
        return world.details

    def held(self, ident):
        """Renseignements du tour sur un monde que le joueur possède ; sinon `None`."""
        details = self.seen(ident)
        return details if details is not None and details.owner == self.view.player else None

    def of(self, action):
        return (o for o in self.orders if o.action is action)

    def _vessels(self):
        """VC et VT que le lot apporte à chaque flotte du joueur, et ceux qu'il lui retire."""
        gained, lost = defaultdict(Counter), defaultdict(Counter)
        for o in self.orders:
            amount = o.amount or 0
            if o.action in FLEET_BUILD_TYPES and o.target in self.own:
                gained[o.target][FLEET_BUILD_TYPES[o.action]] += amount
            elif o.action is Action.ROBOTS_TO_VC and o.target in self.own:
                gained[o.target]["vc"] += amount // 2
            elif o.action is Action.PROBE_VC and o.subject in self.own:
                lost[o.subject]["vc"] += 1
            elif o.action in VESSEL_TRANSFERS:
                rule = VESSEL_TRANSFERS[o.action]
                if not rule.source_world and o.subject in self.own:
                    lost[o.subject][rule.source_ship] += amount
                if rule.same_fleet:
                    gained[o.subject][rule.destination_ship] += amount
                elif not rule.destination_world and o.target in self.own:
                    gained[o.target][rule.destination_ship] += amount
        return gained, lost

    def _expenses(self):
        """Dépenses de production du lot : monde → [(ordre, UP)]."""
        expenses = defaultdict(list)
        for o in self.orders:
            amount = o.amount or 0
            if (o.action in BUILD_ACTIONS or o.action in ALL_RESEARCH_ACTIONS or o.action in EMIGRATIONS
                    or o.action in (Action.BUILD_ROBOTS, Action.EMIGRATE_ROBOTS, Action.SPY)):
                expenses[o.subject].append((o, amount))
            elif o.action is Action.BUILD_INDUSTRY:
                expenses[o.subject].append((o, industry_cost(self.me.role, amount, conversion=False)))
            elif o.action is Action.RAISE_POPULATION_CAP and self.seen(o.subject) is not None:
                cap = self.seen(o.subject).cap
                expenses[o.subject].append((o, plan_capacity(cap, amount).production_units))
        return expenses


def _lowest(details) -> int:
    """Population au plus bas après l'ouverture. Au pire, tout l'excédent d'une surpopulation meurt ; les robots, eux,
    n'en meurent pas (NBL-D76)."""
    return details.population if robotized(details) else min(details.population, details.cap)


def _blocked_budget(batch):
    """Dépenses d'un monde qui peut être bloqué (§ IV.7), toute flotte étrangère étant supposée en guerre.

    La résolution refuse seule une dépense que le budget bloqué ne couvre plus. Le dépôt ne refuse donc que si un autre
    ordre du lot a besoin de ce que cette dépense produit (NBL-D193)."""
    player = batch.view.player
    peaceful = {f.id: bool(getattr(f, "peaceful", False)) for f in batch.own.values()}
    for o in batch.orders:
        if o.action in POSTURES and o.subject in batch.own:
            peaceful[o.subject] = POSTURES[o.action]
    for ident, items in batch.expenses.items():
        details = batch.held(ident)
        if details is None or not batch.foreign.get(ident) or not _depended_on(ident, items, batch):
            continue
        orbit = tuple(OrbitFleet(f.id, player, f.vc, f.vt, peaceful[f.id])
                      for f in batch.own.values() if f.world == ident)
        orbit += tuple(OrbitFleet(fleet, owner, vc, 0, False)
                       for fleet, owner, vc in batch.foreign[ident] if owner is not None)
        available = industry_blockade(player, details.industries, _lowest(details),
                                      details.mp, details.vi, details.vp, orbit).available
        if sum(cost for _, cost in items) > available:
            yield from ((BLOCKED_BUDGET, o.id) for o, _ in items)


def _depended_on(ident, items, batch) -> bool:
    """Vrai si un ordre du lot peut dépendre de ce que produisent les dépenses `items` du monde `ident` (NBL-D261) :
    une émigration ou une recherche payée par ce monde, tout autre ordre sur ce monde, ou un ordre d'une flotte que ces
    dépenses renforcent."""
    if any(o.action in EMIGRATIONS or o.action is Action.EMIGRATE_ROBOTS or o.action in ALL_RESEARCH_ACTIONS
           for o, _ in items):
        return True
    spent = {o.id for o, _ in items}
    concerned = {ident} | {o.target for o, _ in items if o.target in batch.own}
    return any(o.id not in spent and (o.subject in concerned or o.target in concerned) for o in batch.orders)


def _overcrowded_budget(batch):
    """Dépenses d'un monde surpeuplé : ses pertes d'ouverture sont tirées au sort, donc seul le budget qui reste si tout
    l'excédent meurt est garanti."""
    for ident, items in batch.expenses.items():
        details = batch.held(ident)
        if details is None or details.population <= details.cap or robotized(details):
            continue
        guaranteed = min(details.industries, details.cap, details.mp)
        active = getattr(details, "active", None)
        if details.mining_capacity and active is not None:
            guaranteed = min(guaranteed, active)
        if sum(cost for _, cost in items) > guaranteed:
            yield from ((OVERCROWDED_BUDGET, o.id) for o, _ in items)


def _conversion_on_a_lost_world(batch):
    """Conversion de VI en industrie sur un monde que l'ouverture et les émigrations du lot peuvent vider : il n'est
    alors plus au joueur. Les arrivées ne comptent pas."""
    for o in batch.of(Action.CONVERT_VI_TO_INDUSTRY):
        details = batch.held(o.subject)
        leaving = sum(e.amount or 0 for e in batch.orders if e.action in EMIGRATIONS and e.subject == o.subject)
        if details is not None and _lowest(details) <= leaving:
            yield LOST_WORLD_CONVERSION, o.id


def _research_by_technology(batch):
    research = defaultdict(list)
    for o in batch.orders:
        if o.action in ALL_RESEARCH_ACTIONS:
            research[ALL_RESEARCH_ACTIONS[o.action]].append(o)
    return research


def _research(batch):
    """Recherche au-delà du niveau maximal d'une technologie, d'après le niveau et le crédit de la fiche."""
    for technology, group in _research_by_technology(batch).items():
        try:
            _allocate(batch.me, technology, sum(o.amount or 0 for o in group))
        except ResearchOutsideSlice:
            yield from ((RESEARCH_CAP, o.id) for o in group)
        except ValueError:
            continue  # Montant invalide : refusé par `validate`.


def _route_length(batch):
    """Trajet plus long que le DEP du poids 14, recherche du lot comprise."""
    invested = sum(o.amount or 0 for o in _research_by_technology(batch).get(Technology.DEP, ()))
    try:
        dep = _allocate(batch.me, Technology.DEP, invested).level
    except (ResearchOutsideSlice, ValueError):
        dep = batch.me.dep
    for o in batch.of(Action.ROUTE):
        if o.subject in batch.own and len(o.path or ()) > dep:
            yield DEP_SHORT, o.id


def _mp_loads(batch):
    """Chargement explicite de plus de MP que la flotte n'a de place au poids 13 : vaisseaux publiés, moins ceux que le
    lot retire (sondages, transferts, MEVA). Les populations que le lot décharge occupent encore leur place, car le
    déchargement peut échouer."""
    meva = Counter()
    for o in batch.of(Action.MEVA):
        meva[o.subject] += max(0, o.amount or 0)
    for o in batch.of(Action.LOAD_MP):
        fleet = batch.own.get(o.subject)
        if fleet is None or o.amount is None:
            continue
        vc = max(0, fleet.vc - batch.lost[fleet.id]["vc"] - meva[fleet.id])
        vt = max(0, fleet.vt - batch.lost[fleet.id]["vt"])
        if o.amount > vc + vt * batch.me.car - fleet.cargo_mp - carried_people(fleet):
            yield LOAD_QUANTITY, o.id


def _mp_unloads(batch):
    """Déchargement explicite de plus de MP que les sondages du poids 2 n'en laissent à bord."""
    probes = Counter(o.subject for o in batch.of(Action.PROBE_VC))
    for o in batch.of(Action.UNLOAD_MP):
        fleet = batch.own.get(o.subject)
        if fleet is None or o.amount is None or not probes[fleet.id]:
            continue
        if o.amount > min(fleet.cargo_mp, max(0, fleet.vc - probes[fleet.id]) + fleet.vt * batch.me.car):
            yield UNLOAD_QUANTITY, o.id


def _certain_vc(batch) -> Counter:
    """VC de chaque flotte aux poids 14 et 15, au plus bas : publiés, plus les apports certains du lot (constructions,
    robots transformés, VC reçus d'une autre flotte du joueur), moins ses retraits."""
    certain = Counter({ident: fleet.vc - batch.lost[ident]["vc"] for ident, fleet in batch.own.items()})
    for o in batch.orders:
        if o.action is Action.BUILD_VC or o.action is Action.TRANSFER_VC and o.subject in batch.own:
            certain[o.target] += o.amount or 0
        elif o.action is Action.ROBOTS_TO_VC:
            certain[o.target] += (o.amount or 0) // 2
    return certain


def _robot_attacks(batch):
    """Attaque de robots (§ VII.1.3) : le seul Robotron, et un VC pour deux robots lancés."""
    certain = _certain_vc(batch)
    for o in batch.of(Action.ROBOT_ATTACK):
        if o.subject not in batch.own:
            continue
        if batch.me.role != "robotron":
            yield ROBOTRON_ONLY, o.id
        elif batch.seen(batch.own[o.subject].world) is not None and (o.amount or 0) // 2 > certain[o.subject]:
            yield ATTACK_VC, o.id


def _bombs(batch):
    """Construction d'une bombe au poids 15 sans être sûr des 25 VC, attaques de robots du poids 14 déduites. Si même
    tous les apports du lot ne donnent pas 25 VC, l'ordre est laissé : le compte rendu dira pourquoi il échoue
    (NBL-D258)."""
    certain = _certain_vc(batch)
    for o in batch.of(Action.ROBOT_ATTACK):
        certain[o.subject] -= max(0, o.amount or 0) // 2
    for o in batch.of(Action.BUILD_BOMB):
        fleet = batch.own.get(o.subject)
        if fleet is not None and fleet.vc + batch.gained[fleet.id]["vc"] >= BOMB_COST > certain[fleet.id]:
            yield BOMB_VC, o.id
