"""Validation du transport et sélection des opérations du brouillon joueur."""

from re import fullmatch
from typing import Optional
from urllib.parse import parse_qs, urlencode

from ._draft_html import render_draft
from .coloniser import Action, Order, Profile
from .drafts import DraftStore, DraftUnavailable, choices, world_of
from .knowledge import Knowledge


def _params(raw: str, size: int, *, max_fields: int = 10, allow_blank: bool = False) -> dict[str, str]:
    if not raw:
        return {}
    if len(raw) > size:
        raise ValueError
    params = parse_qs(raw, keep_blank_values=True, strict_parsing=True,
                      encoding="utf-8", errors="strict", max_num_fields=max_fields)
    if any(len(entries) != 1 or not allow_blank and not entries[0] for entries in params.values()):
        raise ValueError
    return {key: vals[0] for key, vals in params.items()}


def _number(value: str, *, digits: int = 18) -> int:
    if not fullmatch(rf"[0-9]{{1,{digits}}}", value):
        raise ValueError
    return int(value)


def _body(environ, *, max_fields: int = 10, allow_blank: bool = False) -> dict[str, str]:
    content_type = environ.get("CONTENT_TYPE", "").partition(";")[0].strip().lower()
    if content_type != "application/x-www-form-urlencoded":
        raise ValueError
    size = _number(environ.get("CONTENT_LENGTH", ""))
    if not 0 < size <= 8192:
        raise ValueError
    raw = environ["wsgi.input"].read(size)
    if len(raw) != size:
        raise ValueError
    return _params(raw.decode("ascii"), 8192, max_fields=max_fields, allow_blank=allow_blank)


def _order(view: Knowledge, values: dict[str, str]) -> Order:
    action = Action(values["action"])
    subject = values["sujet"]
    if action not in {Action.EMIGRATE, Action.MOVE, Action.VP_TO_VI}:
        raise DraftUnavailable()
    candidate = Order("en-attente", view.player, action, subject, values.get("cible"))
    origin = world_of(view, candidate)
    options = choices(view, origin) if origin is not None else ()
    option = next((item for item in options if item.action is action and item.subject == subject), None)
    if option is None or candidate.target is not None and candidate.target not in option.targets:
        raise DraftUnavailable()
    amount = _number(values["quantite"]) if "quantite" in values else None
    if amount == 0:
        raise ValueError
    return Order(candidate.id, candidate.player, action, subject, candidate.target, amount)


def _get(
    environ, view: Knowledge, account: str, profile: Profile, store: DraftStore, route: str,
    *, deposit_href: Optional[str] = None,
) -> tuple[str, Optional[str]]:
    values = _params(environ.get("QUERY_STRING", ""), 4096)
    if values.keys() - {"rapport", "monde", "modifier"}:
        raise ValueError
    if "rapport" in values and _number(values["rapport"]) != view.turn:
        raise DraftUnavailable()
    draft = store.read(account, view)
    selected = values.get("monde")
    edit = None
    worlds = {world.id for world in view.worlds}
    if selected is not None and selected not in worlds:
        raise DraftUnavailable()
    if "modifier" in values:
        edit = next((line for line in draft.orders if line.id == values["modifier"]), None)
        if edit is None or selected is not None and selected != world_of(view, edit):
            raise DraftUnavailable()
        selected = world_of(view, edit)
    if selected is None and worlds:
        owned = {item.id for item in view.worlds if item.seen_turn == view.turn
                 and item.details is not None and item.details.owner == view.player}
        selected = min(owned or worlds)
    return render_draft(view, profile, draft, selected, edit, route, deposit_href=deposit_href), None


def _post(
    environ, view: Knowledge, account: str, store: DraftStore, route: str,
) -> tuple[None, str]:
    if environ.get("QUERY_STRING"):
        raise ValueError
    values = _body(environ)
    base = {"operation", "rapport", "revision", "jeton"}
    if not base.issubset(values):
        raise ValueError
    if _number(values["rapport"]) != view.turn:
        raise DraftUnavailable()

    operation = values["operation"]
    extras = {"ordre"} if operation in {"modifier", "enlever"} else set()
    if operation in {"ajouter", "modifier"}:
        extras |= {"action", "sujet"}
        action = values.get("action")
        if action == Action.EMIGRATE.value:
            extras |= {"cible", "quantite"}
        elif action == Action.MOVE.value:
            extras.add("cible")
        elif action == Action.VP_TO_VI.value:
            extras.add("quantite")
        else:
            raise DraftUnavailable()
    if operation not in {"ajouter", "modifier", "enlever", "apercu"} or values.keys() != base | extras:
        raise ValueError

    order = _order(view, values) if operation in {"ajouter", "modifier"} else None
    store.change(account, view, revision=_number(values["revision"]), token=values["jeton"],
                 operation=operation, row=values.get("ordre"), order=order)
    query = {"rapport": view.turn}
    if order is not None:
        query["monde"] = world_of(view, order)
    anchor = "#apercu" if operation == "apercu" else ""
    return None, f"{route}?{urlencode(query)}{anchor}"


def draft_page(
    environ, view: Knowledge, account: str, profile: Profile, store: DraftStore, route: str,
    *, deposit_href: Optional[str] = None,
) -> tuple[Optional[str], Optional[str]]:
    if environ["REQUEST_METHOD"] == "POST":
        return _post(environ, view, account, store, route)
    return _get(environ, view, account, profile, store, route, deposit_href=deposit_href)
