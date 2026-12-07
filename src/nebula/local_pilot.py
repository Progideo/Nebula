"""Enchaîner les instantanés d'une simulation locale sur une tranche existante."""

from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional, Union

from .coloniser import Profile, Snapshot, _check_snapshot, _combat_player_type, duel_supported, terminal_turn_supported
from .durable import DurableGame
from .start_setup import StartDossier
from .turns import TurnFlowError


def provision_pilot(
    path: Union[Path, str], start: StartDossier, profile: Profile,
    deadline: datetime, revision: str, *, clock: Callable[[], datetime],
    administrators: tuple[str, ...] = (), referee: Optional[str] = None,
) -> DurableGame:
    """Action interne explicite. Aucun HTTP opérateur ni avis aux joueurs ici."""
    if (type(start) is not StartDossier or type(profile) is not Profile
            or start.settings.rules != profile.rules or start.settings.chose != profile.chose):
        raise TurnFlowError("dossier_et_profil_incompatibles")
    players = start.players
    if duel_supported(profile):
        player_type = _combat_player_type(profile)
        players = tuple(player_type(p.id, p.role, p.ali, p.rad, p.dep, p.car, p.score) for p in players)
    initial = Snapshot(start.settings.game, 1, revision, profile, start.final_turn,
                       players, start.worlds, start.fleets)
    _check_snapshot(initial)
    return DurableGame.create(path, dict(start.bindings), start.reports, clock=clock,
                              mode=start.settings.mode, administrators=administrators,
                              referee=referee, first_turn=(initial, deadline))


def next_snapshot(game: DurableGame, previous: int, revision: str) -> Snapshot:
    """Copie privée du résultat officiel et des scores vers le futur tour."""
    app, _, _ = game._read()
    turn = app._turn(previous)
    if not app._publication._progress(previous)[1]:
        raise TurnFlowError("resultat_non_publie")
    original = turn.initial
    number = previous + 1
    if number > original.final_turn or (number == original.final_turn
                                        and not terminal_turn_supported(original.profile)):
        raise TurnFlowError("tour_final_hors_tranche")
    outcome = app._publication._resolved[previous].result
    points = {score.player: score.total for score in outcome.scores}
    players = tuple(replace(p, score=points[p.id]) for p in outcome.players)
    return replace(original, turn=number, revision=revision, players=players,
                   worlds=outcome.final.worlds, fleets=outcome.final.fleets, plunder_grants=outcome.plunder_grants,
                   mp_loading_grants=outcome.mp_loading_grants)


def open_next(game: DurableGame, previous: int, deadline: datetime, revision: str) -> Snapshot:
    """Point manuel de la recette : ni planification ni nouvelle règle de fin."""
    state = next_snapshot(game, previous, revision)
    game.open(state, deadline)
    return state
