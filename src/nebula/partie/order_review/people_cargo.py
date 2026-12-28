"""Chargements et déchargements de populations, de convertis et de robots, d’après le rapport publié."""

from nebula.partie.known_fleets import carried_converts, carried_population, carried_robots
from nebula.partie.known_worlds import lowest_population, robotized
from nebula.regles.order_checks import repeated_population_orders
from nebula.regles.orders import POPULATION_LOADS, POPULATION_UNLOADS, Action
from .diagnostic import Diagnostic, refuse, warn


def check_people(lot):
    repeated = {ident for group in repeated_population_orders(tuple(lot.people_orders)) for ident in group}
    if repeated:
        yield Diagnostic("erreur", "ordres_populations_multiples", tuple(sorted(repeated)))
    for order in lot.people_orders:
        fleet = lot.fleets.get(order.subject)
        if fleet is None or lot.is_black_hole(fleet.world):
            yield refuse("flotte_logistique_non_autorisee", order)
        elif order.action is Action.LOAD_ROBOTS:
            yield from check_robot_load(lot, order, fleet)
        elif order.action is Action.UNLOAD_ROBOTS:
            yield from check_robot_unload(lot, order, fleet)
        else:
            yield from check_humans(lot, order, fleet)


def check_humans(lot, order, fleet):
    """Non-convertis et convertis. Chez un autre joueur, il faut son accord, que le rapport ne dit pas (NBL-D123)."""
    refusal = human_refusal(lot, order, fleet)
    if refusal is not None:
        yield refuse(refusal, order)
        return
    details, unloading = lot.under(fleet), order.action in POPULATION_UNLOADS
    if details.owner is None:
        yield warn("prise_par_dechargement_a_verifier" if unloading else "prise_avant_chargement_a_verifier", order)
        return
    if details.owner != lot.view.player:
        yield warn("autorisation_dechargement_populations_a_verifier" if unloading
                   else "autorisation_chargement_populations_a_verifier", order)
    if details.cap == 0 and details.population:  # La surpopulation peut vider ce monde, qui devient neutre.
        yield warn("possession_au_poids_5_a_verifier" if unloading else "possession_au_poids_13_a_verifier", order)


def human_refusal(lot, order, fleet):
    details = lot.under(fleet)
    if details is None:
        return "cargaison_populations_monde_d_autrui_hors_tranche"
    if details.owner is None:
        if order.action in POPULATION_LOADS and fleet.world not in lot.captures:
            return "possession_au_poids_13_requise"
        if order.action in POPULATION_UNLOADS and lowest_population(details):
            return "dechargement_sur_monde_neutre_peuple"
    if order.action is Action.LOAD_CONVERTS and lot.given_role not in (None, "missionnaire"):
        return "convertis_reserves_au_missionnaire"
    if order.action not in POPULATION_UNLOADS:
        return None
    pool, converts = unload_pool(order.action, fleet), order.action is Action.UNLOAD_CONVERTS
    if not pool:
        return "aucun_converti_a_decharger" if converts else "aucune_population_a_decharger"
    if order.amount is not None and order.amount > pool:
        return "cargaison_convertis_insuffisante" if converts else "cargaison_populations_insuffisante"
    return None


def unload_pool(action, fleet) -> int:
    """Passagers publiés que l'ordre de déchargement peut prendre."""
    if action is Action.UNLOAD_CONVERTS:
        return carried_converts(fleet)
    if action is Action.UNLOAD_POPULATIONS:
        return carried_population(fleet) + carried_converts(fleet)
    return carried_population(fleet)


def check_robot_load(lot, order, fleet):
    details = lot.under(fleet)
    if details is None or details.owner is None:
        yield refuse("possession_au_poids_13_requise", order)
    elif not robotized(details):
        yield refuse("aucun_robot_sur_monde_humain", order)
    else:
        yield warn("robots_apres_les_mp_et_les_non_convertis_au_poids_13", order)
        yield warn("chargement_peut_vider_le_monde", order)
        if details.owner != lot.view.player:
            yield warn("autorisation_chargement_populations_a_verifier", order)


def check_robot_unload(lot, order, fleet):
    """Des robots débarqués attaquent les humains du monde (R02 § IV.2 p. 15)."""
    refusal = robot_unload_refusal(lot, order, fleet)
    if refusal is not None:
        yield refuse(refusal, order)
        return
    details = lot.under(fleet)
    yield warn("robots_traites_comme_une_attaque", order)
    if details.owner is None:
        yield warn("prise_par_dechargement_a_verifier", order)
    elif details.owner != lot.view.player:
        yield warn("autorisation_dechargement_populations_a_verifier", order)
    elif not robotized(details):
        yield warn("population_au_poids_5_a_verifier", order)


def robot_unload_refusal(lot, order, fleet):
    details, carried = lot.under(fleet), carried_robots(fleet)
    if not carried:
        return "aucun_robot_a_decharger"
    if order.amount is not None and order.amount > carried:
        return "cargaison_robots_insuffisante"
    if details is None:
        return "dechargement_robots_monde_non_observe_hors_tranche"
    if details.owner is None and lowest_population(details):
        return "dechargement_sur_monde_neutre_peuple"
    if lot.sends_humans(fleet.world):
        return "emigration_robots_et_populations_hors_tranche"
    return None
