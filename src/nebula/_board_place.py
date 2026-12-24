"""Placement automatique des mondes sans coordonnées, par recherche locale reproductible (NBL-D382)."""

from functools import lru_cache
from math import exp
from random import Random
from threading import Lock
from typing import Iterable, Mapping

from ._board_paths import world_order

Cell = tuple[int, int]
_WAYS = tuple((x, y) for x in (-1, 0, 1) for y in (-1, 0, 1) if x or y)
_LENGTHS = (1, 1, 1, 1, 2, 2, 3, 4)  # Longueurs de liaison essayées, les plus courtes plus souvent.
_FAULT = 8  # Prix d'un défaut, face à 1 par case de longueur en trop.
_HOT, _COLD = 4.0, .25
# Des bornes en nombre d'essais, pas en secondes : la même carte donne toujours la même proposition.
_STEPS, _STARTS = 20000, 6
_ONE = Lock()  # Un seul calcul à la fois : les autres joueurs gardent un site réactif.


def gap(a: Cell, b: Cell, sizes) -> Cell:
    """Écart le plus court de `a` à `b`, en passant par le bord si la taille du tore est connue."""
    return tuple(n - m if not size else _short(n - m, size) for m, n, size in zip(a, b, sizes))


def _short(step: int, size: int) -> int:
    turned = (step + size // 2) % size - size // 2
    return -turned if 2 * abs(turned) == size and (step > 0) != (turned > 0) else turned  # Demi-tour : même trait dans les deux sens.


def straight(step: Cell) -> bool:
    return not step[0] or not step[1] or abs(step[0]) == abs(step[1])


def _key(cell, sizes) -> Cell:
    return tuple(n % size if size else n for n, size in zip(cell, sizes))


def between(a: Cell, b: Cell, sizes) -> list[Cell]:
    """Cases qu'une liaison droite traverse entre ses deux mondes."""
    dx, dy = gap(a, b, sizes)
    count = max(abs(dx), abs(dy))
    if count < 2 or not straight((dx, dy)):
        return []
    return [_key((a[0] + dx // count * n, a[1] + dy // count * n), sizes) for n in range(1, count)]


class _Board:
    """Places en cours, avec les cases prises et les cases traversées tenues à jour."""

    def __init__(self, fixed: Mapping[str, Cell], beside, sizes):
        self.fixed, self.beside, self.sizes = fixed, beside, sizes
        self.at: dict[str, Cell] = {}
        self.taken: dict[Cell, str] = {}
        self.over: dict[Cell, int] = {}
        for ident, cell in fixed.items():
            self.at[ident] = _key(cell, sizes)
            self.taken[self.at[ident]] = ident
        if all(sizes):  # Sans la taille du tore, une liaison publiée plus longue qu'une case passe par le bord.
            for ident in fixed:
                self._lines(ident, 1, [other for other in beside[ident] if other in fixed and other > ident])

    def _lines(self, ident, change, others: Iterable[str]):
        for other in others:
            if other in self.at:
                for cell in between(self.at[ident], self.at[other], self.sizes):
                    self.over[cell] = self.over.get(cell, 0) + change

    def put(self, ident, cell):
        self.at[ident] = cell
        self.taken[cell] = ident
        self._lines(ident, 1, self.beside[ident])

    def lift(self, ident):
        self._lines(ident, -1, self.beside[ident])
        del self.taken[self.at.pop(ident)]

    def price(self, ident, cell) -> tuple[int, int]:
        """Défauts et longueur en trop dus à ce monde sur cette case libre, les autres restant en place."""
        bad, long, taken = self.over.get(cell, 0), 0, self.taken
        for other in self.beside[ident]:
            spot = self.at.get(other)
            if spot is not None:
                dx, dy = gap(cell, spot, self.sizes)
                size = max(abs(dx), abs(dy))
                if size > 1:
                    long += size - 1
                    if dx and dy and abs(dx) != abs(dy):
                        bad += 1
                    else:
                        bad += sum(c in taken for c in between(cell, spot, self.sizes))
        return bad, long

    def spots(self, ident) -> list[Cell]:
        near = set()
        for other in self.beside[ident]:
            if other in self.at:
                x, y = self.at[other]
                near.update(_key((x + dx * n, y + dy * n), self.sizes) for dx, dy in _WAYS for n in range(1, 4))
        return sorted(cell for cell in near if cell not in self.taken)


def _build(board: _Board, free, start, dice: Random):
    """Pose les mondes un par un, d'abord ceux qui ont le plus de voisins déjà posés."""
    waiting = set(free)
    while waiting:
        ident = max(sorted(waiting, key=world_order),
                    key=lambda i: (sum(o in board.at for o in board.beside[i]), len(board.beside[i]) + dice.random()))
        choices = [(_cost(board.price(ident, cell)), dice.random(), cell) for cell in board.spots(ident)]
        cell = min(choices)[2] if choices else _key(start[ident], board.sizes)
        tries = 0
        while cell in board.taken or tries < 200 and board.over.get(cell):
            tries += 1
            cell = _key((cell[0] + dice.randint(-1, 1), cell[1] + dice.randint(-1, 1)), board.sizes)
        board.put(ident, cell)
        waiting.remove(ident)


def _cost(price) -> int:
    return _FAULT * price[0] + price[1]


def _anneal(board: _Board, free, dice: Random, steps: int):
    """Recuit : des déplacements au hasard, de moins en moins tolérés quand ils dégradent la carte."""
    movable = [i for i in free if board.beside[i]]
    bad, long = _total(board, movable)
    least, kept = (bad, long), dict(board.at)
    for step in range(steps if movable else 0):
        if least == (0, 0):
            break
        heat = _HOT * (_COLD / _HOT) ** (step / steps)
        ident = dice.choice(movable)
        old = board.at[ident]
        other = dice.choice(board.beside[ident])
        x, y = board.at[other]
        dx, dy = dice.choice(_WAYS)
        n = dice.choice(_LENGTHS)
        cell = _key((x + dx * n, y + dy * n), board.sizes)
        if cell == old:
            continue
        rival = board.taken.get(cell)
        if rival is not None and (rival in board.fixed or rival == ident):
            continue
        board.lift(ident)
        b0, l0 = board.price(ident, old)
        if rival is not None:  # Échange de deux mondes.
            board.lift(rival)
            b1, l1 = board.price(rival, cell)
            b0, l0 = b0 + b1, l0 + l1
            # `ident` était absent quand `rival` est compté, comme au retour.
            b2, l2 = board.price(rival, old)
            board.put(rival, old)
        else:
            b2 = l2 = 0
        b3, l3 = board.price(ident, cell)
        bad1, long1 = b2 + b3 - b0, l2 + l3 - l0
        worse = _FAULT * bad1 + long1
        if worse <= 0 or dice.random() < exp(-worse / heat):
            board.put(ident, cell)
            bad, long = bad + bad1, long + long1
            if (bad, long) < least:
                least, kept = (bad, long), dict(board.at)
        else:
            if rival is not None:
                board.lift(rival)
                board.put(rival, cell)
            board.put(ident, old)
    return least, kept


def _total(board: _Board, movable) -> tuple[int, int]:
    """Défauts et longueurs de toute la carte : chaque monde est compté quand il est retiré, puis tout est remis."""
    bad = long = 0
    cells = {}
    for ident in movable:
        cells[ident] = board.at[ident]
        board.lift(ident)
        b, l = board.price(ident, cells[ident])
        bad, long = bad + b, long + l
    for ident, cell in cells.items():
        board.put(ident, cell)
    return bad, long


def arrange(fixed: Mapping[str, Cell], start: Mapping[str, Cell], edges, sizes) -> dict[str, Cell]:
    """Meilleure place trouvée pour chaque monde de `start`, jamais moins bonne que `start` : peu de défauts, puis liaisons courtes."""
    with _ONE:
        return dict(_arrange(tuple(fixed.items()), tuple(start.items()), tuple(edges), tuple(sizes)))


@lru_cache(maxsize=32)
def _arrange(fixed, start, edges, sizes) -> tuple[tuple[str, Cell], ...]:
    fixed, start = dict(fixed), dict(start)
    beside: dict[str, list[str]] = {ident: [] for ident in (*fixed, *start)}
    for one, other in edges:
        beside[one].append(other)
        beside[other].append(one)
    if all(sizes) and sizes[0] * sizes[1] < len(beside):
        sizes = (0, 0)
    free, best = sorted(start, key=world_order), None
    board = _Board(fixed, beside, sizes)
    spots = {ident: _key(cell, sizes) for ident, cell in start.items()}
    if len({*spots.values(), *board.taken}) == len(beside):
        for ident, cell in spots.items():
            board.put(ident, cell)
        best = _total(board, free), None
    for attempt in range(_STARTS if best is None or best[0] != (0, 0) else 0):
        board, dice = _Board(fixed, beside, sizes), Random(attempt)
        _build(board, free, start, dice)
        found = _anneal(board, free, dice, _STEPS)
        if best is None or found[0] < best[0]:
            best = found
        if not best[0][0]:
            break
    return tuple((start if best[1] is None else _unfolded(fixed, best[1], beside, free, sizes)).items())


def _unfolded(fixed, at, beside, free, sizes) -> dict[str, Cell]:
    """Dessine chaque monde du côté du bord où sont ses voisins, sans déborder de plus de deux cases."""
    drawn, waiting = dict(fixed), list(free)
    while waiting:
        ident = max(waiting, key=lambda i: sum(o in drawn for o in beside[i]))
        near = [drawn[o] for o in beside[ident] if o in drawn]
        drawn[ident] = tuple(
            min((n + turn for turn in ((0, -size, size) if size else (0,)) if not size or -2 <= n + turn < size + 2),
                key=lambda n: sum(abs(n - cell[axis]) for cell in near)) for axis, (n, size) in enumerate(zip(at[ident], sizes)))
        waiting.remove(ident)
    return {ident: drawn[ident] for ident in free}


def faults(grid: Mapping[str, Cell], edges, sizes) -> dict[tuple[str, str], str]:
    """Liaisons qui ne respectent pas les critères : `oblique`, ou le monde qu'elles traversent."""
    found = {}
    for one, other in edges:
        a, b = grid[one], grid[other]
        if not straight(gap(a, b, sizes)):
            found[one, other] = "oblique"
        elif (cells := between(a, b, sizes)):
            crossed = next((i for i, cell in grid.items() if _key(cell, sizes) in cells), None)
            if crossed is not None:
                found[one, other] = crossed
    return found
