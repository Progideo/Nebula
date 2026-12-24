"""Transport HTTP des conversations privées, sans autre effet de jeu."""

from hmac import compare_digest, digest
from json import dumps
from re import fullmatch
from typing import Optional
from urllib.parse import parse_qs, urlencode

from ._diplomacy_html import render_diplomacy
from ._draft_web import _params
from .diplomacy import Conversations, DiplomacySource
from .knowledge import Knowledge
from .publication import PlayerAccessDenied, PublishedReport, PublishedTreasureReport


def _read(source: DiplomacySource, account: str) -> Knowledge:
    report = source.report(account)
    if type(report) not in (PublishedReport, PublishedTreasureReport) or type(report.knowledge) is not Knowledge:
        raise PlayerAccessDenied()
    return report.knowledge


def _contacts(source: DiplomacySource, account: str, view: Knowledge) -> tuple[str, ...]:
    visible = []
    for peer in sorted(set(view.encounters) - {view.player}):
        try:
            source.authorize_exchange(account, (peer,))
        except PlayerAccessDenied:
            continue
        visible.append(peer)
    return tuple(visible)


def _token(secret: bytes, identity: str, game: str, operation: str, thread: str = "") -> str:
    data = dumps((identity, game, operation, thread), separators=(",", ":"), ensure_ascii=True)
    return digest(secret, data.encode("ascii"), "sha256").hex()


def _form(environ) -> dict[str, list[str]]:
    kind = environ.get("CONTENT_TYPE", "").partition(";")[0].strip().lower()
    length = environ.get("CONTENT_LENGTH", "")
    if kind != "application/x-www-form-urlencoded" or not fullmatch(r"[0-9]{1,5}", length):
        raise PlayerAccessDenied()
    size = int(length)
    if not 0 < size <= 65536:
        raise PlayerAccessDenied()
    raw = environ["wsgi.input"].read(size)
    if len(raw) != size:
        raise PlayerAccessDenied()
    data = parse_qs(raw.decode("ascii"), keep_blank_values=True, strict_parsing=True,
                    encoding="utf-8", errors="strict", max_num_fields=256)
    if any((name != "destinataire" and len(values) != 1) or any(not value for value in values)
           for name, values in data.items()):
        raise PlayerAccessDenied()
    return data


def _thread(value: str) -> str:
    if not fullmatch(r"[0-9a-f]{32}", value):
        raise PlayerAccessDenied()
    return value


def diplomacy_page(
    environ, source: DiplomacySource, conversations: Conversations,
    account: str, route: str, secret: bytes, render=render_diplomacy,
) -> tuple[str, str, Optional[str]]:
    view = _read(source, account)
    query = _params(environ.get("QUERY_STRING", ""), 4096)
    if environ["REQUEST_METHOD"] != "POST":
        if query.keys() - {"fil"}:
            raise PlayerAccessDenied()
        selected = conversations.read(account, _thread(query["fil"])) if query else None
        rooms = conversations.list(account)
        contacts = _contacts(source, account, view)
        create = _token(secret, account, view.game, "ouvrir")
        reply = _token(secret, account, view.game, "repondre", selected.id) if selected is not None else ""
        page = render(route, view.player, contacts, rooms, selected,
                      create_ticket=create, reply_ticket=reply)
        return "200 OK", page, None

    form = _form(environ)
    base = {"operation", "jeton", "message"}
    if query or not base.issubset(form):
        raise PlayerAccessDenied()
    operation = form["operation"][0]
    if operation == "ouvrir" and form.keys() == base | {"destinataire"}:
        ident = ""
    elif operation == "repondre" and form.keys() == base | {"fil"}:
        ident = _thread(form["fil"][0])
    else:
        raise PlayerAccessDenied()
    expected = _token(secret, account, view.game, operation, ident)
    if not compare_digest(expected.encode("ascii"), form["jeton"][0].encode("utf-8")):
        raise PlayerAccessDenied()

    if operation == "ouvrir":
        result = conversations.start(account, tuple(form["destinataire"]), form["message"][0])
    else:
        result = conversations.reply(account, ident, form["message"][0])
    return "303 See Other", "", f"{route}?{urlencode({'fil': result.id})}"
