"""Tir direct sur les protections de l'orbite, sans dégâts de débordement."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from types import MappingProxyType

from ._combat_turn import (
    IDLE_SHOOTER, IDLE_TARGET, _DEFENCE, _force, attack_power, jihad_bonus, number_order, split_grouped_loss,
    split_in_turn,
)
from .duel import NavalForce, resolve_concentrated, resolve_exchange, shot_loss

if TYPE_CHECKING:
    from .coloniser import Order


# Valeur de `mixed` dans `complet/1` : pertes partagées par moitié (NBL-D458) au lieu de D12.
HALVES = "moities"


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


def _mixed_protection_losses(vi: int, vp: int, losses: int) -> tuple[int, int]:
    """R-J04 et D12. Épuiser l'écart, puis enlever des paires VP/VI."""
    excess = min(losses, abs(vi - vp))
    pairs, tie = divmod(losses - excess, 2)
    return pairs + (excess if vi > vp else 0), pairs + tie + (excess if vp > vi else 0)


def _halved_protection_losses(vi: int, vp: int, losses: int) -> tuple[int, int]:
    """NBL-D458 (`complet/1`, code d'origine ; remplace D12) : moitié sur les VI, moitié sur les VP, l'unité impaire sur
    les VP ; ce qu'un type ne peut pas perdre passe à l'autre."""
    from_vi = min(vi, losses // 2)
    from_vp = min(vp, losses - from_vi)
    return losses - from_vp, from_vp


def _protection_losses(shooter: NavalForce, vi: int, vp: int, defence: int, *,
                       mixed: bool = False) -> tuple[int, int]:
    total = vi + vp
    if not total:
        raise ProtectionOutsideSlice("protections_absentes_hors_tranche")
    # III.5.1 : les VI et VP ont les caractéristiques d'un VC, sans cargaison.
    protection = NavalForce(total, 0, 0, 0, defence, 1)
    loss = resolve_exchange(shooter, protection, a_fires=True, b_fires=False).at_b.vc_lost
    return _split_protection_loss(loss, vi, vp, mixed=mixed)


def _concentrated_protection_losses(shooters: tuple[NavalForce, ...], vi: int, vp: int, defence: int, *,
                                    mixed: bool = False, each: bool = False) -> tuple[int, int]:
    """Lot P8 (NBL-D168) : plusieurs tirs sur les protections d'un même monde, D11 puis D12.

    `each` (NBL-D383, `complet/1`) : chaque tir est arrondi à part."""
    total = vi + vp
    if not total:
        raise ProtectionOutsideSlice("protections_absentes_hors_tranche")
    loss = resolve_concentrated(shooters, NavalForce(total, 0, 0, 0, defence, 1), each=each)[1].vc_lost
    return _split_protection_loss(loss, vi, vp, mixed=mixed)


def _split_protection_loss(loss: int, vi: int, vp: int, *, mixed) -> tuple[int, int]:
    total = vi + vp
    if loss == total:
        return vi, vp
    if vi and vp:
        if not mixed:
            raise ProtectionOutsideSlice("repartition_protections_mixtes_hors_tranche")
        return (_halved_protection_losses if mixed == HALVES else _mixed_protection_losses)(vi, vp, loss)
    return (loss, 0) if vi else (0, loss)


def plan_protection_shots(orders, worlds, fleets, players, *, mixed: bool = False,
                          jihads=MappingProxyType({}), concentrated: bool = False,
                          idle: bool = False) -> tuple[ProtectionShot, ...]:
    """Tirs du poids 14 sur les protections, calculés sur l'état d'avant ces tirs.

    `concentrated` (lot P8, NBL-D168) : plusieurs flottes sur les protections d'un même monde additionnent leur
    puissance exacte (D11) ; la perte totale se répartit en VI et VP (D12 si `mixed`), puis entre les tireurs au
    prorata de leur puissance (NBL-D60), VI et VP séparément (NBL-D147). Sans lui, le cas est refusé.

    `idle` (lot Q, bloc D, Q23, NBL-D248) : un tir sur un monde qui n'a plus aucun VI ni VP au poids 14 (retirés ou
    détruits avant le tir) est sans effet, motif `cible_vide`, au lieu de `protections_absentes_hors_tranche`.
    """
    if mixed and None in players:
        mixed = HALVES
    orbits = Counter(fleets[o.subject].world for o in orders)
    if any(count > 1 for count in orbits.values()) and not concentrated:
        raise ProtectionOutsideSlice("tirs_concentres_protections_hors_tranche")
    if concentrated and any(count > 1 for count in orbits.values()):
        return _concentrated_protection_shots(orders, worlds, fleets, players, mixed=mixed, jihads=jihads, idle=idle)
    shots = []
    for order in orders:
        fleet, world = _admissible(order, worlds, fleets, players)
        if fleet is None:
            shots.append(ProtectionShot(order, world.id, world.owner, 0, 0, IDLE_SHOOTER))
            continue
        if idle and not (world.vi + world.vp):
            shots.append(ProtectionShot(order, world.id, world.owner, 0, 0, IDLE_TARGET))
            continue
        defence = _DEFENCE[players[world.owner].defence]
        # NBL-D63 : +4 en ATT seulement si les protections appartiennent à la cible du Jihad.
        shooter = _force(fleet, players[order.player], jihad_bonus(jihads, order.player, world.owner))
        vi, vp = _protection_losses(shooter, world.vi, world.vp, defence, mixed=mixed)
        shots.append(ProtectionShot(order, world.id, world.owner, vi, vp))
    return tuple(shots)


def _admissible(order, worlds, fleets, players):
    """NBL-D347, NBL-D348 : avec le joueur neutre parmi `players`, un monde neutre ou minier se vise aussi, et le tir
    d'une flotte vide est sans effet (la flotte rendue est alors `None`)."""
    fleet = fleets[order.subject]
    world = worlds[fleet.world]
    complete = None in players
    if (world.kind != "ordinaire" or world.mining_capacity and not complete
            or world.owner == order.player and not complete  # NBL-D440
            or world.owner not in players):
        raise ProtectionOutsideSlice("protections_non_admissibles_au_poids_14")
    if not (fleet.vc + fleet.vt):
        if complete:
            return None, world
        raise ProtectionOutsideSlice("tir_protections_flotte_vide_hors_tranche")
    return fleet, world


def _concentrated_protection_shots(orders, worlds, fleets, players, *, mixed, jihads, idle=False):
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
        if idle and not (world.vi + world.vp):
            empty.add(ident)
            continue
        defence = _DEFENCE[players[world.owner].defence]
        bonus = {o.id: jihad_bonus(jihads, o.player, world.owner) for o in group}
        forces = tuple(_force(fleets[o.subject], players[o.player], bonus[o.id]) for o in group)
        if len(group) == 1:
            parts[group[0].id] = _protection_losses(forces[0], world.vi, world.vp, defence, mixed=mixed)
            continue
        vi, vp = _concentrated_protection_losses(forces, world.vi, world.vp, defence, mixed=mixed,
                                                 each=None in players)
        if None in players:
            # NBL-D438 : chaque tir à son tour, sur ce que les précédents ont laissé.
            whole = NavalForce(world.vi + world.vp, 0, 0, 0, defence, 1)
            hits = sorted(((o.subject, shot_loss(force, whole)) for o, force in zip(group, forces)),
                          key=lambda hit: number_order(hit[0]))
            taken, left = split_in_turn(vi + vp, tuple(hits)), (world.vi, world.vp)
            by_fleet = {o.subject: o for o in group}
            for ident, _ in hits:
                lost = _split_protection_loss(taken[ident], *left, mixed=mixed) if taken[ident] else (0, 0)
                left = (left[0] - lost[0], left[1] - lost[1])
                parts[by_fleet[ident].id] = lost
            continue
        powers = tuple((o.subject, attack_power(fleets[o.subject], players[o.player], bonus[o.id])) for o in group)
        vi_shares, vp_shares = split_grouped_loss(vi, powers), split_grouped_loss(vp, powers)
        for o in group:
            parts[o.id] = (vi_shares[o.subject], vp_shares[o.subject])
    return tuple(ProtectionShot(o, fleets[o.subject].world, worlds[fleets[o.subject].world].owner, 0, 0,
                                IDLE_SHOOTER if o.id in unable else IDLE_TARGET)
                 if o.id in unable or fleets[o.subject].world in empty else
                 ProtectionShot(o, fleets[o.subject].world, worlds[fleets[o.subject].world].owner, *parts[o.id])
                 for o in orders)
