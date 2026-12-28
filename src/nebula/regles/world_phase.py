"""Le nom et le pillage d’un monde (R02 § III.1) : qui y a droit, ce que cela coûte et rapporte.

Les propriétaires, la classe, les déclarations et les événements sont des
faits déjà arbitrés, pas des données fournies par un joueur ou un aperçu.
"""

from dataclasses import dataclass
from typing import FrozenSet, Optional, Tuple
from unicodedata import category

PLUNDER_RECOVERY = 4  # Valeur du compteur le tour du pillage ; il baisse de 1 à chaque fin de tour.


def valid_world_name(value) -> bool:
    """Libellé non vide sur une ligne, sans les deux délimiteurs interdits par R02."""
    return (type(value) is str and bool(value.strip()) and '"' not in value and "@" not in value
            and not any(category(char) in ("Cc", "Cs", "Zl", "Zp") for char in value))


def _has_recovered(prior_countdown: int) -> bool:
    """Compteur au dernier rapport. Zéro représente l'absence de délai."""
    if type(prior_countdown) is not int or not 0 <= prior_countdown <= PLUNDER_RECOVERY:
        raise ValueError("delai_pillage_hors_borne")
    return prior_countdown <= 1


def ordinary_plunder_loss(population: int) -> int:
    """Un tiers arrondi au plus proche (NBL-D16), en laissant un habitant."""
    if type(population) is not int or population < 1:
        raise ValueError("population_a_piller_invalide")
    return min(population - 1, (population + 1) // 3)


def pirate_plunder_points(world_plunder_number: int) -> int:
    """R02 VI.2 : barème du Pirate, d'après le rang du pillage sur ce monde."""
    if type(world_plunder_number) is not int or world_plunder_number < 1:
        raise ValueError("rang_pillage_invalide")
    return (80, 50, 40, 30, 20)[min(world_plunder_number, 5) - 1]


@dataclass(frozen=True)
class WorldAtWeight16:
    """Les deux propriétaires s'observent avant tout cadeau du poids 17."""

    opening_owner: Optional[str]
    current_owner: Optional[str]
    prior_plunder_countdown: int = 0

    def may_name(self, actor: str) -> bool:
        return bool(actor) and actor == self.current_owner

    def may_plunder(self, actor: str, *, effective_pi: FrozenSet[Tuple[str, str]] = frozenset()) -> bool:
        """Les paires PI effectives sont (déclarant, pilleur), après NPI."""
        if not _has_recovered(self.prior_plunder_countdown) or not self.current_owner:
            return False
        if self.may_name(actor):
            return True
        return bool(actor) and actor == self.opening_owner and (
            self.current_owner, actor
        ) in effective_pi
