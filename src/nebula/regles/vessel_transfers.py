"""Retraits et livraisons ordinaires des vaisseaux au poids 11 (R02 V.4)."""

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from typing import Mapping, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .orders import Action, Order
    from .state import Fleet, World


@dataclass(frozen=True)
class VesselTransfer:
    source_world: bool
    source_ship: str
    destination_world: bool
    destination_ship: str
    same_fleet: bool = False
    merchant_only: bool = False

    @property
    def event(self) -> str:
        old = self.source_ship
        new = self.destination_ship
        return f"transfert_{old}" if old == new else f"transfert_{old}_{new}"


@dataclass(frozen=True)
class TransferAttempt:
    order: "Order"
    destination: str
    reason: Optional[str] = None
    amount: int = 0


def plan_vessel_transfers(orders: tuple["Order", ...], catalogue: Mapping["Action", VesselTransfer],
                          worlds: dict[str, "World"], fleets: dict[str, "Fleet"]):
    """Seuls les stocks du début du poids 11 peuvent être réservés.

    Les types, l'orbite et l'existence des deux extrémités sont déjà contrôlés.
    La possession du monde source, elle, peut avoir changé au poids 5. `accept_neutral` (NBL-D392) : des vaisseaux
    se versent aussi aux protections d'un monde neutre, qui reste neutre, au lieu de lever.
    `overflow` (NBL-D376) : la cargaison peut dépasser la place restante, l'appelant retire l'excédent. Aussi, NBL-D443 :
    chaque ordre prend au plus ce que les précédents ont laissé (`amount` de sa tentative).
    """
    original = {True: worlds, False: fleets}
    withdrawals, deliveries = defaultdict(Counter), defaultdict(Counter)
    attempts = []
    for order in orders:
        rule = catalogue.get(order.action)
        if rule is None:
            continue
        source = original[rule.source_world][order.subject]
        orbit = source.id if rule.source_world else source.world
        target = orbit if rule.destination_world else (source.id if rule.same_fleet else order.target)

        if source.owner != order.player:
            attempts.append(TransferAttempt(order, target, "possession_requise"))
            continue
        amount = order.amount
        left = getattr(source, rule.source_ship) - withdrawals[(rule.source_world, source.id)][rule.source_ship]
        amount = min(amount, left)
        if not amount or getattr(source, rule.source_ship) < amount:
            attempts.append(TransferAttempt(order, target, f"{rule.source_ship}_insuffisants"))
            continue

        withdrawals[(rule.source_world, source.id)][rule.source_ship] += amount
        deliveries[(rule.destination_world, target)][rule.destination_ship] += amount
        attempts.append(TransferAttempt(order, target, amount=amount))

    # Le registre réel n'est pas modifié, même si une autre source est hors tranche.
    after = {True: dict(worlds), False: dict(fleets)}
    for (is_world, ident), quantities in sorted(withdrawals.items()):
        source = after[is_world][ident]
        after[is_world][ident] = replace(source, **{
            ship: getattr(source, ship) - amount for ship, amount in quantities.items()
        })
    for (is_world, ident), quantities in sorted(deliveries.items()):
        destination = after[is_world][ident]
        after[is_world][ident] = replace(destination, **{
            ship: getattr(destination, ship) + amount for ship, amount in quantities.items()
        })
    return after[True], after[False], tuple(attempts)
