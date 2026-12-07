"""Inventaire privé prépositionné. Aucun ordre ni génération des trésors."""

from collections import Counter
from dataclasses import dataclass
from enum import Enum
from typing import Union
from unicodedata import normalize

from .treasure_scores import SpecialTreasure, ordinary_treasure_points, special_treasure_points


class TreasureLocation(str, Enum):
    WORLD = "monde"
    FLEET = "flotte"


@dataclass(frozen=True)
class OrdinaryTreasure:
    id: str
    location: TreasureLocation
    holder: str
    noun: str
    adjective: str


@dataclass(frozen=True)
class SpecialTreasurePiece:
    id: str
    location: TreasureLocation
    holder: str
    kind: SpecialTreasure


EngineTreasure = Union[OrdinaryTreasure, SpecialTreasurePiece]


def _canonical_label(label):
    return type(label) is str and bool(label) and label == normalize("NFC", label.strip())


def valid_inventory(treasures, *, enabled):
    if not enabled:
        return treasures is None
    if type(treasures) is not tuple:
        return False
    ids, pairs, special = [], set(), Counter()
    for item in treasures:
        if (type(item) not in (OrdinaryTreasure, SpecialTreasurePiece)
                or not _canonical_label(item.id) or not _canonical_label(item.holder)
                or type(item.location) is not TreasureLocation):
            return False
        ids.append(item.id)
        if type(item) is OrdinaryTreasure:
            pair = (item.noun, item.adjective)
            if not all(_canonical_label(key) and key == key.lower() for key in pair) or pair in pairs:
                return False
            pairs.add(pair)
        else:
            if type(item.kind) is not SpecialTreasure:
                return False
            special[item.kind] += 1
    # R02 III.6 : paires distinctes, quatre diamants, quatre mangeurs, neuf tomes.
    return (ids == sorted(set(ids)) and len(pairs) <= 182
            and all(count <= (9 if kind is SpecialTreasure.TOME else 1) for kind, count in special.items()))


def collection_outside_slice(treasures, players, worlds):
    """Refuse les bonus récurrents absents, sans décider combien sont dus."""
    antiquarian_worlds = {w.id for w in worlds.values()
                          if w.owner is not None and players[w.owner].role == "antiquaire"}
    at_world, nouns, adjectives = Counter(), Counter(), Counter()
    for item in treasures:
        if item.location is TreasureLocation.WORLD and item.holder in antiquarian_worlds:
            at_world[item.holder] += 1
            if type(item) is OrdinaryTreasure:
                nouns[item.holder, item.noun] += 1
                adjectives[item.holder, item.adjective] += 1
    return (any(count >= 12 for count in at_world.values())
            or any(count >= 5 for counts in (nouns, adjectives) for count in counts.values()))


def treasure_motives(treasures, players, worlds, fleets):
    ordinary, special = Counter(), Counter()
    for item in treasures:
        holder = (worlds if item.location is TreasureLocation.WORLD else fleets)[item.holder]
        if holder.owner is None:
            continue
        role = players[holder.owner].role
        if type(item) is OrdinaryTreasure:
            ordinary[holder.owner] += ordinary_treasure_points(role, item.noun, item.adjective)
        else:
            special[holder.owner] += special_treasure_points(role, item.kind)
    return {owner: tuple((label, totals[owner]) for label, totals in (
                ("tresors_ordinaires", ordinary), ("tresors_speciaux", special),
            ) if totals[owner]) for owner in players}


def holder_fingerprints(treasures, worlds, fleets):
    """État figé des supports (le reste des données du contenant est indépendant)."""
    result = {}
    for item in treasures:
        key = (item.location, item.holder)
        if key in result:
            continue
        if item.location is TreasureLocation.WORLD:
            world = worlds.get(item.holder)
            result[key] = None if world is None else (world.owner,)
        else:
            fleet = fleets.get(item.holder)
            result[key] = None if fleet is None else (fleet.owner, fleet.world, fleet.vc, fleet.vt)
    return result
