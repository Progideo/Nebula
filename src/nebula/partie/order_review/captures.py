"""Mondes que le lot peut prendre au poids 5, en y envoyant des populations."""

from nebula.partie.known_worlds import CONVERTED_DETAILS, lowest_population
from nebula.regles.errors import UnsupportedScenario
from nebula.regles.orders import Action
from nebula.regles.phases.arrivals import emigration_parts
from .people_cargo import unload_pool

ROBOT_LANDINGS = (Action.EMIGRATE_ROBOTS, Action.UNLOAD_ROBOTS)
HUMAN_LANDINGS = (Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS)


def possible_captures(lot) -> frozenset[str]:
    """Le lot peut ensuite s'en servir : y charger, en retirer des vaisseaux. Le tour vérifiera la prise."""
    settled = {order.target for order in lot.emigrations
               if lot.can_emigrate(order) and may_be_neutral(lot, order.target)}
    return frozenset({ident for ident in settled if prevails(lot, ident)} | landed_worlds(lot))


def robot_captures(lot) -> frozenset[str]:
    """Mondes neutres où le lot envoie des robots. Ils s'y battent d'abord : la prise dépend du tour."""
    aimed = {order.target if order.action is Action.EMIGRATE_ROBOTS else lot.fleet_worlds.get(order.subject)
             for order in lot.orders if order.action in ROBOT_LANDINGS}
    return frozenset(ident for ident in aimed if lot.fresh(ident) is not None and may_be_neutral(lot, ident))


def may_be_neutral(lot, ident) -> bool:
    details = lot.fresh(ident)
    return details is None or details.owner is None


def landed_worlds(lot) -> set[str]:
    """Mondes neutres, sans population après l'ouverture, où le lot débarque des populations (NBL-D126, NBL-D396)."""
    found = set()
    for order in lot.orders:
        fleet = lot.fleets.get(order.subject) if order.action in HUMAN_LANDINGS else None
        details = lot.under(fleet)
        if (details is not None and details.owner is None and not lowest_population(details)
                and (order.amount or unload_pool(order.action, fleet))):
            found.add(fleet.world)
    return found


def prevails(lot, target) -> bool:
    """Les émigrés de l'auteur l'emportent-ils sur ceux de chaque autre Foi que son propre lot envoie ?

    Un converti émigré compte pour sa Foi, pas pour l'auteur (NBL-D53, NBL-D54). La réponse n'est « oui » que si elle
    l'est quels que soient les morts de la surpopulation, à l'ouverture. À égalité, le monde n'est pas pris. Les
    émigrés des autres joueurs restent inconnus.
    """
    departures = [departure for subject in sorted({o.subject for o in lot.emigrations if o.target == target})
                  if (departure := possible_departures(lot, subject, target)) is not None]
    if not departures or not all(shares for _, shares in departures):
        return False
    rivals = {faith for faith, _ in departures} - {None, lot.view.player}
    return all(sum(min(own - (converts if faith == rival else 0) for own, converts in shares)
                   for faith, shares in departures) > 0
               for rival in rivals | {None})


def possible_departures(lot, subject, target):
    """`(Foi, [(émigrés de l'auteur, convertis d'une autre Foi)])` d'un monde vers la cible, un couple par ouverture
    possible ; `None` si ce monde n'est pas à l'auteur."""
    details = lot.owned(subject)
    if details is None:
        return None
    claims = [order for order in lot.emigrations if order.subject == subject]
    converted, faith = ((details.converts, details.faith) if isinstance(details, CONVERTED_DETAILS) else (0, None))
    shares = []
    for people, converts in possible_openings(details, converted):
        try:
            parts = emigration_parts(claims, people, converts)
        except UnsupportedScenario:
            continue  # Trop d'émigrés dans ce cas : `totals` refuse l'ordre.
        own = sum(parts[order.id][0] for order in claims if order.target == target)
        faithful = sum(parts[order.id][1] for order in claims if order.target == target)
        shares.append((own + faithful, 0) if faith == lot.view.player else (own, faithful))
    return faith, shares


def possible_openings(details, converted):
    """Chaque `(non-convertis, convertis)` que la surpopulation peut laisser sur un monde de l'auteur."""
    others = details.population - converted
    excess = max(0, details.population - details.cap) if converted else 0
    for dead_converts in range(min(excess, converted) + 1):
        for dead_others in range(min(excess - dead_converts, others) + 1):
            yield others - dead_others, converted - dead_converts
