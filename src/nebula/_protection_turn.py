"""Tir direct sur les protections de l'orbite, sans dégâts de débordement."""

from collections import Counter
from dataclasses import dataclass
from typing import TYPE_CHECKING

from types import MappingProxyType

from ._combat_turn import _DEFENCE, _force, jihad_bonus
from .duel import NavalForce, resolve_exchange

if TYPE_CHECKING:
    from .coloniser import Order


class ProtectionOutsideSlice(ValueError):
    """Le tir nécessite un état ou une répartition non qualifiés."""


@dataclass(frozen=True)
class ProtectionShot:
    order: "Order"
    world: str
    defender: str
    vi_lost: int
    vp_lost: int


def _mixed_protection_losses(vi: int, vp: int, losses: int) -> tuple[int, int]:
    """R-J04 et D12. Épuiser l'écart, puis enlever des paires VP/VI."""
    excess = min(losses, abs(vi - vp))
    pairs, tie = divmod(losses - excess, 2)
    return pairs + (excess if vi > vp else 0), pairs + tie + (excess if vp > vi else 0)


def _protection_losses(shooter: NavalForce, vi: int, vp: int, defence: int, *,
                       mixed: bool = False) -> tuple[int, int]:
    total = vi + vp
    if not total:
        raise ProtectionOutsideSlice("protections_absentes_hors_tranche")
    # III.5.1 : les VI et VP ont les caractéristiques d'un VC, sans cargaison.
    protection = NavalForce(total, 0, 0, 0, defence, 1)
    loss = resolve_exchange(shooter, protection, a_fires=True, b_fires=False).at_b.vc_lost
    if loss == total:
        return vi, vp
    if vi and vp:
        if not mixed:
            raise ProtectionOutsideSlice("repartition_protections_mixtes_hors_tranche")
        return _mixed_protection_losses(vi, vp, loss)
    return (loss, 0) if vi else (0, loss)


def plan_protection_shots(orders, worlds, fleets, players, *, mixed: bool = False,
                          jihads=MappingProxyType({})) -> tuple[ProtectionShot, ...]:
    orbits = Counter(fleets[o.subject].world for o in orders)
    if any(count > 1 for count in orbits.values()):
        raise ProtectionOutsideSlice("tirs_concentres_protections_hors_tranche")
    shots = []
    for order in orders:
        fleet = fleets[order.subject]
        world = worlds[fleet.world]
        if (world.kind != "ordinaire" or world.mining_capacity or world.owner in (None, order.player)):
            raise ProtectionOutsideSlice("protections_non_admissibles_au_poids_14")
        if not (fleet.vc + fleet.vt):
            raise ProtectionOutsideSlice("tir_protections_flotte_vide_hors_tranche")
        defence = _DEFENCE[players[world.owner].defence]
        # NBL-D63 : +4 en ATT seulement si les protections appartiennent à la cible du Jihad.
        shooter = _force(fleet, players[order.player], jihad_bonus(jihads, order.player, world.owner))
        vi, vp = _protection_losses(shooter, world.vi, world.vp, defence, mixed=mixed)
        shots.append(ProtectionShot(order, world.id, world.owner, vi, vp))
    return tuple(shots)
