"""Enchaîner les instantanés d'une simulation locale sur une tranche existante."""

from dataclasses import replace
from datetime import datetime

from .coloniser import Snapshot
from .durable import DurableGame
from .turns import TurnFlowError


def next_snapshot(game: DurableGame, previous: int, revision: str) -> Snapshot:
    """Copie privée du résultat officiel et des scores vers le futur tour."""
    app, _, _ = game._read()
    turn = app._turn(previous)
    if not app._publication._progress(previous)[1]:
        raise TurnFlowError("resultat_non_publie")
    original = turn.initial
    number = previous + 1
    if number >= original.final_turn:
        raise TurnFlowError("tour_final_hors_tranche")
    outcome = app._publication._resolved[previous].result
    points = {score.player: score.total for score in outcome.scores}
    players = tuple(replace(p, score=points[p.id]) for p in outcome.players)
    return replace(original, turn=number, revision=revision, players=players,
                   worlds=outcome.final.worlds, fleets=outcome.final.fleets)


def open_next(game: DurableGame, previous: int, deadline: datetime, revision: str) -> Snapshot:
    """Point manuel de la recette : ni planification ni nouvelle règle de fin."""
    state = next_snapshot(game, previous, revision)
    game.open(state, deadline)
    return state
