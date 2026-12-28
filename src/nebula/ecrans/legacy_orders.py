"""Mode Legacy : le texte des ordres d'un joueur, face à son brouillon et à ce que son rapport permet (NBL-D505).

Le brouillon reste la seule liste d'ordres : c'est lui que le joueur envoie. Le texte en est une écriture, avec en plus
les commentaires et les lignes à compléter. Chaque ordre lu passe par le même contrôle que ceux des formulaires.
"""

from collections import Counter
from dataclasses import dataclass, replace
from typing import Optional

from nebula.partie.draft_route import graph_of
from nebula.partie.drafts import DraftUnavailable
from nebula.partie.order_conflicts import settled
from nebula.partie.order_families import GENERAL_ORDERS, world_of
from nebula.partie.order_prefill import PrefillFacts, prefill
from nebula.partie.order_sections import developed, revised
from nebula.partie.order_text import Fields, Shortcut, State, read_line
from nebula.regles.orders import Action, Order, RouteOrder
from .board_paths import best_path, dangers
from .draft_web import _order
from .legacy_refusals import UNKNOWN, refusal, shortcut_refusal

MODE = "legacy"  # Valeur de la marque `saisie` du carnet ; absente, le joueur se sert des formulaires.
MAX_TEXT = 400_000  # Caractères : plusieurs fois le pré-remplissage d'une fin de partie à 24 joueurs.


@dataclass(frozen=True)
class Line:
    number: int
    text: str
    written: Optional[Order] = None  # L'ordre que la ligne porte à elle seule.
    order: Optional[Order] = None  # Celui qu'elle donne, face aux autres lignes.
    problem: Optional[str] = None  # Pourquoi cette ligne ne donne aucun ordre.


@dataclass(frozen=True)
class OrderText:
    """Un texte et ses lignes utiles : celles qui donnent un ordre, et celles qui en voulaient un."""

    text: str
    lines: tuple[Line, ...]

    @property
    def orders(self) -> tuple[Order, ...]:
        return tuple(line.order for line in self.lines if line.order is not None)

    @property
    def problems(self) -> tuple[Line, ...]:
        return tuple(line for line in self.lines if line.problem is not None)


def _same(order: Order) -> Order:
    return replace(order, id="")


def read_text(desk, text: str) -> OrderText:
    """Chaque ligne se juge seule, puis `settled` tranche entre celles qui se contredisent."""
    lines = []
    for number, line in enumerate(text.split("\n"), 1):
        reading, order, problem = read_line(line), None, None
        if reading.state in (State.EMPTY, State.TO_COMPLETE):
            continue
        if reading.state is State.UNKNOWN:
            problem = UNKNOWN
        elif reading.state is State.SHORTCUT:
            problem = shortcut_refusal(desk, reading.shortcut)
        else:
            order, problem = _judged(desk, reading.order)
        lines.append(Line(number, line.strip(), written=order, problem=problem))
    kept, refused = settled(desk.profile, {line.number: line.written for line in lines if line.written is not None})
    return OrderText(text, tuple(replace(line, order=kept.get(line.number),
                                         problem=line.problem or refused.get(line.number)) for line in lines))


def _judged(desk, fields: Fields) -> tuple[Optional[Order], Optional[str]]:
    action = Action(fields["action"])
    fields = {"sujet": desk.view.player, **fields}
    if action in GENERAL_ORDERS and "cible" in fields or action in (Action.GIFT_FLEET, Action.GIFT_WORLD):
        fields["cible"] = _named(desk, fields["cible"])
    try:
        return _order(desk.view, desk.profile, fields, **desk.entry_facts), None
    except (DraftUnavailable, ValueError, KeyError):
        return None, refusal(desk, action, fields)


def _named(desk, name: str) -> str:
    """Le pseudonyme exact d'un joueur connu, quelle que soit la casse employée ; sinon le nom tel qu'il est écrit."""
    known = [other for other in desk.recipients if other.casefold() == name.casefold()]
    return known[0] if len(known) == 1 else name


# ---------------------------------------------------------------------------------------------------- raccourcis


def with_shortcuts(desk, text: str) -> str:
    """« F_12 -> 34 » devient le trajet le plus sûr, « @C : nom » trois autorisations. Un raccourci impossible reste."""
    answers = {}
    for number, line in enumerate(text.split("\n"), 1):
        reading = read_line(line)
        if reading.state is State.SHORTCUT:
            answers[number] = _developed(desk, reading.shortcut)
    return developed(text, answers) if any(answers.values()) else text


def _developed(desk, shortcut: Shortcut) -> tuple[Order, ...]:
    view = desk.view
    if shortcut.player is not None:
        name = _named(desk, shortcut.player)
        found = (_judged(desk, {"action": action.value, "cible": name})[0] for action in (
            Action.GRANT_LOAD_MP, Action.GRANT_LOAD_POPULATION, Action.GRANT_UNLOAD_POPULATION))
        return tuple(order for order in found if order is not None)
    fleet = next((f for f in view.own_fleets if f.id == shortcut.fleet), None)
    target = shortcut.target or desk.start
    if fleet is None or target is None:
        return ()
    path = best_path(graph_of(view), fleet.world, target, max(1, view.dep),
                     dangers(view, desk.report.foreign_fleets, desk.player_notes), safest=True)
    if path is None:
        return ()
    if len(path) == 1:
        return (Order("en-attente", view.player, Action.MOVE, fleet.id, path[0]),)
    return (RouteOrder("en-attente", view.player, Action.ROUTE, fleet.id, path=path),)


# -------------------------------------------------------------------------------------------- texte et brouillon


def current_text(desk, saved: Optional[str]) -> OrderText:
    """Le texte à montrer, enregistré ou pré-rempli, avec exactement les ordres du brouillon.

    Un ordre enlevé ailleurs perd sa ligne, un ordre ajouté ailleurs en reçoit une. Commentaires, lignes à compléter et
    lignes refusées restent.
    """
    read = read_text(desk, saved if saved is not None else _start(desk))
    dropped, missing = _compared(desk, read)
    added = [(_place(desk, order), order) for order in missing]
    while dropped or added:
        read, added = read_text(desk, revised(read.text, dropped, added)), []
        dropped, _ = _compared(desk, read)  # Une ligne partie peut laisser la place à une autre, jusque-là écartée.
    return read


def _compared(desk, read: OrderText) -> tuple[frozenset[int], tuple[Order, ...]]:
    """Les lignes dont l'ordre n'est plus au brouillon, et les ordres du brouillon qu'aucune ligne ne porte."""
    missing, unmatched = Counter(map(_same, desk.draft.orders)), []
    for line in read.lines:
        if line.order is not None and missing[_same(line.order)]:
            missing[_same(line.order)] -= 1
        elif line.written is not None:
            unmatched.append(line)
    dropped = set()
    for line in unmatched:  # Les formulaires laissent au brouillon deux ordres contraires, ou deux chargements séparés.
        if missing[_same(line.written)]:
            missing[_same(line.written)] -= 1
        elif line.order is not None:
            dropped.add(line.number)
    return frozenset(dropped), tuple(missing.elements())


def _place(desk, order: Order) -> Optional[str]:
    return world_of(desk.view, order, getattr(desk.report, "own_treasures", ()), desk.report.foreign_fleets)


def _start(desk) -> str:
    before = {} if desk.before is None else {f.id: f.world for f in desk.before.knowledge.own_fleets}
    origins = {f.id: before[f.id] for f in desk.view.own_fleets if before.get(f.id, f.world) != f.world}
    origins |= {trail.fleet: trail.origin for trail in desk.report.trails if trail.origin and not trail.destination}
    return prefill(desk.report, PrefillFacts(desk.context.number, desk.car or 1, desk.start, origins, desk.recipients))


def lines_of(desk, read: OrderText) -> dict[str, int]:
    """Par ordre du brouillon, la ligne qui le porte : les remarques du contrôle la citent."""
    numbers: dict[Order, list[int]] = {}
    for line in reversed(read.lines):
        for order in {_same(order) for order in (line.order, line.written) if order is not None}:
            numbers.setdefault(order, []).append(line.number)
    return {order.id: numbers[_same(order)].pop() for order in desk.draft.orders if numbers.get(_same(order))}
