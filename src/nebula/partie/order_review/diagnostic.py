"""Ce que le contrôle d’un lot répond : des refus et des avertissements, chacun sous un code."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Diagnostic:
    severity: str
    code: str
    orders: tuple[str, ...] = ()


@dataclass(frozen=True)
class Review:
    diagnostics: tuple[Diagnostic, ...]

    @property
    def accepted(self) -> bool:
        return not any(d.severity == "erreur" for d in self.diagnostics)


def refuse(code, *orders) -> Diagnostic:
    """Refus : le lot ne peut pas être déposé avec ces ordres."""
    return Diagnostic("erreur", code, tuple(order.id for order in orders))


def warn(code, *orders) -> Diagnostic:
    """Avertissement : l'effet de ces ordres dépend de ce que le joueur ne sait pas. Le lot reste recevable."""
    return Diagnostic("condition", code, tuple(order.id for order in orders))
