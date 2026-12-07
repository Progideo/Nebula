"""Avancement interne d'un tour SQLite, sans planificateur ni notification."""

from enum import Enum
from typing import Mapping, Optional

from .coloniser import DrawKey
from .durable import DurableGame
from .turns import TurnFlowError


class Progress(str, Enum):
    WAIT_DEADLINE = "attente_echeance"
    WAIT_APPROVAL = "attente_accord"
    WAIT_DRAWS = "attente_plan_tirages"
    PUBLISHED = "publie"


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

    app, plans, _ = game._read()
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
