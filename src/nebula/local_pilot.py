"""Enchaîner les instantanés d'une simulation locale sur une tranche existante."""

from dataclasses import astuple, replace
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional, Union

from .coloniser import (
    Converts, Profile, Snapshot, _check_snapshot, _combat_player_type, duel_supported, explorer_discovery_supported,
    explorer_meva_mines_supported, explorer_meva_supported, missionary_converts_supported, missionary_jihad_supported,
    BombLedger, convert_cargo_supported, robot_cargo_supported, population_cargo_supported, population_rights_supported, robotron_bomb_supported, robotron_robots_supported,
    mp_loading_rights_supported, alliances_supported, retyped_world,
    plunder_declarations_supported, published_names_supported, terminal_turn_supported,
    treasure_empty_fleet_capture_supported, complete_supported,
)
from .durable import DurableGame
from ._jihad_turn import seed_jihad_ledger
from .exploration import seed_exploration_ledger
from .knowledge import (
    ActiveIndustryMineDetails, Knowledge, MevaWorldDetails, OwnPosturedFleet, WorldDetails, converted_details, robot_details,
)
from .publication import PublishedReport, following_snapshot
from .published_names import PublishedNames
from .start_setup import ArchiveStartSettings, StartDossier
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
    if type(start.settings) is ArchiveStartSettings:
        reports = tuple(_with_archive_home(report, initial) for report in reports)
    return reports


def _with_archive_home(report: PublishedReport, initial: Snapshot) -> PublishedReport:
    """NBL-D402, NBL-D429 : le tour zéro publie la mine de départ, ses robots, ses convertis et la posture des flottes comme tout tour suivant."""
    player = next(p for p in initial.players if p.id == report.knowledge.player)
    home = next(w for w in initial.worlds if w.owner == player.id)
    details = ActiveIndustryMineDetails(home.owner, home.population, home.cap, home.industries, home.mp,
                                        home.mining_capacity, home.vp, home.vi, home.possession_turns, player.role, home.active)
    faith = next((c for c in initial.converts if c.world == home.id), None)
    if faith is not None:
        details = converted_details(details, faith.count, faith.faith)
    if home.id in initial.robots:
        details = robot_details(details)
    postures = {fleet.id: fleet.peaceful for fleet in initial.fleets}
    return replace(report, knowledge=replace(report.knowledge, worlds=tuple(
        replace(world, details=details) if world.id == home.id else world for world in report.knowledge.worlds),
        own_fleets=tuple(OwnPosturedFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, postures[f.id]) for f in report.knowledge.own_fleets)))


def _archive_homes(start: StartDossier, profile: Profile):
    """Mondes, convertis et robots d'ouverture des départs d'origine : mines possédées depuis zéro tour (NBL-D402)."""
    if not complete_supported(profile) or not start.settings.home.mining:
        raise TurnFlowError("departs_d_origine_incompatibles")
    roles = {player.id: player.role for player in start.players}
    worlds = tuple(world if world.owner is None else retyped_world(
        world, mining=True, possession_turns=0, active=min(world.industries, world.population, world.mp))
        for world in start.worlds)
    homes = tuple(sorted((world.id, world.owner, world.population) for world in worlds if world.owner is not None))
    return (worlds, tuple(Converts(world, owner, count) for world, owner, count in homes if roles[owner] == "missionnaire"),
            tuple(world for world, owner, _ in homes if roles[owner] == "robotron"))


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
    worlds, converts, robots = (_archive_homes(start, profile) if type(start.settings) is ArchiveStartSettings
                                else (start.worlds, (), ()))
    return Snapshot(
        start.settings.game, 1, revision, profile, start.final_turn, players, worlds, start.fleets,
        plunder_grants=() if plunder_declarations_supported(profile) else None,
        mp_loading_grants=() if mp_loading_rights_supported(profile) else None,
        treasures=treasures,
        # D33 : seul le dossier de départ fixe les départs et la mémoire initiale.
        exploration=(seed_exploration_ledger(start.players, start.worlds, start.fleets, start.reports,
                                             meva=explorer_meva_supported(profile),
                                             mines=explorer_meva_mines_supported(profile))
                     if explorer_discovery_supported(profile) else None),
        # Lots M2 et M3 : M3 fait apparaître les convertis par conversion ; au départ, seulement ceux de NBL-D402.
        converts=converts if missionary_converts_supported(profile) else None,
        # Lot M7 (NBL-D65) : premiers propriétaires = mondes de départ, aucun compteur.
        jihad=seed_jihad_ledger(start.worlds) if missionary_jihad_supported(profile) else None,
        # Lot R3 : monde robotisé au départ seulement avec NBL-D402 ou dans un instantané d'arbitre.
        robots=robots if robotron_robots_supported(profile) else None,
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
    app, _, _ = game._state()
    turn = app._turn(previous)
    if not app._publication._progress(previous)[1]:
        raise TurnFlowError("resultat_non_publie")
    original = turn.initial
    number = previous + 1
    if number > original.final_turn or (number == original.final_turn
                                        and not terminal_turn_supported(original.profile)):
        raise TurnFlowError("tour_final_hors_tranche")
    return following_snapshot(original, app._publication._resolved[previous].result, revision)


def open_next(game: DurableGame, previous: int, deadline: datetime, revision: str) -> Snapshot:
    """Point manuel de la recette : ni planification ni nouvelle règle de fin."""
    state = next_snapshot(game, previous, revision)
    game.open(state, deadline)
    return state
