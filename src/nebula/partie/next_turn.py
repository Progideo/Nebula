"""Ouvrir le tour suivant à partir du résultat publié."""

from datetime import datetime

from nebula.regles.result import following_snapshot
from nebula.regles.state import Snapshot
from .durable import DurableGame
from .turn_records import TurnFlowError


def next_snapshot(game: DurableGame, previous: int, revision: str) -> Snapshot:
    """Copie privée du résultat officiel et des scores vers le futur tour."""
    app, _, _ = game._state()
    turn = app._turn(previous)
    if not app._publication._progress(previous)[1]:
        raise TurnFlowError("resultat_non_publie")
    original = turn.initial
    number = previous + 1
    if number > original.final_turn:
        raise TurnFlowError("tour_final_hors_tranche")
    return following_snapshot(original, app._publication._resolved[previous].result, revision)


def open_next(game: DurableGame, previous: int, deadline: datetime, revision: str) -> Snapshot:
    """Point manuel de la recette : ni planification ni nouvelle règle de fin."""
    state = next_snapshot(game, previous, revision)
    game.open(state, deadline)
    return state
