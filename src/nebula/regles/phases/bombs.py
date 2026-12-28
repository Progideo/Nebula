"""Bombes : largage au poids 14, construction au poids 15 (R02 § VII.1.4 p. 39)."""

from collections import defaultdict
from dataclasses import replace

from ..orders import Action
from ..state import retyped_world
from .cargo import trim_cargo
from .faith import apply_faith_deaths, bomb_shares

BOMB_COST_VC = 25


def drop_bombs(turn) -> None:
    """Le monde visé perd toute vie, ses industries et ses protections. Seuls ses trésors et son nom restent.

    Une flotte largue même si elle vient d'être détruite (NBL-D97) ; les flottes en orbite ne souffrent pas.
    """
    start = len(turn.events)
    humans = {ident: world.population for ident, world in turn.worlds.items() if ident not in turn.robotized}
    droppers = defaultdict(list)
    for order in turn.orders:
        if order.action is Action.DROP_BOMB:
            fleet = turn.fleets[order.subject]
            turn.bomb_carriers.discard(fleet.id)
            droppers[fleet.world].append((fleet.id, order.player))
            turn.outcome(order)
            turn.event("14", "largage_bombe", fleet.id, order.player, fleet.world)
    for ident in sorted(droppers):
        devastate(turn, turn.worlds[ident], droppers[ident])
    apply_faith_deaths(turn, start, humans)


def devastate(turn, world, droppers) -> None:
    """Plusieurs bombes ne détruisent qu'une fois ; leurs auteurs se partagent les destructions."""
    ident = world.id
    robots = world.population if ident in turn.robotized else 0
    turn.event("14", "monde_bombe", ident, min(droppers)[1], world.owner, world.population)
    destroyed = {"populations_tuees_par_bombe": world.population - robots, "robots_detruits_par_bombe": robots,
                 "industries_detruites_par_bombe": world.industries,
                 "protections_detruites_par_bombe": world.vi + world.vp, "mp_detruites_par_bombe": world.mp}
    shares = bomb_shares(droppers, destroyed)
    for player, fleet, share in shares:
        for kind, amount in share.items():
            if amount:
                turn.event("14", kind, ident, player, world.owner, amount)
        ships = share["protections_detruites_par_bombe"]
        if ships and turn.players[player].role == "robotron":
            # Trace non publiée. Un auteur seul y figure par la flotte de son premier ordre.
            shooter = fleet if len(shares) > 1 else droppers[0][0]
            turn.event("14", "destruction_du_robotron", shooter, player, ident, ships)
    # La capacité minière tombe à 0 (NBL-D388) et l'historique de pillage disparaît (NBL-D319).
    turn.worlds[ident] = replace(retyped_world(world, mining=False, plundered=False, mining_capacity=0),
                                 owner=None, population=0, cap=0, industries=0, vi=0, vp=0, mp=0)
    turn.robotized.discard(ident)
    turn.bombed_worlds.add(ident)


def build_bombs(turn) -> None:
    """Poids 15 : 25 VC deviennent une bombe. Une flotte qui n'a plus rien d'autre la porte quand même (NBL-D350)."""
    for order in turn.orders:
        if order.action is not Action.BUILD_BOMB:
            continue
        fleet = turn.fleets[order.subject]
        if fleet.vc < BOMB_COST_VC:
            turn.outcome(order, "vc_insuffisants_au_poids_15")
            continue
        turn.fleets[fleet.id] = replace(fleet, vc=fleet.vc - BOMB_COST_VC)
        turn.bomb_carriers.add(fleet.id)
        turn.outcome(order)
        turn.event("15", "construction_bombe", fleet.id, order.player, fleet.world)
        trim_cargo(turn, "15", fleet.id)
