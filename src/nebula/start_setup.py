"""Dossier privé de préparation du tour zéro, sans publication ni lancement."""

from dataclasses import dataclass, replace
from fractions import Fraction
from typing import Mapping
from unicodedata import normalize

from .coloniser import Fleet, Player, World
from .galaxy import DraftGalaxy, distances, validate_galaxy
from .knowledge import Knowledge, OwnFleet, WorldDetails, WorldIntel, identify_explorer_black_holes
from .publication import PlayerAccessDenied, PublishedReport
from .turns import Mode


CLASSIC_ROLES = frozenset((
    "empereur", "pirate", "antiquaire", "missionnaire", "robotron", "explorateur", "marchand",
))


class StartSetupError(ValueError):
    pass


@dataclass(frozen=True)
class EntryChoice:
    role: str
    pseudonym: str
    final_turn: int


@dataclass(frozen=True)
class ChosenEntry:
    account: str
    choices: tuple[EntryChoice, ...]
    selected: int  # Le choix retenu par l'arbitre, zéro pour le premier.


@dataclass(frozen=True)
class Resources:
    population: int
    capacity: int
    industries: int
    mp: int
    mining: int
    vp: int = 0
    vi: int = 0


@dataclass(frozen=True)
class StartSettings:
    game: str
    home: Resources
    other: Resources
    initial_rad: int = 0
    fleet_vc: int = 0
    fleet_vt: int = 0
    duration_min: int = 10
    duration_max: int = 30
    rules: str = "classique-2002/1.0"
    chose: bool = False
    mode: Mode = Mode.REFEREED


@dataclass(frozen=True)
class ArchiveStartSettings(StartSettings):
    """Départs des parties d'origine (NBL-D402) : 40 robots chez le Robotron, population convertie chez le Missionnaire."""

    home_robots: int = 40


@dataclass(frozen=True)
class Crown:
    jumps: int
    worlds: int
    industries: int
    mining_capacity: int


def summarize_crowns(
    galaxy: DraftGalaxy, resources: Mapping[str, tuple[int, int]],
) -> tuple[tuple[str, tuple[Crown, ...]], ...]:
    """Distances de déplacement ordinaire et dotations, sans identité ni seuil."""
    summaries = []
    for origin in galaxy.starts:
        paths = distances(galaxy, origin)
        groups = []
        for radius in range(1, 5):
            members = tuple(dots for world, dots in resources.items() if paths.get(world) == radius)
            groups.append(Crown(radius, len(members), sum(value[0] for value in members),
                                sum(value[1] for value in members)))
        summaries.append((origin, tuple(groups)))
    return tuple(summaries)


@dataclass(frozen=True)
class StartDossier:
    """À conserver côté arbitre. Seule report(compte) sert un document joueur."""

    galaxy: DraftGalaxy
    settings: StartSettings
    entries: tuple[ChosenEntry, ...]
    final_turn: int
    players: tuple[Player, ...]
    worlds: tuple[World, ...]
    fleets: tuple[Fleet, ...]
    bindings: tuple[tuple[str, str], ...]
    reports: tuple[PublishedReport, ...]

    def report(self, account: str) -> PublishedReport:
        if type(account) is not str:
            raise PlayerAccessDenied()
        name = dict(self.bindings).get(account)
        for report in self.reports:
            if report.knowledge.player == name:
                return report
        raise PlayerAccessDenied()

    def crowns(self) -> tuple[tuple[str, tuple[Crown, ...]], ...]:
        """Couronnes privées C1–C4. Indicateurs descriptifs, sans seuil inventé."""
        resources = {world.id: (world.industries, world.mining_capacity) for world in self.worlds}
        return summarize_crowns(self.galaxy, resources)


def _canonical_name(value):
    return normalize("NFKC", value).casefold()


def _positive_label(value):
    return type(value) is str and bool(value.strip()) and value == value.strip()


def _settings(settings):
    if type(settings) not in (StartSettings, ArchiveStartSettings):
        raise StartSetupError("parametres_incoherents")
    if settings.chose is True:
        raise StartSetupError("chose_sans_comportement_versionne")
    if (not _positive_label(settings.game) or settings.rules != "classique-2002/1.0"
            or settings.chose is not False or type(settings.mode) is not Mode):
        raise StartSetupError("parametres_incoherents")
    for resource in (settings.home, settings.other):
        if type(resource) is not Resources:
            raise StartSetupError("dotation_invalide")
        quantities = (resource.population, resource.capacity, resource.industries,
                      resource.mp, resource.mining, resource.vp, resource.vi)
        if (any(type(n) is not int or n < 0 for n in quantities)
                or resource.population > resource.capacity or resource.mining > 10):
            raise StartSetupError("dotation_invalide")
    if type(settings) is ArchiveStartSettings and (type(settings.home_robots) is not int or settings.home_robots < 1):
        raise StartSetupError("dotation_de_depart_invalide")
    if not settings.home.population or settings.home.industries <= settings.other.industries:
        raise StartSetupError("dotation_de_depart_invalide")
    if (any(type(n) is not int or n < 0 for n in
            (settings.initial_rad, settings.fleet_vc, settings.fleet_vt,
             settings.duration_min, settings.duration_max))
            or settings.initial_rad > 3 or not 1 <= settings.duration_min <= settings.duration_max):
        raise StartSetupError("parametres_incoherents")


def _entries(settings, entries, wanted):
    if type(entries) is not tuple or len(entries) != wanted:
        raise StartSetupError("inscriptions_incompletes")
    accounts, names = set(), set()
    selected = {}
    for entry in entries:
        if (type(entry) is not ChosenEntry or not _positive_label(entry.account)
                or _canonical_name(entry.account) in accounts or type(entry.choices) is not tuple
                or type(entry.selected) is not int or not 0 <= entry.selected < len(entry.choices)):
            raise StartSetupError("inscription_invalide")
        accounts.add(_canonical_name(entry.account))
        for choice in entry.choices:
            if (type(choice) is not EntryChoice or type(choice.role) is not str
                    or choice.role not in CLASSIC_ROLES or not _positive_label(choice.pseudonym)
                    or type(choice.final_turn) is not int
                    or not settings.duration_min <= choice.final_turn <= settings.duration_max):
                raise StartSetupError("choix_invalide")
        picked = entry.choices[entry.selected]
        if _canonical_name(picked.pseudonym) in names:
            raise StartSetupError("pseudonyme_deja_utilise")
        names.add(_canonical_name(picked.pseudonym))
        selected[entry.account] = picked
    if accounts & names:
        raise StartSetupError("pseudonyme_identique_a_un_compte_prive")
    return selected


def _duration(choices, original=False):
    total, count = sum(choice.final_turn for choice in choices), len(choices)
    if original:
        return round(Fraction(total, count))  # NBL-D466 : au demi exact, le tour pair, comme l'outil d'origine.
    whole, remainder = divmod(total, count)
    # NBL-D06 : en cas de demi exact, conserver le tour supérieur.
    return whole + (2 * remainder >= count)


def _report(settings, player, home, worlds, fleet):
    index = {world.id: world for world in worlds}
    current = WorldIntel(
        home.id, 0, home.links, home.coordinates if player.rad >= 1 else None,
        WorldDetails(home.owner, home.population, home.cap, home.industries, home.mp,
                     home.mining_capacity, home.vp, home.vi),
    )
    intel = {current.id: current}
    for name in home.links:
        neighbour = index[name]
        position = neighbour.coordinates if player.rad == 3 else None
        intel[name] = WorldIntel(name, coordinates=position)
    identify_explorer_black_holes(intel, worlds, role=player.role, turn=0)
    own = tuple(OwnFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp) for f in fleet if f.owner == player.id)
    return PublishedReport(Knowledge(settings.game, player.id, 0, player.dep,
                                      tuple(intel[name] for name in sorted(intel)), own))


def freeze_start(
    galaxy: DraftGalaxy, settings: StartSettings, entries: tuple[ChosenEntry, ...],
    assignments: tuple[tuple[str, str], ...],
) -> StartDossier:
    """Prépare, mais ne persiste ni ne publie, une version immuable du tour zéro."""
    validate_galaxy(galaxy)
    _settings(settings)
    selected = _entries(settings, entries, galaxy.spec.players)
    if (type(assignments) is not tuple or len(assignments) != galaxy.spec.players
            or any(type(a) is not tuple or len(a) != 2
                   or not all(_positive_label(item) for item in a) for a in assignments)
            or {pair[0] for pair in assignments} != {c.pseudonym for c in selected.values()}
            or {pair[1] for pair in assignments} != set(galaxy.starts)):
        raise StartSetupError("affectation_des_departs_invalide")
    by_name = {choice.pseudonym: choice for choice in selected.values()}
    owners = {world: name for name, world in assignments}
    players = tuple(Player(name, by_name[name].role, ali=0, rad=settings.initial_rad, dep=3, car=1)
                    for name, _ in assignments)
    worlds = []
    for cell in galaxy.worlds:
        if cell.black_hole:
            worlds.append(World(cell.id, cell.links, cell.position, None, 0, 0, 0, 0, 0, 0,
                                kind="trou_noir"))
            continue
        owner = owners.get(cell.id)
        r = settings.home if owner else settings.other
        if owner and type(settings) is ArchiveStartSettings and by_name[owner].role == "robotron":
            r = replace(r, population=settings.home_robots, capacity=max(r.capacity, settings.home_robots))
        worlds.append(World(cell.id, cell.links, cell.position, owner, r.population, r.capacity,
                            r.industries, r.mp, r.mining, r.vp, r.vi))
    # NBL-D429 : les flottes de départ des parties d'origine sont en guerre ; en paix, elles ne captureraient rien.
    peaceful = type(settings) is not ArchiveStartSettings
    fleets = tuple(Fleet(f"{home}-{i}", name, home, settings.fleet_vc, settings.fleet_vt, 0, peaceful)
                   for name, home in assignments for i in range(1, 6))
    index = {world.id: world for world in worlds}
    reports = tuple(_report(settings, player, index[home], worlds, fleets)
                    for player, (_, home) in zip(players, assignments))
    final_turn = _duration(tuple(selected.values()), type(settings) is ArchiveStartSettings)
    return StartDossier(galaxy, settings, entries, final_turn, players,
                        tuple(worlds), fleets, tuple((a, c.pseudonym) for a, c in selected.items()), reports)
