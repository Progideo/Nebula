"""Validation du transport et sélection des opérations du brouillon joueur."""

from re import fullmatch
from typing import Optional
from urllib.parse import parse_qs

from nebula.partie.draft_route import RouteSelection, decode_path, route_origin
from nebula.partie.drafts import DraftStorage, DraftUnavailable
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_treasures import treasure_order_available, treasure_transfer_limited
from nebula.partie.order_choices import choices
from nebula.partie.order_families import (
    DRAFT_ACTIONS, OPTIONAL_QUANTITY, REQUIRED_QUANTITY, TARGETED_ORDERS, TREASURE_ORDERS, ForeignFleet, world_of,
)
from nebula.partie.publication import PublishedTreasureReport
from nebula.regles.order_shape import order_shape
from nebula.regles.orders import Action, Order, Profile, RouteOrder, WorldNameOrder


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


def _body(environ, *, max_fields: int = 10, limit: int = 8192) -> dict[str, str]:
    content_type = environ.get("CONTENT_TYPE", "").partition(";")[0].strip().lower()
    if content_type != "application/x-www-form-urlencoded":
        raise ValueError
    size = _number(environ.get("CONTENT_LENGTH", ""))
    if not 0 < size <= limit:
        raise ValueError
    raw = environ["wsgi.input"].read(size)
    if len(raw) != size:
        raise ValueError
    return _params(raw.decode("ascii"), limit, max_fields=max_fields, allow_blank=True)


def _order(view: Knowledge, profile: Profile, values: dict[str, str],
           foreign_fleets: tuple[ForeignFleet, ...], recipients: tuple[str, ...],
           treasure_report: Optional[PublishedTreasureReport], treasure_active: bool,
           own_role: Optional[str] = None) -> Order:
    action = Action(values["action"])
    subject = values["sujet"]
    if action not in DRAFT_ACTIONS:
        raise DraftUnavailable()
    if action is Action.ROUTE:
        selection = RouteSelection(subject, decode_path(values["chemin"]))
        order = RouteOrder("en-attente", view.player, action, subject, path=selection.path)
        if not order_shape(order) or route_origin(view, profile, selection) is None:
            raise DraftUnavailable()
        return order
    candidate = Order("en-attente", view.player, action, subject, values.get("cible"))
    if action in TREASURE_ORDERS:
        if (not treasure_active or treasure_report is None
                or not order_shape(candidate) or not treasure_order_available(
                    treasure_report, candidate, limited=treasure_transfer_limited(own_role))):
            raise DraftUnavailable()
        return candidate
    origin = world_of(view, candidate, (), foreign_fleets)
    options = choices(view, origin, profile, foreign_fleets=foreign_fleets, recipients=recipients, own_role=own_role)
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
    if action is Action.MEVA:
        # Maquette MEVA : de 1 au total des VC publiés de la flotte, sans plafond aux places.
        fleet = next(f for f in view.own_fleets if f.id == subject)
        if final.amount > fleet.vc:
            raise ValueError
    return final


def command(
    values: dict[str, str], view: Knowledge, account: str, profile: Profile, store: DraftStorage,
    *, foreign_fleets: tuple[ForeignFleet, ...], recipients: tuple[str, ...],
    treasure_report: Optional[PublishedTreasureReport], treasure_active: bool, own_role: Optional[str] = None,
) -> Optional[Order]:
    """Contrôle puis applique une opération du brouillon. Rend l'ordre ajouté ou modifié, s'il y en a un."""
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
        if action in OPTIONAL_QUANTITY:
            optional.add("quantite")
        if action is Action.ROUTE:
            extras.add("chemin")
        if action is Action.NAME_WORLD:
            extras.add("nom")
    if (operation not in {"ajouter", "modifier", "enlever", "apercu"} or values.keys() - optional != base | extras
            or any(not value for key, value in values.items() if key not in optional)):
        raise ValueError

    order = (_order(view, profile, values, foreign_fleets, recipients, treasure_report, treasure_active, own_role)
             if operation in {"ajouter", "modifier"} else None)
    store.change(account, view, revision=_number(values["revision"]), token=values["jeton"],
                 operation=operation, row=values.get("ordre"), order=order)
    return order
