"""Avancement interne SQLite, sans planificateur ni transport de notification."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Mapping, Optional

from .coloniser import DrawKey, _check_snapshot
from .durable import DurableGame
from .local_pilot import next_snapshot
from .notices import EARLY_REMINDER, NoticeLedger, reconcile_order_reminders, reconcile_publication_notices
from .turns import TurnFlowError, _label, _utc


class Progress(str, Enum):
    WAIT_DEADLINE = "attente_echeance"
    WAIT_APPROVAL = "attente_accord"
    WAIT_DRAWS = "attente_plan_tirages"
    PUBLISHED = "publie"


@dataclass(frozen=True)
class GameCycle:
    turn: Optional[int]
    progress: Optional[Progress]
    notices_prepared: int
    reminders_prepared: int = 0


@dataclass(frozen=True)
class ScheduledOpening:
    deadline: datetime
    revision: str


@dataclass(frozen=True)
class ScheduledCycle:
    progress: Progress
    notices_prepared: int = 0
    next_turn: Optional[int] = None
    opened: bool = False
    reminders_prepared: int = 0


def run_scheduled_cycle(game: DurableGame, ledger: NoticeLedger, number: int,
                        opening: Optional[ScheduledOpening] = None, *,
                        early: timedelta = EARLY_REMINDER) -> ScheduledCycle:
    """Avance un tour choisi, puis ouvre au plus un tour à une échéance explicite."""
    if opening is not None:
        if type(opening) is not ScheduledOpening or not _label(opening.revision):
            raise ValueError("ouverture_planifiee_invalide")
        _utc(opening.deadline)
    progress = run_due(game, number, use_system_seed=True)
    if progress is Progress.WAIT_DEADLINE:
        return ScheduledCycle(progress, reminders_prepared=reconcile_order_reminders(game, ledger, number, early))
    if progress is not Progress.PUBLISHED:
        return ScheduledCycle(progress)
    notices = reconcile_publication_notices(game, ledger)
    if opening is None:
        return ScheduledCycle(progress, notices)
    app, _, _ = game._state()
    previous = app._turn(number).initial
    if previous.turn == previous.final_turn:
        return ScheduledCycle(progress, notices)
    state = next_snapshot(game, number, opening.revision)
    _check_snapshot(state)
    created = game.open_future(state, opening.deadline)
    return ScheduledCycle(progress, notices, state.turn, created)


def run_open_cycle(game: DurableGame, ledger: NoticeLedger) -> GameCycle:
    """Avance le tour ouvert s'il y en a un, puis rattrape les avis non préparés."""
    app, _, _ = game._state()
    number = next((n for n in sorted(app._turns) if not app._publication._progress(n)[1]), None)
    progress = None if number is None else run_due(game, number, use_system_seed=True)
    reminders = (reconcile_order_reminders(game, ledger, number)
                 if number is not None and progress is Progress.WAIT_DEADLINE else 0)
    return GameCycle(number, progress, reconcile_publication_notices(game, ledger), reminders)


def run_due(
    game: DurableGame, number: int,
    plan: Optional[Mapping[DrawKey, tuple[int, int]]] = None, *, seed: Optional[str] = None,
    use_system_seed: bool = False,
) -> Progress:
    """Progresse jusqu'à la publication ou la prochaine condition manquante.

    L'appelant interne choisit la partie et le tour. Chaque étape garde sa
    propre transaction et ses règles de rejeu dans DurableGame. Aucun accord
    n'est fabriqué et une panne est remontée, sans effacer l'étape précédente.
    """
    if type(use_system_seed) is not bool or sum((plan is not None, seed is not None, use_system_seed)) > 1:
        raise ValueError("sources_aleatoires_incompatibles")
    try:
        frozen = game.close(number)
    except TurnFlowError as exc:
        if exc.args == ("avant_echeance",):
            return Progress.WAIT_DEADLINE
        raise

    app, plans, _ = game._state()
    turn = app._turn(number)
    resolved, published = app._publication._progress(number)
    if plan is not None and number in plans:
        # Un appel de reprise ne peut jamais proposer un autre aléa.
        game.prepare_draws(number, plan)
    if seed is not None and number in plans:
        game.prepare_seed(number, seed)
    if published:
        return Progress.PUBLISHED
    if not resolved:
        role = frozen.required_role
        granted = turn.authorization
        if role is not None and (granted is None or
                                 (granted.role, granted.reference) != (role, frozen.reference)):
            return Progress.WAIT_APPROVAL
        if number not in plans:
            if seed is not None:
                game.prepare_seed(number, seed)
            elif plan is not None:
                game.prepare_draws(number, plan)
            elif use_system_seed:
                game.ensure_random_plan(number)
            else:
                return Progress.WAIT_DRAWS
        game.resolve(number)

    game.publish(number)
    return Progress.PUBLISHED
