"""Adaptateur WSGI de lecture des rapports privés. Aucun accès à l'état réel."""

from base64 import b64encode
from hashlib import sha256
from re import fullmatch
from typing import Optional, Protocol
from urllib.parse import parse_qs, quote_from_bytes

from ._report_html import STYLE, render_page, shell
from .knowledge import Knowledge
from .publication import PlayerAccessDenied, PublishedReport


class ReportSource(Protocol):
    """Service de confiance, déjà rattaché à une seule partie."""

    def report(self, account: str, turn: Optional[int] = None) -> PublishedReport:
        ...


_STYLE_HASH = b64encode(sha256(STYLE.encode("utf-8")).digest()).decode("ascii")
_UNAVAILABLE = shell("Rapport indisponible", "<main><h1>Rapport indisponible</h1></main>")
_METHOD = shell("Méthode non autorisée", "<main><h1>Méthode non autorisée</h1></main>")


def _response(start_response, status: str, page: str, *, method: str):
    body = page.encode("utf-8")
    headers = [
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "private, no-store"),
        ("Referrer-Policy", "no-referrer"),
        ("X-Content-Type-Options", "nosniff"),
        ("Content-Security-Policy",
         f"default-src 'none'; style-src 'sha256-{_STYLE_HASH}'; "
         "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"),
    ]
    if status == "405 Method Not Allowed":
        headers.append(("Allow", "GET, HEAD"))
    start_response(status, headers)
    return [b"" if method == "HEAD" else body]


def _selection(query: str) -> tuple[Optional[int], Optional[str]]:
    if not query:
        return None, None
    if len(query) > 4096:
        raise ValueError
    params = parse_qs(query, keep_blank_values=True, strict_parsing=True,
                      encoding="utf-8", errors="strict", max_num_fields=2)
    if any(key not in {"tour", "monde"} or len(values) != 1 or not values[0]
           for key, values in params.items()):
        raise ValueError
    turn = params.get("tour", [None])[0]
    if turn is not None and not fullmatch(r"[0-9]{1,20}", turn):
        raise ValueError
    return (None if turn is None else int(turn)), params.get("monde", [None])[0]


def _read(source: ReportSource, account: str, turn: Optional[int]) -> PublishedReport:
    report = source.report(account, turn)
    if (type(report) is not PublishedReport or type(report.knowledge) is not Knowledge
            or turn is not None and report.knowledge.turn != turn):
        raise PlayerAccessDenied()
    return report


def _has_previous(source: ReportSource, account: str, turn: int) -> bool:
    if turn == 0:
        return False
    try:
        _read(source, account, turn - 1)
    except PlayerAccessDenied:
        return False
    return True


def create_app(source: ReportSource):
    """Attend REMOTE_USER du transport de confiance, sans authentifier en HTTP."""

    def app(environ, start_response):
        method = environ["REQUEST_METHOD"]
        if method not in {"GET", "HEAD"}:
            return _response(start_response, "405 Method Not Allowed", _METHOD, method=method)

        account = environ.get("REMOTE_USER")
        if environ.get("PATH_INFO") not in {"/", "/rapport"} or not account:
            return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)
        try:
            requested_turn, world_id = _selection(environ.get("QUERY_STRING", ""))
        except ValueError:
            return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)
        try:
            report = _read(source, account, requested_turn)
            selected = next((w for w in report.knowledge.worlds if w.id == world_id), None)
            if world_id is not None and selected is None:
                raise PlayerAccessDenied()
        except PlayerAccessDenied:
            return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)

        turn = report.knowledge.turn
        previous = turn - 1 if _has_previous(source, account, turn) else None
        prefix = quote_from_bytes(environ.get("SCRIPT_NAME", "").encode("latin-1").strip(b"/"),
                                  safe="/")
        route = f"/{prefix}/rapport" if prefix else "/rapport"
        page = render_page(report, selected, previous=previous, route=route)
        return _response(start_response, "200 OK", page, method=method)

    return app
