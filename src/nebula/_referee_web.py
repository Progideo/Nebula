"""Frontière WSGI limitée à lire un suivi et enregistrer un accord."""

from datetime import datetime
from hmac import compare_digest, digest
from json import dumps
from typing import Callable, Optional, Protocol

from ._draft_web import _body, _number, _params
from ._referee_html import referee_html
from .refereeing import RefereeTurn
from .turns import Authorization, AuthorizationDenied, BatchRef


class RefereeSource(Protocol):
    def referee_turn(self, actor: str, number: Optional[int] = None) -> RefereeTurn:
        ...

    def authorize(self, actor: str, reference: BatchRef, reason: str) -> Authorization:
        ...


def _ticket(secret: bytes, actor: str, reference: BatchRef) -> str:
    message = dumps(
        (actor, reference.game, reference.turn, reference.snapshot_revision, reference.digest),
        separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")
    return digest(secret, message, "sha256").hex()


def _read(source: RefereeSource, actor: str, number: Optional[int]) -> RefereeTurn:
    view = source.referee_turn(actor, number)
    if type(view) is not RefereeTurn or number is not None and view.number != number:
        raise AuthorizationDenied()
    return view


def referee_page(
    environ, source: RefereeSource, actor: str, route: str, secret: bytes,
    clock: Callable[[], datetime],
) -> tuple[str, str, Optional[str]]:
    query = _params(environ.get("QUERY_STRING", ""), 4096)
    if environ["REQUEST_METHOD"] != "POST":
        if query.keys() - {"tour"}:
            raise AuthorizationDenied()
        view = _read(source, actor, _number(query["tour"]) if query else None)
        reference = view.reference
        ticket = (_ticket(secret, actor, reference)
                  if reference is not None and not (view.approval or view.resolved or view.published) else None)
        cutoff = view.cutoff_observed or clock() >= view.deadline
        return "200 OK", referee_html(view, route=route, ticket=ticket, cutoff=cutoff), None

    form = _body(environ)
    fields = {"partie", "tour", "instantane", "empreinte", "motif", "jeton"}
    if query or form.keys() != fields:
        raise AuthorizationDenied()
    reason = form["motif"].strip()
    if not reason or len(reason) > 500:
        raise AuthorizationDenied()
    number = _number(form["tour"])
    view = _read(source, actor, number)
    reference = view.reference
    candidate = BatchRef(form["partie"], number, form["instantane"], form["empreinte"])
    if reference is None or reference != candidate or not compare_digest(
        form["jeton"].encode("utf-8"), _ticket(secret, actor, reference).encode("ascii"),
    ):
        raise AuthorizationDenied()
    if view.approval is None:
        if view.resolved or view.published:
            raise AuthorizationDenied()
        source.authorize(actor, reference, reason)
    return "303 See Other", "", f"{route}?tour={number}#resolution"
