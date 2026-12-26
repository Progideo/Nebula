"""Barème technologique R02 et crédit de recherche, indépendants de la carte."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


TABLE_VERSION = "bareme-r02-derniere-partie/1"
_CLASSES = frozenset(("empereur", "pirate", "antiquaire", "missionnaire", "robotron", "explorateur", "marchand"))


class Technology(str, Enum):
    DEP = "DEP"
    ATT = "ATT"
    DEF = "DEF"
    RAD = "RAD"
    CAR = "CAR"
    ALI = "ALI"


@dataclass(frozen=True)
class ResearchTerms:
    initial: int
    maximum: Optional[int]
    cost: int


@dataclass(frozen=True)
class ResearchCredit:
    level: int
    retained_up: int = 0


class ResearchOutsideSlice(ValueError):
    """Le règlement ne précise pas quoi faire d'excédents au plafond."""


def standard_terms(role: str, category: Technology) -> ResearchTerms:
    """Table par classe imprimée en IV.3, pas un paramétrage obligatoire."""
    if type(role) is not str or role not in _CLASSES or type(category) is not Technology:
        raise ValueError("recherche_invalide")
    if category is Technology.DEP:
        return ResearchTerms(3, 7, {"pirate": 9, "marchand": 8, "explorateur": 6}.get(role, 10))
    if category is Technology.ATT:
        return ResearchTerms(1, {"empereur": 12, "explorateur": 9, "marchand": 9}.get(role, 10),
                             {"empereur": 5, "explorateur": 12, "marchand": 12}.get(role, 10))
    if category is Technology.DEF:
        return ResearchTerms(1, {"antiquaire": 12, "explorateur": 9, "marchand": 8}.get(role, 10),
                             {"antiquaire": 5, "pirate": 11, "explorateur": 12, "marchand": 12}.get(role, 10))
    if category is Technology.RAD:
        return ResearchTerms(0, 3, 4 if role == "explorateur" else 5)
    if category is Technology.CAR:
        return ResearchTerms(1, None, {"marchand": 5, "antiquaire": 8}.get(role, 10))
    return ResearchTerms(0, None, {"explorateur": 3, "antiquaire": 4}.get(role, 5))


def allocate_research(terms: ResearchTerms, credit: ResearchCredit, up: int) -> ResearchCredit:
    """Cumule la recherche d'une catégorie, déjà payée en UP par l'appelant."""
    if (type(terms) is not ResearchTerms or type(credit) is not ResearchCredit
            or any(type(n) is not int for n in (terms.initial, terms.cost, credit.level, credit.retained_up, up))
            or terms.initial < 0 or terms.cost <= 0 or up < 0
            # La Chose peut faire descendre un DEP sous son niveau de départ, jamais sous 1 (NBL-D467).
            or credit.level < min(terms.initial, 1)
            or not 0 <= credit.retained_up < terms.cost
            or terms.maximum is not None and (type(terms.maximum) is not int or credit.level > terms.maximum
                                              or credit.level == terms.maximum and credit.retained_up != 0)):
        raise ValueError("etat_de_recherche_invalide")
    total = credit.retained_up + up
    if terms.maximum is not None and total > (terms.maximum - credit.level) * terms.cost:
        raise ResearchOutsideSlice("up_au_dela_du_plafond")
    levels, retained = divmod(total, terms.cost)
    return ResearchCredit(credit.level + levels, retained)
