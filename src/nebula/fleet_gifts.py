"""Poids 17 de R02, primitive d'arbitrage non raccordée aux parties."""

from dataclasses import dataclass, field, replace

from .coloniser import (
    Action, Event, Fleet, FrozenOrders, InvalidTurn, Outcome, Player, UnsupportedScenario,
    exclusive_conflicts, order_shape,
)
from .published_names import PublishedNames as PublishedNames, bind_published_names


FLEET_GIFT_RULE = "cadeau-flotte-r02/1"


@dataclass(frozen=True)
class FleetGiftResolution:
    """Résultat interne du poids 17. Ne pas le servir aux joueurs."""

    fleets: tuple[Fleet, ...]
    outcomes: tuple[Outcome, ...]
    events: tuple[Event, ...]
    version: str = field(default=FLEET_GIFT_RULE, init=False)


def resolve_fleet_gifts_v1(batch: FrozenOrders, phase_fleets: tuple[Fleet, ...],
                           players: tuple[Player, ...],
                           prior_names: tuple[PublishedNames, ...]) -> FleetGiftResolution:
    """Applique les cadeaux de flotte dans un lot complet, sans autre effet.

    Flottes et joueurs ont déjà été contrôlés par l'arbitre. Les flottes sont
    celles du début du poids 17, après les captures et sans cadeaux appliqués.
    """
    if (not isinstance(batch, FrozenOrders) or type(batch.turn) is not int or batch.turn < 1
            or type(batch.orders) is not tuple or not all(map(order_shape, batch.orders))
            or len({order.id for order in batch.orders}) != len(batch.orders)):
        raise InvalidTurn("lot_de_cadeaux_invalide")
    conflicts = exclusive_conflicts(batch.orders)
    if conflicts:
        raise InvalidTurn("ordres_exclusifs", conflicts)

    participants = {player.id: player for player in players}
    ledger = bind_published_names(prior_names, participants.keys(), game=batch.game, turn=batch.turn)
    fleets = {fleet.id: fleet for fleet in phase_fleets}
    outcomes, events = [], []
    for order in sorted(batch.orders, key=lambda o: o.id):
        if order.action is not Action.GIFT_FLEET:
            continue
        if (order.player not in participants or type(order.target) is not str
                or not order.target.strip() or order.amount is not None):
            raise InvalidTurn("ordre_de_cadeau_invalide")
        permitted = ledger[order.player].permits_reference(order.target, game=batch.game,
                                                           turn=batch.turn, player=order.player)
        fleet = fleets.get(order.subject)
        if not permitted:
            reason = "destinataire_non_autorise"
        elif fleet is None or fleet.owner != order.player:
            reason = "flotte_non_possedee"
        else:
            capacity = fleet.vc + fleet.vt * participants[order.target].car
            if fleet.cargo_mp > capacity:
                raise UnsupportedScenario("cargaison_cadeau_hors_tranche")
            fleets[fleet.id] = replace(fleet, owner=order.target, peaceful=True)
            events.append(Event("17", "cadeau_flotte", fleet.id, order.player, order.target))
            reason = None
        outcomes.append(Outcome(order.id, order.player, "17", reason is None, reason))
    return FleetGiftResolution(tuple(fleets[key] for key in sorted(fleets)), tuple(outcomes), tuple(events))
