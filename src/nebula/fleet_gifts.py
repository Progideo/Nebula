"""Poids 17 de R02, arbitre des cadeaux de flotte."""

from dataclasses import dataclass, field, replace
from types import MappingProxyType

from ._logistics_turn import ownership_cargo_overflow
from .coloniser import (
    Action, Event, Fleet, FrozenOrders, InvalidTurn, Outcome, Player, UnsupportedScenario,
    exclusive_conflicts, order_shape,
)
from .published_names import PublishedNames as PublishedNames, bind_published_names


FLEET_GIFT_RULE = "cadeau-flotte-r02/1"
FLEET_GIFT_WITH_OVERFLOW_RULE = "cadeau-flotte-r02/2"


@dataclass(frozen=True)
class FleetGiftResolution:
    """Résultat interne du poids 17. Ne pas le servir aux joueurs."""

    fleets: tuple[Fleet, ...]
    outcomes: tuple[Outcome, ...]
    events: tuple[Event, ...]
    version: str = field(default=FLEET_GIFT_RULE, init=False)


@dataclass(frozen=True)
class FleetGiftResolutionWithOverflow(FleetGiftResolution):
    version: str = field(default=FLEET_GIFT_WITH_OVERFLOW_RULE, init=False)


def resolve_fleet_gifts_v1(batch: FrozenOrders, phase_fleets: tuple[Fleet, ...],
                           players: tuple[Player, ...],
                           prior_names: tuple[PublishedNames, ...]) -> FleetGiftResolution:
    """Applique les cadeaux en refusant un dépassement du CAR du destinataire."""
    return _resolve_fleet_gifts(batch, phase_fleets, players, prior_names, lose_excess=False)


def resolve_fleet_gifts_v2(batch: FrozenOrders, phase_fleets: tuple[Fleet, ...],
                           players: tuple[Player, ...],
                           prior_names: tuple[PublishedNames, ...], people=MappingProxyType({})) -> FleetGiftResolution:
    """Applique les cadeaux selon D19, avec perte immédiate de l'excédent.

    `people` donne les populations à bord, {flotte: nombre}, qui partagent la place des MP (NBL-D341).
    """
    return _resolve_fleet_gifts(batch, phase_fleets, players, prior_names, lose_excess=True, people=people)


def _resolve_fleet_gifts(batch, phase_fleets, players, prior_names, *, lose_excess, people=MappingProxyType({})):
    # Les flottes et joueurs ont été contrôlés par l'arbitre. On lit l'état
    # du début du poids 17, après capture et piratage, sans cadeaux préappliqués.
    if (not isinstance(batch, FrozenOrders) or type(batch.turn) is not int or batch.turn < 1
            or type(batch.orders) is not tuple or not all(map(order_shape, batch.orders))
            or len({order.id for order in batch.orders}) != len(batch.orders)):
        raise InvalidTurn("lot_de_cadeaux_invalide")
    conflicts = exclusive_conflicts(batch.orders, by_author=lose_excess)  # NBL-D398 : version 2 seule.
    if conflicts:
        raise InvalidTurn("ordres_exclusifs", conflicts)

    participants = {player.id: player for player in players}
    ledger = bind_published_names(prior_names, participants.keys(), game=batch.game, turn=batch.turn)
    fleets = {fleet.id: fleet for fleet in phase_fleets}
    owners = {fleet.id: fleet.owner for fleet in phase_fleets}  # NBL-D398 : au début du poids 17, sans cadeaux en chaîne.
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
        elif fleet is None or owners[fleet.id] != order.player:
            reason = "flotte_non_possedee"
        else:
            lost = ownership_cargo_overflow(fleet, participants[order.target].car, people.get(fleet.id, 0),
                                            shared=bool(people))
            if lost and not lose_excess:
                raise UnsupportedScenario("cargaison_cadeau_hors_tranche")
            fleets[fleet.id] = replace(fleet, owner=order.target, peaceful=True, cargo_mp=fleet.cargo_mp - lost)
            events.append(Event("17", "cadeau_flotte", fleet.id, order.player, order.target))
            if lost:
                events.append(Event("17", "perte_mp_changement_proprietaire", fleet.id, order.target, amount=lost))
            reason = None
        outcomes.append(Outcome(order.id, order.player, "17", reason is None, reason))
    result_type = FleetGiftResolutionWithOverflow if lose_excess else FleetGiftResolution
    return result_type(tuple(fleets[key] for key in sorted(fleets)), tuple(outcomes), tuple(events))
