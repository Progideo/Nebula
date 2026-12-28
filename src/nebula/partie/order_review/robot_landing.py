"""Ordres du lot sur un monde d’autrui où ce même lot débarque des robots.

Le débarquement, au poids 5, peut prendre ce monde, le vider, ou échouer. Un ordre qui n'aurait plus de sens dans l'un
de ces cas est refusé ; un ordre qui serait seulement sans effet reçoit un avertissement (NBL-D144).
"""

from collections import Counter

from nebula.partie.known_fleets import carried_robots
from nebula.partie.known_worlds import robotized
from nebula.regles.orders import PROTECTION_FIRES, WORLD_FIRE_ACTIONS, Action
from .diagnostic import refuse, warn

# Refusés, sauf si le monde est pris à coup sûr : il est alors à l'auteur au poids 11 (NBL-D259).
REINFORCEMENTS = frozenset((Action.TRANSFER_VC_TO_VP, Action.TRANSFER_VC_TO_VI))
REFUSED = PROTECTION_FIRES | REINFORCEMENTS
UNCERTAIN = frozenset((Action.UNLOAD_MP, Action.LOAD_MP, Action.LOAD_POPULATION, Action.LOAD_ROBOTS,
                       Action.ROBOT_ATTACK, Action.DROP_BOMB, *WORLD_FIRE_ACTIONS))


def check_robot_landings(lot):
    disputed = disputed_worlds(lot)
    if not disputed:
        return
    for _, landings in sorted(disputed.items()):
        yield warn("monde_d_autrui_pris_ou_vide_au_poids_5", *landings)
    taken = surely_taken(lot, disputed)
    there = [order for order in lot.by_id
             if order.subject in lot.fleets and lot.fleets[order.subject].world in disputed]
    refused = [order for order in there if order.action in REFUSED
               and not (order.action in REINFORCEMENTS and lot.fleets[order.subject].world in taken)]
    if refused:
        yield refuse("ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche", *refused)
    uncertain = [order for order in there if order.action in UNCERTAIN]
    if uncertain:
        yield warn("possession_apres_dechargement_de_robots_a_verifier", *uncertain)


def disputed_worlds(lot):
    """`{monde d'un autre joueur: [débarquements de robots]}`."""
    disputed = {}
    for order in lot.orders:
        fleet = lot.fleets.get(order.subject) if order.action is Action.UNLOAD_ROBOTS else None
        details = lot.under(fleet)
        if details is not None and details.owner not in (None, lot.view.player):
            disputed.setdefault(fleet.world, []).append(order)
    return disputed


def surely_taken(lot, disputed) -> set[str]:
    """Mondes que le débarquement prend quoi que fassent les autres joueurs.

    Il faut que personne d'autre ne puisse y envoyer de renforts : ni flotte d'un autre joueur sur place, ni monde relié
    qui soit à un autre ou qu'on n'ait pas vu ce tour (NBL-D265).
    """
    landed = certain_landings(lot, disputed)
    occupied = {fleet.world for fleet in lot.foreign_fleets if fleet.owner not in (None, lot.view.player)}
    return {ident for ident, robots in landed.items()
            if ident not in occupied and overwhelms(lot.fresh(ident), robots)
            and not any(may_send_people(lot, neighbour) for neighbour in lot.links[ident])}


def certain_landings(lot, disputed) -> Counter:
    """Robots débarqués sur chaque monde, sauf si un autre ordre du lot peut en changer l'issue."""
    landed, spoiled = Counter(), set()
    for order in lot.orders:
        fleet = lot.fleets.get(order.subject)
        orbit = fleet.world if fleet is not None else None
        if order.action is Action.UNLOAD_ROBOTS and orbit in disputed:
            carried = carried_robots(fleet)
            robots = carried if order.amount is None else order.amount
            if robots > carried or any(other.subject == fleet.id and other.id != order.id
                                       and other.action not in REINFORCEMENTS for other in lot.orders):
                spoiled.add(orbit)
            else:
                landed[orbit] += robots
        elif order.target in disputed or order.subject in disputed:
            spoiled.add(order.target if order.target in disputed else order.subject)
        elif orbit in disputed and order.action not in REFUSED:
            spoiled.add(orbit)
    return Counter({ident: robots for ident, robots in landed.items() if ident not in spoiled})


def overwhelms(details, robots) -> bool:
    """Ces robots l'emportent-ils, même si le propriétaire dépense tout son budget en robots (NBL-D266, NBL-D397) ?"""
    if robotized(details):
        return robots > details.robots + min(details.industries, details.population, details.mp)
    return 4 * (robots - 1) >= details.population


def may_send_people(lot, ident) -> bool:
    details = lot.fresh(ident)
    return details is None or details.owner not in (None, lot.view.player)
