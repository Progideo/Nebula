"""Les ordres qu’un joueur virtuel envisage pour un de ses mondes.

Chaque fonction rend des choix ; un choix est un petit groupe d’ordres donnés ensemble. « Ne rien faire » en est un.
"""

from typing import Optional

from nebula.regles.orders import Action, Order
from nebula.regles.state import Fleet, World
from .situation import Situation

Choice = tuple[Order, ...]
RESEARCH = (Action.RESEARCH_DEP, Action.RESEARCH_ATT, Action.RESEARCH_DEF)


def order(situation: Situation, action: Action, subject: str, target: Optional[str] = None,
          amount: Optional[int] = None) -> Order:
    """Un ordre sans identifiant : `player.py` les numérote quand tout est choisi."""
    return Order("-", situation.me.id, action, subject, target, amount)


def production_units(world: World) -> int:
    active = world.industries if world.active is None else world.active
    return min(active, world.mp, world.population)


def world_choices(situation: Situation, world: World) -> list[Choice]:
    units = production_units(world)
    present = sorted((f for f in situation.fleets if f.world == world.id), key=lambda f: (f.vc + f.vt, f.id))
    choices: list[Choice] = [()]
    if units > 0:
        choices += _ships(situation, world, units, present)
        choices += _research(situation, world, units, present)
        choices += _industries(situation, world, units, present)
        choices += _settlers(situation, world, units, present)
        if situation.me.role == "robotron":
            choices += _robots(situation, world, units, present)
        if situation.me.role == "marchand":
            choices += [_shared_out(situation, world, Action.BUILD_VT, units, present[-1:])] if present else []
            choices.append((order(situation, Action.RESEARCH_CAR, world.id, amount=units),))
    choices += _protections(situation, world, present)
    if (situation.me.role == "pirate" or situation.last) and getattr(world, "plunder_countdown", 0) <= 1:
        plunder = order(situation, Action.PLUNDER_WORLD, world.id)
        choices += [(plunder,), *((*choice, plunder) for choice in choices[1:2])]
    return choices


def _shared_out(situation: Situation, world: World, action: Action, units: int, fleets: list[Fleet]) -> Choice:
    """Des vaisseaux neufs, répartis entre ces flottes."""
    each, rest = divmod(units, len(fleets))
    return tuple(order(situation, action, world.id, fleet.id, each + (rank < rest))
                 for rank, fleet in enumerate(fleets) if each + (rank < rest))


def _ships(situation: Situation, world: World, units: int, present: list[Fleet]) -> list[Choice]:
    sizes = sorted(size for size in {1, 2, 3, 5, len(present)} if 0 < size <= min(units, len(present)))
    return [*(_shared_out(situation, world, Action.BUILD_VC, units, present[:size]) for size in sizes),
            (order(situation, Action.BUILD_VI, world.id, amount=units),)]


def _with_ships(situation: Situation, world: World, first: Choice, rest: int, present: list[Fleet]) -> Choice:
    """Les UP qui restent font des VC."""
    return first + (_shared_out(situation, world, Action.BUILD_VC, rest, present[:3]) if rest > 0 and present else ())


def _research(situation: Situation, world: World, units: int, present: list[Fleet]) -> list[Choice]:
    choices = []
    for action in RESEARCH:
        choices.append((order(situation, action, world.id, amount=units),))
        if units > 5 and present:
            third = units // 3
            choices.append(_with_ships(situation, world, (order(situation, action, world.id, amount=third),),
                                       units - third, present))
    return choices


def _industries(situation: Situation, world: World, units: int, present: list[Fleet]) -> list[Choice]:
    cost, choices = 4 if situation.me.role == "empereur" else 5, []
    if units >= cost:
        choices.append((order(situation, Action.BUILD_INDUSTRY, world.id, amount=units // cost),))
    if units >= 2 * cost and present:
        half = units // cost // 2
        choices.append(_with_ships(situation, world, (order(situation, Action.BUILD_INDUSTRY, world.id, amount=half),),
                                   units - cost * half, present))
    if world.population >= world.cap * .95:
        choices.append((order(situation, Action.RAISE_POPULATION_CAP, world.id, amount=units),))
    return choices


def _settlers(situation: Situation, world: World, units: int, present: list[Fleet]) -> list[Choice]:
    """Émigrer vers un monde neutre voisin, seul ou plusieurs à la fois."""
    robots = world.id in (situation.state.robots or ())
    action = Action.EMIGRATE_ROBOTS if robots else Action.EMIGRATE
    neutral = [near for near in situation.links[world.id]
               if near not in situation.holes and situation.worlds[near].owner is None
               and not (robots and near in situation.unseen)]  # Des robots n'émigrent que vers un monde déjà vu.
    neutral.sort(key=lambda near: (-situation.worlds[near].population, near))
    choices = []
    for near in neutral[:3]:
        for amount in sorted({1, min(3, units)}):
            first = (order(situation, action, world.id, near, amount),)
            choices.append(_with_ships(situation, world, first, units - amount, present))
    if len(neutral) > 1 and units >= 2:
        everywhere = tuple(order(situation, action, world.id, near, 1) for near in neutral[:units])
        choices.append(_with_ships(situation, world, everywhere, units - len(everywhere), present))
    return choices


def _robots(situation: Situation, world: World, units: int, present: list[Fleet]) -> list[Choice]:
    half = max(1, units // 2)
    choices = [(order(situation, Action.BUILD_ROBOTS, world.id, amount=units),),
               _with_ships(situation, world, (order(situation, Action.BUILD_ROBOTS, world.id, amount=half),),
                           units - half, present)]
    if world.id in (situation.state.robots or ()) and world.population >= 4:
        spare = world.population // 4 * 2  # Deux robots font un VC.
        choices += [(order(situation, Action.ROBOTS_TO_VC, world.id, fleet.id, spare),) for fleet in present[:2]]
    return choices


def _protections(situation: Situation, world: World, present: list[Fleet]) -> list[Choice]:
    """Ce que font les VI et les VP : des industries, des tirs, ou des VC pour une flotte."""
    choices, needed = [], {"empereur": 4, "missionnaire": 5}.get(situation.me.role, 6)
    if world.vi >= needed:
        choices.append((order(situation, Action.CONVERT_VI_TO_INDUSTRY, world.id, amount=world.vi // needed),))
    for fleet in situation.armed_fleets(world.id)[:2]:
        choices += [(order(situation, action, world.id, fleet.id),)
                    for action, ships in ((Action.FIRE_VI, world.vi), (Action.FIRE_VP, world.vp)) if ships]
    if world.vi > 3 and present:
        choices.append((order(situation, Action.TRANSFER_VI_TO_FLEET, world.id, present[-1].id, world.vi),))
    return choices
