"""Répartitions entières proportionnelles, convention du projet NBL-D05."""

from collections import defaultdict
from dataclasses import dataclass
from typing import Mapping

from .coloniser import Draw, DrawSource


VERSION = "prorata-plus-forts-restes/1"


class ScoreSplitError(ValueError):
    pass


@dataclass(frozen=True)
class SplitContext:
    game: str
    turn: int
    phase: str
    reason: str  # Motif unique d'une allocation dans cette phase et pour ce monde.
    world: str


@dataclass(frozen=True)
class ScoreSplit:
    points: tuple[tuple[str, int], ...]
    draws: tuple[Draw, ...]


def split_points(
    context: SplitContext, total: int, contributions: Mapping[str, int], draw: DrawSource,
) -> ScoreSplit:
    """Préserve le total. Les seules décisions aléatoires concernent un reste à partager."""
    if (type(context) is not SplitContext or not callable(draw)
            or not all(type(s) is str and s.strip() for s in (
                context.game, context.phase, context.reason, context.world))
            or type(context.turn) is not int or context.turn < 0):
        raise ScoreSplitError("contexte_prorata_invalide")
    if (type(total) is not int or total < 0
            or any(type(p) is not str or not p.strip() or type(w) is not int or w < 0
                   for p, w in contributions.items())):
        raise ScoreSplitError("repartition_invalide")
    weights = dict(contributions)
    scale = sum(weights.values())
    if total and not scale:
        raise ScoreSplitError("aucun_beneficiaire")
    if not total:
        return ScoreSplit(tuple((p, 0) for p in sorted(weights)), ())

    allocations: dict[str, int] = {}
    remainder_groups: dict[int, list[str]] = defaultdict(list)
    for player, contribution in sorted(weights.items()):
        whole, remainder = divmod(total * contribution, scale)
        allocations[player] = whole
        if remainder:
            remainder_groups[remainder].append(player)

    unassigned = total - sum(allocations.values())
    trace = []
    for remainder in sorted(remainder_groups, reverse=True):
        if not unassigned:
            break
        group = remainder_groups[remainder]
        if unassigned >= len(group):  # Tous sont servis : aucun départage nécessaire.
            for player in group:
                allocations[player] += 1
            unassigned -= len(group)
            continue
        for _ in range(unassigned):
            key = (context.game, context.turn, context.phase, f"{VERSION}/{context.reason}",
                   context.world, len(trace))
            bound = len(group)
            try:
                pick = draw(key, bound)
            except LookupError as exc:
                raise ScoreSplitError("tirage_manquant") from exc
            if type(pick) is not int or not 0 <= pick < bound:
                raise ScoreSplitError("tirage_hors_borne")
            trace.append(Draw(key, bound, pick))
            allocations[group.pop(pick)] += 1
        break

    return ScoreSplit(tuple(allocations.items()), tuple(trace))
