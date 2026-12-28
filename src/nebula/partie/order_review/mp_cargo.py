"""MP et PC d’un lot : déchargements aux poids 8 et 9, chargements au poids 13."""

from collections import Counter

from nebula.partie.known_fleets import carried_people
from nebula.partie.known_worlds import lowest_population
from nebula.regles.logistics_turn import repeated_logistics
from nebula.regles.orders import POPULATION_UNLOADS, Action
from .diagnostic import Diagnostic, refuse, warn


def check_mp(lot):
    repeated = repeated_logistics(tuple(lot.mp_orders))
    yield from (Diagnostic("erreur", "ordres_mp_multiples_hors_tranche", group) for group in repeated)
    for order in lot.mp_orders:
        fleet = lot.fleets.get(order.subject)
        if fleet is None or lot.is_black_hole(fleet.world):
            yield refuse("flotte_logistique_non_autorisee", order)
        elif order.action is Action.UNLOAD_MP:
            if (order.amount or 0) > fleet.cargo_mp:
                yield refuse("cargaison_connue_mp_insuffisante", order)
        elif order.action is Action.LOAD_MP:
            yield from check_loading_place(lot, order, fleet)


def check_loading_place(lot, order, fleet):
    """On charge sur son monde ; ailleurs, il faut l'avoir pris avant le poids 13, ou l'accord de son propriétaire."""
    details = lot.under(fleet)
    if details is not None and details.owner == lot.view.player:
        return
    if fleet.world in lot.captures:
        yield warn("possession_a_verifier_au_poids_13", order)
    elif details is not None and details.owner is not None:
        yield warn("autorisation_chargement_mp_a_verifier", order)
    else:
        yield refuse("possession_monde_de_charge_non_etablie", order)


def check_pc(lot):
    """Les PC se prennent sur ce que le déchargement de MP du poids 8 laisse à bord. Sans quantité, il prend tout."""
    repeated = {ident for group in repeated_logistics(tuple(lot.mp_orders)) for ident in group}
    unloaded = Counter()
    for order in lot.mp_orders:
        fleet = lot.fleets.get(order.subject)
        if order.action is Action.UNLOAD_MP and fleet is not None and order.id not in repeated:
            amount = fleet.cargo_mp if order.amount is None else order.amount
            unloaded[fleet.id] = amount if amount <= fleet.cargo_mp else 0
    for order in lot.mp_orders:
        fleet = lot.fleets.get(order.subject)
        if (order.action is Action.UNLOAD_PC and fleet is not None and not lot.is_black_hole(fleet.world)
                and order.amount is not None and order.amount > fleet.cargo_mp - unloaded[fleet.id]):
            yield refuse("cargaison_pc_insuffisante", order)


def check_room(lot):
    """Chargements de plus de MP que la flotte n'aura de place, d'après les seuls ordres de l'auteur (NBL-D157).

    Les dons de vaisseaux des autres joueurs, inconnus, sont ignorés. Un monde que l'ouverture peut vider n'est pas
    contrôlé : le chargement n'y est pas certain.
    """
    late = []
    for order in lot.orders:
        fleet = lot.fleets.get(order.subject)
        if order.action is not Action.LOAD_MP or order.amount is None or fleet is None:
            continue
        details = lot.owned(fleet.world)
        room = free_room(lot, fleet) if details is not None and lowest_population(details) else None
        if room is not None and order.amount > room:
            late.append(order)
    if late:
        yield refuse("quantite_chargement_mp_hors_tranche", *sorted(late, key=lambda order: order.id))


def free_room(lot, fleet):
    """Place d'une flotte au poids 13 ; `None` si elle garde des VT dont la capacité (CAR) n'est pas connue."""
    vc, vt = lot.transfers.left(fleet, "vc"), max(0, lot.transfers.left(fleet, "vt"))
    improving = any(order.action is Action.RESEARCH_CAR for order in lot.orders)
    car = None if improving else lot.own_car
    if vt and car is None:
        return None
    return vc + vt * (car or 0) - lowest_cargo(lot, fleet, car or 1)


def lowest_cargo(lot, fleet, car):
    """MP et passagers encore à bord au poids 13, au moins. Un sondage peut faire perdre une part de la cargaison."""
    after_probes = max(0, fleet.vc - len(lot.probes.get(fleet.id, ()))) + fleet.vt * car
    probed = fleet.id in lot.probes
    mp = min(fleet.cargo_mp, after_probes) if probed else fleet.cargo_mp
    mine = [order for order in lot.orders if order.subject == fleet.id]
    for order in mine:
        if order.action in (Action.UNLOAD_MP, Action.UNLOAD_PC):
            mp = 0 if order.amount is None else mp - order.amount
    people = 0 if any(order.action in POPULATION_UNLOADS for order in mine) else carried_people(fleet)
    if probed:  # Les MP se perdent avant les passagers (NBL-D376).
        people = min(people, after_probes)
        mp = min(mp, after_probes - people)
    return max(0, mp) + people
