"""Familles d’ordres des formulaires : ceux qui ont une cible, une quantité, et le monde où chacun se range."""

from typing import Optional, Union

from nebula.regles.orders import (
    BATTERY_FIRES, BATTERY_FLEET_FIRES, BUILD_ACTIONS, COMBAT_ACTIONS, CONVERT_EMIGRATIONS,
    DIRECTIONAL_DECLARATIONS, FLEET_BUILD_TYPES, FLEET_TRANSFER_TYPES, MP_ACTIONS, POPULATION_CARGO_ACTIONS,
    POSTURES, PROTECTION_FIRES, ROBOT_ACTIONS, VESSEL_TRANSFERS, WORLD_FIRE_ACTIONS, WORLD_PROBES, Action, Order,
)
from .knowledge import Knowledge
from .known_fleets import DetailedFleet, TotalFleet
from .player_report import OwnTreasure


# Liste d'interface distincte des recherches reconnues par le moteur.
DRAFT_RESEARCH = (
    Action.RESEARCH_DEP, Action.RESEARCH_CAR, Action.RESEARCH_ATT,
    Action.RESEARCH_DEF, Action.RESEARCH_RAD, Action.RESEARCH_ALI,
)

ForeignFleet = Union[DetailedFleet, TotalFleet]
FLEET_SCOUTING = PROTECTION_FIRES | {Action.PROBE_VC}
WORLD_TO_FLEET = (Action.TRANSFER_VI_TO_FLEET, Action.TRANSFER_VP_TO_FLEET)
WORLD_TO_MERCHANT_FLEET = (Action.CONVERT_VI_TO_VT_ON_FLEET, Action.CONVERT_VP_TO_VT_ON_FLEET)
FLEET_TO_WORLD = (Action.TRANSFER_VC_TO_VI, Action.TRANSFER_VC_TO_VP)
TRANSFER_TO_FLEET = (frozenset(FLEET_TRANSFER_TYPES) | frozenset((*WORLD_TO_FLEET, *WORLD_TO_MERCHANT_FLEET))
                     | {Action.CONVERT_VC_TO_VT_ON_FLEET})
DIPLOMATIC_ORDERS = DIRECTIONAL_DECLARATIONS | {Action.GIFT_FLEET, Action.GIFT_WORLD}
TREASURE_ORDERS = frozenset((Action.LOAD_TREASURE, Action.UNLOAD_TREASURE))
# Lot R4 : ordres de robots d'un monde robotisé du Robotron ; « M_m T x R F_f » vise une flotte en orbite.
ROBOT_ORDERS = (Action.BUILD_ROBOTS, Action.ROBOTS_TO_VC, Action.ROBOTS_TO_VI, Action.ROBOTS_TO_VP,
                Action.ROBOTS_TO_INDUSTRY)
# Lot Q, bloc F (Q40, NBL-D262) : ordres généraux, sans monde ni flotte. Seuls ces ordres resteront hors de l'écran
# de la carte dans la refonte de l'interface.
GENERAL_ORDERS = DIRECTIONAL_DECLARATIONS | {Action.DECLARE_JIHAD, Action.SUPPRESS_AMBUSHES}
TARGETED_ORDERS = (frozenset((Action.EMIGRATE, Action.EMIGRATE_ROBOTS, Action.MOVE, Action.PROBE_VC, Action.ROBOTS_TO_VC))
                   | frozenset(WORLD_PROBES) | frozenset(FLEET_BUILD_TYPES) | COMBAT_ACTIONS | TRANSFER_TO_FLEET
                   | DIPLOMATIC_ORDERS | CONVERT_EMIGRATIONS | frozenset(BATTERY_FLEET_FIRES)
                   | {Action.LOAD_TREASURE, Action.MEVA, Action.DECLARE_JIHAD, Action.SPY})
WORLD_DEVELOPMENT = (Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY, Action.RAISE_POPULATION_CAP)
REQUIRED_QUANTITY = (frozenset((Action.EMIGRATE, Action.EMIGRATE_ROBOTS, Action.MEVA, Action.ROBOT_ATTACK, Action.SPY,
                                *WORLD_DEVELOPMENT))
                     | BUILD_ACTIONS | ROBOT_ACTIONS | CONVERT_EMIGRATIONS
                     | frozenset(DRAFT_RESEARCH) | frozenset(VESSEL_TRANSFERS))
# Quantité facultative : « le plus possible » (MP, PC du lot M5, populations des lots C1, C5 et R8).
OPTIONAL_QUANTITY = MP_ACTIONS | POPULATION_CARGO_ACTIONS | {Action.UNLOAD_PC}
DRAFT_ACTIONS = (TARGETED_ORDERS | REQUIRED_QUANTITY | OPTIONAL_QUANTITY | frozenset(POSTURES)
                 | FLEET_SCOUTING | TREASURE_ORDERS | WORLD_FIRE_ACTIONS
                 | {Action.ROUTE, Action.NAME_WORLD, Action.PLUNDER_WORLD, Action.SUPPRESS_AMBUSH, Action.SUPPRESS_AMBUSHES}
                 | BATTERY_FIRES
                 | {Action.DROP_BOMB, Action.BUILD_BOMB})

# Ordres dont la cible est un monde, choisi sur la carte.
WORLD_AIMING = CONVERT_EMIGRATIONS | frozenset(WORLD_PROBES) | {
    Action.EMIGRATE, Action.EMIGRATE_ROBOTS, Action.PROBE_VC}


def world_of(view: Knowledge, order: Order, own_treasures: tuple[OwnTreasure, ...] = (),
             foreign_fleets: tuple[ForeignFleet, ...] = ()) -> Optional[str]:
    """Classement d'affichage, indépendant de l'ordre de résolution. `foreign_fleets` : pour le cadeau d'une flotte
    que l'auteur compte prendre (NBL-D398)."""
    if order.action in TREASURE_ORDERS:
        return next((piece.world for piece in own_treasures if piece.id == order.subject), None)
    transfer = VESSEL_TRANSFERS.get(order.action)
    if (order.action in {Action.EMIGRATE, Action.EMIGRATE_ROBOTS, Action.NAME_WORLD, Action.PLUNDER_WORLD,
                         Action.GIFT_WORLD, Action.SUPPRESS_AMBUSH, Action.SPY, *BATTERY_FIRES, *CONVERT_EMIGRATIONS}
            or order.action in BUILD_ACTIONS or order.action in ROBOT_ACTIONS
            or transfer is not None and transfer.source_world
            or order.action in DRAFT_RESEARCH or order.action in WORLD_DEVELOPMENT or order.action in WORLD_PROBES):
        return order.subject
    if (order.action in (Action.MOVE, Action.ROUTE, Action.GIFT_FLEET) or transfer is not None
            or order.action in OPTIONAL_QUANTITY or order.action in COMBAT_ACTIONS
            or order.action in POSTURES or order.action in FLEET_SCOUTING or order.action in WORLD_FIRE_ACTIONS
            or order.action in (Action.MEVA, Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.BUILD_BOMB)):
        fleets = view.own_fleets + (tuple(foreign_fleets or ()) if order.action is Action.GIFT_FLEET else ())
        return next((fleet.world for fleet in fleets if fleet.id == order.subject), None)
    return None
