"""Retraits et livraisons ordinaires des vaisseaux au poids 11 (R02 V.4)."""

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from typing import Mapping, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .coloniser import Action, Fleet, Order, Player, World


class TransferOutsideSlice(ValueError):
    pass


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


def plan_vessel_transfers(orders: tuple["Order", ...], catalogue: Mapping["Action", VesselTransfer],
                          worlds: dict[str, "World"], fleets: dict[str, "Fleet"], players: dict[str, "Player"], *,
                          refuse_neutral: bool = False, overflow: bool = False):
    """Seuls les stocks du début du poids 11 peuvent être réservés.

    Les types, l'orbite et l'existence des deux extrémités sont déjà contrôlés.
    La possession du monde source, elle, peut avoir changé au poids 5. `refuse_neutral` (NBL-D351) : des vaisseaux
    versés aux protections d'un monde neutre rendent l'ordre sans effet, avec un motif, au lieu de lever.
    `overflow` (NBL-D376) : la cargaison peut dépasser la place restante, l'appelant retire l'excédent.
    """
    original = {True: worlds, False: fleets}
    withdrawals, deliveries = defaultdict(Counter), defaultdict(Counter)
    local_vt = Counter()
    merchant_sources = set()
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
        if getattr(source, rule.source_ship) < order.amount:
            attempts.append(TransferAttempt(order, target, f"{rule.source_ship}_insuffisants"))
            continue
        if rule.destination_world and worlds[target].owner is None:
            if refuse_neutral:
                attempts.append(TransferAttempt(order, target, "possession_requise"))
                continue
            raise TransferOutsideSlice("protection_de_monde_neutre_hors_tranche")

        withdrawals[(rule.source_world, source.id)][rule.source_ship] += order.amount
        deliveries[(rule.destination_world, target)][rule.destination_ship] += order.amount
        if rule.same_fleet:
            local_vt[source.id] += order.amount
        # Les mondes et les flottes peuvent porter le même identifiant.
        # Ce registre ne concerne que la capacité des flottes donneuses.
        if rule.merchant_only and not rule.source_world:
            merchant_sources.add(source.id)
        attempts.append(TransferAttempt(order, target))

    # Le registre réel n'est pas modifié, même si une autre source est hors tranche.
    after = {True: dict(worlds), False: dict(fleets)}
    for (is_world, ident), quantities in sorted(withdrawals.items()):
        source = after[is_world][ident]
        remainder = {ship: getattr(source, ship) - amount for ship, amount in quantities.items()}
        if min(remainder.values()) < 0:
            raise TransferOutsideSlice("conflit_de_ressource_transfert" if is_world
                                       else "conflit_de_ressource_transfert_flotte")
        if not is_world:
            vc, vt = remainder.get("vc", source.vc), remainder.get("vt", source.vt)
            # Une transformation marchande utilise le CAR réel des coques
            # que le donneur conserve. Seuls les VT transformés sur place
            # contribuent immédiatement, pas les livraisons entre flottes.
            capacity = (vc + (vt + local_vt[ident]) * players[source.owner].car
                        if ident in merchant_sources else vc + vt)
            if not overflow and source.cargo_mp > capacity:
                raise TransferOutsideSlice("cargaison_transfert_hors_tranche")
        after[is_world][ident] = replace(source, **remainder)
    for (is_world, ident), quantities in sorted(deliveries.items()):
        destination = after[is_world][ident]
        after[is_world][ident] = replace(destination, **{
            ship: getattr(destination, ship) + amount for ship, amount in quantities.items()
        })
    return after[True], after[False], tuple(attempts)
