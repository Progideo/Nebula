"""Frontière HTTP du dépôt. Le service de tours décide et horodate."""

from dataclasses import replace
from datetime import datetime
from hmac import compare_digest, digest
from json import dumps
from typing import Callable, Optional, Protocol
from urllib.parse import urlencode

from ._deposit_html import historical_receipt, render_confirmation, render_deposit
from ._draft_html import render_draft, weight_one_notice
from ._send_checks import send_reminders
from ._draft_web import _body, _number, _params
from .coloniser import Order, treasure_web_supported
from .drafts import Draft, DraftRevisionConflict, DraftStorage, DraftUnavailable, published_recipients
from .knowledge import Knowledge, weight_one_exposure
from .publication import PublishedReport, PublishedTreasureReport
from .turns import PlayerTurn, Receipt, SubmissionResult, TurnFlowError


class DepositSource(Protocol):
    """Capacités joueur du même service que la lecture des rapports."""

    def report(self, account: str, number: Optional[int] = None) -> PublishedReport:
        ...

    def receipt(self, account: str, number: int) -> Optional[Receipt]:
        ...

    def player_turn(self, account: str) -> Optional[PlayerTurn]:
        ...

    def submit(self, account: str, number: int, orders: tuple[Order, ...]) -> SubmissionResult:
        ...


def read_context(source: DepositSource, account: str) -> Optional[PlayerTurn]:
    context = source.player_turn(account)
    if context is not None and (
        type(context) is not PlayerTurn or type(context.knowledge) is not Knowledge
        or context.number != context.knowledge.turn + 1
    ):
        raise DraftUnavailable()
    return context


def deposit_url(route: str, context: PlayerTurn) -> str:
    return f"{route}?{urlencode({'rapport': context.knowledge.turn, 'tour': context.number})}"


def _closed(context: PlayerTurn, clock: Callable[[], datetime]) -> bool:
    return context.sealed or context.cutoff_observed or clock() >= context.deadline


def _matches(context: PlayerTurn, supplied: dict[str, str]) -> bool:
    return _number(supplied["rapport"]) == context.knowledge.turn and _number(supplied["tour"]) == context.number


def _fresh_or_closed(source: DepositSource, account: str, context: PlayerTurn) -> PlayerTurn:
    fresh = read_context(source, account)
    if fresh is not None and fresh.knowledge == context.knowledge and fresh.number == context.number:
        return fresh
    # La publication entre deux lectures ne donne jamais droit à basculer
    # vers le nouveau tour dans la réponse à la tentative précédente.
    return replace(context, sealed=True, receipt=_read_receipt(source, account, context.number))


def _read_receipt(source: DepositSource, account: str, number: int) -> Optional[Receipt]:
    try:
        receipt = source.receipt(account, number)
    except TurnFlowError as error:
        raise DraftUnavailable() from error
    if receipt is not None and receipt.turn != number:
        raise DraftUnavailable()
    return receipt


def _historical_page(source: DepositSource, account: str, query: dict[str, str], route: str) -> str:
    if query.keys() != {"rapport", "tour"}:
        raise DraftUnavailable()
    prior, number = _number(query["rapport"]), _number(query["tour"])
    if number != prior + 1:
        raise DraftUnavailable()
    previous = source.report(account, prior)
    published = source.report(account, number)
    if (type(previous) not in (PublishedReport, PublishedTreasureReport)
            or type(published) not in (PublishedReport, PublishedTreasureReport)
            or type(previous.knowledge) is not Knowledge or type(published.knowledge) is not Knowledge
            or previous.knowledge.turn != prior or published.knowledge.turn != number
            or previous.knowledge.game != published.knowledge.game
            or previous.knowledge.player != published.knowledge.player):
        raise DraftUnavailable()
    return historical_receipt(number, _read_receipt(source, account, number), route)


def _confirmation_token(secret: bytes, account: str, context: PlayerTurn, draft: Draft) -> str:
    identity = [account, context.knowledge.game, context.knowledge.turn, context.number,
                draft.revision, draft.token]
    return digest(secret, dumps(identity, separators=(",", ":")).encode("utf-8"), "sha256").hex()


def complete_view_token(secret: bytes, account: str, context: PlayerTurn, draft: Draft) -> str:
    identity = ["vue-integrale", account, context.knowledge.game, context.knowledge.turn, context.number,
                draft.revision, draft.token]
    return digest(secret, dumps(identity, separators=(",", ":")).encode("utf-8"), "sha256").hex()


def _preflight(
    source: DepositSource, account: str, context: PlayerTurn, draft: Draft, route: str,
    clock: Callable[[], datetime], secret: bytes,
) -> tuple[str, str, Optional[str]]:
    if _closed(context, clock):
        return "409 Conflict", render_deposit(context, draft, route, closed=True), None
    view = context.knowledge
    published = source.report(account, view.turn)
    if (type(published) not in (PublishedReport, PublishedTreasureReport) or published.knowledge != view
            or treasure_web_supported(context.profile) and type(published) is not PublishedTreasureReport):
        raise DraftUnavailable()
    # Lot Q, bloc F (Q41, NBL-D263) : budget du poids 1 au pire, rappelé avant l'envoi (le dépôt reste seul juge).
    exposures = weight_one_exposure(view, context.profile, draft.orders, foreign_fleets=published.foreign_fleets,
                                    own_role=getattr(context, "fiche_role", None))
    budget = tuple(f"{weight_one_notice(item)} Des ordres de production peuvent être refusés à la phase 1 ; ils "
                   "s’exécutent par phase, puis dans l’ordre de saisie." for item in exposures.values())
    dialog = render_confirmation(context, draft, route,
                                 reminders=send_reminders(view, draft.orders) + budget,
                                 token=_confirmation_token(secret, account, context, draft))
    orders_route = f'{route.rsplit("/", 1)[0]}/ordres'
    page = render_draft(view, context.profile, draft, None, None, orders_route,
                        deposit_href=deposit_url(route, context), foreign_fleets=published.foreign_fleets,
                        confirmation=dialog, recipients=published_recipients(view, published.known_names, context.profile),
                        treasure_report=published if type(published) is PublishedTreasureReport else None,
                        treasure_active=treasure_web_supported(context.profile),
                        fiche_role=getattr(context, "fiche_role", None), fiche_car=getattr(context, "fiche_car", None),
                        fiche_pending_mines=getattr(context, "fiche_pending_mines", frozenset()))
    return "200 OK", page, None


def deposit_page(
    environ, source: DepositSource, account: str, store: DraftStorage, route: str,
    clock: Callable[[], datetime], secret: bytes,
) -> tuple[str, str, Optional[str]]:
    context = read_context(source, account)
    query = _params(environ.get("QUERY_STRING", ""), 4096)
    if environ["REQUEST_METHOD"] != "POST":
        if query and (context is None or query.keys() != {"rapport", "tour"} or not _matches(context, query)):
            return "200 OK", _historical_page(source, account, query, route), None
        if context is None:
            raise DraftUnavailable()
        draft = store.read(account, context.knowledge)
        page = render_deposit(context, draft, route, closed=_closed(context, clock))
        return "200 OK", page, None

    if context is None:
        raise DraftUnavailable()
    view = context.knowledge
    base = {"rapport", "tour", "revision", "jeton"}
    form = _body(environ)
    treasure_web = treasure_web_supported(context.profile)
    check_fields = base | {"verifier"} | ({"vue_integrale"} if treasure_web else set())
    checking = form.keys() == check_fields and form.get("verifier") == "oui"
    confirming = form.keys() in (base | {"confirmation_envoi"}, base | {"confirmation_envoi", "confirmer_vide"})
    if query or not (checking or confirming) or not _matches(context, form):
        raise DraftUnavailable()
    try:
        draft = store.checked(account, view, revision=_number(form["revision"]), token=form["jeton"])
    except DraftRevisionConflict:
        page = render_deposit(context, store.read(account, view), route, closed=_closed(context, clock),
                              notice="Le brouillon a changé. Vérifiez la nouvelle révision avant de déposer.")
        return "409 Conflict", page, None

    if checking:
        if treasure_web and not compare_digest(complete_view_token(secret, account, context, draft).encode("ascii"),
                                               form["vue_integrale"].encode("utf-8")):
            raise DraftUnavailable()
        return _preflight(source, account, context, draft, route, clock, secret)
    expected = _confirmation_token(secret, account, context, draft)
    if not compare_digest(expected.encode("ascii"), form["confirmation_envoi"].encode("utf-8")):
        raise DraftUnavailable()

    confirmation = form.get("confirmer_vide")
    if not draft.orders and confirmation != "oui" or draft.orders and confirmation is not None:
        page = render_deposit(context, draft, route, closed=_closed(context, clock),
                              notice="Pour déposer zéro ordre, confirmez explicitement un brouillon vide.")
        return "422 Unprocessable Entity", page, None

    try:
        result = source.submit(account, context.number, draft.orders)
    except TurnFlowError as error:
        if error.args not in (("depot_tardif",), ("tour_gele",)):
            raise DraftUnavailable() from error
        current = _fresh_or_closed(source, account, context)
        page = render_deposit(current, store.read(account, view), route, closed=True,
                              notice="Dépôt refusé. L’échéance est atteinte ou le tour est gelé.")
        return "409 Conflict", page, None

    if result.receipt is None:
        current = _fresh_or_closed(source, account, context)
        page = render_deposit(current, store.read(account, view), route, closed=_closed(current, clock),
                              notice=f"Dépôt refusé pour le brouillon révision {draft.revision}.",
                              rejected=result.review)
        return "422 Unprocessable Entity", page, None

    return "303 See Other", "", deposit_url(route, context) + "#recu"
