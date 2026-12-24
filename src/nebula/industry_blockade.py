"""Capacité industrielle sous pression orbitale, sans arbitrage de tour."""

from dataclasses import dataclass
from typing import Optional

from .ordinary_capture import OrbitFleet


BLOCKADE_VERSION = "blocage-industriel-r02/2"


class BlockadeOutsideSlice(ValueError):
    """La situation ne relève pas du blocage industriel ordinaire."""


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
    hostile = own_vc = 0
    for fleet in orbit:
        if (type(fleet) is not OrbitFleet or not _label(fleet.id) or fleet.id in ids
                or not all(map(_count, (fleet.vc, fleet.vt))) or type(fleet.peaceful) is not bool):
            raise ValueError("flotte_de_blocage_invalide")
        fleet_owner: Optional[str] = fleet.owner
        if fleet_owner is None:
            # NBL-D346 : le neutre « est en guerre avec tout le monde » (R02 § VII.2 p. 41) ; ses VC bloquent (§ IV.7).
            hostile += fleet.vc
        elif not _label(fleet_owner):
            raise ValueError("flotte_de_blocage_invalide")
        elif fleet_owner == owner:
            # NBL-D07 : un VC propre défend même si sa flotte est en paix.
            own_vc += fleet.vc
        elif not fleet.peaceful and (fleet_owner, owner) not in alliances:
            hostile += fleet.vc
        ids.add(fleet.id)

    defence = 2 * vi + vp + own_vc
    base = min(industries, population, mp)
    blocked = min(base, max(0, hostile - defence))
    return Blockade(blocked, base - blocked)
