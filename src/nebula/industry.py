"""Barème des poids 6 et 7 de R02, avant raccordement au budget d'un tour."""

from dataclasses import dataclass
from types import MappingProxyType


TABLE_VERSION = "industries-r02/1"
# Unité de production au poids 6, vaisseau industriel au poids 7.
_COSTS = MappingProxyType({
    "empereur": (4, 4),
    "pirate": (5, 6),
    "antiquaire": (5, 6),
    "robotron": (5, 6),
    "missionnaire": (5, 5),
    "explorateur": (5, 6),
    "marchand": (5, 6),
})
CLASS_ROLES = tuple(_COSTS)


@dataclass(frozen=True)
class IndustrialPlan:
    built: int
    converted: int
    up: int
    vi: int


def industrial_plan(role: str, *, built: int = 0, converted: int = 0) -> IndustrialPlan:
    """Exprime les coûts distincts pour un monde. Aucun stock n'est débité ici."""
    if (type(role) is not str or role not in _COSTS
            or any(type(count) is not int or count < 0 for count in (built, converted))):
        raise ValueError("plan_d_industries_invalide")
    up_rate, vi_rate = _COSTS[role]
    return IndustrialPlan(built, converted, built * up_rate, converted * vi_rate)
