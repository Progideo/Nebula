"""Les ordres qu’un joueur virtuel envisage pour une de ses flottes."""

from collections import deque

from nebula.regles.orders import Action, Order, RouteOrder
from nebula.regles.state import Fleet, World
from .situation import Situation, carried_people, fleet_cargo
from .world_choices import Choice, order

NEAREST = 9  # Destinations gardées parmi celles à portée.
BOMB_COST = 25  # VC changés en une bombe.
MOST_IMPROVED = 8  # Mises en valeur qu'un monde accepte.


def fleet_choices(situation: Situation, fleet: Fleet) -> list[Choice]:
    if not fleet.vc + fleet.vt:
        return [()]  # Une flotte sans vaisseau ne bouge pas.
    world = situation.worlds[fleet.world]
    moves = [_move(situation, fleet, path) for path in _destinations(situation, fleet)]
    choices: list[Choice] = [(), *((move,) for move in moves)]
    for first in _cargo_orders(situation, fleet, world):
        choices += [first, *((*first, move) for move in moves)]
    choices += _attacks(situation, fleet, world)
    choices += _reinforcements(situation, fleet, world, moves)
    choices += _class_orders(situation, fleet, world, moves)
    return choices


def _destinations(situation: Situation, fleet: Fleet) -> list[tuple[str, ...]]:
    """Les trajets les plus utiles : vers des mondes à prendre, puis vers les mondes qui manquent de MP."""
    def appeal(path):
        world = situation.worlds[path[-1]]
        wealth = world.population + 5 * world.industries + 3 * world.mining_capacity
        wealth += 8 * (world.id in situation.unseen)
        return world.id not in situation.targets, situation.distance(world.id, situation.targets), -wealth, world.id

    def nearness(goals):
        return lambda path: (situation.distance(path[-1], goals), len(path), path[-1])

    paths = _paths(situation, fleet.world)
    kept = sorted(paths, key=appeal)[:NEAREST] + sorted(paths, key=nearness(situation.workshops))[:2]
    kept += sorted((path for path in paths if situation.production(path[-1])),
                   key=lambda path: (-situation.production(path[-1]), len(path), path[-1]))[:2]
    if situation.me.role == "marchand":
        kept += sorted(paths, key=nearness(situation.markets))[:4] if situation.markets else []
        kept += sorted((path for path in paths if situation.stock(path[-1])),
                       key=lambda path: (-situation.stock(path[-1]), len(path), path[-1]))[:3]
    return list(dict.fromkeys(kept))


def _paths(situation: Situation, start: str) -> list[tuple[str, ...]]:
    """Le plus court trajet vers chaque monde à portée. Il ne traverse ni trou noir, ni monde d'un autre joueur."""
    found: dict[str, tuple[str, ...]] = {start: ()}
    waiting = deque([start])
    while waiting:
        place = waiting.popleft()
        if len(found[place]) >= situation.me.dep or place != start and place in situation.rivals:
            continue
        for near in situation.links.get(place, ()):
            if near not in found and near not in situation.holes:
                found[near] = (*found[place], near)
                waiting.append(near)
    del found[start]
    return list(found.values())


def _move(situation: Situation, fleet: Fleet, path: tuple[str, ...]) -> Order:
    if len(path) == 1:
        return order(situation, Action.MOVE, fleet.id, path[0])
    return RouteOrder("-", situation.me.id, Action.ROUTE, fleet.id, None, None, path=path)


def _cargo_orders(situation: Situation, fleet: Fleet, world: World) -> list[Choice]:
    """Ce qui peut précéder un départ : décharger, charger."""
    merchant, own = situation.me.role == "marchand", world.owner == situation.me.id
    if fleet.cargo_mp:
        paid = 2 * world.industries  # Au-delà, une livraison ne rapporte rien : le reste sert au monde suivant.
        part = [(order(situation, Action.UNLOAD_MP, fleet.id, amount=paid),)] if 0 < paid < fleet.cargo_mp else []
        return [(order(situation, Action.UNLOAD_MP, fleet.id),)] + part * (not own) if own or merchant and paid else []
    spare = world.mp - (0 if merchant else min(world.industries, world.population))
    amount = min(spare, fleet_cargo(situation, fleet))
    return [(order(situation, Action.LOAD_MP, fleet.id, amount=amount),)] if own and amount > 0 else []


def _attacks(situation: Situation, fleet: Fleet, world: World) -> list[Choice]:
    choices = [(order(situation, Action.FIRE, fleet.id, other.id),) for other in situation.armed_fleets(world.id)[:4]]
    if world.owner != situation.me.id and world.vi + world.vp:
        choices.append((order(situation, Action.FIRE_PROTECTIONS, fleet.id),))
    return choices


def _reinforcements(situation: Situation, fleet: Fleet, world: World, moves: list[Order]) -> list[Choice]:
    """Garnir les flottes vides en orbite, ou les VI du monde."""
    choices = []
    empty = [f for f in situation.fleets if f.world == fleet.world and not f.vc + f.vt][:3]
    if empty and fleet.vc >= 4:
        share = fleet.vc // (len(empty) + 1)
        gifts = tuple(order(situation, Action.TRANSFER_VC, fleet.id, other.id, share) for other in empty)
        choices += [gifts, *((*gifts, move) for move in moves[:3])]
    if empty and situation.me.role == "marchand" and fleet.vt > len(empty) and not fleet.cargo_mp:
        share = fleet.vt // (len(empty) + 1)  # Plusieurs petites flottes livrent plus de mondes.
        choices.append(tuple(order(situation, Action.TRANSFER_VT, fleet.id, other.id, share) for other in empty))
    if world.owner == situation.me.id and fleet.vc >= 4:
        choices.append((order(situation, Action.TRANSFER_VC_TO_VI, fleet.id, amount=4),))
    if world.owner is None and not world.population and carried_people(situation, fleet.id):
        choices.append((order(situation, Action.UNLOAD_POPULATION, fleet.id),))
    return choices


def robots_needed(world: World) -> int:
    """Robots qui videraient ce monde de ses habitants : un pour quatre, et deux de réserve. Ils se lancent par deux."""
    return (world.population // 4 + 3) // 2 * 2


def _improvements(situation: Situation, fleet: Fleet, world: World, moves: list[Order]) -> list[Choice]:
    """Mettre en valeur, puis repartir avec les vaisseaux qui restent."""
    room, choices = min(fleet.vc, MOST_IMPROVED - situation.improved.get(world.id, 0)), []
    for amount in sorted({size for size in (1, 2, 4, room) if 0 < size <= room}):
        for kind in ("P", "CM"):
            meva = order(situation, Action.MEVA, fleet.id, kind, amount)
            choices += [(meva,), *((meva, move) for move in moves[:3] if fleet.vc + fleet.vt > amount)]
    return choices


def _class_orders(situation: Situation, fleet: Fleet, world: World, moves: list[Order]) -> list[Choice]:
    role = situation.me.role
    if role == "explorateur":
        return _improvements(situation, fleet, world, moves)
    if role == "marchand" and fleet.vc > 4:
        return [(order(situation, Action.CONVERT_VC_TO_VT, fleet.id, amount=fleet.vc // 2),)]
    if role != "robotron":
        return []
    choices = []
    bombs = situation.state.bombs
    if bombs is not None and fleet.id in bombs.fleets:
        if world.owner != situation.me.id and world.population:
            choices.append((order(situation, Action.DROP_BOMB, fleet.id),))
    elif fleet.vc > BOMB_COST:
        choices.append((order(situation, Action.BUILD_BOMB, fleet.id),))
    if world.owner != situation.me.id and world.population and fleet.vc >= 2:
        choices += [(order(situation, Action.ROBOT_ATTACK, fleet.id, amount=amount),)
                    for amount in sorted({min(2 * fleet.vc, robots_needed(world)), 2 * fleet.vc})]
        choices += [(order(situation, Action.FIRE_POPULATIONS, fleet.id),)]
        choices += [(order(situation, Action.FIRE_INDUSTRIES, fleet.id),)] if world.industries else []
    return choices
