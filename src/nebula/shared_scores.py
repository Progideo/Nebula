"""Barèmes partagés isolés du tour (T09, NBL-D05)."""

from dataclasses import dataclass
from typing import Mapping

from .coloniser import DrawSource
from .score_split import ScoreSplit, SplitContext, split_points


@dataclass(frozen=True)
class ExplorationAward:
    points: ScoreSplit
    remaining: int


def merchant_points(context: SplitContext, industries: int, eligible_mp: Mapping[str, int],
                    draw: DrawSource) -> ScoreSplit:
    """MP éligibles déjà filtrées (ni monde propre ni reprise le même tour)."""
    if type(industries) is not int or industries < 0:
        raise ValueError("industries_invalides")
    if any(type(value) is not int or value < 0 for value in eligible_mp.values()):
        raise ValueError("mp_invalides")
    credited = min(sum(eligible_mp.values()), 2 * industries)
    return split_points(context, 7 * credited, eligible_mp, draw)


def explorer_points(context: SplitContext, previous_pe: int, eligible: tuple[str, ...],
                    draw: DrawSource) -> ExplorationAward:
    """Ajoute 100 PE à un départ, paie les explorateurs éligibles puis solde."""
    if type(previous_pe) is not int or previous_pe < 0:
        raise ValueError("pe_invalide")
    if (type(eligible) is not tuple or any(type(p) is not str or not p.strip() for p in eligible)
            or len(set(eligible)) != len(eligible)):
        raise ValueError("explorateurs_invalides")
    available = previous_pe + 100
    total = min(available, 300 * len(eligible))
    result = split_points(context, total, dict.fromkeys(eligible, 1), draw)
    return ExplorationAward(result, available - total)
