"""Adaptateur WSGI pour rapports privés et brouillons, sans état réel."""

from base64 import b64encode
from datetime import datetime, timezone
from hashlib import sha256
from re import fullmatch
from secrets import token_bytes
from typing import Callable, Optional, Protocol, cast
from urllib.parse import parse_qs, quote_from_bytes

from ._archive_html import render_archive
from ._board_style import POLICY, page as board_page
from ._board_web import PATHS, Board
from ._deposit_web import DepositSource, _closed, complete_view_token, deposit_page, deposit_url, read_context
from ._diplomacy_web import diplomacy_page
from ._draft_web import draft_page
from ._enrollment_web import EnrollmentSource, enrollment_page
from ._preparation_web import preparation_page
from ._referee_web import RefereeSource, referee_page
from ._report_html import STYLE, render_page, shell
from .annexes import AnnexError, Annexes
from .coloniser import Profile, published_names_supported, transfer_supported, treasure_web_supported
from .diplomacy import ConversationStorageError, Conversations, DiplomacySource
from .drafts import DraftRevisionConflict, DraftStorage, DraftStorageError, DraftStore, DraftUnavailable, published_recipients
from .durable import DurabilityError
from .enrollment import EnrollmentStorageError
from .knowledge import Knowledge, treasure_transfer_limited
from .preparation import DurablePreparation
from .publication import OwnArchive, PlayerAccessDenied, PublishedReport, PublishedTreasureReport
from .turns import AuthorizationDenied


class ReportSource(Protocol):
    """Service de confiance, déjà rattaché à une seule partie."""

    def report(self, account: str, turn: Optional[int] = None) -> PublishedReport:
        ...


_STYLE_HASH = b64encode(sha256(STYLE.encode("utf-8")).digest()).decode("ascii")
_UNAVAILABLE = shell("Rapport indisponible", "<main><h1>Rapport indisponible</h1></main>")
_DIPLOMACY_UNAVAILABLE = shell("Échange indisponible", "<main><h1>Échange indisponible</h1></main>")
_ENROLLMENT_UNAVAILABLE = shell("Inscription indisponible", "<main><h1>Inscription indisponible</h1></main>")
_PREPARATION_UNAVAILABLE = shell("Préparation indisponible", "<main><h1>Préparation indisponible</h1></main>")
_METHOD = shell("Méthode non autorisée", "<main><h1>Méthode non autorisée</h1></main>")
_DRAFTS_UNAVAILABLE = shell("Brouillon indisponible", "<main><h1>Brouillon indisponible</h1></main>")
_DEPOSIT_UNAVAILABLE = shell("Dépôt indisponible", "<main><h1>Dépôt indisponible</h1>"
                             "<p>Vos ordres n’ont pas été déposés. Le brouillon est conservé : réessayez.</p></main>")
_STALE = shell("Brouillon modifié", "<main><h1>Brouillon modifié</h1>"
               "<p>Rechargez l’écran des ordres avant de réessayer.</p></main>")


def _response(start_response, status: str, page: str, *, method: str,
              forms: bool = False, location: Optional[str] = None, policy: Optional[str] = None):
    body = page.encode("utf-8")
    form_action = "'self'" if forms else "'none'"
    headers = [
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "private, no-store"),
        ("Referrer-Policy", "no-referrer"),
        ("X-Content-Type-Options", "nosniff"),
        ("Content-Security-Policy", policy or
         f"default-src 'none'; style-src 'sha256-{_STYLE_HASH}'; "
         f"base-uri 'none'; form-action {form_action}; frame-ancestors 'none'"),
    ]
    if status == "405 Method Not Allowed":
        headers.append(("Allow", "GET, HEAD, POST" if forms else "GET, HEAD"))
    if location is not None:
        headers.append(("Location", location))
    start_response(status, headers)
    return [b"" if method == "HEAD" else body]


def _base(environ) -> str:
    prefix = quote_from_bytes(environ.get("SCRIPT_NAME", "").encode("latin-1").strip(b"/"), safe="/")
    return f"/{prefix}" if prefix else ""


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
    if (type(report) not in (PublishedReport, PublishedTreasureReport) or type(report.knowledge) is not Knowledge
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


def create_app(source: Optional[ReportSource] = None, *, profile: Optional[Profile] = None,
               drafts: Optional[DraftStorage] = None, enable_submissions: bool = False,
               clock: Optional[Callable[[], datetime]] = None, enable_refereeing: bool = False,
               enable_diplomacy: bool = False, enable_archive: bool = False,
               enrollment: Optional[EnrollmentSource] = None,
               preparation: Optional[DurablePreparation] = None,
               conversation_store: Optional[Conversations] = None, annexes: Optional[Annexes] = None,
               home: Optional[str] = None):
    """Attend REMOTE_USER du transport de confiance, sans authentifier en HTTP.

    Avec un carnet `annexes`, le joueur reçoit l'écran de jeu complet (NBL-D370). Sans lui, les pages de recette d'origine.
    `home` : préfixe du site qui porte la partie, pour y revenir et s'y déconnecter.
    """

    store = DraftStore() if drafts is None else drafts
    if source is None and enrollment is None and preparation is None:
        raise TypeError("service_web_requis")
    if enrollment is not None and not all(callable(getattr(enrollment, method, None)) for method in ("read", "save")):
        raise TypeError("service_d_inscription_requis")
    enrollment_secret = token_bytes(32) if enrollment is not None else b""
    preparation_secret = token_bytes(32) if preparation is not None else b""
    if enable_submissions and not all(callable(getattr(source, method, None))
                                      for method in ("player_turn", "submit", "receipt")):
        raise TypeError("service_de_depot_requis")
    deposits = cast(DepositSource, source) if enable_submissions else None
    deposit_secret = token_bytes(32) if enable_submissions else b""
    if enable_refereeing and not all(callable(getattr(source, method, None))
                                      for method in ("referee_turn", "authorize")):
        raise TypeError("service_d_arbitrage_requis")
    refereeing = cast(RefereeSource, source) if enable_refereeing else None
    referee_secret = token_bytes(32) if enable_refereeing else b""

    # L'horloge web affiche les échéances et date les messages; seul le service
    # de tours décide de l'heure effective du dépôt et de l'accord.
    web_clock = (lambda: datetime.now(timezone.utc)) if clock is None else clock
    if enable_diplomacy and not callable(getattr(source, "authorize_exchange", None)):
        raise TypeError("service_diplomatique_requis")
    diplomacy = cast(DiplomacySource, source) if enable_diplomacy else None
    if conversation_store is not None and (diplomacy is None or not isinstance(conversation_store, Conversations)
                                           or not conversation_store.uses_source(diplomacy)):
        raise TypeError("source_de_conversations_incompatible")
    conversations = (conversation_store if conversation_store is not None else
                     Conversations(diplomacy, web_clock) if diplomacy is not None else None)
    diplomacy_secret = token_bytes(32) if enable_diplomacy else b""
    own_archive = getattr(source, "own_archive", None)
    if enable_archive and not callable(own_archive):
        raise TypeError("service_d_archive_requis")

    if annexes is not None and (deposits is None or not enable_archive):
        raise TypeError("service_de_depot_requis")
    board = Board(source, store, annexes, conversations, web_clock, home) if annexes is not None else None

    def play(environ, start_response):
        method = environ["REQUEST_METHOD"]
        reply = dict(method=method, forms=True, policy=POLICY)
        base = _base(environ)
        if method not in ("GET", "HEAD", "POST"):
            return _response(start_response, "405 Method Not Allowed", _METHOD, method=method, forms=True)
        account = environ.get("REMOTE_USER")
        if account:
            try:
                status, page, location = board.handle(environ, account, base)
                return _response(start_response, status, page, location=location, **reply)
            except (AnnexError, ConversationStorageError, DraftStorageError, DurabilityError):
                said = ("Vos ordres n’ont pas été envoyés. Le brouillon est conservé" if (method, environ["PATH_INFO"]) == ("POST", "/envoi")
                        else "Votre dernière action n’a peut-être pas été enregistrée")
                return _response(start_response, "503 Service Unavailable", board_page("Service indisponible", (
                    f'<body class="page"><main><h1>Service indisponible</h1><p>{said} : réessayez dans un instant.</p>'
                    f'<p><a href="{base}/carte">Revenir à la carte</a></p></main></body>')), **reply)
            except (AuthorizationDenied, DraftUnavailable, PlayerAccessDenied, ValueError):
                pass
        return _response(start_response, "404 Not Found", board_page("Page introuvable", (
            '<body class="page"><main><h1>Page introuvable</h1><p>Cette page n’existe pas ou n’est plus à jour.</p>'
            f'<p><a href="{base}/carte">Revenir à la carte</a></p></main></body>')), **reply)

    def read_archive(account: str) -> Optional[OwnArchive]:
        view = own_archive(account) if callable(own_archive) else None
        if view is not None and type(view) is not OwnArchive:
            raise PlayerAccessDenied()
        return view

    def app(environ, start_response):
        method = environ["REQUEST_METHOD"]
        path = environ.get("PATH_INFO")
        if board is not None and path in PATHS:
            return play(environ, start_response)
        is_draft = path == "/ordres" and (profile is not None or deposits is not None)
        is_deposit = path == "/depot" and deposits is not None
        is_referee = path == "/arbitrage" and refereeing is not None
        is_diplomacy = path == "/diplomatie" and conversations is not None
        is_archive = path == "/archive" and enable_archive
        is_enrollment = path == "/inscription" and enrollment is not None
        is_preparation = path == "/preparation" and preparation is not None
        enrollment_path = enrollment is not None and isinstance(path, str) and (
            is_enrollment or path.startswith("/inscription/")
        )
        forms = is_draft or is_deposit or is_referee or is_diplomacy or is_enrollment or is_preparation
        methods = {"GET", "HEAD", "POST"} if forms else {"GET", "HEAD"}
        if method not in methods:
            return _response(start_response, "405 Method Not Allowed", _METHOD,
                             method=method, forms=forms)

        account = environ.get("REMOTE_USER")
        if not account or path not in {"/", "/rapport"} and not (forms or is_archive):
            denied = _DIPLOMACY_UNAVAILABLE if is_diplomacy else _UNAVAILABLE
            if enrollment_path:
                denied = _ENROLLMENT_UNAVAILABLE
            if is_preparation:
                denied = _PREPARATION_UNAVAILABLE
            return _response(start_response, "404 Not Found", denied, method=method)

        base = _base(environ)
        if is_archive:
            try:
                archived = read_archive(account)
                if archived is None or environ.get("QUERY_STRING", ""):
                    raise PlayerAccessDenied()
            except PlayerAccessDenied:
                return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)
            return _response(start_response, "200 OK", render_archive(archived, f"{base}/rapport"), method=method)

        if is_preparation:
            try:
                status, page, location = preparation_page(environ, preparation, account,
                                                          f"{base}/preparation", preparation_secret)
            except (PlayerAccessDenied, ValueError):
                return _response(start_response, "404 Not Found", _PREPARATION_UNAVAILABLE, method=method)
            except EnrollmentStorageError:
                return _response(start_response, "503 Service Unavailable", _PREPARATION_UNAVAILABLE, method=method)
            return _response(start_response, status, page, method=method, forms=True, location=location)

        if is_enrollment:
            try:
                status, page, location = enrollment_page(environ, enrollment, account,
                                                         f"{base}/inscription", enrollment_secret)
            except (PlayerAccessDenied, ValueError):
                return _response(start_response, "404 Not Found", _ENROLLMENT_UNAVAILABLE, method=method)
            except EnrollmentStorageError:
                return _response(start_response, "503 Service Unavailable", _ENROLLMENT_UNAVAILABLE, method=method)
            return _response(start_response, status, page, method=method, forms=True, location=location)

        if source is None:
            return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)

        diplomacy_route = f"{base}/diplomatie"
        if is_diplomacy:
            try:
                if read_archive(account) is not None:
                    raise PlayerAccessDenied()
                status, page, location = diplomacy_page(environ, diplomacy, conversations,
                                                        account, diplomacy_route, diplomacy_secret)
            except (PlayerAccessDenied, ValueError):
                return _response(start_response, "404 Not Found", _DIPLOMACY_UNAVAILABLE, method=method)
            except ConversationStorageError:
                return _response(start_response, "503 Service Unavailable", _DIPLOMACY_UNAVAILABLE, method=method)
            return _response(start_response, status, page, method=method, forms=True, location=location)

        if is_referee:
            try:
                status, page, location = referee_page(environ, refereeing, account, f"{base}/arbitrage",
                                                      referee_secret, web_clock)
            except (AuthorizationDenied, PlayerAccessDenied, ValueError):
                return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)
            return _response(start_response, status, page, method=method, forms=True, location=location)

        orders_route = f"{base}/ordres"
        deposit_route = f"{base}/depot"
        if is_deposit:
            try:
                status, page, location = deposit_page(environ, deposits, account, store, deposit_route,
                                                      web_clock, deposit_secret)
            except DurabilityError:
                return _response(start_response, "503 Service Unavailable", _DEPOSIT_UNAVAILABLE, method=method)
            except DraftStorageError:
                return _response(start_response, "503 Service Unavailable", _DRAFTS_UNAVAILABLE, method=method)
            except (DraftUnavailable, PlayerAccessDenied, ValueError):
                return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)
            return _response(start_response, status, page, method=method, forms=True, location=location)

        if is_draft:
            try:
                if read_archive(account) is not None:
                    raise DraftUnavailable()
                context = read_context(deposits, account) if deposits is not None else None
                if context is None and profile is None:
                    raise DraftUnavailable()
                active_profile = context.profile if context is not None else profile
                treasure_web = treasure_web_supported(active_profile)
                if context is None:
                    published = _read(source, account, None)
                    view = published.knowledge
                else:
                    view = context.knowledge
                    published = (_read(source, account, view.turn)
                                 if treasure_web or transfer_supported(active_profile)
                                 or published_names_supported(active_profile) else None)
                    if published is not None and published.knowledge != view:
                        raise DraftUnavailable()
                treasure_report = published if treasure_web and type(published) is PublishedTreasureReport else None
                open_turn = context is not None and not _closed(context, web_clock)
                treasure_active = treasure_report is not None and open_turn
                if treasure_web and (treasure_report is None or method == "POST" and not treasure_active):
                    raise DraftUnavailable()
                deposit_href = deposit_url(deposit_route, context) if context is not None else None
                page, location = draft_page(environ, view, account, active_profile, store, orders_route,
                                            deposit_href=deposit_href,
                                            deposit_action=deposit_route if open_turn else None,
                                            foreign_fleets=published.foreign_fleets if published is not None else (),
                                            recipients=published_recipients(view, published.known_names, active_profile)
                                            if published is not None else (),
                                            treasure_report=treasure_report, treasure_active=treasure_active,
                                            complete_view_token=(lambda draft: complete_view_token(
                                                deposit_secret, account, context, draft))
                                            if treasure_web and open_turn and method == "GET" else None,
                                            own_role=context.own_role if context is not None else None,
                                            fiche_role=getattr(context, "fiche_role", None),
                                            fiche_car=getattr(context, "fiche_car", None))
            except DraftStorageError:
                return _response(start_response, "503 Service Unavailable", _DRAFTS_UNAVAILABLE, method=method)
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
            archive = read_archive(account)
            selected = next((w for w in report.knowledge.worlds if w.id == world_id), None)
            if world_id is not None and selected is None:
                raise PlayerAccessDenied()
            treasure_report = type(report) is PublishedTreasureReport
            has_draft = archive is None and profile is not None
            limited = False
            if archive is None and deposits is not None and (treasure_report or not has_draft):
                context = read_context(deposits, account)
                has_draft = context is not None and context.knowledge == report.knowledge
                limited = has_draft and treasure_transfer_limited(context.profile, context.fiche_role)
                if treasure_report:
                    has_draft = has_draft and treasure_web_supported(context.profile) and not _closed(context, web_clock)
            elif treasure_report:
                has_draft = False
            current_report = (has_draft or conversations is not None) and (
                requested_turn is None or _read(source, account, None).knowledge.turn == report.knowledge.turn
            )
        except (DraftUnavailable, PlayerAccessDenied):
            return _response(start_response, "404 Not Found", _UNAVAILABLE, method=method)

        turn = report.knowledge.turn
        previous = turn - 1 if _has_previous(source, account, turn) else None
        page = render_page(report, selected, previous=previous, route=f"{base}/rapport",
                           drafts_route=orders_route if current_report and has_draft else None,
                           diplomacy_route=diplomacy_route if archive is None and current_report
                           and conversations is not None else None,
                           archive_route=f"{base}/archive" if enable_archive and archive is not None else None,
                           limited_treasures=limited)
        return _response(start_response, "200 OK", page, method=method)

    return app
