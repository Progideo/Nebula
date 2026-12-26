"""R02 IV.6, augmentation du plafond et surpopulation à l'ouverture."""

from dataclasses import dataclass
from typing import Callable


POPULATION_VERSION = "population-r02/1"
MAX_ARRIVAL_EXCESS = 10


@dataclass(frozen=True)
class PopulationCapacity:
    new_cap: int
    production_units: int


@dataclass(frozen=True)
class PopulationLoss:
    nonconverted: int
    converted: int


def _quantities(*values):
    if any(type(n) is not int or n < 0 for n in values):
        raise ValueError("quantite_population_invalide")


def plan_capacity(cap: int, additional: int) -> PopulationCapacity:
    """Une UP par place ouverte, sans calculer ni débiter les UP du monde."""
    _quantities(cap, additional)
    return PopulationCapacity(cap + additional, additional)


def shared_opening_losses(population: int, converted: int, cap: int, draw: Callable[[str, int, int], int]) -> PopulationLoss:
    """Code d'origine (NBL-D461) : une chance sur deux pour chaque habitant en trop, quel qu'en soit le nombre, puis les
    convertis perdent leur part des morts, arrondie vers le bas."""
    _quantities(population, converted, cap)
    dead = sum(draw("survie", index, 2) == 0 for index in range(max(0, population - cap)))
    faithful = converted * dead // population if population else 0
    return PopulationLoss(dead - faithful, faithful)


def opening_losses(nonconverted: int, converted: int, cap: int,
                   draw: Callable[[str, int, int], int]) -> PopulationLoss:
    """Sélection proportionnelle des excédentaires, puis mortalité à une chance sur deux."""
    _quantities(nonconverted, converted, cap)
    excess = max(0, nonconverted + converted - cap)
    if excess > MAX_ARRIVAL_EXCESS:
        raise ValueError("surpopulation_hors_enveloppe_r02")
    remaining_n, remaining_c = nonconverted, converted
    loss_n, loss_c = 0, 0

    def value(kind, index, bound):
        result = draw(kind, index, bound)
        if type(result) is not int or not 0 <= result < bound:
            raise ValueError("tirage_population_hors_borne")
        return result

    for index in range(excess):
        is_converted = remaining_c > 0 and (remaining_n == 0 or
                       value("candidat", index, remaining_n + remaining_c) >= remaining_n)
        remaining_c -= is_converted
        remaining_n -= not is_converted
        dies = value("survie", index, 2) == 0
        loss_c += dies and is_converted
        loss_n += dies and not is_converted
    return PopulationLoss(loss_n, loss_c)
