"""Coûts industriels de la tranche et bornes pour un rapport sans classe."""

from typing import Optional

from .industry import CLASS_ROLES, industrial_plan


INDUSTRY_ROLES = ("empereur", "antiquaire")
# Classes dont le coût publié se lit dans le rapport (R02 § IV.5 p. 20) : le
# Missionnaire construit une industrie pour 5 UP et la transforme pour 5 VI ;
# le Robotron (lot R2, premier profil qui lui ouvre les industries) pour 5 UP et 6 VI.
INDUSTRY_COST_ROLES = (*INDUSTRY_ROLES, "marchand", "missionnaire", "robotron")


def industry_cost(role: str, amount: int, *, conversion: bool) -> int:
    if conversion:
        return industrial_plan(role, converted=amount).vi
    return industrial_plan(role, built=amount).up


def industry_cost_range(role: Optional[str], amount: int, *, conversion: bool) -> tuple[int, int]:
    """Coût exact d'une classe du barème, sinon bornes de l'Empereur et de l'Antiquaire.

    Une classe publiée vient de `INDUSTRY_COST_ROLES` ; au dépôt, la classe du joueur
    peut être n'importe quelle classe du barème (NBL-D104).
    """
    roles = (role,) if role in CLASS_ROLES else INDUSTRY_ROLES
    costs = tuple(industry_cost(r, amount, conversion=conversion) for r in roles)
    return min(costs), max(costs)
