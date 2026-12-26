"""Inventaire privé des trésors, sans génération."""

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from enum import Enum
from typing import Union
from unicodedata import normalize

from .treasure_scores import (
    FAMILY_MAX_SIZE, FAMILY_MIN_SIZE, SpecialTreasure, family_points, museum_points,
    ordinary_treasure_points, special_treasure_points, tome_end_bonus, wanted_collection_end_bonus,
)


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
    # R02 III.6 : paires distinctes, quatre diamants, quatre mangeurs, neuf tomes, la Chose.
    return (ids == sorted(set(ids)) and len(pairs) <= 182
            and all(count <= (9 if kind is SpecialTreasure.TOME else 1) for kind, count in special.items()))


def same_treasure_catalogue(initial, final) -> bool:
    """Compare deux inventaires canoniques en ignorant seulement leurs supports."""
    if (not valid_inventory(initial, enabled=True) or not valid_inventory(final, enabled=True)
            or len(initial) != len(final)):
        return False
    return all(replace(before, location=after.location, holder=after.holder) == after
               for before, after in zip(initial, final))


def load_treasure_piece(piece, donor, receiver_id, worlds, fleets, roles=None, *, again=False):
    """Projette un transfert admissible à l'entrée du poids 12, sans mutation.

    `roles` (`complet/1`, NBL-D358) : classe de chaque joueur. Un trésor va d'un monde à une flotte du même joueur ;
    toute autre destination est la flotte d'un Antiquaire, sauf sur l'ordre d'un Antiquaire (toute flotte, NBL-D450).
    `again` (NBL-D482) : `donor` a déjà chargé ce trésor plus tôt dans le même poids ; il peut le déplacer de nouveau,
    même s'il vient de le confier à la flotte d'un autre joueur."""
    receiver = fleets.get(receiver_id)
    antiquarian = roles is not None and roles.get(donor) == "antiquaire"
    if piece is None or receiver is None or receiver.owner is None and not antiquarian:
        return None
    world = worlds.get(receiver.world)
    if world is None or world.kind != "ordinaire":
        return None
    if piece.location is TreasureLocation.WORLD:
        if world.id != piece.holder or world.owner != donor:
            return None
    else:
        source = fleets.get(piece.holder)
        if source is None or source.world != world.id:
            return None
        if not again and (source.id == receiver.id or source.owner != donor):
            return None
    if roles is not None and not antiquarian and roles.get(receiver.owner) != "antiquaire":
        if piece.location is not TreasureLocation.WORLD or receiver.owner != donor:
            return None
    return replace(piece, location=TreasureLocation.FLEET, holder=receiver.id)


def _antiquarian_world_collections(treasures, players, worlds, *, count_families):
    eligible = {w.id for w in worlds.values() if w.owner is not None and players[w.owner].role == "antiquaire"}
    at_world, nouns, adjectives = Counter(), Counter(), Counter()
    for item in treasures:
        if item.location is TreasureLocation.WORLD and item.holder in eligible:
            at_world[item.holder] += 1
            if count_families and type(item) is OrdinaryTreasure:
                nouns[item.holder, item.noun] += 1
                adjectives[item.holder, item.adjective] += 1
    return at_world, nouns, adjectives


def collection_outside_slice(treasures, players, worlds, *, museums_supported=False, families_supported=False):
    """Refuse les collections non raccordées ou dépassant le domaine du barème."""
    at_world, nouns, adjectives = _antiquarian_world_collections(treasures, players, worlds, count_families=True)
    family_max = FAMILY_MAX_SIZE if families_supported else FAMILY_MIN_SIZE - 1
    return ((not museums_supported and any(count >= 12 for count in at_world.values()))
            or any(count > family_max for counts in (nouns, adjectives) for count in counts.values()))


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


def collection_motives(treasures, players, worlds, fleets, *, final: bool, families_supported=False):
    """Motifs privés d'un profil statique terminal, sans effets ni tirages."""
    at_world, nouns, adjectives = _antiquarian_world_collections(
        treasures, players, worlds, count_families=families_supported,
    )
    placed, held, tomes = set(), defaultdict(set), Counter()
    if final:
        for item in treasures:
            owner = (worlds if item.location is TreasureLocation.WORLD else fleets)[item.holder].owner
            if type(item) is OrdinaryTreasure:
                pair = (item.noun, item.adjective)
                # Les trésors neutres restent dans le catalogue de départ.
                placed.add(pair)
                if owner is not None:
                    held[owner].add(pair)
            elif owner is not None and item.kind is SpecialTreasure.TOME:
                tomes[owner] += 1

    recurrent, end = Counter(), Counter()
    for world_id, count in at_world.items():
        owner = worlds[world_id].owner
        points = museum_points(count)
        recurrent[owner] += points.per_turn
        if final:
            end[owner] += points.end_bonus

    recurring_families, final_families = Counter(), Counter()
    for same_adjective, by_world in ((False, nouns), (True, adjectives)):
        for (world_id, _), count in by_world.items():
            owner = worlds[world_id].owner
            points = family_points(count, same_adjective=same_adjective, on_world=True)
            recurring_families[owner] += points.per_turn
            if final:
                final_families[owner] += points.end_bonus

    catalogue = frozenset(placed)
    result = {}
    for owner, player in players.items():
        motives = [("tresors_musees", recurrent[owner]), ("tresors_familles", recurring_families[owner])]
        if final:
            motives.extend((
                ("bonus_final_musees", end[owner]),
                ("bonus_final_familles", final_families[owner]),
                ("bonus_final_tomes", tome_end_bonus(tomes[owner])),
                ("bonus_final_collections", wanted_collection_end_bonus(
                    player.role, initial_pairs=catalogue, owned_pairs=frozenset(held[owner]),
                )),
            ))
        result[owner] = tuple((label, points) for label, points in motives if points)
    return result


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
