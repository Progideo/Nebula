"""Forme d’un ordre et conflits entre deux ordres du même lot, sans regarder l’état de la partie."""

from collections import defaultdict

from .errors import InvalidTurn
from .orders import (
    ALL_RESEARCH_ACTIONS, ALLIANCE_DECLARATIONS, BATTERY_FIRES, BATTERY_FLEET_FIRES, BATTERY_POPULATION_FIRES,
    BUILD_ACTIONS, CARGO_ACTIONS, CATALOGUE, DIRECTIONAL_DECLARATIONS, EMIGRATIONS, INDUSTRY_ACTIONS, MEVA_EFFECTS,
    PLUNDER_DECLARATIONS, POPULATION_CARGO_ACTIONS, POPULATION_LOADING_DECLARATIONS,
    POPULATION_UNLOADING_DECLARATIONS, POSTURES, PROTECTION_FIRES, ROBOT_ACTIONS, SPY_CATEGORIES, VESSEL_TRANSFERS,
    WORLD_BUILD_TYPES, WORLD_FIRE_ACTIONS, WORLD_PROBES, Action, Order, RouteOrder, WorldNameOrder,
)
from .world_phase import valid_world_name


def _label(value):
    return type(value) is str and bool(value.strip())


def _natural(value):
    return type(value) is int and value >= 0


def order_shape(order: Order) -> bool:
    if not isinstance(order, Order) or not isinstance(order.action, Action):
        return False
    if not all(_label(s) for s in (order.id, order.player, order.subject)):
        return False
    if order.action is Action.ROUTE:
        return (type(order) is RouteOrder and order.target is None and order.amount is None
                and type(order.path) is tuple and len(order.path) >= 2 and all(map(_label, order.path)))
    if order.action is Action.NAME_WORLD:
        return (type(order) is WorldNameOrder and order.target is None and order.amount is None
                and valid_world_name(order.name))
    if isinstance(order, (RouteOrder, WorldNameOrder)):
        return False
    if order.action in DIRECTIONAL_DECLARATIONS or order.action is Action.DECLARE_JIHAD:
        return order.subject == order.player and _label(order.target) and order.amount is None
    if order.action is Action.SUPPRESS_AMBUSHES:
        return (type(order) is Order and order.subject == order.player and order.target is None
                and order.amount is None)
    if order.action is Action.SPY:
        return (type(order) is Order and order.target in SPY_CATEGORIES
                and _natural(order.amount) and order.amount > 0)
    if order.action in BATTERY_FLEET_FIRES:
        return type(order) is Order and _label(order.target) and order.amount is None
    if order.action is Action.GIFT_WORLD:
        return _label(order.target) and order.amount is None
    if order.action is Action.UNLOAD_TREASURE:
        return type(order) is Order and order.target is None and order.amount is None
    if order.action is Action.LOAD_TREASURE:
        return type(order) is Order and _label(order.target) and order.amount is None
    if (order.action in POSTURES or order.action in (Action.SUPPRESS_AMBUSH, Action.PLUNDER_WORLD)
            or order.action in PROTECTION_FIRES or order.action in WORLD_FIRE_ACTIONS
            or order.action in BATTERY_POPULATION_FIRES):
        return order.target is None and order.amount is None
    if order.action in CARGO_ACTIONS or order.action in POPULATION_CARGO_ACTIONS:
        return (order.target is None and (order.amount is None or _natural(order.amount) and order.amount > 0)
                and (order.action in CARGO_ACTIONS or type(order) is Order))
    if order.action in VESSEL_TRANSFERS:
        if not _natural(order.amount) or not order.amount:
            return False
        rule = VESSEL_TRANSFERS[order.action]
        return order.target is None if rule.destination_world or rule.same_fleet else _label(order.target)
    if order.action in ROBOT_ACTIONS:
        # Lot R4 : « M_m T x R F_f » vise une flotte ; les autres ordres de robots, le monde seul.
        return (type(order) is Order and _natural(order.amount) and order.amount > 0
                and (_label(order.target) if order.action is Action.ROBOTS_TO_VC else order.target is None))
    if (order.action in ALL_RESEARCH_ACTIONS or order.action in INDUSTRY_ACTIONS
            or order.action is Action.RAISE_POPULATION_CAP):
        return order.target is None and _natural(order.amount) and order.amount > 0
    if order.action in BUILD_ACTIONS or order.action in EMIGRATIONS or order.action is Action.EMIGRATE_ROBOTS:
        if not _natural(order.amount) or not order.amount:
            return False
        if order.action in WORLD_BUILD_TYPES:
            return order.target is None
        return _label(order.target)
    if order.action in (Action.PROBE_VC, Action.MOVE) or order.action in WORLD_PROBES:
        return _label(order.target) and order.amount is None
    if order.action is Action.MEVA:
        return (type(order) is Order and order.target in MEVA_EFFECTS
                and _natural(order.amount) and order.amount > 0)
    # Le profil de combat vérifie la cible flotte lors de ses gardes.
    # Les anciens lots gardent leur diagnostic d'exclusivité avant le refus.
    # Les autres actions ne sont reconnues que pour compter l'exclusivité.
    return True


def plunder_conflicts(orders: tuple[Order, ...]) -> tuple[tuple[str, ...], ...]:
    by_actor_world = defaultdict(list)
    for order in orders:
        if order.action is Action.PLUNDER_WORLD:
            by_actor_world[order.player, order.subject].append(order.id)
    return tuple(sorted(tuple(sorted(ids)) for ids in by_actor_world.values() if len(ids) > 1))


def declaration_conflicts(orders: tuple[Order, ...]) -> tuple[tuple[str, ...], ...]:
    per_target = defaultdict(lambda: defaultdict(list))
    for order in orders:
        if order.action in DIRECTIONAL_DECLARATIONS:
            family = ("pi" if order.action in PLUNDER_DECLARATIONS else "cp" if order.action in
                      POPULATION_LOADING_DECLARATIONS else "dp" if order.action in POPULATION_UNLOADING_DECLARATIONS
                      else "a" if order.action in ALLIANCE_DECLARATIONS else "mp")
            per_target[order.player, order.target, family][order.action].append(order.id)
    return tuple(sorted(tuple(sorted(ident for group in actions.values() for ident in group))
                        for actions in per_target.values() if len(actions) > 1))


def world_gift_conflicts(orders: tuple[Order, ...]) -> tuple[tuple[str, ...], ...]:
    by_actor_world = defaultdict(list)
    for order in orders:
        if order.action is Action.GIFT_WORLD:
            by_actor_world[order.player, order.subject].append(order.id)
    return tuple(sorted(tuple(sorted(ids)) for ids in by_actor_world.values() if len(ids) > 1))


def treasure_unload_conflicts(orders: tuple[Order, ...]) -> tuple[tuple[str, ...], ...]:
    by_actor_treasure = defaultdict(list)
    for order in orders:
        if order.action is Action.UNLOAD_TREASURE:
            by_actor_treasure[order.player, order.subject].append(order.id)
    return tuple(sorted(tuple(sorted(ids)) for ids in by_actor_treasure.values() if len(ids) > 1))


def exclusive_conflicts(orders: tuple[Order, ...], *, by_author=False) -> tuple[tuple[str, ...], ...]:
    """Au plus un ordre exclusif par flotte et, sur un monde, par groupe de vaisseaux de protection (VI, VP)."""
    by_fleet = defaultdict(list)
    for order in orders:
        # NBL-D398 (`by_author`, `complet/1`) : une flotte prise ce tour peut porter un ordre de l'ancien et du nouveau
        # propriétaire.
        author = order.player if by_author else None
        if order.action in BATTERY_FIRES:
            by_fleet[author, order.subject, BATTERY_FLEET_FIRES.get(order.action, "vp")].append(order.id)
        elif CATALOGUE[order.action].exclusive:
            by_fleet[author, order.subject].append(order.id)
    return tuple(sorted(tuple(sorted(ids)) for ids in by_fleet.values() if len(ids) > 1))


def _index(records, kind):
    if not isinstance(records, tuple) or any(not isinstance(record, kind) for record in records):
        raise InvalidTurn(f"types_invalides:{kind.__name__}")
    if any(not _label(record.id) for record in records):
        raise InvalidTurn(f"identifiant_invalide:{kind.__name__}")
    indexed = {record.id: record for record in sorted(records, key=lambda r: r.id)}
    if len(indexed) != len(records):
        raise InvalidTurn(f"identifiant_duplique:{kind.__name__}")
    return indexed


def valid_grants(players, grants) -> bool:
    """Vrai si `grants` est un registre de déclarations bien formé : paires (déclarant, bénéficiaire) de deux joueurs
    différents de la partie, triées et sans doublon."""
    return (type(grants) is tuple and all(
        type(pair) is tuple and len(pair) == 2 and all(_label(p) and p in players for p in pair)
        and pair[0] != pair[1] for pair in grants
    ) and grants == tuple(sorted(set(grants))))
