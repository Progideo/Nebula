"""Poids 14, deuxième partie : déplacements, embuscades et trous noirs."""

from dataclasses import dataclass, field, replace

from ..ambush_turn import ambush_legs, plan_fleet_ambushes, route_trail
from ..battery_turn import ambush_worlds
from ..black_hole_turn import plan_black_hole_passage
from ..destruction_scores import Destruction
from ..orders import BATTERY_FIRES, CATALOGUE, MOVEMENTS, Action
from ..result import BlackHoleOutcome, Event
from .cargo import shed_people


@dataclass
class Travel:
    """Ce qui se décide avant le premier déplacement, sur la position de départ de toutes les flottes."""

    exits: tuple[str, ...]  # Mondes où un trou noir peut faire sortir une flotte.
    passages: dict = field(default_factory=dict)  # {flotte: (passage, flotte à la sortie)} des sauts vers un trou noir.
    ambushes: dict = field(default_factory=dict)


def movements(turn, battle) -> None:
    travel = Travel(tuple(sorted(world.id for world in turn.worlds.values() if world.kind == "ordinaire")))
    for order in turn.orders:
        fleet = turn.fleets.get(order.subject)
        if (order.action is Action.MOVE and turn.worlds[order.target].kind == "trou_noir"
                and fleet.vc + fleet.vt):
            travel.passages[fleet.id] = black_hole_passage(turn, travel, order, fleet, order.target)
    if any(order.action is Action.ROUTE for order in turn.orders):
        travel.ambushes = plan_ambushes(turn, battle, travel)
        credit_ambushes(turn, battle, travel)
    for order in turn.orders:
        if order.action in MOVEMENTS:
            move(turn, travel, order)


def black_hole_passage(turn, travel, order, fleet, hole):
    """Tire le monde de sortie et les pertes."""
    return plan_black_hole_passage(turn.state.game, turn.state.turn, fleet, hole, travel.exits,
                                   turn.players[order.player].car, turn.draw, turn.people_aboard().get(fleet.id, 0))


def route_steps(turn, order):
    """Étapes d'un trajet, jusqu'au premier trou noir compris (NBL-D367)."""
    for index, step in enumerate(order.path):
        if turn.worlds[step].kind == "trou_noir":
            return order.path[:index + 1]
    return order.path


def destination(turn, travel, order):
    """Mondes où passe et s'arrête une flotte."""
    if order.action is Action.ROUTE:
        return route_steps(turn, order)
    return (travel.passages[order.subject][0].exit if order.subject in travel.passages else order.target,)


def plan_ambushes(turn, battle, travel):
    """Les vaisseaux en guerre qui n'ont rien fait d'autre ce tour tirent sur les trajets ennemis (R02 § VII.1.5)."""
    moving = tuple((order, destination(turn, travel, order)) for order in turn.orders
                   if order.action in MOVEMENTS and turn.fleets[order.subject].vc + turn.fleets[order.subject].vt)
    busy = {order.subject for order in turn.orders if CATALOGUE[order.action].exclusive
            and order.action not in BATTERY_FIRES and not gift_by_another(turn, order)}
    busy.update(fleet.id for fleet in turn.fleets.values() if fleet.owner in turn.truces)
    # Les tirs du tour ne réduisent que les flottes en mouvement : celles qui embusquent tirent avec tous les vaisseaux
    # qu'elles avaient avant d'être visées (NBL-D436).
    travellers = {order.subject for order, _ in moving}
    squadrons = {ident: fleet if ident in travellers else battle.fleets[ident] for ident, fleet in turn.fleets.items()}
    return plan_fleet_ambushes(
        moving, squadrons, ambush_worlds(turn.orders, battle.worlds, turn.truces, battle.fires.refused),
        battle.combatants, busy, suppressed=turn.ambush_bans, alliances=frozenset(turn.alliances), jihads=turn.aims,
        aboard={ident: tuple(cargo.get(ident, 0) for cargo in turn.living) for ident in turn.people_aboard()})


def gift_by_another(turn, order) -> bool:
    """Offrir une flotte l'empêche d'embusquer, si l'ordre vient de son propriétaire (NBL-D463, NBL-D481)."""
    return order.action is Action.GIFT_FLEET and turn.fleets[order.subject].owner != order.player


def credit_ambushes(turn, battle, travel) -> None:
    """Les destructions d'une embuscade vont au propriétaire de la flotte ou du monde qui l'a tendue."""
    means = {"vc": ("embuscade", "vaisseaux"), "vt": ("embuscade", "vaisseaux"),
             "n": ("cargaison", "populations"), "c": ("cargaison", "populations")}
    for order in turn.orders:
        for leg in ambush_legs(travel.ambushes.get(order.subject)) if order.action is Action.ROUTE else ():
            for kind, author, amount, from_world in leg.losses:
                owner = (battle.worlds if from_world else turn.fleets)[author].owner if kind in means else None
                if owner is not None and amount:
                    battle.destructions.append(Destruction(owner, *means[kind], amount, order.player, leg.world))


def move(turn, travel, order) -> None:
    fleet = turn.fleets[order.subject]
    if not fleet.vc + fleet.vt:
        turn.outcome(order, "flotte_vide")
    elif fleet.id in travel.passages:
        cross_black_hole(turn, order, fleet, travel.passages[fleet.id])
    elif order.action is Action.ROUTE:
        follow_route(turn, travel, order, fleet)
    else:
        turn.outcome(order)
        turn.fleets[fleet.id] = replace(fleet, world=order.target)
        turn.event("14", "deplacement", fleet.id, order.player, order.target)


def follow_route(turn, travel, order, fleet) -> None:
    """Vidée par une embuscade, la flotte s'arrête sur le monde de l'embuscade (NBL-D167)."""
    ambush = travel.ambushes.get(fleet.id)
    steps = route_steps(turn, order)
    stopped = ambush is not None and not ambush.survivor.vc + ambush.survivor.vt
    arrival = steps[ambush.step] if stopped else steps[-1]
    engulfed = not stopped and turn.worlds[arrival].kind == "trou_noir"
    if not engulfed:
        turn.outcome(order, "flotte_vide" if stopped else None)
    fleet = replace(ambush.survivor if ambush else fleet, world=arrival)
    turn.fleets[fleet.id] = fleet
    registers = dict(zip(("n", "c", "r"), turn.living))
    for leg in ambush_legs(ambush):
        for kind, _, amount, _ in leg.losses:
            if kind in registers:
                registers[kind][fleet.id] -= amount
    turn.events.extend(route_trail(fleet.id, order.player, steps[:-1] if engulfed else steps, ambush, Event))
    if engulfed:
        cross_black_hole(turn, order, fleet, black_hole_passage(turn, travel, order, fleet, arrival))


def cross_black_hole(turn, order, fleet, planned) -> None:
    passage, arrived = planned
    turn.fleets[fleet.id] = arrived
    turn.outcomes.append(BlackHoleOutcome(order.id, order.player, "14", True, passage))
    turn.event("14", "traversee_trou_noir", fleet.id, order.player, passage.entrance)
    turn.event("14", "sortie_trou_noir", fleet.id, order.player, passage.exit)
    room = arrived.vc + arrived.vt * turn.players[order.player].car - arrived.cargo_mp
    losses = (passage.vc_lost, passage.vt_lost, passage.mp_lost, *shed_people(turn, arrived, room))
    for kind, amount in zip(("vc", "vt", "mp", "n", "c", "r"), losses):
        if amount:
            turn.event("14", f"perte_{kind}_trou_noir", fleet.id, order.player, amount=amount)
