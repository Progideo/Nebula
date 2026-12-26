"""Barèmes privés des trésors de R02, sans gestion d'inventaire."""

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType


FAVOURITES = MappingProxyType({
    "empereur": ("couronne", "royal"),
    "pirate": ("épée", "brillant"),
    "missionnaire": ("croix", "sacré"),
    "antiquaire": ("statue", "ancien"),
    "robotron": ("machine", "noir"),
    "explorateur": ("arche", "perdu"),
    "marchand": ("monnaie", "doré"),
})


class SpecialTreasure(str, Enum):
    SMALL_DIAMOND = "petit_diamant"
    LARGE_DIAMOND = "grand_diamant"
    HUGE_DIAMOND = "tres_grand_diamant"
    GIANT_DIAMOND = "diamant_gigantesque"
    SMALL_EATER = "petit_mangeur"
    LARGE_EATER = "grand_mangeur"
    HUGE_EATER = "tres_grand_mangeur"
    GIANT_EATER = "mangeur_gigantesque"
    TOME = "tome_magique"
    THING = "la_chose"  # NBL-D467.


_SPECIAL = MappingProxyType({
    SpecialTreasure.SMALL_DIAMOND: (10, 30),
    SpecialTreasure.LARGE_DIAMOND: (20, 30),
    SpecialTreasure.HUGE_DIAMOND: (30, 40),
    SpecialTreasure.GIANT_DIAMOND: (40, 40),
    SpecialTreasure.SMALL_EATER: (-15, 30),
    SpecialTreasure.LARGE_EATER: (-30, 30),
    SpecialTreasure.HUGE_EATER: (-35, 40),
    SpecialTreasure.GIANT_EATER: (-40, 40),
    SpecialTreasure.TOME: (0, 30),
    SpecialTreasure.THING: (0, 15),
})


def _role(role: str) -> bool:
    if type(role) is not str or role not in FAVOURITES:
        raise ValueError("classe_inconnue")
    return role == "antiquaire"


def ordinary_treasure_points(role: str, noun: str, adjective: str) -> int:
    """Les deux clés grammaticales déjà validées par un inventaire de confiance."""
    antiquarian = _role(role)
    if not all(type(value) is str and bool(value) and value == value.strip().lower()
               for value in (noun, adjective)):
        raise ValueError("cle_de_tresor_invalide")
    favourite_noun, favourite_adj = FAVOURITES[role]
    matches = (noun == favourite_noun) + (adjective == favourite_adj)
    points = (15, 30, 90) if antiquarian else (0, 5, 15)
    return points[matches] - (10 if adjective == "maudit" and not antiquarian else 0)


def special_treasure_points(role: str, treasure: SpecialTreasure) -> int:
    antiquarian = _role(role)
    if type(treasure) is not SpecialTreasure:
        raise ValueError("tresor_special_hors_bareme")
    return _SPECIAL[treasure][antiquarian]


def tome_end_bonus(count: int) -> int:
    """Un unique palier sur le nombre total de tomes distincts possédés."""
    if type(count) is not int or not 0 <= count <= 9:
        raise ValueError("nombre_de_tomes_invalide")
    return 500 * max(count - 2, 0)


def wanted_category_end_bonus(role: str) -> int:
    """Prime pour une catégorie déjà reconnue complète, pas son cumul."""
    return 1500 if _role(role) else 500


def wanted_categories_end_bonus(role: str, *, noun_complete: bool, adjective_complete: bool) -> int:
    """Somme des primes finales des deux catégories reconnues complètes (D22)."""
    if type(noun_complete) is not bool or type(adjective_complete) is not bool:
        raise ValueError("etat_de_collection_invalide")
    return wanted_category_end_bonus(role) * (noun_complete + adjective_complete)


def wanted_collection_end_bonus(
    role: str, *,
    initial_pairs: frozenset[tuple[str, str]],
    owned_pairs: frozenset[tuple[str, str]],
) -> int:
    """Bonus D22/D24 pour des paires ordinaires prévalidées, au dernier tour."""
    _role(role)
    if type(initial_pairs) is not frozenset or type(owned_pairs) is not frozenset:
        raise ValueError("paires_de_collection_non_figees")
    noun, adjective = FAVOURITES[role]
    required_noun = {pair for pair in initial_pairs if pair[0] == noun}
    required_adjective = {pair for pair in initial_pairs if pair[1] == adjective}
    return wanted_categories_end_bonus(
        role,
        noun_complete=bool(required_noun) and required_noun <= owned_pairs,
        adjective_complete=bool(required_adjective) and required_adjective <= owned_pairs,
    )


@dataclass(frozen=True)
class CollectionPoints:
    per_turn: int
    end_bonus: int


FAMILY_MIN_SIZE = 5
FAMILY_MAX_SIZE = 14
_NOUN_FAMILY_MAX_TIER = 13
_FAMILIES = (100, 150, 250, 400, 600, 850, 1150, 1500, 1900, 2350)


def family_points(count: int, *, same_adjective: bool, on_world: bool) -> CollectionPoints:
    """Famille d'un antiquaire, dont le barème par nom s'arrête au palier 13 (D25)."""
    if (type(same_adjective) is not bool or type(on_world) is not bool
            or type(count) is not int or not 0 <= count <= FAMILY_MAX_SIZE):
        raise ValueError("famille_invalide")
    tier = count if same_adjective else min(count, _NOUN_FAMILY_MAX_TIER)
    end = _FAMILIES[tier - FAMILY_MIN_SIZE] if on_world and tier >= FAMILY_MIN_SIZE else 0
    return CollectionPoints(end // 10, end)


def museum_points(count: int) -> CollectionPoints:
    """Barème D23 pour un monde d'antiquaire, à partir de son nombre de trésors distincts."""
    if type(count) is not int or count < 0:
        raise ValueError("taille_de_musee_invalide")
    return CollectionPoints(100, 1000) if count >= 12 else CollectionPoints(0, 0)
