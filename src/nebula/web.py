"""Adaptateur WSGI pour rapports privés et brouillons, sans état réel."""

from base64 import b64encode
from hashlib import sha256
from re import fullmatch
from typing import Optional, Protocol
from urllib.parse import parse_qs, quote_from_bytes

from ._draft_web import draft_page
from ._report_html import STYLE, render_page, shell
from .coloniser import Profile
from .drafts import DraftRevisionConflict, DraftStore, DraftUnavailable
from .knowledge import Knowledge
from .publication import PlayerAccessDenied, PublishedReport


class ReportSource(Protocol):
    """Service de confiance, déjà rattaché à une seule partie."""

    def report(self, account: str, turn: Optional[int] = None) -> PublishedReport:
        ...


_STYLE_HASH = b64encode(sha256(STYLE.encode("utf-8")).digest()).decode("ascii")
_UNAVAILABLE = shell("Rapport indisponible", "<main><h1>Rapport indisponible</h1></main>")
_METHOD = shell("Méthode non autorisée", "<main><h1>Méthode non autorisée</h1></main>")
_STALE = shell("Brouillon modifié", "<main><h1>Brouillon modifié</h1>"
               "<p>Rechargez l’écran des ordres avant de réessayer.</p></main>")


def _response(start_response, status: str, page: str, *, method: str,
              forms: bool = False, location: Optional[str] = None):
    body = page.encode("utf-8")
    form_action = "'self'" if forms else "'none'"
    headers = [
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "private, no-store"),
        ("Referrer-Policy", "no-referrer"),
        ("X-Content-Type-Options", "nosniff"),
        ("Content-Security-Policy",
         f"default-src 'none'; style-src 'sha256-{_STYLE_HASH}'; "
         f"base-uri 'none'; form-action {form_action}; frame-ancestors 'none'"),
    ]
    if status == "405 Method Not Allowed":
        headers.append(("Allow", "GET, HEAD, POST" if forms else "GET, HEAD"))
    if location is not None:
        headers.append(("Location", location))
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


def create_app(source: ReportSource, *, profile: Optional[Profile] = None,
               drafts: Optional[DraftStore] = None):
    """Attend REMOTE_USER du transport de confiance, sans authentifier en HTTP."""

    store = DraftStore() if drafts is None else drafts

    def app(environ, start_response):
        method = environ["REQUEST_METHOD"]
        path = environ.get("PATH_INFO")
        is_draft = path == "/ordres" and profile is not None
        methods = {"GET", "HEAD", "POST"} if is_draft else {"GET", "HEAD"}
        if method not in methods:
            return _response(start_response, "405 Method Not Allowed", _METHOD,
                             method=method, forms=is_draft)

        account = environ.get("REMOTE_USER")
        if not account or path not in {"/", "/rapport"} and not is_draft:
            return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)

        prefix = quote_from_bytes(environ.get("SCRIPT_NAME", "").encode("latin-1").strip(b"/"),
                                  safe="/")
        base = f"/{prefix}" if prefix else ""
        orders_route = f"{base}/ordres"
        if is_draft:
            try:
                view = _read(source, account, None).knowledge
                page, location = draft_page(environ, view, account, profile, store, orders_route)
            except DraftRevisionConflict:
                return _response(start_response, "409 Conflict", _STALE, method=method)
            except (DraftUnavailable, PlayerAccessDenied, ValueError):
                return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)
            if location is not None:
                return _response(start_response, "303 See Other", "", method=method, location=location)
            return _response(start_response, "200 OK", page, method=method, forms=True)

        try:
            requested_turn, world_id = _selection(environ.get("QUERY_STRING", ""))
        except ValueError:
            return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)
        try:
            report = _read(source, account, requested_turn)
            selected = next((w for w in report.knowledge.worlds if w.id == world_id), None)
            if world_id is not None and selected is None:
                raise PlayerAccessDenied()
            current_report = profile is not None and (
                requested_turn is None or _read(source, account, None).knowledge.turn == report.knowledge.turn
            )
        except PlayerAccessDenied:
            return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)

        turn = report.knowledge.turn
        previous = turn - 1 if _has_previous(source, account, turn) else None
        page = render_page(report, selected, previous=previous, route=f"{base}/rapport",
                           drafts_route=orders_route if current_report else None)
        return _response(start_response, "200 OK", page, method=method)

    return app
