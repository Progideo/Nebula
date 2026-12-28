"""Itinéraire R02 et garde de périmètre des interactions au poids 14."""

from typing import TYPE_CHECKING, Mapping

if TYPE_CHECKING:
    pass


def connected_path(origin: str, path: tuple[str, ...], graph: Mapping[str, tuple[str, ...]]) -> bool:
    """Vérifie chaque liaison, sur le graphe réel ou le seul graphe publié."""
    for step in path:
        if step not in graph.get(origin, ()):
            return False
        origin = step
    return True
