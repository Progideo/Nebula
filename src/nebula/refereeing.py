"""Projection privée de suivi, distincte des données et commandes du moteur."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .turns import BatchRef, Mode, Receipt, Role, _Turn


@dataclass(frozen=True)
class DepositLine:
    pseudonym: str
    receipt: Optional["Receipt"]
    onr: bool


@dataclass(frozen=True)
class Approval:
    recorded_at: datetime
    reason: str


@dataclass(frozen=True)
class RefereeTurn:
    number: int
    deadline: datetime
    mode: "Mode"
    role: "Role"
    deposits: tuple[DepositLine, ...]
    cutoff_observed: bool
    reference: Optional["BatchRef"]
    closed_at: Optional[datetime]
    approval: Optional[Approval]
    resolved: bool
    published: bool
    # NBL-D339 : (code, nombre d'ordres) des cas non prévus du tour résolu, sans joueur, ordre ni objet.
    unforeseen: tuple[tuple[str, int], ...] = ()


def project_referee_turn(
    turn: "_Turn", players: tuple[str, ...], mode: "Mode", role: "Role",
    *, resolved: bool, published: bool, unforeseen: tuple[tuple[str, int], ...] = (),
) -> RefereeTurn:
    batch = turn.batch
    if batch is None:
        receipts = {player: entry.receipt for player, entry in turn.submissions.items()}
        onr = ()
    else:
        receipts = {entry.player: entry.receipt for entry in batch.accepted}
        onr = batch.onr
    rows = tuple(DepositLine(player, receipts.get(player), player in onr) for player in players)
    approval = turn.authorization
    return RefereeTurn(
        turn.initial.turn, turn.deadline, mode, role, rows, turn.cutoff_observed_at is not None,
        None if batch is None else batch.reference, None if batch is None else batch.closed_at,
        None if approval is None else Approval(approval.recorded_at, approval.reason),
        resolved, published, unforeseen,
    )
