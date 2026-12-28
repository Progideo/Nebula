"""Tire le rapport d’un joueur du résultat réel d’un tour. Ce qui n’est pas ajouté ici n’est jamais publié."""

from dataclasses import replace
from typing import Optional

from nebula.regles.espionage import published_survey, statistics
from nebula.regles.fallback import unforeseen_code
from nebula.regles.jihad_turn import JIHAD_CHANGE_DELAY, corruption_index, is_corrupted
from nebula.regles.published_names import PublishedNames
from nebula.regles.radar import radar_coordinates
from nebula.regles.report_mentions import fleet_trails, report_scope
from nebula.regles.result import BlackHoleOutcome, MpLoadOutcome, Resolution
from nebula.regles.state import MiningWorld, NamedWorld, PlunderedWorld
from .knowledge import Knowledge, ProjectedKnowledge, require_published
from .known_fleets import (
    BombDetailedFleet, BombTotalFleet, DetailedFleet, OwnBombFleet, OwnConvertFleet, OwnLoadedBombFleet,
    OwnMixedFleet, OwnPopulationFleet, OwnPosturedFleet, OwnRobotFleet, TotalFleet,
)
from .known_treasures import project_own_treasures
from .known_worlds import (
    ActiveIndustryMineDetails, BlackHoleIntel, BombedWorldIntel, IndustryWorldDetails, MevaWorldDetails,
    MiningWorldDetails, NamedWorldIntel, PlunderedBombedWorldIntel, PlunderedNamedWorldIntel, PlunderedWorldIntel,
    WorldDetails, WorldIntel, converted_details, robot_details,
)
from .player_report import (
    JihadIntel, KnownMilitaryTechnology, OwnBlackHoleOutcome, OwnMpLoadOutcome, OwnOutcome, OwnScore,
    OwnUnforeseenOutcome, PlayerReport, PlayerTreasureReport,
)

CAPTURES = ("capture_emigration", "capture_ordinaire", "capture_conversion", "capture_robots")


def project_report(result: Resolution, prior: Knowledge, *,
                   prior_names: Optional[PublishedNames] = None) -> PlayerReport:
    """Rapport d'un joueur après le tour résolu, à partir de ce qu'il savait déjà (`prior`)."""
    require_published(prior)
    viewer = next((p for p in result.players if p.id == prior.player), None)
    if prior.game != result.game or prior.turn != result.turn - 1 or viewer is None:
        raise ValueError("connaissance_non_rattachee_au_joueur_et_au_tour")
    scope = report_scope(result, viewer.id)
    foreign = [fleet for fleet in result.final.fleets if fleet.owner != viewer.id and fleet.world in scope.visible]
    met = met_players(scope.own, foreign)
    encounters = set(prior.encounters) | met
    names = known_names(result, viewer, prior_names, met)
    knowledge = ProjectedKnowledge(
        prior.game, viewer.id, result.turn, viewer.dep, project_worlds(result, prior, viewer, scope),
        project_own_fleets(result, scope.own), tuple(sorted(encounters)))
    treasures, museums = project_own_treasures(viewer, result.final.worlds, result.final.fleets, result.treasures or ())
    score = result.score(viewer.id)
    return PlayerTreasureReport(
        knowledge, tuple(project_foreign_fleet(result, viewer, fleet) for fleet in foreign),
        tuple(dict.fromkeys(event.subject for event in result.events
                            if event.kind in CAPTURES and event.subject in scope.visible)),
        tuple(project_outcome(outcome) for outcome in scope.outcomes),
        OwnScore(score.delta, score.total, score.motives), names, known_military(result, viewer, names),
        jihad=known_jihad(result, viewer.id, scope.mentions.described), own_treasures=treasures, museum_worlds=museums,
        statistics=statistics(result)[viewer.id],
        surveys=tuple(published_survey(s, encounters) for s in result.surveys if s.player == viewer.id),
        trails=fleet_trails(result, viewer.id, scope.mentions.described))


# Mondes.


def project_worlds(result, prior, viewer, scope) -> tuple:
    """Les mondes vus ce tour, le souvenir daté des autres, et ceux qui sont seulement signalés."""
    known = {world.id: world for world in prior.worlds}
    for world in result.final.worlds:
        if world.id in scope.mentions.described or world.id in scope.mentions.identified_holes:
            known[world.id] = project_world(result, viewer, world)
    for ident in scope.mentions.signalled:
        known.setdefault(ident, WorldIntel(ident))
    identify_explorer_black_holes(known, result.final.worlds, role=viewer.role, turn=result.turn)
    # Sans RAD, aucune position n'est donnée, même déjà connue ; sinon, les anciennes restent.
    positions = radar_coordinates(result.final.worlds, scope.visible, viewer.id, viewer.rad)
    remembered = {world.id: world.coordinates for world in prior.worlds}
    return tuple(replace(known[ident], coordinates=positions.get(ident, remembered.get(ident)) if viewer.rad else None)
                 for ident in sorted(known))


def project_world(result, viewer, world):
    """Un monde vu ce tour. Sa position s'ajoute dans `project_worlds`."""
    if world.kind == "trou_noir":
        return BlackHoleIntel(world.id, result.turn)
    seen = world.id, result.turn, tuple(sorted(world.links)), None, project_details(result, viewer, world), world.active
    bombed = world.id in result.bombs.worlds
    if isinstance(world, PlunderedWorld):
        record = {"plunder_count": world.plunder_count, "plunder_countdown": world.plunder_countdown}
        if bombed:  # Le nom d'un monde bombé n'est pas publié (NBL-D278, NBL-D319).
            return PlunderedBombedWorldIntel(*seen, **record)
        if isinstance(world, NamedWorld):
            return PlunderedNamedWorldIntel(*seen, name=world.name, **record)
        return PlunderedWorldIntel(*seen, **record)
    if bombed:
        return BombedWorldIntel(*seen)
    return NamedWorldIntel(*seen, name=world.name) if isinstance(world, NamedWorld) else WorldIntel(*seen)


def project_details(result, viewer, world):
    """Contenu d'un monde. Seul son propriétaire voit sa propre classe et les industries actives de sa mine (NBL-D13).

    Les convertis et les robots se publient avec la population, à quiconque la voit. L'indicateur E des mises en valeur
    ne paraît que sur un monde d'autrui sans convertis ni robots.
    """
    base = (world.owner, world.population, world.cap, world.industries, world.mp, world.mining_capacity, world.vp,
            world.vi)
    own, mine = world.owner == viewer.id, isinstance(world, MiningWorld)
    faithful = next((entry for entry in result.converts if entry.world == world.id), None)
    robotized = world.id in result.robots
    if own:
        details = (ActiveIndustryMineDetails(*base, world.possession_turns, viewer.role, world.active) if mine
                   else IndustryWorldDetails(*base, viewer.role))
    elif faithful is None and not robotized:
        return MevaWorldDetails(*base, dict(result.exploration.counts)[world.id])
    else:
        details = MiningWorldDetails(*base, world.possession_turns) if mine else WorldDetails(*base)
    if faithful is not None:
        details = converted_details(details, faithful.count, faithful.faith)
    return robot_details(details) if robotized else details


def identify_explorer_black_holes(intel, worlds, *, role: str, turn: int) -> None:
    """Précise la nature de voisins déjà publiables, sans étendre la vue."""
    if role != "explorateur":
        return
    neighbours = {name for anchor in intel.values()
                  if anchor.seen_turn == turn and anchor.details is not None
                  for name in anchor.links}
    for world in worlds:
        if world.kind != "trou_noir" or world.id not in neighbours:
            continue
        projected = intel.get(world.id)
        if projected is not None and not isinstance(projected, BlackHoleIntel):
            intel[world.id] = BlackHoleIntel(world.id, turn, coordinates=projected.coordinates)


# Flottes et ordres.


def project_own_fleets(result, fleets) -> tuple:
    """Les flottes du joueur, avec tout ce qu'elles transportent. Lui seul le voit (NBL-D112, NBL-D130, NBL-D136)."""
    populations, converts, robots = (
        {entry.fleet: entry.count for entry in cargo or ()}
        for cargo in (result.population_cargo, result.convert_cargo, result.robot_cargo))
    projected = []
    for fleet in fleets:
        base = fleet.id, fleet.world, fleet.vc, fleet.vt, fleet.cargo_mp, fleet.peaceful
        aboard = populations.get(fleet.id, 0), converts.get(fleet.id, 0), robots.get(fleet.id, 0)
        projected.append(own_fleet(base, *aboard, bomb=fleet.id in result.bombs.fleets))
    return tuple(projected)


def own_fleet(base, population, converts, robots, *, bomb):
    if bomb:
        return (OwnLoadedBombFleet(*base, population, converts, robots) if population or converts or robots
                else OwnBombFleet(*base))
    if converts and robots:
        return OwnMixedFleet(*base, population, converts, robots)
    if converts:
        return OwnConvertFleet(*base, population, converts)
    if robots:
        return OwnRobotFleet(*base, population, robots)
    return OwnPopulationFleet(*base, population) if population else OwnPosturedFleet(*base)


def project_foreign_fleet(result, viewer, fleet):
    """Flotte d'un autre : VC et VT séparés à partir de l'ALI 1, sinon leur total. La bombe se voit toujours."""
    bomb = fleet.id in result.bombs.fleets
    if viewer.ali >= 1:
        return (BombDetailedFleet if bomb else DetailedFleet)(fleet.id, fleet.owner, fleet.world, fleet.vc, fleet.vt)
    return (BombTotalFleet if bomb else TotalFleet)(fleet.id, fleet.owner, fleet.world, fleet.vc + fleet.vt)


def project_outcome(outcome):
    base = outcome.id, outcome.phase, outcome.applied
    if isinstance(outcome, BlackHoleOutcome):
        return OwnBlackHoleOutcome(*base, outcome.passage)
    if isinstance(outcome, MpLoadOutcome):
        return OwnMpLoadOutcome(*base, outcome.amount)
    return (OwnUnforeseenOutcome if unforeseen_code(outcome) else OwnOutcome)(*base)


# Autres joueurs.


def met_players(own, foreign) -> set[str]:
    """Joueurs rencontrés : deux flottes qui ont des vaisseaux finissent le tour au même endroit."""
    places = {fleet.world for fleet in own if fleet.vc or fleet.vt}
    return {fleet.owner for fleet in foreign
            if fleet.owner is not None and fleet.world in places and (fleet.vc or fleet.vt)}


def known_names(result, viewer, prior_names, met) -> PublishedNames:
    if prior_names is not None:  # Lève si ces noms sont ceux d'une autre partie, d'un autre tour ou d'un autre joueur.
        prior_names.permits_reference(None, game=result.game, turn=result.turn, player=viewer.id)
    known = met.union(prior_names.names if prior_names is not None else ())
    return PublishedNames(result.game, result.turn, viewer.id, tuple(sorted(known)))


def known_military(result, viewer, names) -> tuple[KnownMilitaryTechnology, ...]:
    """DEF des joueurs connus à partir de l'ALI 2, et leur ATT à partir de l'ALI 3.

    Un joueur d'ALI 4 ou plus ne se montre qu'à qui a une ALI au moins égale.
    """
    if viewer.ali < 2:
        return ()
    return tuple(KnownMilitaryTechnology(other.id, other.defence, other.att if viewer.ali >= 3 else None)
                 for other in sorted(result.players, key=lambda player: player.id)
                 if other.id != viewer.id and other.id in names.names and (other.ali < 4 or viewer.ali >= other.ali))


def known_jihad(result, viewer: str, described) -> Optional[JihadIntel]:
    """Le Jihad du joueur et les mondes que sa cible a corrompus (R02 § VI.4.1 p. 29, NBL-D65).

    Seuls les mondes décrits par son rapport de ce tour sont nommés : signaler les autres dévoilerait leur passé.
    """
    jihad = next((j for j in result.jihad.jihads if j.missionary == viewer), None)
    if jihad is None:
        return None
    records = corruption_index(result.jihad)
    corrupted = sorted(world.id for world in result.final.worlds if world.id in described
                       and is_corrupted(records.get(world.id), world.owner, jihad.target))
    return JihadIntel(jihad.target, jihad.declared, jihad.declared + JIHAD_CHANGE_DELAY, tuple(corrupted))
