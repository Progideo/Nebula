"""Enchaîner les instantanés d'une simulation locale sur une tranche existante."""

from dataclasses import astuple, replace
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional, Union

from .coloniser import (
    Profile, Snapshot, _check_snapshot, _combat_player_type, duel_supported, explorer_discovery_supported,
    explorer_meva_mines_supported, explorer_meva_supported, missionary_converts_supported, missionary_jihad_supported,
    BombLedger, convert_cargo_supported, robot_cargo_supported, population_cargo_supported, population_rights_supported, robotron_bomb_supported, robotron_robots_supported,
    mp_loading_rights_supported, alliances_supported,
    plunder_declarations_supported, published_names_supported, terminal_turn_supported,
    treasure_empty_fleet_capture_supported, complete_supported,
)
from .durable import DurableGame
from ._jihad_turn import seed_jihad_ledger
from .exploration import seed_exploration_ledger
from .knowledge import Knowledge, MevaWorldDetails, WorldDetails
from .publication import PublishedReport
from .published_names import PublishedNames
from .start_setup import StartDossier
from .treasure_inventory import EngineTreasure
from .treasure_setup import TreasureSetup, place_treasures
from .turns import TurnFlowError


def provision_pilot(
    path: Union[Path, str], start: StartDossier, profile: Profile,
    deadline: datetime, revision: str, *, clock: Callable[[], datetime],
    administrators: tuple[str, ...] = (), referee: Optional[str] = None,
    treasures: Optional[tuple[EngineTreasure, ...]] = None,
    treasure_setup: Optional[TreasureSetup] = None,
) -> DurableGame:
    """Amorce interne avec inventaire privé placé ou plan explicite de placement."""
    if (type(start) is not StartDossier or type(profile) is not Profile
            or start.settings.rules != profile.rules or start.settings.chose != profile.chose):
        raise TurnFlowError("dossier_et_profil_incompatibles")
    if treasure_setup is not None:
        if treasures is not None or not treasure_empty_fleet_capture_supported(profile):
            raise TurnFlowError("placement_de_tresors_incompatible")
        treasures = place_treasures(treasure_setup, start)
    initial = pilot_snapshot(start, profile, revision, treasures)
    _check_snapshot(initial)
    reports = pilot_reports(start, profile, initial)
    return DurableGame.create(path, dict(start.bindings), reports, clock=clock,
                              mode=start.settings.mode, administrators=administrators,
                              referee=referee, first_turn=(initial, deadline))


def pilot_reports(start: StartDossier, profile: Profile, initial: Snapshot) -> tuple[PublishedReport, ...]:
    """Rapports du tour zéro du dossier, complétés selon le profil (rubrique des noms, indicateur E)."""
    reports = start.reports
    if published_names_supported(profile):
        # Le dossier de départ n'a ni rencontre ni annuaire. La rubrique
        # officielle commence vide pour chacun, même si leurs comptes existent.
        if (type(reports) is not tuple
                or any(type(report) is not PublishedReport or type(report.knowledge) is not Knowledge
                       or report.knowledge.turn != 0 or report.knowledge.game != start.settings.game
                       or report.knowledge.encounters or report.known_names is not None or report.known_military
                       for report in reports)):
            raise TurnFlowError("rapport_initial_de_noms_incompatible")
        reports = tuple(replace(report, known_names=PublishedNames(
            start.settings.game, 0, report.knowledge.player, (),
        )) for report in reports)
    if explorer_meva_supported(profile):
        reports = tuple(_with_meva_indicator(report, initial.exploration) for report in reports)
    return reports


def pilot_snapshot(start: StartDossier, profile: Profile, revision: str,
                   treasures: Optional[tuple[EngineTreasure, ...]] = None) -> Snapshot:
    """Instantané du premier tour : chaque registre du profil amorcé, prédicat par prédicat.

    Lot S1 (NBL-D277) : dans `complet/1`, tous les registres coexistent ; sans inventaire fourni, celui des
    trésors part vide (aucun trésor placé), au lieu d'un instantané invalide. Ailleurs, rien ne change.
    """
    if treasures is None and complete_supported(profile):
        treasures = ()
    players = start.players
    if duel_supported(profile):
        player_type = _combat_player_type(profile)
        players = tuple(player_type(p.id, p.role, p.ali, p.rad, p.dep, p.car, p.score) for p in players)
    return Snapshot(
        start.settings.game, 1, revision, profile, start.final_turn, players, start.worlds, start.fleets,
        plunder_grants=() if plunder_declarations_supported(profile) else None,
        mp_loading_grants=() if mp_loading_rights_supported(profile) else None,
        treasures=treasures,
        # D33 : seul le dossier de départ fixe les départs et la mémoire initiale.
        exploration=(seed_exploration_ledger(start.players, start.worlds, start.fleets, start.reports,
                                             meva=explorer_meva_supported(profile),
                                             mines=explorer_meva_mines_supported(profile))
                     if explorer_discovery_supported(profile) else None),
        # Lots M2 et M3 : aucun converti au départ ; M3 les fait apparaître par conversion.
        converts=() if missionary_converts_supported(profile) else None,
        # Lot M7 (NBL-D65) : premiers propriétaires = mondes de départ, aucun compteur.
        jihad=seed_jihad_ledger(start.worlds) if missionary_jihad_supported(profile) else None,
        # Lot R3 : aucun monde robotisé au départ ; un instantané d'arbitre peut en amorcer.
        robots=() if robotron_robots_supported(profile) else None,
        # Lot R7 : aucune bombe ni monde bombé au départ.
        bombs=BombLedger() if robotron_bomb_supported(profile) else None,
        # Lot C1 : aucune population transportée au départ.
        population_cargo=() if population_cargo_supported(profile) else None,
        # Lot C3 : aucun chargeur ni déchargeur de populations déclaré au départ (NBL-D120).
        population_loading_grants=() if population_rights_supported(profile) else None,
        population_unloading_grants=() if population_rights_supported(profile) else None,
        # Lot C5 : aucun converti transporté au départ.
        convert_cargo=() if convert_cargo_supported(profile) else None,
        # Lot R8 : aucun robot transporté au départ.
        robot_cargo=() if robot_cargo_supported(profile) else None,
        # Lot « Alliances » (NBL-D171) : aucune alliance au départ ; tout autre joueur est ennemi (§ VII.3.1 p. 42).
        alliance_grants=() if alliances_supported(profile) else None,
    )


def _with_meva_indicator(report: PublishedReport, ledger) -> PublishedReport:
    """NBL-D39 : le rapport du tour zéro publie E = 0 sur les mondes ordinaires vus en détail."""
    counts = dict(ledger.counts)
    if type(report) is not PublishedReport or type(report.knowledge) is not Knowledge:
        raise TurnFlowError("rapport_initial_meva_incompatible")
    worlds = []
    for world in report.knowledge.worlds:
        if world.details is not None and world.seen_turn == 0:
            if type(world.details) is not WorldDetails or world.id not in counts:
                raise TurnFlowError("rapport_initial_meva_incompatible")
            world = replace(world, details=MevaWorldDetails(*astuple(world.details), counts[world.id]))
        worlds.append(world)
    return replace(report, knowledge=replace(report.knowledge, worlds=tuple(worlds)))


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
                   mp_loading_grants=outcome.mp_loading_grants, treasures=outcome.treasures,
                   exploration=outcome.exploration, converts=outcome.converts, jihad=outcome.jihad,
                   robots=outcome.robots, bombs=outcome.bombs, population_cargo=outcome.population_cargo,
                   population_loading_grants=outcome.population_loading_grants,
                   population_unloading_grants=outcome.population_unloading_grants,
                   convert_cargo=outcome.convert_cargo, robot_cargo=outcome.robot_cargo,
                   alliance_grants=outcome.alliance_grants)


def open_next(game: DurableGame, previous: int, deadline: datetime, revision: str) -> Snapshot:
    """Point manuel de la recette : ni planification ni nouvelle règle de fin."""
    state = next_snapshot(game, previous, revision)
    game.open(state, deadline)
    return state
