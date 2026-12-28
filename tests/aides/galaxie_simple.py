"""Petites galaxies tirées au sort pour les tests. Le jeu, lui, emploie `nebula.creation.archive_galaxy`."""

from random import Random

from nebula.creation.galaxy import (
    MIN_HOME_JUMPS, VERSION, DraftGalaxy, GalaxyError, GalaxySpec, MapWorld, _bfs, _check_spec, validate_galaxy,
)


def _neighbours(spec, position):
    x, y = position
    return {((x + dx) % spec.width, (y + dy) % spec.height)
            for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - {position}


def _generate(spec, seed, rng):
    origin = rng.randrange(spec.width), rng.randrange(spec.height)
    graph = {origin: set()}
    frontier = _neighbours(spec, origin)
    order = [origin]
    while len(order) < spec.worlds:
        position = rng.choice(sorted(frontier))
        adjacent = _neighbours(spec, position)
        parent = rng.choice(sorted(adjacent & graph.keys()))
        graph[position] = {parent}
        graph[parent].add(position)
        order.append(position)
        frontier.discard(position)
        frontier |= adjacent - graph.keys()

    for source in sorted(graph):
        for target in sorted((_neighbours(spec, source) & graph.keys()) - graph[source]):
            if source < target and rng.randrange(100) < spec.density:
                graph[source].add(target)
                graph[target].add(source)

    count = spec.worlds - spec.black_holes
    normal = {p: graph[p] for p in order[:count]}
    known = set(normal)
    starts = [rng.choice(sorted(known))]
    nearest = _bfs(normal, starts[0])
    while len(starts) < spec.players:
        farthest = max(nearest.values())
        if farthest < MIN_HOME_JUMPS:
            return None
        next_start = rng.choice(sorted(p for p in nearest if nearest[p] == farthest))
        starts.append(next_start)
        for p, length in _bfs(normal, next_start).items():
            nearest[p] = min(nearest[p], length)

    ids = {position: str(i + 1) for i, position in enumerate(order)}
    worlds = tuple(MapWorld(ids[p], p, tuple(sorted(ids[q] for q in graph[p])), p not in known)
                   for p in order)
    return DraftGalaxy(spec, seed, VERSION, worlds, tuple(ids[p] for p in starts))


def generate_galaxy(spec: GalaxySpec, seed: int) -> DraftGalaxy:
    """Produit un brouillon déterministe ou refuse, sans rapprocher les départs."""
    _check_spec(spec)
    if type(seed) is not int:
        raise GalaxyError("graine_invalide")
    rng = Random(seed)
    for _ in range(24):
        draft = _generate(spec, seed, rng)
        if draft is not None:
            validate_galaxy(draft)
            return draft
    raise GalaxyError("generation_impossible_avec_ces_parametres")
