"""Classification privée et locale de la capture ordinaire (R02 VII.4)."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class CaptureOutsideSlice(ValueError):
    """Aucune règle ne dit qui prend ce monde ; aucun résultat partiel."""


class WorldCaptureReason(str, Enum):
    NO_POPULATION = "monde_sans_population"
    PROTECTED = "protections_en_place"
    NO_HOSTILE = "aucun_adversaire_en_guerre"
    CAPTURE = "capture_ordinaire"
    CONTESTED = "concurrence_neutralisante"


@dataclass(frozen=True)
class CaptureSite:
    owner: Optional[str]
    population: int
    vi: int
    vp: int
    kind: str = "ordinaire"


@dataclass(frozen=True)
class OrbitFleet:
    id: str
    owner: Optional[str]
    vc: int
    vt: int
    peaceful: bool


@dataclass(frozen=True)
class EmptyFleetDecision:
    id: str
    owner: Optional[str]


@dataclass(frozen=True)
class CaptureDecision:
    world_owner: Optional[str]
    world_reason: WorldCaptureReason
    war_owners: tuple[Optional[str], ...]  # None désigne le camp neutre.
    empty_fleets: tuple[EmptyFleetDecision, ...]


def _label(value):
    return type(value) is str and bool(value.strip())


def _owner(value):
    return value is None or _label(value)


def _counts(*values):
    return all(type(value) is int and value >= 0 for value in values)


def _check_inputs(site, fleets):
    if (type(site) is not CaptureSite or not _owner(site.owner)
            or not _counts(site.population, site.vi, site.vp)
            or not _label(site.kind) or type(fleets) is not tuple):
        raise ValueError("etat_de_capture_invalide")
    ids = set()
    for fleet in fleets:
        if (type(fleet) is not OrbitFleet or not _label(fleet.id) or fleet.id in ids or not _owner(fleet.owner)
                or not _counts(fleet.vc, fleet.vt) or type(fleet.peaceful) is not bool
                or fleet.owner is None and fleet.peaceful):
            raise ValueError("flotte_de_capture_invalide")
        ids.add(fleet.id)
    if site.kind != "ordinaire":
        raise CaptureOutsideSlice("type_de_monde_hors_tranche")


def classify_ordinary_capture(
    site: CaptureSite, fleets: tuple[OrbitFleet, ...], *, alliances: frozenset = frozenset(),
) -> CaptureDecision:
    """Détermine la possession, à partir des seules forces encore en orbite.

    L'appelant de confiance fournit la situation après conversion. Aucun transfert, changement d'attitude, traitement
    minier ou effet particulier de classe n'est appliqué ici. NBL-D15 ne modifie que le classement des enveloppes et
    laisse intact le classement du monde.

    `alliances` (NBL-D175) : paires (déclarant, allié) en vigueur. R02 § VII.3.1 p. 42 : « Vous ne lui capturerez
    pas un monde lui appartenant, même si les conditions de capture sont
    respectées » : le seul camp en guerre qui a déclaré le propriétaire allié
    laisse le monde à son propriétaire. NBL-D218 : il en va de même
    quand le propriétaire est lui-même en guerre sur son monde, ou que
    plusieurs camps l'ont déclaré allié : seuls ses ennemis le lui disputent
    (§ VII.4 p. 44). Dès qu'un camp en guerre n'a pas déclaré le propriétaire
    allié, les alliés comptent comme tout autre camp dans « seul joueur à
    avoir des vaisseaux en guerre » ;
    une flotte sans vaisseau suit alors le seul joueur en guerre ou protégé sur le monde, s'il y en a un.
    """
    _check_inputs(site, fleets)
    owner = site.owner if site.population else None
    armed = {f.owner for f in fleets if not f.peaceful and f.vc + f.vt}
    protected = bool(site.vi or site.vp)
    if protected:
        # Les protections comptent aussi (VII.4), y compris neutres (VII.2).
        armed.add(owner)

    if not site.population:
        world_owner, reason = None, WorldCaptureReason.NO_POPULATION
    elif protected:
        world_owner, reason = owner, WorldCaptureReason.PROTECTED
    elif not armed or armed == {owner}:
        world_owner, reason = owner, WorldCaptureReason.NO_HOSTILE
    elif owner is not None and all(p == owner or (p, owner) in alliances for p in armed):
        # « Un monde non protégé reste à son propriétaire tant qu'aucun ennemi ne débarque avec des vaisseaux en guerre
        # » (§ VII.4 p. 44, NBL-D218) ; un camp qui a déclaré le propriétaire allié n'est pas son ennemi (§ VII.3.1 p.
        # 42). Le propriétaire garde le monde, qu'il y soit en guerre ou non.
        world_owner, reason = owner, WorldCaptureReason.NO_HOSTILE
    elif len(armed) == 1:
        world_owner, reason = next(iter(armed)), WorldCaptureReason.CAPTURE
    else:
        world_owner, reason = None, WorldCaptureReason.CONTESTED

    empty = tuple(sorted((f for f in fleets if not (f.vc or f.vt)), key=lambda f: f.id))
    fleet_owner = next(iter(armed)) if empty and len(armed) == 1 else None
    envelopes = tuple(EmptyFleetDecision(f.id, fleet_owner) for f in empty)
    return CaptureDecision(world_owner, reason, tuple(sorted(armed, key=lambda p: (p is not None, p or ""))), envelopes)
