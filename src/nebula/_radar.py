"""Localise sur le graphe courant, sans changer les droits d'observation."""

from typing import AbstractSet, TYPE_CHECKING

if TYPE_CHECKING:
    from .coloniser import World


def radar_coordinates(worlds: tuple["World", ...], visible: AbstractSet[str],
                      player: str, level: int) -> dict[str, tuple[int, int]]:
    """Un voisin localisé n'étend pas la vue et ne révèle pas sa nature.

    Le sondage d'un trou noir en révèle la nature, mais ni les voisins ni une
    nouvelle position exacte par ce seul fait. Un ancrage ordinaire visible
    peut localiser cette même connexion indépendamment au RAD 3.
    """
    if type(level) is not int or level not in (0, 1, 2, 3):
        raise ValueError("niveau_radar_invalide")
    if level == 0:
        return {}
    sightings = tuple(w for w in worlds if w.id in visible and w.kind == "ordinaire")
    if level == 1:
        return {w.id: w.coordinates for w in sightings if w.owner == player}
    positions = {w.id: w.coordinates for w in sightings}
    if level == 3:
        neighbors = {other for w in sightings for other in w.links}
        positions.update((w.id, w.coordinates) for w in worlds if w.id in neighbors)
    return positions
