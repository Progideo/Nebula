"""Classification privée et locale de la capture ordinaire (R02 VII.4)."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


CAPTURE_VERSION = "capture-ordinaire-r02/1"


class CaptureOutsideSlice(ValueError):
    """L'oracle ne tranche pas ce cas, sans aucun résultat partiel."""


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


def _check_inputs(site, fleets, local_alliances, *, armed_neutrals):
    if (type(site) is not CaptureSite or not _owner(site.owner)
            or not _counts(site.population, site.vi, site.vp)
            or not _label(site.kind) or type(fleets) is not tuple or type(local_alliances) is not tuple):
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
    if local_alliances:
        raise CaptureOutsideSlice("alliances_de_capture_hors_tranche")
    if not armed_neutrals and any(f.owner is None and f.vc + f.vt for f in fleets):
        raise CaptureOutsideSlice("flotte_neutre_armee_hors_tranche")


def classify_ordinary_capture(
    site: CaptureSite, fleets: tuple[OrbitFleet, ...], *, local_alliances: tuple[tuple[str, str], ...] = (),
    complete_envelopes: bool = False, neutral_protected_envelopes: bool = False,
    armed_neutrals: bool = False, alliances: frozenset = frozenset(),
) -> CaptureDecision:
    """Détermine la possession, à partir des seules forces encore en orbite.

    L'appelant de confiance fournit la situation après conversion. Aucun
    transfert, changement d'attitude, traitement minier ou effet particulier
    de classe n'est appliqué ici. D15 ne modifie que le classement des
    enveloppes et laisse intact le classement du monde.

    `alliances` (lot « Alliances », NBL-D175) : paires (déclarant, allié) du
    registre de `alliances/1`. R02 § VII.3.1 p. 42 : « Vous ne lui capturerez
    pas un monde lui appartenant, même si les conditions de capture sont
    respectées » : le seul camp en guerre qui a déclaré le propriétaire allié
    laisse le monde à son propriétaire. Lot Q (NBL-D218) : il en va de même
    quand le propriétaire est lui-même en guerre sur son monde, ou que
    plusieurs camps l'ont déclaré allié : seuls ses ennemis le lui disputent
    (§ VII.4 p. 44). Dès qu'un camp en guerre n'a pas déclaré le propriétaire
    allié, les alliés comptent comme tout autre camp dans « seul joueur à
    avoir des vaisseaux en guerre » ; les enveloppes suivent la règle du profil.
    """
    _check_inputs(site, fleets, local_alliances, armed_neutrals=armed_neutrals)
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
        # Lot Q (NBL-D218) : « Un monde non protégé reste à son propriétaire tant qu'aucun ennemi ne débarque
        # avec des vaisseaux en guerre » (§ VII.4 p. 44) ; un camp qui a déclaré le propriétaire allié n'est pas
        # son ennemi (§ VII.3.1 p. 42). Le propriétaire garde le monde, qu'il y soit en guerre ou non.
        world_owner, reason = owner, WorldCaptureReason.NO_HOSTILE
    elif len(armed) == 1:
        world_owner, reason = next(iter(armed)), WorldCaptureReason.CAPTURE
    else:
        world_owner, reason = None, WorldCaptureReason.CONTESTED

    empty = tuple(sorted((f for f in fleets if not (f.vc or f.vt)), key=lambda f: f.id))
    if empty and armed:
        if protected and owner is None and not neutral_protected_envelopes:
            raise CaptureOutsideSlice("enveloppe_protection_neutre_hors_tranche")
        if not complete_envelopes:
            if len(armed) > 1:
                raise CaptureOutsideSlice("enveloppe_plusieurs_camps_hors_tranche")
            if not site.population:
                raise CaptureOutsideSlice("enveloppe_monde_sans_population_hors_tranche")
            if protected and any(f.owner not in (None, owner) for f in empty):
                raise CaptureOutsideSlice("enveloppe_tierce_sur_monde_protege_hors_tranche")
    fleet_owner = next(iter(armed)) if empty and len(armed) == 1 else None
    envelopes = tuple(EmptyFleetDecision(f.id, fleet_owner) for f in empty)
    return CaptureDecision(world_owner, reason, tuple(sorted(armed, key=lambda p: (p is not None, p or ""))), envelopes)
