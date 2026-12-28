"""Contrôle d’un lot d’ordres face à l’état réel, avant de calculer le tour."""

from collections import Counter, defaultdict
from dataclasses import replace
from typing import Optional

from .errors import InvalidTurn, UnsupportedScenario
from .industry_turn import industry_cost
from .logistics_turn import repeated_logistics
from .order_shape import _label, exclusive_conflicts, order_shape, treasure_unload_conflicts
from .orders import (
    ALL_RESEARCH_ACTIONS, BUILD_ACTIONS, CARGO_ACTIONS, CATALOGUE, EMIGRATIONS, POPULATION_CARGO_ACTIONS, Action, Order,
    action_supported,
)
from .population import plan_capacity
from .published_names import NamesFreeze
from .state import FrozenOrders, FrozenOrdersWithNames, MiningWorld, Snapshot, World
from .treasure_inventory import EngineTreasure, TreasureLocation, load_treasure_piece


def _ordered_batch(state, batch, players):
    if not isinstance(batch, FrozenOrders) or (batch.game, batch.turn, batch.revision) != (
        state.game, state.turn, state.revision
    ):
        raise InvalidTurn("lot_non_rattache_a_l_instantane")
    if not isinstance(batch, FrozenOrdersWithNames) or type(batch.name_binding) is not NamesFreeze:
        raise InvalidTurn("noms_geles_requis")
    batch.name_binding.verify(players.keys(), game=state.game, turn=state.turn)
    if not isinstance(batch.orders, tuple) or not all(map(order_shape, batch.orders)):
        raise InvalidTurn("ordre_mal_forme")
    orders = tuple(sorted(batch.orders, key=lambda o: o.id))
    if len({o.id for o in orders}) != len(orders):
        raise InvalidTurn("identifiant_ordre_duplique")
    conflicts = exclusive_conflicts(orders, by_author=True)
    if conflicts:
        raise InvalidTurn("ordres_exclusifs", conflicts)
    if any(not action_supported(state.profile, o.action) for o in orders):
        raise UnsupportedScenario("ordre_hors_tranche")
    if repeated_logistics(tuple(o for o in orders if o.action in CARGO_ACTIONS)):
        raise UnsupportedScenario("ordres_mp_multiples_hors_tranche")
    if repeated_population_orders(orders):
        # Un chargement et un déchargement de populations au plus par flotte et par tour, sauf la paire non-convertis
        # et convertis (NBL-D400).
        raise InvalidTurn("ordres_populations_multiples")
    if any(o.player not in players for o in orders):
        raise InvalidTurn("joueur_d_ordre_inconnu")
    return orders


def repeated_population_orders(orders) -> tuple[tuple[str, ...], ...]:
    """Ordres de populations d'une même flotte au même poids (un chargement, un déchargement).

    « C x N », « C x C » et « C x P » d'une même flotte se cumulent dans un seul ordre « C x P » ; la flotte n'en
    donne qu'un par tour, de même au déchargement (NBL-D132). Elle peut pourtant donner « C x N » et « C x C », ou
    « D x N » et « D x C » (NBL-D400).
    """
    groups = defaultdict(list)
    for o in orders:
        if o.action in POPULATION_CARGO_ACTIONS:
            groups[CATALOGUE[o.action].phase, o.subject].append(o)
    allowed = ({Action.LOAD_POPULATION, Action.LOAD_CONVERTS}, {Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS})
    return tuple(sorted(tuple(sorted(o.id for o in group)) for group in groups.values()
                        if len(group) > 1 and not (len(group) == 2 and {o.action for o in group} in allowed)))


def _opening_treasure_unload(state: Snapshot, player: str, item_id: str) -> Optional[EngineTreasure]:
    if not _label(player) or not _label(item_id):
        return None
    item = next((piece for piece in state.treasures or () if piece.id == item_id), None)
    if item is None or item.location is not TreasureLocation.FLEET:
        return None
    fleet = next((f for f in state.fleets if f.id == item.holder and f.owner == player), None)
    if fleet is None or not any(w.id == fleet.world and w.kind == "ordinaire" for w in state.worlds):
        return None
    return replace(item, location=TreasureLocation.WORLD, holder=fleet.world)


def _plan_treasure_unloads(state, orders):
    conflicts = treasure_unload_conflicts(orders)
    if conflicts:
        raise InvalidTurn("dechargements_tresor_multiples", conflicts)
    planned = []
    for order in orders:
        if order.action is Action.UNLOAD_TREASURE:
            placed = _opening_treasure_unload(state, order.player, order.subject)
            if placed is None:
                raise InvalidTurn("tresor_a_decharger_indisponible")
            planned.append((order, placed))
    return tuple(planned)


def plan_treasure_loads(treasures, worlds, fleets, orders, roles=None,
                         positions=None) -> tuple[tuple[Order, Optional[EngineTreasure]], ...]:
    """Plan privé du poids 12, lu avant toute attribution de ce poids.

    `positions` (NBL-D482) : rang de saisie de chaque ordre. Un même trésor peut être chargé plusieurs fois dans le
    tour ; les ordres s'exécutent l'un après l'autre et leur auteur garde la main sur le trésor jusqu'au bout.
    """
    loads = sorted((order for order in orders if order.action is Action.LOAD_TREASURE), key=lambda o: o.id)
    if positions is not None:
        pieces, movers, plan = {piece.id: piece for piece in treasures or ()}, {}, []
        for order in sorted(loads, key=lambda o: positions[o.id]):
            mover = movers.get(order.subject, order.player)
            piece = None if mover != order.player else load_treasure_piece(
                pieces.get(order.subject), order.player, order.target, worlds, fleets, roles, again=order.subject in movers)
            if piece is not None:
                pieces[order.subject], movers[order.subject] = piece, order.player
            plan.append((order, piece))
        return tuple(plan)
    by_actor_treasure = Counter((order.player, order.subject) for order in loads)
    pieces = {piece.id: piece for piece in treasures or ()}
    return tuple((
        order,
        load_treasure_piece(pieces.get(order.subject), order.player, order.target, worlds, fleets, roles)
        if by_actor_treasure[order.player, order.subject] == 1 else None,
    ) for order in loads)


def production_claims(orders, worlds, players) -> dict[str, list]:
    """`{monde: [(ordre, coût en UP), …]}` des ordres qui dépensent le budget d'un monde (NBL-D160).

    Mêmes coûts que le contrôle du lot (`phases.control`) : constructions, recherche et robots au poids 3, plafond de
    population au poids 4, émigrations au poids 5, industries au poids 6. `worlds` : état du poids 1.
    """
    claims = defaultdict(list)
    for o in orders:
        if (o.action in BUILD_ACTIONS or o.action in ALL_RESEARCH_ACTIONS or o.action in EMIGRATIONS
                or o.action in (Action.BUILD_ROBOTS, Action.EMIGRATE_ROBOTS, Action.SPY)):
            cost = o.amount
        elif o.action is Action.RAISE_POPULATION_CAP:
            cost = plan_capacity(worlds[o.subject].cap, o.amount).production_units
        elif o.action is Action.BUILD_INDUSTRY:
            cost = industry_cost(players[o.player].role, o.amount, conversion=False)
        else:
            continue
        claims[o.subject].append((o, cost))
    return claims


def weight_one_budget(world: World, blocked=None) -> int:
    """Budget des UP d'un monde : le relevé du blocage s'il y en a un, sinon `min(industries, population, MP)`."""
    if world.owner is None and world.active is not None:
        return world.active  # Qui prend le monde ce tour reçoit les industries actives du rapport (NBL-D508).
    budget = blocked.available if blocked is not None else min(world.industries, world.population, world.mp)
    if isinstance(world, MiningWorld) and world.active is not None:
        # Le décompte de la mise au point précédente limite le budget d'ouverture.
        budget = min(budget, world.active)
    return budget
