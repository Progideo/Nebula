"""Validation du transport et sélection des opérations du brouillon joueur."""

from re import fullmatch
from typing import Optional
from urllib.parse import parse_qs, urlencode

from ._draft_html import render_draft
from ._draft_route import RouteSelection, decode_path, route_origin
from .coloniser import Action, MP_ACTIONS, Order, Profile, RouteOrder, WorldNameOrder, order_shape
from .drafts import (
    DRAFT_ACTIONS, REQUIRED_QUANTITY, TARGETED_ORDERS, DraftStorage, DraftUnavailable, ForeignFleet, choices, world_of,
)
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


def _order(view: Knowledge, profile: Profile, values: dict[str, str],
           foreign_fleets: tuple[ForeignFleet, ...], recipients: tuple[str, ...]) -> Order:
    action = Action(values["action"])
    subject = values["sujet"]
    if action not in DRAFT_ACTIONS:
        raise DraftUnavailable()
    if action is Action.ROUTE:
        selection = RouteSelection(subject, decode_path(values["chemin"]))
        order = RouteOrder("en-attente", view.player, action, subject, path=selection.path)
        if not order_shape(order) or route_origin(view, profile, selection, complete=True) is None:
            raise DraftUnavailable()
        return order
    candidate = Order("en-attente", view.player, action, subject, values.get("cible"))
    origin = world_of(view, candidate)
    options = choices(view, origin, profile, foreign_fleets=foreign_fleets, recipients=recipients)
    option = next((item for item in options if item.action is action and item.subject == subject), None)
    if option is None or candidate.target is not None and candidate.target not in option.targets:
        raise DraftUnavailable()
    raw_amount = values.get("quantite", "")
    amount = _number(raw_amount) if raw_amount else None
    if action is Action.NAME_WORLD:
        final = WorldNameOrder(candidate.id, candidate.player, action, subject, name=values["nom"])
    else:
        final = Order(candidate.id, candidate.player, action, subject, candidate.target, amount)
    if not order_shape(final):
        raise ValueError
    return final


def _get(
    environ, view: Knowledge, account: str, profile: Profile, store: DraftStorage, route: str,
    *, deposit_href: Optional[str], deposit_action: Optional[str], foreign_fleets: tuple[ForeignFleet, ...],
    recipients: tuple[str, ...],
) -> tuple[Optional[str], Optional[str]]:
    values = _params(environ.get("QUERY_STRING", ""), 4096)
    if values.keys() - {"rapport", "monde", "modifier", "itineraire", "chemin"}:
        raise ValueError
    if "rapport" in values and _number(values["rapport"]) != view.turn:
        raise DraftUnavailable()
    selected = values.get("monde")
    worlds = {world.id for world in view.worlds}
    if selected is not None and selected not in worlds:
        raise DraftUnavailable()
    selection = None
    if "itineraire" in values:
        if "rapport" not in values:
            raise DraftUnavailable()
        selection = RouteSelection(values["itineraire"], decode_path(values.get("chemin", "[]")))
        origin = route_origin(view, profile, selection)
        if origin is None or selected is not None and selected != origin:
            raise DraftUnavailable()
        selected = origin
    elif "chemin" in values:
        raise DraftUnavailable()
    draft = edit = None
    if "modifier" in values:
        draft = store.peek(account, view)
        if draft is None:
            raise DraftUnavailable()
        edit = next((line for line in draft.orders if line.id == values["modifier"]), None)
        if edit is None:
            raise DraftUnavailable()
        origin = world_of(view, edit)
        if selected is not None and selected != origin:
            raise DraftUnavailable()
        if selection is not None:
            if not isinstance(edit, RouteOrder) or edit.subject != selection.fleet:
                raise DraftUnavailable()
        elif isinstance(edit, RouteOrder):
            selection = RouteSelection(edit.subject, edit.path)
            if origin is None or route_origin(view, profile, selection, complete=True) != origin:
                raise DraftUnavailable()
        selected = origin
    if selection is not None and draft is None:
        draft = store.peek(account, view)
        if draft is None:
            query = urlencode({"rapport": view.turn, "monde": selected})
            return None, f"{route}?{query}#saisie"
    if draft is None:
        draft = store.read(account, view)
    if selected is None and worlds and edit is None:
        owned = {item.id for item in view.worlds if item.seen_turn == view.turn
                 and item.details is not None and item.details.owner == view.player}
        selected = min(owned or worlds)
    return render_draft(view, profile, draft, selected, edit, route, deposit_href=deposit_href,
                        foreign_fleets=foreign_fleets, selection=selection, deposit_action=deposit_action,
                        recipients=recipients), None


def _post(
    environ, view: Knowledge, account: str, profile: Profile, store: DraftStorage, route: str,
    *, foreign_fleets: tuple[ForeignFleet, ...], recipients: tuple[str, ...],
) -> tuple[None, str]:
    if environ.get("QUERY_STRING"):
        raise ValueError
    values = _body(environ, allow_blank=True)
    base = {"operation", "rapport", "revision", "jeton"}
    if not base.issubset(values):
        raise ValueError
    if _number(values["rapport"]) != view.turn:
        raise DraftUnavailable()

    operation = values["operation"]
    extras = {"ordre"} if operation in {"modifier", "enlever"} else set()
    optional = set()
    if operation in {"ajouter", "modifier"}:
        extras |= {"action", "sujet"}
        action = Action(values.get("action"))
        if action not in DRAFT_ACTIONS:
            raise DraftUnavailable()
        if action in TARGETED_ORDERS:
            extras.add("cible")
        if action in REQUIRED_QUANTITY:
            extras.add("quantite")
        if action in MP_ACTIONS:
            optional.add("quantite")
        if action is Action.ROUTE:
            extras.add("chemin")
        if action is Action.NAME_WORLD:
            extras.add("nom")
    if (operation not in {"ajouter", "modifier", "enlever", "apercu"} or values.keys() - optional != base | extras
            or any(not value for key, value in values.items() if key not in optional)):
        raise ValueError

    order = _order(view, profile, values, foreign_fleets, recipients) if operation in {"ajouter", "modifier"} else None
    store.change(account, view, revision=_number(values["revision"]), token=values["jeton"],
                 operation=operation, row=values.get("ordre"), order=order)
    query = {"rapport": view.turn}
    if order is not None and (origin := world_of(view, order)) is not None:
        query["monde"] = origin
    anchor = "#apercu" if operation == "apercu" else ""
    return None, f"{route}?{urlencode(query)}{anchor}"


def draft_page(
    environ, view: Knowledge, account: str, profile: Profile, store: DraftStorage, route: str,
    *, deposit_href: Optional[str] = None, deposit_action: Optional[str] = None,
    foreign_fleets: tuple[ForeignFleet, ...] = (), recipients: tuple[str, ...] = (),
) -> tuple[Optional[str], Optional[str]]:
    if environ["REQUEST_METHOD"] == "POST":
        return _post(environ, view, account, profile, store, route, foreign_fleets=foreign_fleets, recipients=recipients)
    return _get(environ, view, account, profile, store, route, deposit_href=deposit_href, deposit_action=deposit_action,
                foreign_fleets=foreign_fleets, recipients=recipients)
