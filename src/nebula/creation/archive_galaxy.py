"""Carte tirée au hasard sur le modèle des parties d'origine (NBL-D402).

Au tour 0 de 18 parties de 1997 à 2003, toutes les liaisons suivent une ligne, une colonne ou une diagonale. Chaque départ a
trois voisins et, à un ou deux près, autant de mondes que les autres à deux puis à trois sauts.
Les liaisons et les trous noirs sont en plus répartis également autour des départs.
"""

from math import ceil, sqrt
from random import Random

from .galaxy import ARCHIVE_VERSION, DraftGalaxy, GalaxyError, GalaxySpec, MapWorld, validate_galaxy
from .map_balance import NearLinks, level_links

FILLING = 0.71      # Part des cases occupées (de 0,60 à 0,87 dans les archives).
LINKS = 3.4         # Liaisons par monde, en moyenne (de 2,8 à 5,2).
SECOND_RING = 10    # Mondes à deux sauts au plus de chaque départ, dont trois voisins (de 7 à 15, le plus souvent 9 à 11).
THIRD_RING = 8      # Mondes de plus à trois sauts (de 6 à 12).
_LONGEST = 7


class _Map:
    def __init__(self, rng: Random, width: int, height: int):
        self.rng, self.width, self.height = rng, width, height
        self.links = {}

    def steps(self, one, other):
        """Écart en colonnes et en lignes, par le plus court chemin sur le tore."""
        dx, dy = abs(one[0] - other[0]), abs(one[1] - other[1])
        return min(dx, self.width - dx), min(dy, self.height - dy)

    def length(self, one, other):
        return max(self.steps(one, other))

    def straight(self, one, other):
        dx, dy = self.steps(one, other)
        return dx == 0 or dy == 0 or dx == dy

    def join(self, one, other):
        self.links[one].add(other)
        self.links[other].add(one)

    def room(self, *cells, most=8):
        return all(len(self.links[cell]) < most for cell in cells)


def _homes(board: _Map, players: int) -> list:
    """Départs au hasard, puis écartés les uns des autres par petites touches."""
    cells = [(x, y) for x in range(board.width) for y in range(board.height)]
    homes = board.rng.sample(cells, players)

    def apart(cell, others):
        return min(max(steps) + 0.3 * sum(steps) for steps in (board.steps(cell, other) for other in others))

    for _ in range(12):
        for i in range(players):
            others = homes[:i] + homes[i + 1:]
            if others:
                homes[i] = max([*board.rng.sample(cells, min(40, len(cells))), homes[i]], key=lambda cell: apart(cell, others))
    if len(set(homes)) != players:
        raise GalaxyError("departs_trop_proches")
    return homes


def generate_archive_galaxy(worlds: int, players: int, black_holes: int, seed: int) -> DraftGalaxy:
    """Brouillon déterministe, ou `GalaxyError` si ce tirage n'aboutit pas : l'appelant essaie une autre graine."""
    if any(type(n) is not int for n in (worlds, players, black_holes, seed)) or players < 2 or black_holes < 0:
        raise GalaxyError("parametres_incoherents")
    if worlds < players * (1 + SECOND_RING) + black_holes + 1:
        raise GalaxyError("parametres_incoherents")
    rng = Random(seed)
    width = ceil(sqrt(worlds / FILLING))
    board = _Map(rng, width, ceil(worlds / FILLING / width))
    homes = _homes(board, players)
    taken = set(homes)
    others = rng.sample([(x, y) for x in range(width) for y in range(board.height) if (x, y) not in taken], worlds - players)
    cells = homes + others
    board.links = {cell: set() for cell in cells}
    free, realm = set(others), {home: [] for home in homes}
    first, second = {}, {}  # Monde → départ dont il est voisin, puis à deux sauts.
    for step in range(SECOND_RING):
        for home in rng.sample(homes, players):  # Chacun prend à son tour le monde libre le plus proche, en ligne droite.
            roots = [home] if step < 3 else realm[home][:3]
            cost, _, root, cell = min(((board.length(cell, root) + 3 * (len(board.links[root]) > 5), rng.random(), root, cell)
                                       for cell in sorted(free) for root in roots if board.straight(cell, root)),
                                      default=(_LONGEST, 0, None, None))
            if cost > 4:
                raise GalaxyError("depart_trop_isole")
            free.discard(cell)
            realm[home].append(cell)
            board.join(root, cell)
            (first if step < 3 else second)[cell] = home
    holes = set(rng.sample(sorted(free), black_holes))
    _connect(board, cells, homes, first, second, holes, target=round(worlds * LINKS / 2))

    names = [str(i) for i in rng.sample(range(1, worlds + 1), worlds)]  # Tirés au sort : l'ordre trahirait la carte.
    name = dict(zip(cells, names))
    draft = DraftGalaxy(
        GalaxySpec(width, board.height, worlds, players, black_holes, density=0), seed, ARCHIVE_VERSION,
        tuple(sorted((MapWorld(name[cell], cell, tuple(sorted(name[other] for other in board.links[cell])), cell in holes)
                      for cell in cells), key=lambda world: int(world.id))),
        tuple(name[home] for home in homes))
    validate_galaxy(draft)
    return draft


def _connect(board: _Map, cells, homes, first, second, holes, target: int) -> None:
    """Relie tout l'univers sans ajouter de monde à deux sauts d'un départ, ni rapprocher deux départs de moins de six."""
    rng, links = board.rng, board.links
    homes = set(homes)

    def allowed(one, other):
        if one in homes or other in homes:
            return False
        mine, theirs = (first.get(cell) or second.get(cell) for cell in (one, other))
        if one in first or other in first or one in second and other in second:
            return mine == theirs
        return True

    pairs = sorted((board.length(one, other) + 0.9 * rng.random(), one, other)
                   for i, one in enumerate(cells) for other in cells[i + 1:]
                   if board.length(one, other) <= _LONGEST and board.straight(one, other) and allowed(one, other))
    plain = [pair for pair in pairs if pair[1] not in holes and pair[2] not in holes]
    reach = {home: set() for home in homes}  # Mondes à trois sauts de chaque départ.

    def third(one, other):
        if other in second:
            one, other = other, one
        return (second[one], other) if one in second and other not in second and other not in first else None

    def fits(one, other):
        found = third(one, other)
        return found is None or found[1] in reach[found[0]] or len(reach[found[0]]) < THIRD_RING

    def join(one, other):
        found = third(one, other)
        if found:
            reach[found[0]].add(found[1])
        board.join(one, other)

    parent = {cell: cell for cell in cells}

    def root(cell):
        while parent[cell] != cell:
            parent[cell] = parent[parent[cell]]
            cell = parent[cell]
        return cell

    for one in cells:
        for other in sorted(links[one]):
            parent[root(one)] = root(other)
    for strict in (True, False):  # L'univers entier d'abord ; l'égalité à trois sauts cède s'il le faut.
        for _, one, other in plain:
            if root(one) != root(other) and board.room(one, other, most=7) and (not strict or fits(one, other)):
                parent[root(one)] = root(other)
                join(one, other)
    for _, one, other in plain:
        found = third(one, other)
        if found and found[1] not in reach[found[0]] and fits(one, other) and board.room(one, other):
            join(one, other)
    _open_holes(board, pairs, holes, second)
    rings = {home: (*([world for world in ring if ring[world] == home] for ring in (first, second)), reach[home])
             for home in homes}
    near = NearLinks(links, rings)
    level_links(near, [pair for pair in plain if near.near(pair[1]) or near.near(pair[2])],
                lambda one, other: board.room(one, other) and fits(one, other), join, rng)
    far = [pair for pair in plain if not near.near(pair[1]) and not near.near(pair[2])]
    missing = target - sum(map(len, links.values())) // 2
    for _ in range(60 * len(cells) if far else 0):  # Le reste va loin des départs, de préférence en liaisons courtes.
        if missing <= 0:
            break
        _, one, other = min(rng.choice(far), rng.choice(far))
        if other not in links[one] and board.room(one, other):
            join(one, other)
            missing -= 1


def _open_holes(board: _Map, pairs, holes, second) -> None:
    """Relie chaque trou noir à un, deux ou trois mondes, jamais à moins de quatre sauts d'un départ."""
    for hole in sorted(holes):
        exits = [other if one == hole else one for _, one, other in pairs if hole in (one, other)]
        exits = [cell for cell in exits if cell not in holes and cell not in second and board.room(cell)]
        if not exits:
            raise GalaxyError("trou_noir_isole")
        for cell in exits[:board.rng.choice((1, 2, 2, 3))]:
            board.join(hole, cell)
