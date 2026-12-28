"""Le texte des ordres d'un joueur, rangé par monde comme dans Nebutil : y ajouter et en retirer des lignes (NBL-D505).

Une rubrique commence par un commentaire qui porte sa balise : « ; Monde 28 (@M_28@) ». Les ordres sans monde vont
sous « ; Autres ordres (@M_0@) », toujours en dernier.
"""

from re import compile as pattern
from types import MappingProxyType
from typing import Mapping, Optional, Sequence

from nebula.regles.orders import MOVEMENTS, Order
from .order_text import State, read_line, without_comment, write_order

GENERAL = "0"
_TAG = pattern(r"\s*[;#].*@M_([^@\s]+)@")
_MOVE_TO_COMPLETE = pattern(r"[Ff][\s_]*([0-9]+)[\s_]*->")


def heading(world: str) -> str:
    return f"; {'Autres ordres' if world == GENERAL else f'Monde {world}'} (@M_{world}@)"


def _start(lines: Sequence[str], world: str) -> Optional[int]:
    return next((rank for rank, line in enumerate(lines) if (tag := _TAG.match(line)) and tag[1] == world), None)


def _open(lines: list[str], world: str) -> int:
    """La ligne de titre de la rubrique, créée si elle manque."""
    found = _start(lines, world)
    if found is not None:
        return found
    last = None if world == GENERAL else _start(lines, GENERAL)
    if last is None:
        while lines and not lines[-1].strip():
            lines.pop()
        lines += ["", heading(world), ""] if lines else [heading(world), ""]
        return len(lines) - 2
    lines[last:last] = [heading(world), "", ""]
    return last


def _insert(lines: list[str], world: str, order: Order, text: str) -> None:
    """Après le dernier ordre de la rubrique, sinon après ses commentaires de tête."""
    start = _open(lines, world)
    end = next((rank for rank in range(start + 1, len(lines)) if _TAG.match(lines[rank])), len(lines))
    if order.action in MOVEMENTS:  # Le déplacement prend la place de sa proposition « F_12 -> ».
        for rank in range(start + 1, end):
            waiting = _MOVE_TO_COMPLETE.fullmatch(without_comment(lines[rank]))
            if waiting and waiting[1] == order.subject:
                lines[rank] = text
                return
    written = [rank for rank in range(start + 1, end) if without_comment(lines[rank])]
    if written:
        lines.insert(written[-1] + 1, text)
        return
    place = start + 1
    while place < end and lines[place].strip():
        place += 1
    lines[place:place] = ["", text]


def revised(text: str, dropped: frozenset[int], added: Sequence[tuple[Optional[str], Order]],
            numbers: Mapping[str, int] = MappingProxyType({})) -> str:
    """Le texte sans les lignes `dropped`, comptées à partir de 1, avec chaque ordre `added` rangé sous son monde."""
    lines = [line for rank, line in enumerate(text.split("\n"), 1) if rank not in dropped]
    for world, order in added:
        _insert(lines, world or GENERAL, order, write_order(order, numbers))
    return "\n".join(lines)


def developed(text: str, answers: Mapping[int, tuple[Order, ...]],
              numbers: Mapping[str, int] = MappingProxyType({})) -> str:
    """Remplace chaque raccourci compris par ses ordres ; ce que le joueur avait écrit reste en commentaire."""
    lines = []
    for rank, line in enumerate(text.split("\n"), 1):
        orders = answers.get(rank, ())
        if not orders or read_line(line).state is not State.SHORTCUT:
            lines.append(line)
            continue
        first, *others = (write_order(order, numbers) for order in orders)
        steps = len(getattr(orders[0], "path", ".")) if orders[0].action in MOVEMENTS else 0
        lines += [f"{first} ; {line.strip()}{f' [dist = {steps}]' if steps else ''}", *others]
    return "\n".join(lines)
