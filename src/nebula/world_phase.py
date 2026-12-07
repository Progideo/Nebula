"""R02 A5–A6, politiques officielles des phases d’un monde.

Les propriétaires, la classe, les déclarations et les événements sont des
faits déjà arbitrés, pas des données fournies par un joueur ou un aperçu.
"""

from dataclasses import dataclass
from typing import Callable, FrozenSet, Optional, Tuple
from unicodedata import category


def valid_world_name(value) -> bool:
    """Libellé non vide sur une ligne, sans les deux délimiteurs interdits par R02."""
    return (type(value) is str and bool(value.strip()) and '"' not in value and "@" not in value
            and not any(category(char) in ("Cc", "Cs", "Zl", "Zp") for char in value))


def _has_recovered(prior_countdown: int) -> bool:
    """Compteur au dernier rapport. Zéro représente l'absence de délai."""
    if type(prior_countdown) is not int or not 0 <= prior_countdown <= 4:
        raise ValueError("delai_pillage_hors_borne")
    return prior_countdown <= 1


def ordinary_plunder_loss(population: int) -> int:
    """Un tiers arrondi au plus proche (D16), en laissant un habitant."""
    if type(population) is not int or population < 1:
        raise ValueError("population_a_piller_invalide")
    return min(population - 1, (population + 1) // 3)


def plunder_overlaps_mining_threshold(capacity: int, possession_turns: int, *, captured: bool = False) -> bool:
    """Un palier réel tombe dans la fenêtre des quatre tours sans extraction."""
    if not 0 < capacity < 10:
        return False
    first = possession_turns if captured else possession_turns + 1
    return any(turns > 0 and turns % 7 == 0 for turns in range(first, first + 4))


@dataclass(frozen=True)
class WorldAtWeight16:
    """Les deux propriétaires s'observent avant tout cadeau du poids 17."""

    opening_owner: Optional[str]
    current_owner: Optional[str]
    prior_plunder_countdown: int = 0

    def may_name(self, actor: str) -> bool:
        return bool(actor) and actor == self.current_owner

    def may_plunder(self, actor: str, *, is_pirate: bool,
                    effective_pi: FrozenSet[Tuple[str, str]] = frozenset()) -> bool:
        """Les paires PI effectives sont (déclarant, pilleur), après NPI."""
        if not _has_recovered(self.prior_plunder_countdown) or not self.current_owner:
            return False
        if self.may_name(actor):
            return True
        return bool(actor) and is_pirate and actor == self.opening_owner and (
            self.current_owner, actor
        ) in effective_pi


@dataclass(frozen=True)
class WorldProduction:
    growth: int
    extraction: int


def settle_ordinary_world(population: int, cap: int, *, owner: Optional[str],
                          draw: Callable[[int], int], extract: Callable[[int], int],
                          captured: bool = False, gifted: bool = False, plundered: bool = False,
                          prior_plunder_countdown: int = 0) -> WorldProduction:
    """Retourne les gains de mise au point pour une population ordinaire.

    Population et faits de phase incluent les effets précédents. `draw(bound)`
    n'est invoqué que pour un arrondi utile. `extract(population)` reçoit la
    population après croissance et calcule la production normale avec les
    capacités et la main-d'œuvre déjà suivies par l'appelant. Il n'est jamais
    invoqué lorsque l'extraction est interdite.
    """
    if type(population) is not int or type(cap) is not int or min(population, cap) < 0:
        raise ValueError("population_ou_plafond_hors_borne")
    recovered = _has_recovered(prior_plunder_countdown)
    growth = 0
    if not (captured or plundered) and population < cap:
        whole, remainder = divmod(population, 10)
        if remainder and population + whole < cap:
            roll = draw(10)
            if type(roll) is not int or not 0 <= roll < 10:
                raise ValueError("tirage_hors_borne")
            whole += roll < remainder
        growth = min(cap - population, whole)

    extraction = 0
    if owner and recovered and not (captured or gifted or plundered):
        extraction = extract(population + growth)
        if type(extraction) is not int or extraction < 0:
            raise ValueError("extraction_hors_borne")
    return WorldProduction(growth, extraction)
