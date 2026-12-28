"""Qui joue une partie qui part, et quelle classe chacun reçoit."""

from random import Random

from nebula.regles.research import CLASSES


_RANK_COST, _OTHER_COST, _EXTRA_COST = (0, 1, 3), 10, 1000


def participants(minimums: list[int], low: int, high: int) -> tuple[int, ...]:
    """Rangs des joueurs de la plus grande partie dont chacun accepte la taille ; vide si aucune n'est possible.

    Un minimum supérieur au maximum de la partie vaut ce maximum : une partie pleine convient à tous.
    """
    for size in range(min(high, len(minimums)), low - 1, -1):
        willing = [i for i, wanted in enumerate(minimums) if min(wanted, high) <= size]
        if len(willing) >= size:
            return tuple(willing[:size])
    return ()


def assign_roles(wishes: list[tuple[str, ...]], rng: Random) -> tuple[str, ...]:
    """Répartit les sept classes à une près, au plus près des préférences. Les égalités sont tirées au sort."""
    count, roles = len(wishes), sorted(CLASSES)
    if count < len(roles):
        raise ValueError("sept_classes_requises")
    slots = [(role, 0) for role in roles for _ in range(count // len(roles))]
    slots += [(role, _EXTRA_COST) for role in roles] if count % len(roles) else []
    rng.shuffle(slots)
    order = rng.sample(range(count), count)
    costs = [[extra + (_RANK_COST[wishes[i].index(role)] if role in wishes[i] else _OTHER_COST) for role,
              extra in slots]
             for i in order]
    return tuple(slots[column][0] for _, column in sorted(zip(order, _cheapest(costs))))


def _cheapest(costs: list[list[int]]) -> list[int]:
    """Colonne de chaque ligne dans l'affectation de coût minimal (méthode hongroise, lignes <= colonnes).

    Les lignes entrent une à une. Chacune cherche le chemin le moins cher vers une colonne libre, puis les lignes de ce
    chemin changent de colonne. La ligne et la colonne 0 servent de départ au chemin.
    """
    rows, columns = len(costs), len(costs[0])
    row_price, column_price = [0] * (rows + 1), [0] * (columns + 1)
    owner = [0] * (columns + 1)  # Ligne de chaque colonne ; 0 si elle est libre.
    for row in range(1, rows + 1):
        owner[0] = row
        current, back = _path_to_free_column(costs, owner, row_price, column_price)
        while current:
            owner[current], current = owner[back[current]], back[current]
    found = {line: column - 1 for column, line in enumerate(owner) if column and line}
    return [found[line] for line in range(1, rows + 1)]


def _path_to_free_column(costs, owner, row_price, column_price) -> tuple[int, list[int]]:
    """La colonne libre atteinte et, pour chaque colonne, la précédente du chemin. Met les prix à jour en route."""
    columns = len(owner)
    slack, back, seen = [float("inf")] * columns, [0] * columns, set()
    current = 0
    while owner[current]:
        seen.add(current)
        line = owner[current]
        for column in set(range(1, columns)) - seen:
            price = costs[line - 1][column - 1] - row_price[line] - column_price[column]
            if price < slack[column]:
                slack[column], back[column] = price, current
        following = min((c for c in range(1, columns) if c not in seen), key=slack.__getitem__)
        step = slack[following]
        for column in range(columns):
            if column in seen:
                row_price[owner[column]] += step
                column_price[column] -= step
            else:
                slack[column] -= step
        current = following
    return current, back
