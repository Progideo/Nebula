"""Les ordres qu’un formulaire propose pour un monde et les flottes qui y sont, d’après le seul rapport publié."""

from dataclasses import dataclass
from typing import Optional

from nebula.regles.orders import (
    BATTERY_FLEET_FIRES, BATTERY_POPULATION_FIRES, CONVERT_EMIGRATIONS, DIRECTIONAL_DECLARATIONS,
    FLEET_TRANSFER_TYPES, POSTURES, PROTECTION_FIRES, SPY_CATEGORIES, WORLD_FIRE_ACTIONS, WORLD_PROBES, Action,
    Profile, action_supported,
)
from nebula.regles.published_names import PublishedNames
from .draft_route import graph_of, initial_steps
from .drafts import DraftUnavailable
from .knowledge import Knowledge, merchant_is_published
from .known_fleets import carried_converts, carried_people, carried_population, carried_robots, carries_bomb
from .known_worlds import CONVERTED_DETAILS, BlackHoleIntel, MevaWorldDetails, lowest_population, robotized
from .order_families import (
    DRAFT_RESEARCH, FLEET_TO_WORLD, ROBOT_ORDERS, WORLD_DEVELOPMENT, WORLD_TO_FLEET, WORLD_TO_MERCHANT_FLEET,
    ForeignFleet,
)


MEVA_DRAFT_EFFECTS = ("P", "CM")
MEVA_PLACES = 8
BOMB_COST = 25  # VC (R02 § VII.1.4 p. 39).


@dataclass(frozen=True)
class OrderChoice:
    action: Action
    subject: str
    targets: tuple[str, ...] = ()
    neutral_targets: tuple[str, ...] = ()
    conditional_loading: bool = False
    vacant_world: bool = False  # Débarquer sur ce monde neutre et vide le prend (NBL-D125).


def published_recipients(view: Knowledge, names: Optional[PublishedNames],
                         profile: Optional[Profile] = None) -> tuple[str, ...]:
    if names is None:
        if profile is not None:
            # Sans rubrique des noms officiels : les joueurs déjà rencontrés (NBL-D62, NBL-D120).
            return tuple(sorted(set(view.encounters) - {view.player}))
        return ()
    if (type(names) is not PublishedNames
            or (names.game, names.player, names.turn) != (view.game, view.player, view.turn)
            or type(names.names) is not tuple or any(type(name) is not str or not name for name in names.names)):
        raise DraftUnavailable()
    return tuple(sorted(set(names.names) - {view.player}))


def meva_places(view: Knowledge, world: str) -> Optional[int]:
    """Places restantes `max(0, 8 − E)` (NBL-D31) d'après le seul indicateur du dernier rapport."""
    intel = next((item for item in view.worlds if item.id == world), None)
    if intel is None or intel.seen_turn != view.turn or not isinstance(intel.details, MevaWorldDetails):
        return None
    return max(0, MEVA_PLACES - intel.details.meva_count)


def choices(view: Knowledge, world: Optional[str], profile: Profile, *,
            foreign_fleets: tuple[ForeignFleet, ...] = (), recipients: tuple[str, ...] = (),
            own_role: Optional[str] = None) -> tuple[OrderChoice, ...]:
    """Ordres à proposer pour un monde, dans l'ordre d'affichage ; sans monde, les ordres généraux.

    Un ordre proposé peut encore être refusé : le contrôle du lot décide. `own_role` : classe du joueur, si elle est
    connue ; elle ouvre les ordres d'une seule classe. `recipients` : joueurs dont il connaît le nom.
    """
    if world is None:
        found = general_orders(view, recipients, own_role)
    elif all(item.id != world for item in view.worlds):
        return ()
    else:
        place = Place(view, world, foreign_fleets, recipients, own_role)
        steps = STEPS if not isinstance(place.intel, BlackHoleIntel) else BLACK_HOLE_STEPS
        found = (choice for step in steps for choice in step(place))
    return tuple(choice for choice in found if action_supported(profile, choice.action))


class Place:
    """Un monde de la carte, les flottes qui y sont, et ce que le joueur en sait."""

    def __init__(self, view, world, foreign_fleets, recipients, own_role):
        me = view.player
        self.view, self.world, self.recipients, self.role = view, world, recipients, own_role
        self.intel = next(item for item in view.worlds if item.id == world)
        # Un monde qui n'est pas vu ce tour n'a pas de détails à jour.
        self.details = self.intel.details if self.intel.seen_turn == view.turn else None
        self.neighbours = tuple(sorted(set(self.intel.links) & {item.id for item in view.worlds}))
        self.owned = self.details is not None and self.details.owner == me
        self.foreign = self.details is not None and self.details.owner not in (None, me)
        self.neutral_world = self.details is not None and self.details.owner is None
        self.robots = robotized(self.details)
        self.fleets = tuple(sorted((f for f in view.own_fleets if f.world == world), key=lambda fleet: fleet.id))
        self.merchant = bool(self.fleets) and merchant_is_published(view)

        others = {f.id: f.owner for f in foreign_fleets if f.world == world and f.owner != me}
        self.others = tuple(sorted(others))
        self.neutral = tuple(ident for ident in self.others if others[ident] is None)
        # Toute flotte présente peut recevoir des vaisseaux : celles du joueur, celles des autres, puis les neutres.
        self.hosts = (*(f.id for f in self.fleets), *(i for i in self.others if i not in self.neutral), *self.neutral)

    def of_world(self, action, targets=()):
        return OrderChoice(action, self.world, targets, tuple(t for t in targets if t in self.neutral))

    def of_fleets(self, action, targets=(), *, only=lambda fleet: True, **conditions):
        """L'ordre, pour chaque flotte du joueur qui remplit la condition `only`."""
        return [OrderChoice(action, fleet.id, targets, **conditions) for fleet in self.fleets if only(fleet)]


def general_orders(view, recipients, own_role):
    if recipients:
        yield from (OrderChoice(action, view.player, recipients) for action in Action
                    if action in DIRECTIONAL_DECLARATIONS)
    met = tuple(sorted(set(view.encounters) - {view.player}))
    if met and own_role == "missionnaire":  # Le Jihad ne vise qu'un joueur rencontré (NBL-D62).
        yield OrderChoice(Action.DECLARE_JIHAD, view.player, met)
    yield OrderChoice(Action.SUPPRESS_AMBUSHES, view.player)


def departures(place):
    if not place.owned or not place.neighbours:
        return
    yield OrderChoice(Action.EMIGRATE_ROBOTS if place.robots else Action.EMIGRATE, place.world, place.neighbours)
    for action, ship in WORLD_PROBES.items():
        if getattr(place.details, ship):
            yield OrderChoice(action, place.world, place.neighbours)
    if not place.robots:
        converts = isinstance(place.details, CONVERTED_DETAILS)
        yield from (OrderChoice(action, place.world, place.neighbours) for action in sorted(CONVERT_EMIGRATIONS)
                    if converts or action is Action.EMIGRATE_POPULATIONS)


def ambush_ban(place):
    yield place.of_world(Action.SUPPRESS_AMBUSH)


def moves(place):
    if place.neighbours:
        yield from place.of_fleets(Action.MOVE, place.neighbours)
    if place.view.dep >= 2 and place.fleets and initial_steps(graph_of(place.view), place.world):
        yield from place.of_fleets(Action.ROUTE)


def protections(place):
    yield place.of_world(Action.VP_TO_VI)  # Même sur un monde qu'on espère seulement prendre.


def production(place):
    if not place.owned:
        return
    for action in (Action.BUILD_VC, Action.BUILD_VT):
        if place.hosts:
            yield place.of_world(action, place.hosts)
    yield from (place.of_world(action) for action in (Action.BUILD_VI, Action.BUILD_VP, *DRAFT_RESEARCH,
                                                      *WORLD_DEVELOPMENT))
    yield OrderChoice(Action.SPY, place.world, SPY_CATEGORIES)


def production_if_taken(place):
    """Un monde neutre pris au poids 5 sert dès les poids 6 et 7 (NBL-D507), même vu pour la dernière fois plus tôt."""
    known = getattr(place.intel, "details", None)
    if known is not None and known.owner is None:
        if known.industries:
            yield place.of_world(Action.BUILD_INDUSTRY)
        if known.vi:
            yield place.of_world(Action.CONVERT_VI_TO_INDUSTRY)


def battery_fires(place):
    if not (place.owned or place.neutral_world and (place.details.vi or place.details.vp)):
        return
    if place.others:
        yield from (place.of_world(action, place.others) for action in BATTERY_FLEET_FIRES)
    if not place.robots:  # Les convertis, et leur Foi à surveiller, ne se visent que s'il y en a.
        converts = isinstance(place.details, CONVERTED_DETAILS)
        yield from (place.of_world(action) for action in sorted(BATTERY_POPULATION_FIRES)
                    if converts or action is Action.FIRE_VP_NONCONVERTS)


def robot_production(place):
    if not place.owned or place.role != "robotron":
        return
    if not place.robots:
        yield place.of_world(Action.BUILD_ROBOTS)  # Ils attaqueront la population (NBL-D389).
        return
    for action in ROBOT_ORDERS:
        if action is not Action.ROBOTS_TO_VC:
            yield place.of_world(action)
        elif place.hosts:
            yield place.of_world(action, place.hosts)


def gifts(place):
    if not place.recipients:
        return
    yield OrderChoice(Action.GIFT_WORLD, place.world, place.recipients)
    yield from place.of_fleets(Action.GIFT_FLEET, place.recipients)
    if place.fleets:  # Une flotte prise ou piratée ce tour peut être offerte aussitôt (NBL-D398).
        yield from (OrderChoice(Action.GIFT_FLEET, ident, place.recipients) for ident in place.others)


def merchant_fleets(place):
    if not place.merchant:
        return
    yield from place.of_fleets(Action.CONVERT_VC_TO_VT)
    if len(place.hosts) > 1:
        for fleet in place.fleets:
            hosts = tuple(ident for ident in place.hosts if ident != fleet.id)
            yield OrderChoice(Action.CONVERT_VC_TO_VT_ON_FLEET, fleet.id, hosts, place.neutral)


def probes_and_meva(place):
    if place.neighbours:
        yield from place.of_fleets(Action.PROBE_VC, place.neighbours, only=lambda fleet: fleet.vc)
    if place.role == "explorateur":
        yield from place.of_fleets(Action.MEVA, MEVA_DRAFT_EFFECTS, only=lambda fleet: fleet.vc)


def merchant_worlds(place):
    if place.merchant and not place.foreign:  # Un monde neutre peut être pris au poids 5.
        yield from (place.of_world(action, place.hosts) for action in WORLD_TO_MERCHANT_FLEET)


def world_acts(place):
    yield place.of_world(Action.NAME_WORLD)
    yield place.of_world(Action.PLUNDER_WORLD)


def robots_and_bombs(place):
    seen = place.details is not None
    if place.role == "robotron" and seen:
        yield from place.of_fleets(Action.ROBOT_ATTACK, only=lambda fleet: fleet.vc)
    yield from place.of_fleets(Action.BUILD_BOMB, only=lambda fleet: fleet.vc >= BOMB_COST and not carries_bomb(fleet))
    if seen:
        yield from place.of_fleets(Action.DROP_BOMB, only=carries_bomb)


def world_fires(place):
    if place.details is None:
        return
    fires = sorted(PROTECTION_FIRES) if place.details.vi or place.details.vp else []
    for action in (*fires, *sorted(WORLD_FIRE_ACTIONS)):
        yield from place.of_fleets(action, only=has_ships)


def postures(place):
    for action in POSTURES:
        yield from place.of_fleets(action)


def ship_transfers(place):
    if place.owned:
        yield place.of_world(Action.VI_TO_VP)
        if len(place.hosts) > len(place.neutral):
            yield from (place.of_world(action, tuple(sorted(place.hosts))) for action in WORLD_TO_FLEET)
    if place.details is not None:  # Le monde d'un autre et un monde neutre compris (NBL-D392).
        for action in FLEET_TO_WORLD:
            yield from place.of_fleets(action)
    for fleet in place.fleets:
        hosts = tuple(sorted(ident for ident in place.hosts if ident != fleet.id))
        if hosts:
            yield from (OrderChoice(action, fleet.id, hosts, place.neutral) for action in FLEET_TRANSFER_TYPES)


def fleet_fires(place):
    if place.others:
        for action in (Action.FIRE, Action.CONDITIONAL_FIRE):
            yield from place.of_fleets(action, place.others, only=has_ships)


def mp_cargo(place):
    yield from place.of_fleets(Action.UNLOAD_MP)
    yield from place.of_fleets(Action.UNLOAD_PC, only=lambda fleet: fleet.cargo_mp)
    if place.owned or place.foreign:
        yield from place.of_fleets(Action.LOAD_MP, conditional_loading=place.foreign)


def human_cargo(place):
    """Chez un autre joueur, il faut son accord (NBL-D121, NBL-D396)."""
    if not (place.owned or place.foreign):
        return
    humans = place.details.population and not place.robots
    needs = {"conditional_loading": place.foreign}
    yield from place.of_fleets(Action.UNLOAD_POPULATION, only=carried_population, **needs)
    if humans:
        yield from place.of_fleets(Action.LOAD_POPULATION, only=lambda f: has_room(f, carried_population(f)), **needs)
    yield from place.of_fleets(Action.UNLOAD_CONVERTS, only=carried_converts, **needs)
    yield from place.of_fleets(Action.UNLOAD_POPULATIONS, only=carried_humans, **needs)
    if humans:
        faithful = isinstance(place.details, CONVERTED_DETAILS) and place.details.faith == place.view.player
        if faithful and place.role in (None, "missionnaire"):
            yield from place.of_fleets(Action.LOAD_CONVERTS, only=has_room, **needs)
        yield from place.of_fleets(Action.LOAD_POPULATIONS, only=has_room, **needs)


def landings(place):
    """Débarquer sur un monde neutre sans population le prend, comme une émigration (R02 § V.3 p. 24)."""
    if is_vacant(place):
        for action, carried in ((Action.UNLOAD_POPULATION, carried_population),
                                (Action.UNLOAD_CONVERTS, carried_converts),
                                (Action.UNLOAD_POPULATIONS, carried_humans)):
            yield from place.of_fleets(action, only=carried, conditional_loading=True, vacant_world=True)


def robot_cargo(place):
    if place.robots and place.details.population:
        yield from place.of_fleets(Action.LOAD_ROBOTS, only=has_room, conditional_loading=place.foreign)
    if place.owned or place.foreign or is_vacant(place):
        yield from place.of_fleets(Action.UNLOAD_ROBOTS, only=carried_robots, conditional_loading=place.foreign,
                                   vacant_world=is_vacant(place))


def is_vacant(place) -> bool:
    return place.neutral_world and not lowest_population(place.details)


def has_ships(fleet) -> bool:
    return fleet.vc + fleet.vt > 0


def carried_humans(fleet) -> int:
    return carried_population(fleet) + carried_converts(fleet)


def has_room(fleet, aboard=None) -> bool:
    """La place d'un VT dépend de la CAR, que le rapport ne dit pas : une flotte qui en a peut toujours charger."""
    return bool(fleet.vt) or fleet.vc > fleet.cargo_mp + (carried_people(fleet) if aboard is None else aboard)


BLACK_HOLE_STEPS = (departures, ambush_ban, moves, protections, production, production_if_taken, battery_fires,
                    robot_production)
STEPS = (*BLACK_HOLE_STEPS, gifts, merchant_fleets, probes_and_meva, merchant_worlds, world_acts, robots_and_bombs,
         world_fires, postures, ship_transfers, fleet_fires, mp_cargo, human_cargo, landings, robot_cargo)
