"""Rappels avant envoi, calculés sur le dernier rapport individuel."""

from dataclasses import dataclass

from .coloniser import (
    ALL_RESEARCH_ACTIONS, BUILD_ACTIONS, EMIGRATIONS, FLEET_BUILD_TYPES, MOVEMENTS, MP_ACTIONS,
    POPULATION_CARGO_ACTIONS, POSTURES, PROTECTION_FIRES, VESSEL_TRANSFERS, WORLD_FIRE_ACTIONS, Action, Order,
)
from .knowledge import ActiveIndustryMineDetails, ActiveMevaMineDetails, Knowledge


_FLEET_SUBJECTS = (MOVEMENTS | MP_ACTIONS | POPULATION_CARGO_ACTIONS | frozenset(POSTURES) | PROTECTION_FIRES | WORLD_FIRE_ACTIONS | {
    Action.PROBE_VC, Action.FIRE, Action.CONDITIONAL_FIRE,
    Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.BUILD_BOMB, Action.GIFT_FLEET,
    Action.UNLOAD_PC,  # Lot Q, bloc F (Q40) : proposé par le brouillon.
})
_PRODUCTION = BUILD_ACTIONS | frozenset(ALL_RESEARCH_ACTIONS) | {
    Action.BUILD_INDUSTRY, Action.RAISE_POPULATION_CAP, Action.EMIGRATE_ROBOTS, Action.SPY,
} | EMIGRATIONS


@dataclass(frozen=True)
class Reminder:
    kind: str  # « flotte » ou « monde ».
    subject: str
    world: str  # Où aller sur la carte.
    text: str

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.subject}"


def send_reminders(view: Knowledge, orders: tuple[Order, ...]) -> tuple[str, ...]:
    return tuple(item.text for item in reminders_of(view, orders))


def reminders_of(view: Knowledge, orders: tuple[Order, ...]) -> tuple[Reminder, ...]:
    """Un identifiant de monde ou de destinataire n'est pas un identifiant de flotte."""
    fleets = set()
    producing = set()
    for order in orders:
        if order.action in _PRODUCTION:
            producing.add(order.subject)
        if order.action in _FLEET_SUBJECTS:
            fleets.add(order.subject)
        elif order.action in FLEET_BUILD_TYPES:
            fleets.add(order.target)
        elif order.action in VESSEL_TRANSFERS:
            transfer = VESSEL_TRANSFERS[order.action]
            if not transfer.source_world:
                fleets.add(order.subject)
            if not transfer.destination_world and not transfer.same_fleet:
                fleets.add(order.target)

    reminders = [Reminder("flotte", fleet.id, fleet.world, f"Flotte {fleet.id} sans ordre.")
                 for fleet in sorted(view.own_fleets, key=lambda f: f.id) if fleet.id not in fleets]
    for world in sorted(view.worlds, key=lambda w: w.id):
        details = world.details
        if (world.seen_turn != view.turn or details is None or details.owner != view.player
                or world.id in producing):
            continue
        active = isinstance(details, (ActiveIndustryMineDetails, ActiveMevaMineDetails))
        known_capacity = (details.active if active
                          else min(details.industries, details.population, details.mp))
        if known_capacity > 0:
            reminders.append(Reminder("monde", world.id, world.id, f"Monde {world.id} : industries sans ordre de production."))
    return tuple(reminders)
