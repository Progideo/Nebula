"""Frontière HTTP du dépôt. Le service de tours décide et horodate."""

from datetime import datetime
from typing import Callable, Optional, Protocol

from nebula.partie.drafts import DraftUnavailable
from nebula.partie.knowledge import Knowledge
from nebula.partie.publication import PublishedReport
from nebula.partie.turn_records import PlayerTurn, Receipt, SubmissionResult
from nebula.regles.orders import Order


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


def _closed(context: PlayerTurn, clock: Callable[[], datetime]) -> bool:
    return context.sealed or context.cutoff_observed or clock() >= context.deadline
