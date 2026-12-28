"""Les ordres sous leur forme d'origine, une ligne de texte par ordre, comme dans Nebutil (NBL-D505).

La forme de chaque ordre vient de `CATALOGUE` : « F_f D (x) MP » donne « F_12 D 5 MP » et « F_12 D MP ». Espaces,
soulignés et casse ne comptent pas. Ce module ne juge que l'écriture : l'appelant vérifie que l'ordre est possible.
"""

from dataclasses import dataclass, replace
from enum import Enum
from re import IGNORECASE, compile as pattern
from types import MappingProxyType
from typing import Iterator, Mapping, Optional

from nebula.regles.orders import CATALOGUE, MOVEMENTS, Action, Order, RouteOrder, WorldNameOrder
from .draft_route import encode_path

# Un ordre lu, avec les noms de champs des formulaires : `action`, `sujet`, `cible`, `quantite`, `chemin`, `nom`.
Fields = dict[str, str]


class State(Enum):
    EMPTY = "vide"
    TO_COMPLETE = "a_completer"  # Proposition du pré-remplissage laissée telle quelle.
    ORDER = "ordre"
    SHORTCUT = "raccourci"  # À développer avant lecture : voir `Shortcut`.
    UNKNOWN = "inconnu"


@dataclass(frozen=True)
class Shortcut:
    """« F_12 -> 34 » (`fleet`, `target`), « F_12 -> Md » (vers le monde de départ) ou « @C : nom » (`player`)."""

    fleet: Optional[str] = None
    target: Optional[str] = None
    player: Optional[str] = None


@dataclass(frozen=True)
class Reading:
    state: State
    order: Optional[Fields] = None
    shortcut: Optional[Shortcut] = None


# Un guillemet à l'intérieur d'un pseudonyme s'écrit deux fois.
_QUOTED = r'"(?:[^"]|"")*"'
_COMMENT = pattern(rf"{_QUOTED}|[;#]")
_NUMBER = pattern(r"[0-9]+")
_SEPARATORS = pattern(r"[\s_]+")
_PLACEHOLDER = pattern(r"_[a-z]\b|\(x\)|\bx\b|\by\b")
_SPECIAL = MOVEMENTS | {Action.MEVA, Action.NAME_WORLD}
_DECLARATIONS = {rule.historical.partition(":")[0].strip(): action for action, rule in CATALOGUE.items()
                 if rule.historical.endswith("j") and "_" not in rule.historical}
_DECLARED = pattern(rf"({'|'.join(sorted(_DECLARATIONS, key=len, reverse=True))}|@C)[\s_]*:(.+)", IGNORECASE)
_GIFT = pattern(r"([FM])[\s_]*([0-9]+)[\s_]*C[\s_]*:(.+)", IGNORECASE)
_NAMED = pattern(rf"M[\s_]*([0-9]+)[\s_]*=\s*({_QUOTED})", IGNORECASE)
_GIFTS = {"F": Action.GIFT_FLEET, "M": Action.GIFT_WORLD}
_NAMING = frozenset((*_DECLARATIONS.values(), *_GIFTS.values()))
_MOVE = pattern(r"Fn(?:MMn+|(?:Mn)+)")
_ARROW = pattern(r"Fn->M?n")
_UNFINISHED = pattern(r"MnCn?|Fn->|Fn?T[nX]VCFn")
_SPY_LETTERS = {"CM": "1", "P": "2", "CAR": "3", "M": "4", "F": "5", "I": "6", "V": "7", "T": "8", "IA": "9"}


def _template(action: Action) -> str:
    """« F_f D (x) MP » devient « F_{sujet} D {quantite} MP » : le premier objet nommé agit, le second est visé."""
    named = iter(("{sujet}", "{cible}"))

    def field(match) -> str:
        return "{quantite}" if "x" in match[0] else "{cible}" if match[0] == "y" else f"_{next(named)}"

    return _PLACEHOLDER.sub(field, CATALOGUE[action].historical.replace("Z m", "Z_m"))


_TEMPLATES = {action: _template(action) for action, rule in CATALOGUE.items()
              if ":" not in rule.historical and action not in _SPECIAL}
_TEMPLATES[Action.SUPPRESS_AMBUSH] = "Z {sujet}"


def _shape(text: str) -> str:
    """Le texte sans séparateurs, en majuscules, chaque nombre remplacé par `n` : « M_12 C 3 vp » donne « MnCnVP »."""
    return _SEPARATORS.sub("", _NUMBER.sub("n", text.upper()))


def _shapes() -> dict[str, tuple[Fields, tuple[str, ...]]]:
    """Par forme : ce qu'elle fixe déjà, et le champ que remplit chacun de ses nombres."""
    found = {}
    named = pattern(r"\{(\w+)\}")
    for action, template in _TEMPLATES.items():
        optional = "(x)" in CATALOGUE[action].historical
        for text in (template, *([template.replace("{quantite}", "")] if optional else [])):
            found[_shape(named.sub("1", text))] = {"action": action.value}, tuple(named.findall(text))
    found["ZMn"] = found["Zn"]
    for letters, category in _SPY_LETTERS.items():
        found[f"MnCnE{letters}"] = {"action": Action.SPY.value, "cible": category}, ("sujet", "quantite")
    for effect in ("P", "CM"):
        found[f"FnEnVC{effect}"] = {"action": Action.MEVA.value, "cible": effect}, ("sujet", "quantite")
    return found


_SHAPES = _shapes()


def without_comment(line: str) -> str:
    """Un « ; » ou un « # » ouvre un commentaire, sauf entre guillemets."""
    mark = next((m for m in _COMMENT.finditer(line) if m[0] in ";#"), None)
    return (line if mark is None else line[:mark.start()]).strip()


def _unquoted(name: str) -> str:
    name = name.strip()
    return name[1:-1].replace('""', '"').strip() if len(name) > 1 and name[0] == name[-1] == '"' else name


def _ordered(action: Action, **fields: str) -> Reading:
    return Reading(State.ORDER, {"action": action.value, **fields})


def read_line(line: str) -> Reading:
    """Ce qu'une ligne demande. Une déclaration n'a pas de champ `sujet` : c'est le joueur lui-même."""
    text = without_comment(line)
    if not text or text.upper().startswith(("@BEGIN", "@END")):
        return Reading(State.EMPTY)
    if text.startswith("?"):
        return Reading(State.TO_COMPLETE)
    named = _NAMED.fullmatch(text)
    if named:
        return _ordered(Action.NAME_WORLD, sujet=_plain(named[1]), nom=_unquoted(named[2]))
    gift = _GIFT.fullmatch(text)
    if gift:
        return _ordered(_GIFTS[gift[1].upper()], sujet=_plain(gift[2]), cible=_unquoted(gift[3]))
    declared = _DECLARED.fullmatch(text)
    if declared:
        name = _unquoted(declared[2])
        if declared[1].upper() == "@C":
            return Reading(State.SHORTCUT, shortcut=Shortcut(player=name))
        return _ordered(_DECLARATIONS[declared[1].upper()], cible=name)
    return _read_shape(_shape(text), [_plain(number) for number in _NUMBER.findall(text)])


def _read_shape(shape: str, numbers: list[str]) -> Reading:
    if shape in _SHAPES:
        fixed, names = _SHAPES[shape]
        return Reading(State.ORDER, {**fixed, **dict(zip(names, numbers))})
    if shape == "Z":
        return _ordered(Action.SUPPRESS_AMBUSHES)
    if _MOVE.fullmatch(shape):
        fleet, *path = numbers
        if len(path) == 1:
            return _ordered(Action.MOVE, sujet=fleet, cible=path[0])
        return _ordered(Action.ROUTE, sujet=fleet, chemin=encode_path(tuple(path)))
    if _ARROW.fullmatch(shape):
        return Reading(State.SHORTCUT, shortcut=Shortcut(fleet=numbers[0], target=numbers[1]))
    if shape == "Fn->MD":
        return Reading(State.SHORTCUT, shortcut=Shortcut(fleet=numbers[0]))
    return Reading(State.TO_COMPLETE if _UNFINISHED.fullmatch(shape) else State.UNKNOWN)


def _plain(number: str) -> str:
    return number.lstrip("0") or "0"


def _quoted(name: str) -> str:
    """Un pseudonyme s'écrit tel quel, sauf si un signe le ferait lire autrement."""
    return '"' + name.replace('"', '""') + '"' if any(mark in name for mark in ';#"') else name


def write_order(order: Order, numbers: Mapping[str, int] = MappingProxyType({})) -> str:
    """L'ordre en une ligne, telle que `read_line` la relit. Un joueur de `numbers` s'écrit par son numéro, comme les
    outils d'origine l'attendent, et son pseudonyme suit en commentaire."""
    if order.action in _NAMING and order.target in numbers:
        return f"{write_order(replace(order, target=str(numbers[order.target])))} ; {order.target}"
    if isinstance(order, RouteOrder):
        return f"F_{order.subject} MM {' '.join(order.path)}"
    if isinstance(order, WorldNameOrder):
        return f'M_{order.subject} = "{order.name}"'
    if order.action is Action.MOVE:
        return f"F_{order.subject} MM {order.target}"
    if order.action is Action.MEVA:
        return f"F_{order.subject} E {order.amount} VC {order.target}"
    if order.action is Action.SUPPRESS_AMBUSHES:
        return "Z"
    if order.action in (Action.GIFT_FLEET, Action.GIFT_WORLD):
        kind = "F" if order.action is Action.GIFT_FLEET else "M"
        return f"{kind}_{order.subject} C : {_quoted(order.target)}"
    if order.action not in _TEMPLATES:
        return f"{CATALOGUE[order.action].historical.partition(':')[0].strip()} : {_quoted(order.target)}"
    text = _TEMPLATES[order.action].format(sujet=order.subject, cible=order.target or "",
                                           quantite="" if order.amount is None else order.amount)
    return " ".join(text.split())


def codes() -> Iterator[tuple[Action, str]]:
    """Chaque ordre et son écriture d'origine, pour l'aide du joueur."""
    return ((action, rule.historical) for action, rule in CATALOGUE.items())
