"""Coûts industriels de la tranche et bornes pour un rapport sans classe."""

from typing import Optional

from .industry import industrial_plan


INDUSTRY_ROLES = ("empereur", "antiquaire")
INDUSTRY_COST_ROLES = (*INDUSTRY_ROLES, "marchand")


def industry_cost(role: str, amount: int, *, conversion: bool) -> int:
    if conversion:
        return industrial_plan(role, converted=amount).vi
    return industrial_plan(role, built=amount).up


def industry_cost_range(role: Optional[str], amount: int, *, conversion: bool) -> tuple[int, int]:
    roles = (role,) if role in INDUSTRY_COST_ROLES else INDUSTRY_ROLES
    costs = tuple(industry_cost(r, amount, conversion=conversion) for r in roles)
    return min(costs), max(costs)
