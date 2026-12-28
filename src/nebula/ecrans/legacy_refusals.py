"""Pourquoi une ligne du mode Legacy ne donne pas d'ordre, en une phrase (NBL-D505).

Tout se dit d'après le seul rapport du joueur : une phrase ne lui apprend rien qu'il ne puisse déjà y lire.
"""

from re import findall
from typing import Optional

from nebula.partie.draft_route import decode_path, graph_of, links_of
from nebula.partie.order_families import DIPLOMATIC_ORDERS, GENERAL_ORDERS, TREASURE_ORDERS
from nebula.partie.order_text import Fields, Shortcut
from nebula.regles.orders import CATALOGUE, MOVEMENTS, Action, action_supported

IMPOSSIBLE = "Cet ordre n’est pas possible d’après votre rapport."
UNKNOWN = "Cette ligne n’est pas un ordre reconnu. Voyez l’aide-mémoire des ordres."


def refusal(desk, action: Action, fields: Fields) -> str:
    """La cause la plus simple d'un refus. À n'appeler que pour un ordre refusé."""
    if not action_supported(desk.profile, action):
        return "Cet ordre n’existe pas dans une partie CRUEL."
    subject, target = fields["sujet"], fields.get("cible")
    if (action in DIPLOMATIC_ORDERS or action is Action.DECLARE_JIHAD) and target not in desk.recipients:
        return unknown_player(target)
    if fields.get("quantite") is not None and not int(fields["quantite"][:18]):
        return "Le nombre doit être d’au moins 1."
    if action in TREASURE_ORDERS:
        return _treasure(desk, subject)
    if action in GENERAL_ORDERS:
        return IMPOSSIBLE
    if CATALOGUE[action].historical.startswith("F_"):
        fleet = _own_fleet(desk, subject)
        if fleet is None:
            return _not_mine(subject)
        if action in MOVEMENTS:
            return _route(desk, fleet, (target,) if action is Action.MOVE else decode_path(fields["chemin"]))
        place = fleet.world
    else:
        if all(world.id != subject for world in desk.view.worlds):
            return f"Le monde {subject} n’est pas dans votre rapport."
        place = subject
    return _aim(desk, action, place, target) or IMPOSSIBLE


def unknown_player(name: Optional[str]) -> str:
    if name is not None and name.isdigit():
        return "Écrivez le pseudonyme du joueur, pas son numéro : les joueurs n’ont pas de numéro sur ce site."
    return f"Vous ne connaissez pas de joueur « {name} »."


def shortcut_refusal(desk, shortcut: Shortcut) -> str:
    """Un raccourci que l'enregistrement n'a pas pu développer."""
    if shortcut.player is not None:
        return unknown_player(shortcut.player) if shortcut.player not in desk.recipients else IMPOSSIBLE
    if _own_fleet(desk, shortcut.fleet) is None:
        return _not_mine(shortcut.fleet)
    if shortcut.target is None:
        return f"Aucun chemin vers votre monde de départ en {_steps(desk)}."
    return f"Aucun chemin connu vers le monde {shortcut.target} en {_steps(desk)}."


def _own_fleet(desk, ident: Optional[str]):
    return next((fleet for fleet in desk.view.own_fleets if fleet.id == ident), None)


def _not_mine(fleet: Optional[str]) -> str:
    return f"La flotte {fleet} n’est pas à vous."


def _steps(desk) -> str:
    return f"{desk.view.dep} déplacement{'s' if desk.view.dep > 1 else ''} (votre DEP)"


def _treasure(desk, ident: str) -> str:
    if all(piece.id != ident for piece in getattr(desk.report, "own_treasures", ())):
        return f"Le trésor {ident} n’est pas à vous."
    return IMPOSSIBLE


def _route(desk, fleet, path: tuple[str, ...]) -> str:
    links, graph, here = links_of(desk.view), graph_of(desk.view), fleet.world
    for step in path:
        if step not in links.get(here, ()):
            return f"Les mondes {here} et {step} ne sont pas reliés d’après votre carte."
        if step not in graph.get(here, ()):
            return f"Le monde {here} est un trou noir : le trajet s’arrête là."
        here = step
    return f"Ce trajet est trop long : au plus {_steps(desk)}." if len(path) > desk.view.dep else IMPOSSIBLE


def _aim(desk, action: Action, place: str, target: Optional[str]) -> Optional[str]:
    """Une flotte visée doit être au même endroit ; un monde visé doit être voisin."""
    aimed = findall(r"([MF])_[a-z]", CATALOGUE[action].historical)[1:]
    if target is None or not aimed:
        return None
    if aimed[0] == "M":
        return None if target in links_of(desk.view).get(place, ()) else (
            f"Les mondes {place} et {target} ne sont pas reliés d’après votre carte.")
    present = {fleet.id for fleet in (*desk.view.own_fleets, *desk.report.foreign_fleets) if fleet.world == place}
    return None if target in present else f"La flotte {target} n’est pas sur le monde {place} dans votre rapport."
