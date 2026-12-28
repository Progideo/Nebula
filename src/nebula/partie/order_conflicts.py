"""Quand deux lignes d'un même texte se contredisent, laquelle compte (NBL-D505).

Le programme d'origine lit les ordres dans l'ordre du fichier. Il garde le premier ordre valable : le second tir des VI
d'un monde, ou le départ d'une flotte qui tire déjà, reste sans effet. Une déclaration ou une posture remplace au
contraire la précédente, et les chargements d'une même flotte s'additionnent.

Les formulaires n'ont pas cet ordre de lecture : le contrôle avant l'envoi y refuse toujours deux ordres contraires.
"""

from collections import defaultdict
from dataclasses import replace
from typing import NamedTuple

from nebula.regles.order_checks import repeated_population_orders
from nebula.regles.orders import CARGO_ACTIONS, POPULATION_CARGO_ACTIONS, Order, Profile, RouteOrder
from .order_review.review import incompatible_orders

_LAST_COUNTS = frozenset(("postures_incompatibles", "declarations_contradictoires"))
_ADDED_UP = frozenset(CARGO_ACTIONS) | frozenset(POPULATION_CARGO_ACTIONS)


class Settled(NamedTuple):
    kept: dict[int, Order]  # Par numéro de ligne, les ordres retenus.
    refused: dict[int, str]  # Les lignes écartées, et pourquoi.
    behind: dict[int, int]  # Par ligne écartée ou additionnée, la ligne retenue dont elle dépend.


def settled(profile: Profile, written: dict[int, Order]) -> Settled:
    """`written` : numéro de ligne → ordre valable. Une ligne additionnée n'est ni retenue ni écartée : son nombre
    compte, sur la première des deux lignes."""
    kept, behind = _added_up(written)
    refused = {}
    for winner, loser, last in _conflicts(profile, kept):
        refused[loser], behind[loser] = _reason(kept[loser], kept[winner], winner, last), winner
    kept = {number: order for number, order in kept.items() if number not in refused}
    for number, winner in _repeated(kept):
        refused[number], behind[number] = _already(winner), winner
        del kept[number]
    return Settled(kept, refused, {number: _leader(behind, number) for number in behind})


def _leader(behind: dict[int, int], number: int) -> int:
    while number in behind:
        number = behind[number]
    return number


def _added_up(written: dict[int, Order]) -> tuple[dict[int, Order], dict[int, int]]:
    """Sans quantité, un chargement ou un déchargement prend tout : la somme aussi."""
    kept, first, behind = {}, {}, {}
    for number, order in sorted(written.items()):
        before = first.setdefault((order.action, order.subject), number) if order.action in _ADDED_UP else number
        if before == number:
            kept[number] = order
        else:
            amounts = kept[before].amount, order.amount
            kept[before] = replace(kept[before], amount=None if None in amounts else sum(amounts))
            behind[number] = before
    return kept, behind


def _conflicts(profile, kept):
    """La ligne qui compte, une ligne qu'elle écarte, et si c'est parce qu'elle vient après."""
    orders = {number: replace(order, id=str(number)) for number, order in kept.items()}
    for found in incompatible_orders(profile, tuple(orders.values())):
        numbers, last = tuple(map(int, found.orders)), found.code in _LAST_COUNTS
        winner = max(numbers) if last else min(numbers)
        yield from ((winner, number, last) for number in numbers if number != winner)
    for group in repeated_population_orders(tuple(orders.values())):
        first, *others = sorted(map(int, group))
        aboard = [first]
        for number in others:  # Non-convertis et convertis montent ensemble : seule la ligne de trop est écartée.
            if repeated_population_orders(tuple(orders[one] for one in (*aboard, number))):
                yield first, number, False
            else:
                aboard.append(number)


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
