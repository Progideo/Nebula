"""Tir direct sur les protections de l'orbite, sans dégâts de débordement."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from types import MappingProxyType

from ._combat_turn import (
    IDLE_SHOOTER, IDLE_TARGET, _DEFENCE, _force, jihad_bonus, number_order, split_in_turn,
)
from .duel import NavalForce, resolve_concentrated, resolve_exchange, shot_loss

if TYPE_CHECKING:
    from .coloniser import Order


# Valeur de `mixed` dans `complet/1` : pertes partagées par moitié (NBL-D458) au lieu de D12.


class ProtectionOutsideSlice(ValueError):
    """Le tir nécessite un état ou une répartition non qualifiés."""


@dataclass(frozen=True)
class ProtectionShot:
    order: "Order"
    world: str
    defender: str
    vi_lost: int
    vp_lost: int
    # Lot Q, bloc D (Q23, NBL-D248) : `cible_vide` si le monde n'a plus aucun VI ni VP au poids 14 (tir sans effet,
    # comme NBL-D164) ; l'agression demeure.
    idle: Optional[str] = None


def _halved_protection_losses(vi: int, vp: int, losses: int) -> tuple[int, int]:
    """NBL-D458 (`complet/1`, code d'origine ; remplace D12) : moitié sur les VI, moitié sur les VP, l'unité impaire sur
    les VP ; ce qu'un type ne peut pas perdre passe à l'autre."""
    from_vi = min(vi, losses // 2)
    from_vp = min(vp, losses - from_vi)
    return losses - from_vp, from_vp


def _protection_losses(shooter: NavalForce, vi: int, vp: int, defence: int) -> tuple[int, int]:
    # III.5.1 : les VI et VP ont les caractéristiques d'un VC, sans cargaison.
    protection = NavalForce(vi + vp, 0, 0, 0, defence, 1)
    loss = resolve_exchange(shooter, protection, b_fires=False).at_b.vc_lost
    return _split_protection_loss(loss, vi, vp)


def _concentrated_protection_losses(shooters: tuple[NavalForce, ...], vi: int, vp: int,
                                    defence: int) -> tuple[int, int]:
    """Lot P8 (NBL-D168) : plusieurs tirs sur les protections d'un même monde, D11 puis D12.

    `each` (NBL-D383, `complet/1`) : chaque tir est arrondi à part."""
    loss = resolve_concentrated(shooters, NavalForce(vi + vp, 0, 0, 0, defence, 1))[1].vc_lost
    return _split_protection_loss(loss, vi, vp)


def _split_protection_loss(loss: int, vi: int, vp: int) -> tuple[int, int]:
    if vi and vp:
        return _halved_protection_losses(vi, vp, loss)
    return (loss, 0) if vi else (0, loss)


def plan_protection_shots(orders, worlds, fleets, players, *, jihads=MappingProxyType({})) -> tuple[ProtectionShot, ...]:
    """Tirs du poids 14 sur les protections, calculés sur l'état d'avant ces tirs.

    Plusieurs flottes sur les protections d'un même monde tirent chacune à son tour, sur ce que les précédentes ont laissé
    (NBL-D168, NBL-D438). Une perte se partage par moitié entre VI et VP (NBL-D458). Un tir sur un monde sans VI ni VP
    est sans effet, motif `cible_vide` (NBL-D248).
    """
    orbits = Counter(fleets[o.subject].world for o in orders)
    if any(count > 1 for count in orbits.values()):
        return _concentrated_protection_shots(orders, worlds, fleets, players, jihads=jihads)
    shots = []
    for order in orders:
        fleet, world = _admissible(order, worlds, fleets, players)
        if fleet is None:
            shots.append(ProtectionShot(order, world.id, world.owner, 0, 0, IDLE_SHOOTER))
            continue
        if not (world.vi + world.vp):
            shots.append(ProtectionShot(order, world.id, world.owner, 0, 0, IDLE_TARGET))
            continue
        defence = _DEFENCE[players[world.owner].defence]
        # NBL-D63 : +4 en ATT seulement si les protections appartiennent à la cible du Jihad.
        shooter = _force(fleet, players[order.player], jihad_bonus(jihads, order.player, world.owner))
        vi, vp = _protection_losses(shooter, world.vi, world.vp, defence)
        shots.append(ProtectionShot(order, world.id, world.owner, vi, vp))
    return tuple(shots)


def _admissible(order, worlds, fleets, players):
    """NBL-D347, NBL-D348 : avec le joueur neutre parmi `players`, un monde neutre ou minier se vise aussi, et le tir
    d'une flotte vide est sans effet (la flotte rendue est alors `None`)."""
    fleet = fleets[order.subject]
    world = worlds[fleet.world]
    if (world.kind != "ordinaire"  # NBL-D440
            or world.owner not in players):
        raise ProtectionOutsideSlice("protections_non_admissibles_au_poids_14")
    if not (fleet.vc + fleet.vt):
        return None, world
    return fleet, world


def _concentrated_protection_shots(orders, worlds, fleets, players, *, jihads):
    """NBL-D168 : même contrôle par ordre que le tir seul, puis un calcul commun par monde visé."""
    groups = defaultdict(list)
    unable = set()
    for order in orders:
        fleet, world = _admissible(order, worlds, fleets, players)
        if fleet is None:
            unable.add(order.id)
            continue
        groups[world.id].append(order)
    parts = {}
    empty = set()
    for ident, group in groups.items():
        world = worlds[ident]
        if not (world.vi + world.vp):
            empty.add(ident)
            continue
        defence = _DEFENCE[players[world.owner].defence]
        bonus = {o.id: jihad_bonus(jihads, o.player, world.owner) for o in group}
        forces = tuple(_force(fleets[o.subject], players[o.player], bonus[o.id]) for o in group)
        if len(group) == 1:
            parts[group[0].id] = _protection_losses(forces[0], world.vi, world.vp, defence)
            continue
        vi, vp = _concentrated_protection_losses(forces, world.vi, world.vp, defence)
        # NBL-D438 : chaque tir à son tour, sur ce que les précédents ont laissé.
        whole = NavalForce(world.vi + world.vp, 0, 0, 0, defence, 1)
        hits = sorted(((o.subject, shot_loss(force, whole)) for o, force in zip(group, forces)),
                      key=lambda hit: number_order(hit[0]))
        taken, left = split_in_turn(vi + vp, tuple(hits)), (world.vi, world.vp)
        by_fleet = {o.subject: o for o in group}
        for ident, _ in hits:
            lost = _split_protection_loss(taken[ident], *left) if taken[ident] else (0, 0)
            left = (left[0] - lost[0], left[1] - lost[1])
            parts[by_fleet[ident].id] = lost
        continue
    return tuple(ProtectionShot(o, fleets[o.subject].world, worlds[fleets[o.subject].world].owner, 0, 0,
                                IDLE_SHOOTER if o.id in unable else IDLE_TARGET)
                 if o.id in unable or fleets[o.subject].world in empty else
                 ProtectionShot(o, fleets[o.subject].world, worlds[fleets[o.subject].world].owner, *parts[o.id])
                 for o in orders)
