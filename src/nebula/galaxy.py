"""Graphe torique de brouillon, réservé à la création et à l'arbitrage."""

from collections import deque
from dataclasses import dataclass


VERSION = "graphe-torique/1"
ARCHIVE_VERSION = "archives/1"  # Tirage de `archive_galaxy`, réglé sur les parties d'origine (NBL-D402).
MIN_HOME_JUMPS = 6  # Choix du profil classique, voir référence § 2.


class GalaxyError(ValueError):
    pass


@dataclass(frozen=True)
class GalaxySpec:
    width: int
    height: int
    worlds: int
    players: int
    black_holes: int = 0
    density: int = 20  # Pourcentage d'ajout de chacune des liaisons locales libres.


@dataclass(frozen=True)
class MapWorld:
    id: str
    position: tuple[int, int]
    links: tuple[str, ...]
    black_hole: bool = False


@dataclass(frozen=True)
class DraftGalaxy:
    spec: GalaxySpec
    seed: int
    generator: str
    worlds: tuple[MapWorld, ...]
    starts: tuple[str, ...]  # Emplacements, pas comptes utilisateurs.


def _check_spec(spec: GalaxySpec):
    if type(spec) is not GalaxySpec:
        raise GalaxyError("parametres_incoherents")
    numbers = (spec.width, spec.height, spec.worlds, spec.players, spec.black_holes, spec.density)
    if (any(type(n) is not int for n in numbers)
            or spec.width < 1 or spec.height < 1
            or not 2 <= spec.worlds <= spec.width * spec.height
            or not 1 <= spec.players <= spec.worlds - spec.black_holes
            or spec.black_holes < 0 or not 0 <= spec.density <= 100):
        raise GalaxyError("parametres_incoherents")


def _bfs(graph, origin):
    found = {origin: 0}
    queue = deque([origin])
    while queue:
        current = queue.popleft()
        for neighbour in graph[current]:
            if neighbour in graph and neighbour not in found:
                found[neighbour] = found[current] + 1
                queue.append(neighbour)
    return found


def distances(draft: DraftGalaxy, start: str) -> dict[str, int]:
    """Nombre de liaisons de déplacement normal, sans aucun trou noir."""
    graph = {w.id: w.links for w in draft.worlds if not w.black_hole}
    if start not in graph:
        raise GalaxyError("depart_invalide")
    return _bfs(graph, start)


def validate_galaxy(draft: DraftGalaxy) -> None:
    """Refuse les cartes incohérentes, y compris après retouche manuelle."""
    if type(draft) is not DraftGalaxy or type(draft.worlds) is not tuple or type(draft.starts) is not tuple:
        raise GalaxyError("forme_brouillon_invalide")
    spec = draft.spec
    _check_spec(spec)
    if any(type(start) is not str for start in draft.starts):
        raise GalaxyError("depart_invalide")
    for world in draft.worlds:
        if (type(world) is not MapWorld or type(world.id) is not str or not world.id.strip()
                or type(world.black_hole) is not bool or type(world.links) is not tuple
                or any(type(other) is not str for other in world.links)):
            raise GalaxyError("forme_monde_invalide")
        if (type(world.position) is not tuple or len(world.position) != 2
                or any(type(n) is not int for n in world.position)):
            raise GalaxyError("position_invalide")
    if type(draft.seed) is not int or draft.generator not in (VERSION, ARCHIVE_VERSION):
        raise GalaxyError("provenance_invalide")
    if len(draft.worlds) != spec.worlds or sum(w.black_hole for w in draft.worlds) != spec.black_holes:
        raise GalaxyError("nombres_de_mondes_incoherents")
    worlds = {w.id: w for w in draft.worlds}
    positions = {w.position for w in draft.worlds}
    if len(worlds) != spec.worlds or len(positions) != spec.worlds:
        raise GalaxyError("mondes_ou_positions_dupliques")
    for world in draft.worlds:
        x, y = world.position
        if not (0 <= x < spec.width and 0 <= y < spec.height):
            raise GalaxyError("position_invalide")
        if not 1 <= len(world.links) <= 8:
            raise GalaxyError("degre_invalide")
        if len(set(world.links)) != len(world.links):
            raise GalaxyError("liaisons_dupliquees")
        if any(other == world.id or other not in worlds for other in world.links):
            raise GalaxyError("extremite_invalide")
    for world in draft.worlds:
        if any(world.id not in worlds[other].links for other in world.links):
            raise GalaxyError("liaison_non_reciproque")
    if (len(draft.starts) != spec.players or len(set(draft.starts)) != spec.players
            or any(i not in worlds or worlds[i].black_hole for i in draft.starts)):
        raise GalaxyError("depart_invalide")
    first = draft.starts[0]
    if len(_bfs({w.id: w.links for w in draft.worlds}, first)) != spec.worlds:
        raise GalaxyError("galaxie_non_connexe")
    if len(distances(draft, first)) != spec.worlds - spec.black_holes:
        raise GalaxyError("mondes_jouables_isoles")
    for index, start in enumerate(draft.starts):
        routes = distances(draft, start)
        if any(routes[other] < MIN_HOME_JUMPS for other in draft.starts[index + 1:]):
            raise GalaxyError("departs_trop_proches")
