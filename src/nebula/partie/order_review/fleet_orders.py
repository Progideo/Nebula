"""Contrôle de chaque ordre donné à une flotte, à un trésor ou contre un joueur.

Un contrôle rend les refus et les avertissements de l'ordre.
"""

from nebula.partie.known_fleets import TotalFleet, carries_bomb
from nebula.regles.orders import COMBAT_ACTIONS, POSTURES, PROTECTION_FIRES, WORLD_FIRE_ACTIONS, Action, Order
from nebula.regles.route_turn import connected_path
from .diagnostic import refuse, warn


def check_posture(lot, order):
    if order.subject not in lot.fleets:
        yield refuse("posture_flotte_non_possedee", order)


def check_gift(lot, order):
    """Aussi une flotte vue chez un autre, que l'auteur compte prendre ou pirater ce tour (NBL-D398)."""
    named = type(order.target) is str and order.target.strip()
    if order.subject not in lot.fleet_worlds or not named or order.amount is not None:
        yield refuse("ordre_de_cadeau_invalide", order)


def check_jihad(lot, order):
    """Même refus pour soi, un inconnu ou un joueur jamais rencontré : il ne révèle pas qui joue (NBL-D62)."""
    if order.target == lot.view.player or order.target not in lot.view.encounters:
        yield refuse("cible_de_jihad_non_autorisee", order)


def check_treasure_load(lot, order):
    """Le trésor lui-même n'est pas contrôlé : il peut arriver sur place avant le poids 12."""
    if order.target not in lot.fleet_worlds:
        yield refuse("flotte_destinataire_indisponible", order)


def check_probe(lot, order):
    if not lot.can_probe(order):
        yield refuse("sondage_flotte_ou_liaison_non_autorisee", order)


def check_meva(lot, order):
    fleet = lot.fleets.get(order.subject)
    if fleet is None or fleet.world not in lot.worlds or lot.is_black_hole(fleet.world):
        yield refuse("meva_flotte_ou_monde_non_autorise", order)
    else:
        lot.meva[fleet.id].append(order)


def check_world_fire(lot, order):
    """Tir sur les populations ou les industries du monde où est la flotte, quel qu'en soit le propriétaire."""
    fleet = lot.fleets.get(order.subject)
    if lot.under(fleet) is None:
        yield refuse("tir_monde_ou_orbite_non_autorise", order)
    elif lot.transfers.ships_left(fleet) <= 0:
        yield refuse("flotte_vide_pour_tir", order)
    elif (order.action in (Action.FIRE_POPULATIONS, Action.CONDITIONAL_POPULATIONS)
          and any(other.target == fleet.world and other.action is not Action.EMIGRATE for other in lot.emigrations)):
        # Des convertis émigrés peuvent y rejoindre une autre Foi : le partage des pertes n'est pas réglé (NBL-D183).
        yield refuse("tir_populations_et_emigration_convertis_hors_tranche", order)


def check_protection_fire(lot, order):
    fleet = lot.fleets.get(order.subject)
    details = lot.under(fleet)
    if details is None or not (details.vi or details.vp):
        yield refuse("tir_protections_ou_orbite_non_autorise", order)
    elif lot.transfers.ships_left(fleet) <= 0:
        yield refuse("flotte_vide_pour_tir", order)


def check_fleet_fire(lot, order):
    fleet = lot.fleets.get(order.subject)
    if (fleet is None or type(order.target) is not str or order.amount is not None
            or lot.fire_targets.get(order.target) != fleet.world):
        yield refuse("tir_flottes_ou_orbite_non_autorise", order)
    elif lot.transfers.ships_left(fleet) <= 0:
        yield refuse("flotte_vide_pour_tir", order)
    elif seen_empty(lot, order.target):
        # Sans effet sur la cible, un tir direct reste une agression : il peut déclencher une riposte (NBL-D164).
        yield warn("cible_vide_au_rapport", order)


def seen_empty(lot, ident) -> bool:
    return any(not (fleet.total if isinstance(fleet, TotalFleet) else fleet.vc + fleet.vt)
               for fleet in lot.foreign_fleets if fleet.id == ident)


def check_robot_attack(lot, order):
    """Classe et VC nécessaires : `deposit_guard`, qui lit la fiche du joueur."""
    if order.target is not None or type(order.amount) is not int or order.amount <= 0:
        yield refuse("attaque_robots_ordre_invalide", order)
    elif lot.under(lot.fleets.get(order.subject)) is None:
        yield refuse("attaque_robots_flotte_ou_orbite_non_autorisee", order)
    elif order.amount % 2:
        yield refuse("robots_quantite_non_multiple", order)


def check_bomb(lot, order):
    """VC nécessaires à la construction : `deposit_guard`."""
    fleet = lot.fleets.get(order.subject)
    if type(order) is not Order or order.target is not None or order.amount is not None:
        yield refuse("bombe_ordre_invalide", order)
    elif fleet is None:
        yield refuse("bombe_flotte_invalide", order)
    elif order.action is Action.BUILD_BOMB:
        others = [other.action for other in lot.orders if other.subject == order.subject and other.id != order.id]
        if Action.BUILD_BOMB in others:
            yield refuse("constructions_de_bombe_multiples", order)
        elif carries_bomb(fleet) and Action.DROP_BOMB not in others:
            yield refuse("bombe_deja_transportee", order)
    elif not carries_bomb(fleet):
        yield refuse("bombe_absente", order)
    elif lot.under(fleet) is None:
        yield refuse("bombe_flotte_ou_orbite_non_autorisee", order)


def check_move(lot, order):
    fleet = lot.fleets.get(order.subject)
    origin = lot.worlds.get(fleet.world) if fleet is not None else None
    if origin is None or order.target not in origin.links or lot.view.dep < 1:
        yield refuse("flotte_ou_liaison_non_autorisee", order)
    else:
        yield from check_ships_to_move(lot, order, fleet, "flotte_ou_liaison_non_autorisee")


def check_route(lot, order):
    fleet = lot.fleets.get(order.subject)
    if fleet is None or len(order.path) > lot.dep or not connected_path(fleet.world, order.path, lot.links):
        yield refuse("trajet_non_autorise", order)
        return
    if len(order.path) > lot.view.dep:
        yield warn("dep_a_verifier_apres_recherche", order)
    yield from check_ships_to_move(lot, order, fleet, "trajet_non_autorise")


def check_ships_to_move(lot, order, fleet, refusal):
    """Une flotte vide ne part pas, sauf si un autre joueur présent peut lui donner des vaisseaux au poids 11."""
    if lot.transfers.ships_left(fleet) <= 0:
        yield (warn("flotte_non_vide_apres_transferts", order) if others_present(lot, fleet.world)
               else refuse(refusal, order))


def others_present(lot, ident) -> bool:
    me = lot.view.player
    details = lot.fresh(ident)
    return (details is not None and details.owner not in (None, me)
            or any(fleet.world == ident and fleet.owner not in (None, me) for fleet in lot.foreign_fleets))


CHECKS = {
    **dict.fromkeys(POSTURES, check_posture),
    **dict.fromkeys(WORLD_FIRE_ACTIONS, check_world_fire),
    **dict.fromkeys(PROTECTION_FIRES, check_protection_fire),
    **dict.fromkeys(COMBAT_ACTIONS, check_fleet_fire),
    Action.GIFT_FLEET: check_gift,
    Action.DECLARE_JIHAD: check_jihad,
    Action.LOAD_TREASURE: check_treasure_load,
    Action.PROBE_VC: check_probe,
    Action.MEVA: check_meva,
    Action.ROBOT_ATTACK: check_robot_attack,
    Action.DROP_BOMB: check_bomb,
    Action.BUILD_BOMB: check_bomb,
    Action.MOVE: check_move,
    Action.ROUTE: check_route,
}
