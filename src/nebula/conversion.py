"""Primitives de la conversion et des conflits entre robots (T07)."""

from dataclasses import dataclass
from fractions import Fraction
from math import lcm
from typing import Mapping, Optional

from .coloniser import Draw, DrawKey, DrawSource


@dataclass(frozen=True)
class FaithResult:
    winner: Optional[str]
    converts: int
    draws: tuple[Draw, ...]


@dataclass(frozen=True)
class RobotResult:
    winner: Optional[str]
    robots: int


def _count(number):
    if type(number) is not int or number < 0:
        raise ValueError("effectif_invalide")


def _forces(totals):
    for ruler, n in totals.items():
        if type(ruler) is not str or not ruler.strip():
            raise ValueError("participant_invalide")
        _count(n)


def _sample(key, bound, draw):
    try:
        value = draw(key, bound)
    except LookupError as error:
        raise ValueError("tirage_manquant") from error
    if type(value) is not int or not 0 <= value < bound:
        raise ValueError("tirage_hors_borne")
    return Draw(key, bound, value)


def round_converts(
    units: int, key: DrawKey, draw: DrawSource,
) -> tuple[int, tuple[Draw, ...]]:
    """Chaque unité éligible produit un quart de conversion potentielle."""
    _count(units)
    whole, fraction = divmod(units, 4)
    if not fraction:
        return whole, ()
    sample = _sample(key, 4, draw)
    return whole + (sample.value < fraction), (sample,)


def faith_probabilities(potential: Mapping[str, int]) -> tuple[tuple[str, Fraction], ...]:
    """R02 p.30–31 et A3, calcul exact avec renormalisation."""
    _forces(potential)
    total = sum(potential.values())
    labels = sorted(potential)
    if not total:
        return tuple((name, Fraction(0)) for name in labels)
    participants = sum(1 for name in labels if potential[name] > 0)
    average = Fraction(total, participants)
    raw = {name: (2 * value - average) / total for name, value in potential.items()}
    sure = next((name for name in labels if raw[name] >= 1), None)
    if sure is not None:
        return tuple((name, Fraction(name == sure)) for name in labels)
    weights = {name: max(Fraction(0), raw[name]) for name in labels}
    weight_sum = sum(weights.values())
    return tuple((name, weights[name] / weight_sum) for name in labels)


def standing_faiths(potential: Mapping[str, int]) -> dict[str, int]:
    """NBL-D473 (`complet/1`) : les Foi qui participent au tirage, une fois les plus faibles écartées.

    Est écartée toute Foi qui n'a pas plus du tiers de la première, ou pas plus de la moitié de la moyenne. La moyenne
    change alors : on recommence tant qu'une Foi s'en va.
    """
    _forces(potential)
    left = {name: n for name, n in potential.items() if n}
    while left:
        total, most = sum(left.values()), max(left.values())
        kept = {name: n for name, n in left.items() if 3 * n > most and 2 * n * len(left) > total}
        if len(kept) == len(left):
            break
        left = kept
    return left


def resolve_faith(potential: Mapping[str, int], population: int, key: DrawKey,
                  draw: DrawSource, *, original: bool = False) -> FaithResult:
    _count(population)
    if original:
        potential = standing_faiths(potential)
    probabilities = tuple((name, p) for name, p in faith_probabilities(potential) if p)
    if not population or not probabilities:
        return FaithResult(None, 0, ())
    if len(probabilities) == 1:
        name = probabilities[0][0]
        return FaithResult(name, min(population, potential[name]), ())
    bound = lcm(*(p.denominator for _, p in probabilities))
    sample = _sample(key, bound, draw)
    position = sample.value
    for name, p in probabilities:
        width = int(bound * p)
        if position < width:
            return FaithResult(name, min(population, potential[name]), (sample,))
        position -= width
    raise AssertionError("distribution_incomplete")


def clash_robots(forces: Mapping[str, int]) -> RobotResult:
    """R02 en duel et extension A4 en conflit multilatéral."""
    _forces(forces)
    if not forces or not max(forces.values()):
        return RobotResult(None, 0)
    leader = max(forces, key=lambda name: forces[name])
    margin = 2 * forces[leader] - sum(forces.values())
    if margin <= 0:
        return RobotResult(None, 0)
    return RobotResult(leader, margin)
