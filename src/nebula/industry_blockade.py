"""Capacité industrielle sous pression orbitale, sans arbitrage de tour."""

from dataclasses import dataclass
from typing import Optional

from .ordinary_capture import OrbitFleet


BLOCKADE_VERSION = "blocage-industriel-r02/1"


class BlockadeOutsideSlice(ValueError):
    """Deux lectures du calcul défensif ne donnent pas la même capacité."""


@dataclass(frozen=True)
class Blockade:
    blocked: int
    available: int


def _label(value):
    return type(value) is str and bool(value.strip())


def _count(value):
    return type(value) is int and value >= 0


def industry_blockade(
    owner: str, industries: int, population: int, mp: int, vi: int, vp: int, orbit: tuple[OrbitFleet, ...],
    *, alliances: frozenset[tuple[str, str]] = frozenset(),
) -> Blockade:
    """Budget d’un monde possédé, avant dépense des UP."""
    if (not _label(owner) or not all(map(_count, (industries, population, mp, vi, vp))) or type(orbit) is not tuple
            or type(alliances) is not frozenset
            or any(type(pair) is not tuple or len(pair) != 2 or not all(map(_label, pair)) or pair[0] == pair[1]
                   for pair in alliances)):
        raise ValueError("etat_de_blocage_invalide")

    ids = set()
    hostile = own_armed = own_peaceful = 0
    for fleet in orbit:
        if (type(fleet) is not OrbitFleet or not _label(fleet.id) or fleet.id in ids
                or not all(map(_count, (fleet.vc, fleet.vt))) or type(fleet.peaceful) is not bool):
            raise ValueError("flotte_de_blocage_invalide")
        fleet_owner: Optional[str] = fleet.owner
        if fleet_owner is None:
            if fleet.peaceful or fleet.vc or fleet.vt:
                raise BlockadeOutsideSlice("flotte_neutre_hors_tranche_de_blocage")
        elif not _label(fleet_owner):
            raise ValueError("flotte_de_blocage_invalide")
        elif fleet_owner == owner:
            if fleet.peaceful:
                own_peaceful += fleet.vc
            else:
                own_armed += fleet.vc
        elif not fleet.peaceful and (fleet_owner, owner) not in alliances:
            hostile += fleet.vc
        ids.add(fleet.id)

    defence = 2 * vi + vp + own_armed
    base = min(industries, population, mp)
    upper = min(base, max(0, hostile - defence))
    lower = min(base, max(0, hostile - defence - own_peaceful))
    if lower != upper:
        raise BlockadeOutsideSlice("defense_propre_en_paix_hors_tranche")
    return Blockade(upper, base - upper)
