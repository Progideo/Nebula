"""Contrôle de chaque ordre donné à un monde.

Un contrôle rend les refus et les avertissements de l'ordre. S'il l'admet, il inscrit sa dépense au lot.
"""

from nebula.partie.known_worlds import BlackHoleIntel, PlunderedWorldIntel, robotized
from nebula.regles.orders import (
    ALL_RESEARCH_ACTIONS, BATTERY_FIRES, BATTERY_FLEET_FIRES, BUILD_ACTIONS, EMIGRATIONS, INDUSTRY_ACTIONS,
    ROBOT_ACTIONS, WORLD_PROBES, Action,
)
from .diagnostic import refuse, warn


def check_name(lot, order):
    if order.subject not in lot.worlds or lot.is_black_hole(order.subject):
        yield refuse("monde_a_nommer_indisponible", order)


def check_gift(lot, order):
    if order.subject not in lot.worlds or lot.is_black_hole(order.subject):
        yield refuse("monde_a_offrir_indisponible", order)


def check_plunder(lot, order):
    site = lot.worlds.get(order.subject)
    if site is None or isinstance(site, BlackHoleIntel):
        yield refuse("monde_a_piller_indisponible", order)
    elif isinstance(site, PlunderedWorldIntel) and site.seen_turn == lot.view.turn and site.plunder_countdown > 1:
        yield refuse("pillage_monde_en_recuperation", order)


def check_ambush_ban(lot, order):
    """« Z m » retient les vaisseaux de l'auteur sur tout monde qu'il connaît, même s'il n'est pas à lui (NBL-D437)."""
    if order.subject not in lot.worlds:
        yield refuse("annulation_embuscade_monde_non_possede", order)


def check_probe(lot, order):
    if not lot.can_probe_from_world(order):
        yield refuse("sondage_monde_ou_liaison_non_autorise", order)


def check_construction(lot, order):
    if lot.can_build(order):
        lot.expenses[order.subject].append(order)
    else:
        yield refuse("construction_source_ou_flotte_non_autorisee", order)


def check_robots(lot, order):
    reason = lot.robot_refusal(order)
    if reason is not None:
        yield refuse(reason, order)
        return
    lot.robot_uses[order.subject].append(order)
    if order.action is Action.BUILD_ROBOTS:
        if not robotized(lot.owned(order.subject)):
            yield warn("robots_attaquent_le_monde", order)  # Ils y tuent des habitants (NBL-D389).
        lot.expenses[order.subject].append(order)


def check_research(lot, order):
    if lot.owned(order.subject) is None:
        yield refuse("recherche_monde_non_possede", order)
    else:
        lot.expenses[order.subject].append(order)
        yield warn("credit_de_recherche_non_publie", order)


def check_raised_cap(lot, order):
    if lot.owned(order.subject) is None:
        yield refuse("agrandissement_monde_non_possede", order)
    else:
        lot.expenses[order.subject].append(order)


def check_spying(lot, order):
    if lot.owned(order.subject) is None:
        yield refuse("espionnage_monde_non_possede", order)
    else:
        lot.expenses[order.subject].append(order)


def check_industry(lot, order):
    if not lot.usable(order.subject):
        yield refuse("industrie_monde_non_possede", order)
        return
    claims = lot.conversions if order.action is Action.CONVERT_VI_TO_INDUSTRY else lot.expenses
    claims[order.subject].append(order)
    if lot.owned(order.subject) is None:
        yield warn("industrie_si_le_monde_est_pris", order)
    if not lot.role_on(lot.fresh(order.subject)):
        yield warn("cout_classe_non_publie", order)


def check_emigration(lot, order):
    if not lot.can_emigrate(order):
        yield refuse("source_ou_liaison_non_autorisee", order)
        return
    lot.expenses[order.subject].append(order)
    if robotized(lot.owned(order.subject)):
        yield refuse("emigration_non_convertis_monde_robotise", order)  # Ses robots partent par « E x R » (NBL-D90).
    target = lot.worlds.get(order.target)
    # Même vu robotisé à un tour passé : il l'est sans doute encore (NBL-D87).
    if target is not None and robotized(target.details):
        yield refuse("emigration_vers_monde_robotise_hors_tranche", order)


def check_robot_emigration(lot, order):
    """« E x R », vers un monde vu ce tour : sinon, l'issue de l'arrivée est inconnue (NBL-D93)."""
    details = lot.owned(order.subject)
    if details is None or order.target not in lot.worlds[order.subject].links:
        yield refuse("source_ou_liaison_non_autorisee", order)
    elif not robotized(details):
        yield refuse("emigration_robots_monde_humain", order)
    elif lot.is_black_hole(order.target):
        yield refuse("emigration_trou_noir_hors_tranche", order)
    elif lot.fresh(order.target) is None:
        yield refuse("emigration_robots_monde_non_observe_hors_tranche", order)
    elif lot.sends_humans(order.target):
        yield refuse("emigration_robots_et_populations_hors_tranche", order)
    else:
        lot.expenses[order.subject].append(order)
        lot.robot_uses[order.subject].append(order)


def check_battery_fire(lot, order):
    """Tir des VI ou des VP de son monde, y compris de ceux que le lot y ajoute (NBL-D359)."""
    if not lot.usable(order.subject):
        yield refuse("tir_des_protections_monde_non_possede", order)
    elif order.action in BATTERY_FLEET_FIRES:
        if lot.fire_targets.get(order.target) != order.subject:
            yield refuse("tir_flottes_ou_orbite_non_autorise", order)
    elif robotized(lot.fresh(order.subject)):
        yield refuse("tir_des_vp_sur_monde_robotise", order)


CHECKS = {
    **dict.fromkeys(WORLD_PROBES, check_probe),
    **dict.fromkeys(BUILD_ACTIONS, check_construction),
    **dict.fromkeys(ROBOT_ACTIONS, check_robots),
    **dict.fromkeys(ALL_RESEARCH_ACTIONS, check_research),
    **dict.fromkeys(INDUSTRY_ACTIONS, check_industry),
    **dict.fromkeys(EMIGRATIONS, check_emigration),
    **dict.fromkeys(BATTERY_FIRES, check_battery_fire),
    Action.NAME_WORLD: check_name,
    Action.GIFT_WORLD: check_gift,
    Action.PLUNDER_WORLD: check_plunder,
    Action.SUPPRESS_AMBUSH: check_ambush_ban,
    Action.RAISE_POPULATION_CAP: check_raised_cap,
    Action.SPY: check_spying,
    Action.EMIGRATE_ROBOTS: check_robot_emigration,
}
