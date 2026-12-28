"""Quand deux lignes d'un même texte se contredisent, laquelle compte (NBL-D505).

Le programme d'origine lit les ordres dans l'ordre du fichier. Il garde le premier ordre valable : le second tir des VI
d'un monde, ou le départ d'une flotte qui tire déjà, reste sans effet. Une déclaration ou une posture remplace au
contraire la précédente, et les chargements d'une même flotte s'additionnent.

Les formulaires n'ont pas cet ordre de lecture : le contrôle avant l'envoi y refuse toujours deux ordres contraires.
"""

from collections import defaultdict
from dataclasses import replace

from nebula.regles.order_checks import repeated_population_orders
from nebula.regles.orders import CARGO_ACTIONS, POPULATION_CARGO_ACTIONS, Order, Profile, RouteOrder
from .order_review.review import incompatible_orders

_LAST_COUNTS = frozenset(("postures_incompatibles", "declarations_contradictoires"))
_ADDED_UP = frozenset(CARGO_ACTIONS) | frozenset(POPULATION_CARGO_ACTIONS)


def settled(profile: Profile, written: dict[int, Order]) -> tuple[dict[int, Order], dict[int, str]]:
    """Les ordres retenus, puis les lignes écartées et pourquoi. `written` : numéro de ligne → ordre valable.

    Une ligne additionnée à une autre n'est dans aucun des deux : son nombre compte, sur la première des deux lignes.
    """
    kept, refused = _added_up(written), {}
    for numbers, last in _conflicts(profile, kept):
        winner = max(numbers) if last else min(numbers)
        for number in numbers:
            if number != winner:
                refused[number] = _reason(kept[number], kept[winner], winner, last)
    kept = {number: order for number, order in kept.items() if number not in refused}
    for number, winner in _repeated(kept):
        refused[number] = _already(winner)
        del kept[number]
    return kept, refused


def _added_up(written: dict[int, Order]) -> dict[int, Order]:
    """Sans quantité, un chargement ou un déchargement prend tout : la somme aussi."""
    kept, first = {}, {}
    for number, order in sorted(written.items()):
        before = first.setdefault((order.action, order.subject), number) if order.action in _ADDED_UP else number
        if before == number:
            kept[number] = order
        else:
            amounts = kept[before].amount, order.amount
            kept[before] = replace(kept[before], amount=None if None in amounts else sum(amounts))
    return kept


def _conflicts(profile, kept):
    """Les groupes de lignes dont une seule compte, et si c'est la dernière."""
    orders = tuple(replace(order, id=str(number)) for number, order in kept.items())
    for found in incompatible_orders(profile, orders):
        yield tuple(map(int, found.orders)), found.code in _LAST_COUNTS
    for group in repeated_population_orders(orders):
        yield tuple(map(int, group)), False


def _repeated(kept):
    """Un ordre sans quantité écrit deux fois ne compte qu'une fois : le répéter bloquerait souvent l'envoi."""
    same = defaultdict(list)
    for number, order in kept.items():
        if order.amount is None and not isinstance(order, RouteOrder):
            same[replace(order, id="")].append(number)
    return [(number, first) for first, *others in same.values() for number in others]


def _reason(order: Order, winning: Order, winner: int, last: bool) -> str:
    if replace(order, id=winning.id) == winning:
        return _already(winner)
    if last:
        return f"La ligne {winner} dit autre chose et la remplace : pour cet ordre, la dernière ligne compte."
    return f"Ne va pas avec la ligne {winner}, qui est gardée : la première ligne compte."


def _already(winner: int) -> str:
    return f"Cet ordre est déjà écrit à la ligne {winner}."
