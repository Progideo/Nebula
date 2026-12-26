"""Planifie les transferts de MP sur une seule phase, sans modifier l'instantané."""

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from typing import Optional, TYPE_CHECKING

from ._combat_turn import split_mixed_loss

if TYPE_CHECKING:
    from .coloniser import Fleet, Order, Player, World


class LogisticsOutsideSlice(ValueError):
    """La tranche ne fixe aucun partage ni traitement d'une quantité excessive."""


@dataclass(frozen=True)
class MpTransfer:
    order: "Order"
    world: str
    amount: int
    refusal: Optional[str] = None


def ownership_cargo_overflow(fleet: "Fleet", recipient_car: int, people: int = 0, *,
                             shared: bool = False) -> int:
    """MP excédentaires pour les VC, VT et le CAR du nouveau propriétaire, à côté de `people` populations à bord.

    `shared` (NBL-D464, `complet/1`) : les MP ne perdent que leur part de l'excédent, au prorata."""
    if shared:
        excess = max(0, fleet.cargo_mp + people - (fleet.vc + fleet.vt * recipient_car))
        return split_mixed_loss(excess, (fleet.cargo_mp, people))[0] if excess else 0
    return min(fleet.cargo_mp, max(0, fleet.cargo_mp + people - (fleet.vc + fleet.vt * recipient_car)))


def repeated_logistics(orders: tuple["Order", ...]) -> tuple[tuple[str, ...], ...]:
    by_phase_and_fleet = defaultdict(list)
    for order in orders:
        by_phase_and_fleet[order.action, order.subject].append(order.id)
    return tuple(sorted(tuple(sorted(ids)) for ids in by_phase_and_fleet.values() if len(ids) > 1))


def plan_mp(orders: tuple["Order", ...], worlds: dict[str, "World"], fleets: dict[str, "Fleet"],
            players: dict[str, "Player"], *, loading: bool,
            loading_grants: Optional[frozenset[tuple[str, str]]] = None,
            allocate=None, occupied=None, partial=False) -> tuple[MpTransfer, ...]:
    """Stocks et capacité sont lus avant toute exécution de cette phase.

    `occupied` : place déjà prise par d'autres cargaisons, par flotte (lot C1 : non-convertis
    transportés, NBL-D109) ; `None` dans les autres profils. `partial` (`complet/1`, NBL-D376) : un déchargement
    prend ce qui reste à bord, et un chargement ce que permettent la place et le stock (NBL-D443).
    """
    plans = []
    total_loads = Counter()
    for order in orders:
        fleet = fleets[order.subject]
        world = worlds[fleet.world]
        if (loading and world.owner != order.player
                and (loading_grants is None or (world.owner, order.player) not in loading_grants)):
            refusal = "possession_requise" if loading_grants is None else "autorisation_chargement_mp_requise"
            plans.append(MpTransfer(order, world.id, 0, refusal))
            continue
        if loading:
            free = fleet.vc + fleet.vt * players[order.player].car - fleet.cargo_mp
            if occupied is not None:
                free -= occupied.get(fleet.id, 0)
            available = free if allocate is not None else min(world.mp, free)
        else:
            available = fleet.cargo_mp
        if available < 0:
            raise LogisticsOutsideSlice("capacite_logistique_hors_tranche")
        amount = available if order.amount is None else order.amount
        if partial:
            amount = min(amount, available)
        if amount > available:
            raise LogisticsOutsideSlice("quantite_chargement_mp_hors_tranche" if loading
                                        else "quantite_dechargement_mp_hors_tranche")
        if loading:
            total_loads[world.id] += amount
        refusal = None if amount else ("aucune_mp_chargeable" if loading else "aucune_mp_a_decharger")
        plans.append(MpTransfer(order, world.id, amount, refusal))
    shortages = {ident for ident, total in total_loads.items() if total > worlds[ident].mp}
    if shortages:
        if allocate is None:
            raise LogisticsOutsideSlice("conflit_chargement_mp_hors_tranche")
        grants = _share_mp(plans, worlds, shortages, allocate)
        plans = [replace(plan, amount=grants[plan.order.subject],
                         refusal=None if grants[plan.order.subject] else "aucune_mp_chargeable")
                 if plan.order.subject in grants else plan for plan in plans]
    return tuple(plans)


def _share_mp(plans, worlds, shortages, allocate):
    requests = defaultdict(lambda: defaultdict(dict))
    for plan in plans:
        if plan.amount and plan.world in shortages:
            requests[plan.world][plan.order.player][plan.order.subject] = plan.amount

    grants = {}
    for world, by_player in sorted(requests.items()):
        totals = {player: sum(fleets.values()) for player, fleets in by_player.items()}
        shares = allocate("chargements_mp_joueurs", world, worlds[world].mp, totals)
        for player, fleets in sorted(by_player.items()):
            if shares[player] == totals[player]:
                grants.update(fleets)
            else:
                grants.update(allocate(f"chargements_mp_flottes/{player}", world, shares[player], fleets))
    return grants
