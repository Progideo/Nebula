"""Les objets d’un tour en cours : dépôts, reçus, lot clos et autorisations."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Optional

from nebula.partie.order_review.diagnostic import Review
from nebula.regles.orders import EngineOrder, Profile
from nebula.regles.research import ResearchCredit, ResearchTerms, Technology
from nebula.regles.state import FrozenOrders, Snapshot
from .knowledge import Knowledge
from .publication import PublicationError


class TurnFlowError(PublicationError):
    """Transition incompatible avec l'état du tour."""


class AuthorizationDenied(PermissionError):
    def __init__(self):
        super().__init__("autorisation_indisponible")


class Mode(str, Enum):
    AUTOMATED = "automatise"
    AUTOMATED_ONR = "automatise_validation_onr"
    REFEREED = "arbitre"


class Role(str, Enum):
    ADMINISTRATOR = "administrateur"
    REFEREE = "arbitre"


@dataclass(frozen=True)
class Receipt:
    turn: int
    revision: int
    registered_at: datetime
    order_count: int


@dataclass(frozen=True)
class PlayerTurn:
    """Un contexte de dépôt propre au joueur, à partir du rapport publié."""

    number: int
    deadline: datetime
    knowledge: Knowledge
    profile: Profile
    receipt: Optional[Receipt]
    sealed: bool
    cutoff_observed: bool = False
    # La fiche du joueur, dans toute partie : l'aperçu du brouillon contrôle ainsi le lot comme le dépôt.
    own_role: Optional[str] = None
    own_car: Optional[int] = None
    own_research: tuple[tuple[Technology, ResearchTerms, ResearchCredit], ...] = ()


@dataclass(frozen=True)
class SubmissionResult:
    review: Review
    receipt: Optional[Receipt] = None


@dataclass(frozen=True)
class AcceptedSubmission:
    player: str
    receipt: Receipt
    orders: tuple[EngineOrder, ...]


@dataclass(frozen=True)
class BatchRef:
    game: str
    turn: int
    snapshot_revision: str
    digest: str


@dataclass(frozen=True)
class ClosedBatch:
    """Trace interne du gel. Ne jamais renvoyer cette structure à un joueur."""

    reference: BatchRef
    accepted: tuple[AcceptedSubmission, ...]
    onr: tuple[str, ...]
    required_role: Optional[Role]
    engine_batch: FrozenOrders
    local_order_ids: tuple[tuple[str, str], ...]
    closed_at: datetime


@dataclass(frozen=True)
class Authorization:
    actor: str
    role: Role
    reference: BatchRef
    recorded_at: datetime
    reason: str


@dataclass
class OpenTurn:
    initial: Snapshot
    deadline: datetime
    submissions: dict[str, AcceptedSubmission] = field(default_factory=dict)
    batch: Optional[ClosedBatch] = None
    authorization: Optional[Authorization] = None
    cutoff_observed_at: Optional[datetime] = None


def utc(value: datetime) -> datetime:
    if type(value) is not datetime or value.utcoffset() != timedelta(0):
        raise TurnFlowError("heure_utc_requise")
    return value.astimezone(timezone.utc)


def is_label(value) -> bool:
    return type(value) is str and bool(value.strip())
