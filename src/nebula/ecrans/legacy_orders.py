"""Mode Legacy : le texte des ordres d'un joueur, face à son brouillon et à ce que son rapport permet (NBL-D505).

Le brouillon reste la seule liste d'ordres : c'est lui que le joueur envoie. Le texte en est une écriture, avec en plus
les commentaires et les lignes à compléter. Chaque ordre lu passe par le même contrôle que ceux des formulaires.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from typing import Optional

from nebula.partie.drafts import DraftUnavailable
from nebula.partie.order_conflicts import settled
from nebula.partie.order_families import GENERAL_ORDERS, world_of
from nebula.partie.order_prefill import PrefillFacts, prefill
from nebula.partie.order_sections import developed, revised
from nebula.partie.order_text import Fields, Shortcut, State, read_line
from nebula.regles.orders import Action, Order, RouteOrder
from .draft_web import _order
from .legacy_paths import Routes
from .legacy_refusals import UNKNOWN, refusal, shortcut_refusal

MODE = "legacy"  # Valeur de la marque `saisie` du carnet ; absente, le joueur se sert des formulaires.
MAX_TEXT = 400_000  # Caractères : plusieurs fois le pré-remplissage d'une fin de partie à 24 joueurs.

MAX_SHORTCUTS = 500
MAX_ORDERS = 2_000  # Lignes d'ordres lues : bien plus qu'une fin de partie n'en demande.


@dataclass(frozen=True)
class Line:
    number: int
    text: str
    written: Optional[Order] = None  # L'ordre que la ligne porte à elle seule.
    order: Optional[Order] = None  # Celui qu'elle donne, face aux autres lignes.
    problem: Optional[str] = None  # Pourquoi cette ligne ne donne aucun ordre.
    behind: Optional[int] = None  # La ligne retenue qui l'écarte, ou à laquelle son nombre s'additionne.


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
    lines, judged = [], 0
    for number, line in enumerate(text.split("\n"), 1):
        reading, order, problem = read_line(line), None, None
        if reading.state in (State.EMPTY, State.TO_COMPLETE):
            continue
        judged += 1
        if judged > MAX_ORDERS:
            problem = f"Au-delà de {MAX_ORDERS} lignes d’ordres, le reste n’est pas lu."
        elif reading.state is State.UNKNOWN:
            problem = UNKNOWN
        elif reading.state is State.SHORTCUT:
            problem = shortcut_refusal(desk, reading.shortcut)
        else:
            order, problem = _judged(desk, reading.order)
        lines.append(Line(number, line.strip(), written=order, problem=problem))
    found = settled(desk.profile, {line.number: line.written for line in lines if line.written is not None})
    return OrderText(text, tuple(replace(
        line, order=found.kept.get(line.number), problem=line.problem or found.refused.get(line.number),
        behind=found.behind.get(line.number)) for line in lines))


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
    """Le pseudonyme exact d'un joueur connu, écrit par son numéro (NBL-D506) ou par son nom, quelle que soit la casse ;
    sinon le nom tel qu'il est écrit."""
    if name.isascii() and name.isdigit():
        found = next((other for other, number in _numbers(desk).items() if number == int(name[:9])), None)
        if found is not None:
            return found
    known = [other for other in desk.recipients if other.casefold() == name.casefold()]
    return known[0] if len(known) == 1 else name


def _numbers(desk) -> dict[str, int]:
    """Les seuls joueurs que l'auteur peut nommer."""
    found = ((name, desk.number_of(name)) for name in desk.recipients)
    return {name: number for name, number in found if number is not None}


# ---------------------------------------------------------------------------------------------------- raccourcis


def with_shortcuts(desk, text: str) -> str:
    """« F_12 -> 34 » devient le trajet que Nebutil choisirait, « @C : nom » trois autorisations.

    Un raccourci impossible reste. Au-delà de `MAX_SHORTCUTS`, les suivants attendent l'enregistrement d'après.
    """
    answers, routes = {}, Routes(desk)
    for number, line in enumerate(text.split("\n"), 1):
        reading = read_line(line)
        if reading.state is State.SHORTCUT and len(answers) < MAX_SHORTCUTS:
            answers[number] = _developed(desk, reading.shortcut, routes)
    return developed(text, answers, _numbers(desk)) if any(answers.values()) else text


def _developed(desk, shortcut: Shortcut, routes: Routes) -> tuple[Order, ...]:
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
    path = routes.path(fleet.world, target)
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
    if not dropped and not missing:
        return read
    added = [(_place(desk, order), order) for order in missing]
    return read_text(desk, revised(read.text, dropped, added, _numbers(desk)))


def _compared(desk, read: OrderText) -> tuple[frozenset[int], tuple[Order, ...]]:
    """Les lignes dont l'ordre n'est plus au brouillon, et les ordres du brouillon qu'aucune ligne ne porte.

    Les lignes qui dépendent d'une autre, écartées ou additionnées, partent avec elle : seules, elles donneraient un
    ordre que le joueur n'a plus.
    """
    missing, together = Counter(map(_same, desk.draft.orders)), defaultdict(list)
    for line in read.lines:
        if line.written is not None:
            together[line.behind or line.number].append(line)
    dropped = set()
    for lines in together.values():
        # Les formulaires laissent au brouillon deux ordres contraires, ou deux chargements séparés.
        apart = Counter(_same(line.written) for line in lines)
        given = Counter(_same(line.order) for line in lines if line.order is not None)
        held = next((orders for orders in (apart, given) if orders <= missing), None)
        if held is None:
            dropped.update(line.number for line in lines)
        else:
            missing -= held
    return frozenset(dropped), tuple(missing.elements())


def _place(desk, order: Order) -> Optional[str]:
    return world_of(desk.view, order, getattr(desk.report, "own_treasures", ()), desk.report.foreign_fleets)


def _start(desk) -> str:
    before = {} if desk.before is None else {f.id: f.world for f in desk.before.knowledge.own_fleets}
    origins = {f.id: before[f.id] for f in desk.view.own_fleets if before.get(f.id, f.world) != f.world}
    origins |= {trail.fleet: trail.origin for trail in desk.report.trails if trail.origin and not trail.destination}
    numbers = _numbers(desk)
    names = tuple(f"{numbers[name]} = {name}" if name in numbers else name
                  for name in sorted(desk.recipients, key=lambda name: numbers.get(name, 0)))
    return prefill(desk.report, PrefillFacts(desk.context.number, desk.car or 1, desk.start, origins, names, desk.name))


def lines_of(desk, read: OrderText) -> dict[str, int]:
    """Par ordre du brouillon, la ligne qui le porte : les remarques du contrôle la citent."""
    numbers: dict[Order, list[int]] = {}
    for line in reversed(read.lines):
        for order in {_same(order) for order in (line.order, line.written) if order is not None}:
            numbers.setdefault(order, []).append(line.number)
    return {order.id: numbers[_same(order)].pop() for order in desk.draft.orders if numbers.get(_same(order))}
