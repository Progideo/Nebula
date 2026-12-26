"""Placement privé d'un catalogue explicite, sans génération de pièces (T09f).

R02 § III.6, pp. 11–13 et D03 bornent les pièces prises en charge. La FAQ
historique U-3 atteste le tirage moitié monde, moitié flotte, et autorise
les mondes de départ. Le choix uniforme du support dans chaque famille
est la convention de placement versionnée de Nebula.
"""

from dataclasses import dataclass, field, replace
from hashlib import sha256
from json import dumps
from typing import Union

from ._start_balance import surroundings
from .coloniser import Fleet, World
from .galaxy import GalaxyError, validate_galaxy
from .start_setup import ArchiveStartSettings, StartDossier, StartSettings
from .treasure_inventory import (
    EngineTreasure, OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation, _canonical_label, valid_inventory,
)
from .treasure_scores import SpecialTreasure
from .turn_random import joint_seed_value, valid_seed


TREASURE_SETUP_VERSION = "placement-tresors/1"
# NBL-D402 : tous les trésors sur des mondes neutres, comme au tour 0 des parties d'origine.
WORLDS_ONLY_VERSION = "placement-tresors/2"
# NBL-D466 : de plus, le même nombre de trésors à deux sauts au plus de chaque départ.
EVEN_VERSION = "placement-tresors/3"
_INVALID = "placement_tresors_invalide"


class TreasureSetupError(ValueError):
    """Le placement est refusé sans exposer sa configuration privée."""


@dataclass(frozen=True)
class OrdinaryTreasureSpec:
    id: str
    noun: str
    adjective: str


@dataclass(frozen=True)
class SpecialTreasureSpec:
    id: str
    kind: SpecialTreasure


@dataclass(frozen=True)
class TreasureSetup:
    catalogue: tuple[Union[OrdinaryTreasureSpec, SpecialTreasureSpec], ...] = field(repr=False)
    seed: str = field(repr=False)
    version: str = TREASURE_SETUP_VERSION


def _catalogue(setup: TreasureSetup) -> tuple[EngineTreasure, ...]:
    if (type(setup) is not TreasureSetup or type(setup.version) is not str
            or setup.version not in (TREASURE_SETUP_VERSION, WORLDS_ONLY_VERSION, EVEN_VERSION) or not valid_seed(setup.seed)
            or type(setup.catalogue) is not tuple):
        raise TreasureSetupError(_INVALID)
    # Le même validateur que le moteur vérifie IDs, paires et multiplicités.
    catalogue = []
    for spec in setup.catalogue:
        if type(spec) is OrdinaryTreasureSpec:
            piece = OrdinaryTreasure(spec.id, TreasureLocation.WORLD, "_catalogue", spec.noun, spec.adjective)
        elif type(spec) is SpecialTreasureSpec:
            piece = SpecialTreasurePiece(spec.id, TreasureLocation.WORLD, "_catalogue", spec.kind)
        else:
            raise TreasureSetupError(_INVALID)
        if not _canonical_label(piece.id):
            raise TreasureSetupError(_INVALID)
        catalogue.append(piece)
    ordered = tuple(sorted(catalogue, key=lambda piece: piece.id))
    if not valid_inventory(ordered, enabled=True):
        raise TreasureSetupError(_INVALID)
    return ordered


def validate_treasure_setup(setup: TreasureSetup) -> None:
    """Vérifie le plan privé sans carte et sans exécuter de tirage."""
    _catalogue(setup)


def _supports(start: StartDossier) -> tuple[tuple[str, ...], tuple[tuple[str, str], ...]]:
    if (type(start) is not StartDossier or type(start.settings) not in (StartSettings, ArchiveStartSettings)
            or not _canonical_label(start.settings.game) or not _canonical_label(start.settings.rules)
            or start.settings.chose is not False
            or type(start.worlds) is not tuple or type(start.fleets) is not tuple):
        raise TreasureSetupError(_INVALID)
    try:
        validate_galaxy(start.galaxy)
    except GalaxyError:
        raise TreasureSetupError(_INVALID) from None
    cells = {cell.id: cell for cell in start.galaxy.worlds}
    worlds = {}
    for world in start.worlds:
        if type(world) is not World or not _canonical_label(world.id) or world.id in worlds:
            raise TreasureSetupError(_INVALID)
        cell = cells.get(world.id)
        if (cell is None or type(world.kind) is not str
                or world.kind != ("trou_noir" if cell.black_hole else "ordinaire")
                or type(world.coordinates) is not tuple or any(type(n) is not int for n in world.coordinates)
                or world.coordinates != cell.position
                or type(world.links) is not tuple or any(type(link) is not str for link in world.links)
                or world.links != cell.links):
            raise TreasureSetupError(_INVALID)
        worlds[world.id] = world.kind
    if worlds.keys() != cells.keys():
        raise TreasureSetupError(_INVALID)
    fleets = {}
    for fleet in start.fleets:
        if (type(fleet) is not Fleet or not _canonical_label(fleet.id) or fleet.id in fleets
                or not _canonical_label(fleet.world) or fleet.world not in worlds):
            raise TreasureSetupError(_INVALID)
        fleets[fleet.id] = fleet.world
    return (tuple(sorted(world for world, kind in worlds.items() if kind == "ordinaire")),
            tuple(sorted((fleet, world) for fleet, world in fleets.items() if worlds[world] == "ordinaire")))


def _shared_evenly(placed, start, neutral, draw):
    """Même nombre de trésors, la moyenne arrondie, à deux sauts au plus de chaque départ."""
    near = surroundings(start.galaxy, 2)
    around = {world for worlds in near.values() for world in worlds}
    away = [world for world in neutral if world not in around]
    holders = {piece.id: piece.holder for piece in placed}
    held = {home: [name for name, world in holders.items() if world in set(worlds)] for home, worlds in near.items()}
    spare = [name for name, world in holders.items() if world not in around]
    wanted, step = round(sum(map(len, held.values())) / len(held)), 0

    def move(source, target, worlds):
        nonlocal step
        name = source.pop(draw(step, len(source)))
        holders[name] = worlds[draw(step + 1, len(worlds))]
        target.append(name)
        step += 2

    for home, names in held.items():
        while len(names) > wanted and away:
            move(names, spare, away)
        while len(names) < wanted and spare:
            move(spare, names, near[home])
    return tuple(replace(piece, holder=holders[piece.id]) for piece in placed)


def place_treasures(setup: TreasureSetup, start: StartDossier) -> tuple[EngineTreasure, ...]:
    """Place chaque pièce exactement une fois, avec remise, sans modifier le dossier.

    Le domaine du tirage lie la version, la partie, la règle et les seuls
    supports admissibles canoniques. Il ne dépend ni de la graine de carte, ni
    des comptes, ni de l'ordre ou du nombre de pièces au catalogue.
    """
    catalogue = _catalogue(setup)
    worlds, fleets = _supports(start)
    if int(setup.seed, 16) == start.galaxy.seed or (catalogue and (not worlds or not fleets)):
        raise TreasureSetupError(_INVALID)
    if not catalogue:
        return ()
    game = start.settings.game
    if setup.version in (WORLDS_ONLY_VERSION, EVEN_VERSION):
        owned = {world.id for world in start.worlds if world.owner is not None}
        neutral = tuple(world for world in worlds if world not in owned)
        if not neutral:
            raise TreasureSetupError(_INVALID)
        payload = dumps((setup.version, game, start.settings.rules, neutral), ensure_ascii=True, separators=(",", ":"))
        scope = sha256(payload.encode("ascii")).hexdigest()
        placed = tuple(replace(piece, holder=neutral[joint_seed_value(
            setup.seed, scope, (game, 0, setup.version, TreasureLocation.WORLD.value, piece.id, 0), len(neutral))])
            for piece in catalogue)
        if setup.version == WORLDS_ONLY_VERSION:
            return placed
        return _shared_evenly(placed, start, neutral, lambda step, count: joint_seed_value(
            setup.seed, scope, (game, 0, setup.version, "partage", str(step), 0), count))
    payload = dumps((TREASURE_SETUP_VERSION, game, start.settings.rules, worlds, fleets),
                    ensure_ascii=True, separators=(",", ":")).encode("ascii")
    scope = sha256(payload).hexdigest()
    fleet_ids = tuple(fleet for fleet, _ in fleets)
    placed = []
    for piece in catalogue:
        family = joint_seed_value(setup.seed, scope, (game, 0, TREASURE_SETUP_VERSION, "famille", piece.id, 0), 2)
        if family == 0:
            location, holders = TreasureLocation.WORLD, worlds
        else:
            location, holders = TreasureLocation.FLEET, fleet_ids
        key = (game, 0, TREASURE_SETUP_VERSION, location.value, piece.id, 0)
        holder = holders[joint_seed_value(setup.seed, scope, key, len(holders))]
        placed.append(replace(piece, location=location, holder=holder))
    return tuple(placed)
