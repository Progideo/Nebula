"""Arbitrage interne de Coloniser N, pas un moteur de partie complet."""

from collections import Counter, defaultdict
from dataclasses import dataclass, fields, replace
from enum import Enum
from functools import lru_cache
from types import MappingProxyType
from typing import Callable, Optional, Union
from weakref import WeakValueDictionary

from . import _thing_turn
from ._ambush_turn import AmbushOutsideSlice, ambush_legs, plan_fleet_ambushes, plan_shield_ambushes, route_trail
from ._battery_turn import ambush_worlds, plan_fires, population_shot_events, population_shot_loss
from ._black_hole_turn import BlackHolePassage, plan_black_hole_passage
from ._blockade_turn import BlockadeWindow
from ._capture_turn import guard_industrial_blockade, plan_ordinary_capture, posture_conflicts
from ._piracy_turn import plan_piracy
from ._jihad_turn import (
    JihadLedger, JihadLedgerError, check_jihad_ledger, corruption_index, declaration_refusal, declare,
    is_corrupted, jihad_awards, jihad_conflicts, jihad_targets, settle_counters,
)
from ._combat_turn import (
    IDLE_SHOOTER, CombatOutsideSlice, attack_power, firing_orders, jihad_bonus, resolve_combat_shots,
    split_grouped_loss, split_mixed_loss, valid_combat_levels, with_neutral,
)
from ._industry_turn import INDUSTRY_ROLES, industry_cost
from ._merchant_turn import TradeOutsideSlice, pc_points, trade_points
from ._logistics_turn import LogisticsOutsideSlice, ownership_cargo_overflow, plan_mp, repeated_logistics
from ._research_turn import advance_research, validate_research
from ._protection_turn import ProtectionOutsideSlice, plan_protection_shots
from ._world_fire_turn import (
    POPULATIONS as WORLD_FIRE_POPULATIONS, emptied_worlds, plan_world_fire, world_fire_events,
)
from ._route_turn import connected_path, transit_outside_slice
from ._vessel_transfers import TransferOutsideSlice, VesselTransfer, plan_vessel_transfers
from .destruction_scores import Destruction, Drop, destruction_motives, holy_destruction, trace_kind
from .duel import Attempt, Fire
from .espionage import Survey, take_surveys
from .industry_blockade import BlockadeOutsideSlice
from .mining import settle_meva_mine, settle_ordinary_mine, transfer_mine
from .ordinary_capture import CaptureOutsideSlice, WorldCaptureReason
from .population import MAX_ARRIVAL_EXCESS, opening_losses, plan_capacity, shared_opening_losses
from .exploration import ExplorationLedger, MevaLedger, MevaMinesLedger, check_ledger
from .published_names import NamesFreeze
from .research import ResearchOutsideSlice, Technology
from .treasure_inventory import (
    EngineTreasure, TreasureLocation, collection_motives, collection_outside_slice, holder_fingerprints,
    load_treasure_piece, treasure_motives, valid_inventory,
)
from .world_phase import WorldAtWeight16, ordinary_plunder_loss, pirate_plunder_points, valid_world_name


class Action(str, Enum):
    DECLARE_PLUNDERER = "declarer_pilleur"
    REVOKE_PLUNDERER = "retirer_pilleur"
    # Lot « Alliances » (`alliances/1`, NBL-D170) : R02 § VII.3.1 p. 42, « A:j » et « E:j » ; mêmes valeurs que la
    # primitive `declarations-r02/1`.
    DECLARE_ALLY = "declarer_allie"
    DECLARE_ENEMY = "declarer_ennemi"
    GRANT_LOAD_MP = "declarer_chargeur_mp"
    REVOKE_LOAD_MP = "retirer_chargeur_mp"
    # Lot C3 (`cargaison-populations/2`) : R02 § VII.3.3 p. 42, déclarations « CP : j », « NCP : j », « DP : j »,
    # « NDP : j » ; mêmes valeurs que la primitive `declarations-r02/1`.
    GRANT_LOAD_POPULATION = "declarer_chargeur_population"
    REVOKE_LOAD_POPULATION = "retirer_chargeur_population"
    GRANT_UNLOAD_POPULATION = "declarer_dechargeur_population"
    REVOKE_UNLOAD_POPULATION = "retirer_dechargeur_population"
    SET_PEACE = "mettre_flotte_en_paix"
    SET_WAR = "mettre_flotte_en_guerre"
    SUPPRESS_AMBUSH = "annuler_embuscade"
    SUPPRESS_AMBUSHES = "annuler_embuscades"
    DECLARE_JIHAD = "declarer_jihad"
    PROBE_VC = "sonder_vc"
    PROBE_VI = "sonder_vi"
    PROBE_VP = "sonder_vp"
    BUILD_VC = "construire_vc"
    BUILD_VT = "construire_vt"
    BUILD_VI = "construire_vi"
    BUILD_VP = "construire_vp"
    RESEARCH_DEP = "rechercher_dep"
    RESEARCH_CAR = "rechercher_car"
    RESEARCH_ATT = "rechercher_att"
    RESEARCH_DEF = "rechercher_def"
    RESEARCH_RAD = "rechercher_rad"
    RESEARCH_ALI = "rechercher_ali"
    RAISE_POPULATION_CAP = "agrandir_limite_population"
    BUILD_INDUSTRY = "construire_industrie"
    CONVERT_VI_TO_INDUSTRY = "convertir_vi_en_industrie"
    EMIGRATE = "emigrer_non_convertis"
    EMIGRATE_CONVERTS = "emigrer_convertis"
    EMIGRATE_POPULATIONS = "emigrer_populations"
    # Lot R6 (`robotron-emigration/1`) : R02 § IV.2 p. 15, § VII.4 p. 44 et § VIII.1 p. 46.
    EMIGRATE_ROBOTS = "emigrer_robots"
    UNLOAD_MP = "decharger_mp"
    # Lot C1 (`cargaison-populations/1`) : R02 § V.3 pp. 23–24 et § VIII.1 pp. 46–47 (poids 5 et 13).
    UNLOAD_POPULATION = "decharger_non_convertis"
    # Lot C5 (`missionnaire-cargaison/1`) : convertis et populations au prorata, R02 § V.3 pp. 23–24.
    UNLOAD_CONVERTS = "decharger_convertis"
    UNLOAD_POPULATIONS = "decharger_populations"
    # Lot R8 (`robotron-cargaison/1`) : robots transportés, R02 § V.3 pp. 23–24 et § VIII.1 pp. 46–47.
    UNLOAD_ROBOTS = "decharger_robots"
    UNLOAD_PC = "decharger_pc"
    UNLOAD_TREASURE = "decharger_tresor"
    LOAD_TREASURE = "charger_tresor"
    VP_TO_VI = "transferer_vp_vers_vi"
    VI_TO_VP = "transferer_vi_vers_vp"
    TRANSFER_VI_TO_FLEET = "transferer_vi_vers_flotte"
    TRANSFER_VP_TO_FLEET = "transferer_vp_vers_flotte"
    TRANSFER_VC_TO_VI = "transferer_vc_vers_vi"
    TRANSFER_VC_TO_VP = "transferer_vc_vers_vp"
    TRANSFER_VC = "transferer_vc_flotte"
    TRANSFER_VT = "transferer_vt_flotte"
    CONVERT_VC_TO_VT = "convertir_vc_en_vt"
    CONVERT_VC_TO_VT_ON_FLEET = "convertir_vc_en_vt_flotte"
    CONVERT_VI_TO_VT_ON_FLEET = "convertir_vi_en_vt_flotte"
    CONVERT_VP_TO_VT_ON_FLEET = "convertir_vp_en_vt_flotte"
    LOAD_MP = "charger_mp"
    LOAD_POPULATION = "charger_non_convertis"
    LOAD_CONVERTS = "charger_convertis"
    LOAD_POPULATIONS = "charger_populations"
    LOAD_ROBOTS = "charger_robots"
    MOVE = "deplacer"
    ROUTE = "suivre_trajet"
    FIRE = "tir_direct"
    FIRE_PROTECTIONS = "tir_protections"
    # Lot R9 (R02 § VII.1.1 p. 36) : « F_f * P » et « F_f * I ».
    FIRE_POPULATIONS = "tir_populations"
    FIRE_INDUSTRIES = "tir_industries"
    CONDITIONAL_PROTECTIONS = "tir_conditionnel_protections"
    CONDITIONAL_POPULATIONS = "tir_conditionnel_populations"
    CONDITIONAL_INDUSTRIES = "tir_conditionnel_industries"
    FIRE_VI = "tir_vi"
    FIRE_VP = "tir_vp"
    CONDITIONAL_VI = "tir_conditionnel_vi"
    CONDITIONAL_VP = "tir_conditionnel_vp"
    FIRE_VP_NONCONVERTS = "tir_vp_non_convertis"
    FIRE_VP_CONVERTS = "tir_vp_convertis"
    CONDITIONAL_VP_CONVERTS = "tir_conditionnel_vp_convertis"
    SPY = "espionner"
    CONDITIONAL_FIRE = "tir_conditionnel"
    ROBOT_ATTACK = "attaque_robots"
    # Lot R4 (`robotron-construction/1`) : R02 § VI.5.1 p. 32 et § VIII.1 pp. 46–47.
    BUILD_ROBOTS = "construire_robots"
    ROBOTS_TO_VC = "transformer_robots_en_vc"
    ROBOTS_TO_VI = "transformer_robots_en_vi"
    ROBOTS_TO_VP = "transformer_robots_en_vp"
    ROBOTS_TO_INDUSTRY = "transformer_robots_en_industries"
    DROP_BOMB = "larguer_bombe"
    # Lot R7 (`robotron-bombe/1`) : R02 § VII.1.4 p. 39 et § VIII.1 p. 47 (poids 15).
    BUILD_BOMB = "construire_bombe"
    NAME_WORLD = "nommer_monde"
    PLUNDER_WORLD = "piller_monde"
    GIFT_FLEET = "offrir_flotte"
    GIFT_WORLD = "offrir_monde"
    MEVA = "mettre_en_valeur"


@dataclass(frozen=True)
class Rule:
    phase: str
    historical: str
    exclusive: bool = False
    supported: bool = True


CATALOGUE = MappingProxyType({
    Action.DECLARE_PLUNDERER: Rule("1", "PI : j", supported=False),
    Action.REVOKE_PLUNDERER: Rule("1", "NPI : j", supported=False),
    Action.DECLARE_ALLY: Rule("1", "A : j", supported=False),
    Action.DECLARE_ENEMY: Rule("1", "E : j", supported=False),
    Action.GRANT_LOAD_MP: Rule("1", "C : j", supported=False),
    Action.REVOKE_LOAD_MP: Rule("1", "N : j", supported=False),
    Action.GRANT_LOAD_POPULATION: Rule("1", "CP : j", supported=False),
    Action.REVOKE_LOAD_POPULATION: Rule("1", "NCP : j", supported=False),
    Action.GRANT_UNLOAD_POPULATION: Rule("1", "DP : j", supported=False),
    Action.REVOKE_UNLOAD_POPULATION: Rule("1", "NDP : j", supported=False),
    Action.SET_PEACE: Rule("1", "F_f P", supported=False),
    Action.SET_WAR: Rule("1", "F_f G", supported=False),
    Action.SUPPRESS_AMBUSH: Rule("1", "Z m", supported=False),
    Action.SUPPRESS_AMBUSHES: Rule("1", "Z", supported=False),
    # Lot M7 (`missionnaire-jihad/1`) : R02 § VI.4.1 p. 29 et annexe « Liste des ordres ».
    Action.DECLARE_JIHAD: Rule("1", "J:j", supported=False),
    Action.PROBE_VC: Rule("2", "F_f S M_m"),
    Action.PROBE_VI: Rule("2", "VI M_m S M_n", supported=False),
    Action.PROBE_VP: Rule("2", "VP M_m S M_n", supported=False),
    Action.SPY: Rule("3", "M_m C x E y", supported=False),
    Action.BUILD_VC: Rule("3", "M_m C x VC F_f"),
    Action.BUILD_VT: Rule("3", "M_m C x VT F_f"),
    Action.BUILD_VI: Rule("3", "M_m C x VI"),
    Action.BUILD_VP: Rule("3", "M_m C x VP"),
    # Lot R4 : construction et transformation de robots au poids 3, industries au poids 6.
    Action.BUILD_ROBOTS: Rule("3", "M_m C x R", supported=False),
    Action.ROBOTS_TO_VC: Rule("3", "M_m T x R F_f", supported=False),
    Action.ROBOTS_TO_VI: Rule("3", "M_m T x R VI", supported=False),
    Action.ROBOTS_TO_VP: Rule("3", "M_m T x R VP", supported=False),
    Action.RESEARCH_DEP: Rule("3", "M_m C x DEP", supported=False),
    Action.RESEARCH_CAR: Rule("3", "M_m C x CAR", supported=False),
    Action.RESEARCH_ATT: Rule("3", "M_m C x ATT", supported=False),
    Action.RESEARCH_DEF: Rule("3", "M_m C x DEF", supported=False),
    Action.RESEARCH_RAD: Rule("3", "M_m C x RAD", supported=False),
    Action.RESEARCH_ALI: Rule("3", "M_m C x ALI", supported=False),
    Action.RAISE_POPULATION_CAP: Rule("4", "M_m C x P", supported=False),
    Action.BUILD_INDUSTRY: Rule("6", "M_m C x I", supported=False),
    Action.CONVERT_VI_TO_INDUSTRY: Rule("7", "VI M_m C x I", supported=False),
    Action.ROBOTS_TO_INDUSTRY: Rule("6", "M_m T x R I", supported=False),
    Action.EMIGRATE: Rule("5", "M_m E x N M_n"),
    # Lot M4 (`missionnaire-emigration/1`) : R02 § IV.2 pp. 14–15.
    Action.EMIGRATE_CONVERTS: Rule("5", "M_m E x C M_n", supported=False),
    Action.EMIGRATE_POPULATIONS: Rule("5", "M_m E x P M_n", supported=False),
    # Lot R6 (`robotron-emigration/1`) : émigration de robots, traitée comme une attaque de robots.
    Action.EMIGRATE_ROBOTS: Rule("5", "M_m E x R M_n", supported=False),
    Action.UNLOAD_MP: Rule("8", "F_f D (x) MP", supported=False),
    # Lot C1 : « Les populations et robots déchargés par les flottes sont comptées comme des populations
    # émigrées » (§ VIII.1 p. 46, poids 5) ; chargement avec les MP au poids 13 (§ VIII.1 p. 47).
    Action.UNLOAD_POPULATION: Rule("5", "F_f D (x) N", supported=False),
    # Lot C5 : « F_f D (x) C » et « F_f D (x) P », même poids que « D x N » (§ VIII.1 p. 46).
    Action.UNLOAD_CONVERTS: Rule("5", "F_f D (x) C", supported=False),
    Action.UNLOAD_POPULATIONS: Rule("5", "F_f D (x) P", supported=False),
    # Lot R8 : « Les populations et robots déchargés par les flottes sont comptées comme des populations
    # émigrées » (§ VIII.1 p. 46) ; l'émigration de robots est traitée comme une attaque de robots (§ IV.2 p. 15).
    Action.UNLOAD_ROBOTS: Rule("5", "F_f D (x) R", supported=False),
    # Lot M5 (`missionnaire-deconversion/1`) : R02 § V.3 p. 24, § VI.4.3 p. 31, § VIII.1 p. 46.
    Action.UNLOAD_PC: Rule("9", "F_f D (x) PC", supported=False),
    Action.UNLOAD_TREASURE: Rule("10", "T_t M", supported=False),
    Action.LOAD_TREASURE: Rule("12", "T_t F_f", supported=False),
    Action.VP_TO_VI: Rule("11", "M_m T x VP VI"),
    Action.VI_TO_VP: Rule("11", "M_m T x VI VP", supported=False),
    Action.TRANSFER_VI_TO_FLEET: Rule("11", "M_m T x VI F_f", supported=False),
    Action.TRANSFER_VP_TO_FLEET: Rule("11", "M_m T x VP F_f", supported=False),
    Action.TRANSFER_VC_TO_VI: Rule("11", "F_f T x VC VI", supported=False),
    Action.TRANSFER_VC_TO_VP: Rule("11", "F_f T x VC VP", supported=False),
    Action.TRANSFER_VC: Rule("11", "F_f T x VC F_g"),
    Action.TRANSFER_VT: Rule("11", "F_f T x VT F_g"),
    Action.CONVERT_VC_TO_VT: Rule("11", "F_f T x VC VT", supported=False),
    Action.CONVERT_VC_TO_VT_ON_FLEET: Rule("11", "F_f T x VC VT F_g", supported=False),
    Action.CONVERT_VI_TO_VT_ON_FLEET: Rule("11", "M_m T x VI VT F_f", supported=False),
    Action.CONVERT_VP_TO_VT_ON_FLEET: Rule("11", "M_m T x VP VT F_f", supported=False),
    Action.MEVA: Rule("12", "F_f E x VC P|CM"),
    Action.LOAD_MP: Rule("13", "F_f C (x) MP", supported=False),
    Action.LOAD_POPULATION: Rule("13", "F_f C (x) N", supported=False),
    # Lot C5 : « Populations (N, C, R) » au poids 13 (§ VIII.1 p. 47).
    Action.LOAD_CONVERTS: Rule("13", "F_f C (x) C", supported=False),
    Action.LOAD_POPULATIONS: Rule("13", "F_f C (x) P", supported=False),
    # Lot R8 : « Populations (N, C, R) » au poids 13, après les MP puis les non-convertis (§ VIII.1 p. 47).
    Action.LOAD_ROBOTS: Rule("13", "F_f C (x) R", supported=False),
    Action.MOVE: Rule("14", "F_f MM n", exclusive=True),
    Action.ROUTE: Rule("14", "F_f MM m n ... o", exclusive=True, supported=False),
    Action.FIRE: Rule("14", "F_f * F_g", exclusive=True, supported=False),
    Action.FIRE_PROTECTIONS: Rule("14", "F_f * M", exclusive=True, supported=False),
    # Lot R9 : tirs sur les populations et les industries du monde d'orbite (§ VII.1.1 p. 36, § VIII.1 p. 47).
    Action.FIRE_POPULATIONS: Rule("14", "F_f * P", exclusive=True, supported=False),
    Action.FIRE_INDUSTRIES: Rule("14", "F_f * I", exclusive=True, supported=False),
    Action.CONDITIONAL_FIRE: Rule("14", "F_f ? F_g", exclusive=True, supported=False),
    # `complet/1` (NBL-D359 à NBL-D361) : autres tirs conditionnels des flottes, tirs des VI et des VP d'un monde.
    Action.CONDITIONAL_PROTECTIONS: Rule("14", "F_f ? M", exclusive=True, supported=False),
    Action.CONDITIONAL_POPULATIONS: Rule("14", "F_f ? P", exclusive=True, supported=False),
    Action.CONDITIONAL_INDUSTRIES: Rule("14", "F_f ? I", exclusive=True, supported=False),
    Action.FIRE_VI: Rule("14", "VI M_m * F_f", exclusive=True, supported=False),
    Action.FIRE_VP: Rule("14", "VP M_m * F_f", exclusive=True, supported=False),
    Action.CONDITIONAL_VI: Rule("14", "VI M_m ? F_f", exclusive=True, supported=False),
    Action.CONDITIONAL_VP: Rule("14", "VP M_m ? F_f", exclusive=True, supported=False),
    Action.FIRE_VP_NONCONVERTS: Rule("14", "VP M_m * N", exclusive=True, supported=False),
    Action.FIRE_VP_CONVERTS: Rule("14", "VP M_m * C", exclusive=True, supported=False),
    Action.CONDITIONAL_VP_CONVERTS: Rule("14", "VP M_m ? C", exclusive=True, supported=False),
    Action.ROBOT_ATTACK: Rule("14", "F_f T x R", exclusive=True, supported=False),
    Action.DROP_BOMB: Rule("14", "F_f L BOMBE", exclusive=True, supported=False),
    # Lot R7 : « La construction de la bombe n'est pas exclusive » (§ VII.1.4 p. 39), poids 15 (§ VIII.1 p. 47).
    Action.BUILD_BOMB: Rule("15", "F_f C BOMBE", supported=False),
    Action.NAME_WORLD: Rule("16", 'M_m = "Nom"', supported=False),
    Action.PLUNDER_WORLD: Rule("16", "M_m P", supported=False),
    Action.GIFT_FLEET: Rule("17", "F_f C : j", exclusive=True, supported=False),
    Action.GIFT_WORLD: Rule("17", "M_m C : j", supported=False),
})


FLEET_TRANSFER_TYPES = MappingProxyType({Action.TRANSFER_VC: "vc", Action.TRANSFER_VT: "vt"})
VESSEL_TRANSFERS = MappingProxyType({
    Action.VP_TO_VI: VesselTransfer(True, "vp", True, "vi"),
    Action.VI_TO_VP: VesselTransfer(True, "vi", True, "vp"),
    Action.TRANSFER_VI_TO_FLEET: VesselTransfer(True, "vi", False, "vc"),
    Action.TRANSFER_VP_TO_FLEET: VesselTransfer(True, "vp", False, "vc"),
    Action.TRANSFER_VC_TO_VI: VesselTransfer(False, "vc", True, "vi"),
    Action.TRANSFER_VC_TO_VP: VesselTransfer(False, "vc", True, "vp"),
    Action.CONVERT_VC_TO_VT: VesselTransfer(False, "vc", False, "vt", same_fleet=True, merchant_only=True),
    Action.CONVERT_VC_TO_VT_ON_FLEET: VesselTransfer(False, "vc", False, "vt", merchant_only=True),
    Action.CONVERT_VI_TO_VT_ON_FLEET: VesselTransfer(True, "vi", False, "vt", merchant_only=True),
    Action.CONVERT_VP_TO_VT_ON_FLEET: VesselTransfer(True, "vp", False, "vt", merchant_only=True),
    **{action: VesselTransfer(False, ship, False, ship) for action, ship in FLEET_TRANSFER_TYPES.items()},
})
FLEET_BUILD_TYPES = MappingProxyType({Action.BUILD_VC: "vc", Action.BUILD_VT: "vt"})
WORLD_BUILD_TYPES = MappingProxyType({Action.BUILD_VI: "vi", Action.BUILD_VP: "vp"})
WORLD_PROBES = MappingProxyType({Action.PROBE_VI: "vi", Action.PROBE_VP: "vp"})
PROBE_EVENTS = frozenset(("sondage_vc", "sondage_vi", "sondage_vp"))
BUILD_ACTIONS = frozenset(FLEET_BUILD_TYPES) | frozenset(WORLD_BUILD_TYPES)
# La première tranche expose ces deux actions aux adaptateurs existants.
RESEARCH_ACTIONS = MappingProxyType({Action.RESEARCH_DEP: Technology.DEP, Action.RESEARCH_CAR: Technology.CAR})
COMBAT_RESEARCH_ACTIONS = MappingProxyType({Action.RESEARCH_ATT: Technology.ATT, Action.RESEARCH_DEF: Technology.DEF})
OBSERVATION_RESEARCH_ACTIONS = MappingProxyType({Action.RESEARCH_RAD: Technology.RAD, Action.RESEARCH_ALI: Technology.ALI})
ALL_RESEARCH_ACTIONS = MappingProxyType({**RESEARCH_ACTIONS, **COMBAT_RESEARCH_ACTIONS, **OBSERVATION_RESEARCH_ACTIONS})
INDUSTRY_ACTIONS = frozenset((Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY))
POSTURES = MappingProxyType({Action.SET_PEACE: True, Action.SET_WAR: False})
PLUNDER_DECLARATIONS = frozenset((Action.DECLARE_PLUNDERER, Action.REVOKE_PLUNDERER))
MP_LOADING_DECLARATIONS = frozenset((Action.GRANT_LOAD_MP, Action.REVOKE_LOAD_MP))
# Lot C3 (NBL-D119) : chargeur (« CP : j », « NCP : j ») et déchargeur (« DP : j », « NDP : j ») de populations.
POPULATION_LOADING_DECLARATIONS = frozenset((Action.GRANT_LOAD_POPULATION, Action.REVOKE_LOAD_POPULATION))
POPULATION_UNLOADING_DECLARATIONS = frozenset((Action.GRANT_UNLOAD_POPULATION, Action.REVOKE_UNLOAD_POPULATION))
POPULATION_DECLARATIONS = POPULATION_LOADING_DECLARATIONS | POPULATION_UNLOADING_DECLARATIONS
# Lot « Alliances » (NBL-D170) : « A : j » et « E : j ».
ALLIANCE_DECLARATIONS = frozenset((Action.DECLARE_ALLY, Action.DECLARE_ENEMY))
DIRECTIONAL_DECLARATIONS = (PLUNDER_DECLARATIONS | MP_LOADING_DECLARATIONS | POPULATION_DECLARATIONS
                            | ALLIANCE_DECLARATIONS)
# Ordres fermés dans une partie CRUEL (NBL-D469) : comme l'original, l'attitude des flottes et l'annulation d'embuscade aussi.
DIPLOMATIC_ACTIONS = (DIRECTIONAL_DECLARATIONS | set(POSTURES)
                      | {Action.GIFT_FLEET, Action.GIFT_WORLD, Action.SUPPRESS_AMBUSH, Action.SUPPRESS_AMBUSHES})
COMBAT_ACTIONS = frozenset((Action.FIRE, Action.CONDITIONAL_FIRE))
# Lot R9 (NBL-D145) : tirs d'une flotte sur les populations et les industries de son monde d'orbite.
# NBL-D360 : « F_f ? P » et « F_f ? I » de `complet/1` en font partie ; un tir déclenché devient le tir direct associé.
WORLD_FIRE_ACTIONS = frozenset((Action.FIRE_POPULATIONS, Action.FIRE_INDUSTRIES, Action.CONDITIONAL_POPULATIONS,
                                Action.CONDITIONAL_INDUSTRIES))
PROTECTION_FIRES = frozenset((Action.FIRE_PROTECTIONS, Action.CONDITIONAL_PROTECTIONS))
CONDITIONAL_WORLD_FIRES = MappingProxyType({
    Action.CONDITIONAL_PROTECTIONS: Action.FIRE_PROTECTIONS,
    Action.CONDITIONAL_POPULATIONS: Action.FIRE_POPULATIONS,
    Action.CONDITIONAL_INDUSTRIES: Action.FIRE_INDUSTRIES,
})
# NBL-D359 : tirs des vaisseaux de protection d'un monde (§ VII.1.1 p. 36), sur une flotte ou sur sa population.
BATTERY_FLEET_FIRES = MappingProxyType({
    Action.FIRE_VI: "vi", Action.FIRE_VP: "vp", Action.CONDITIONAL_VI: "vi", Action.CONDITIONAL_VP: "vp"})
BATTERY_POPULATION_FIRES = frozenset((Action.FIRE_VP_NONCONVERTS, Action.FIRE_VP_CONVERTS,
                                      Action.CONDITIONAL_VP_CONVERTS))
BATTERY_FIRES = frozenset(BATTERY_FLEET_FIRES) | BATTERY_POPULATION_FIRES
# Ordres propres à `complet/1`, sans profil intermédiaire.
COMPLETE_ACTIONS = BATTERY_FIRES | frozenset(CONDITIONAL_WORLD_FIRES) | {Action.SUPPRESS_AMBUSHES, Action.SPY}
SPY_CATEGORIES = tuple(str(number) for number in range(1, 10))  # § IV.4 p. 19.
MP_ACTIONS = frozenset((Action.UNLOAD_MP, Action.LOAD_MP))
# Lot M5 : les PC sont des MP de la cargaison déchargées au poids 9 (R02 § VI.4.3).
CARGO_ACTIONS = MP_ACTIONS | frozenset((Action.UNLOAD_PC,))
# Lot C1 (NBL-D108) : non-convertis chargés et déchargés par leur propriétaire, sur son propre monde.
# Lot C5 (NBL-D130) : convertis (« C x C », « D x C ») et populations au prorata (« C x P », « D x P »).
CONVERT_CARGO_ACTIONS = frozenset((Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS, Action.UNLOAD_CONVERTS,
                                   Action.UNLOAD_POPULATIONS))
# Lot R8 (NBL-D136) : robots chargés depuis son monde robotisé (« C x R ») et déchargés (« D x R »), comptés avec
# les populations : un chargement et un déchargement au plus par flotte et par tour, même place, mêmes refus.
ROBOT_CARGO_ACTIONS = frozenset((Action.LOAD_ROBOTS, Action.UNLOAD_ROBOTS))
POPULATION_CARGO_ACTIONS = (frozenset((Action.LOAD_POPULATION, Action.UNLOAD_POPULATION)) | CONVERT_CARGO_ACTIONS
                            | ROBOT_CARGO_ACTIONS)
POPULATION_LOADS = frozenset((Action.LOAD_POPULATION, Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS,
                              Action.LOAD_ROBOTS))
POPULATION_UNLOADS = frozenset((Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS,
                                Action.UNLOAD_ROBOTS))
MOVEMENTS = frozenset((Action.MOVE, Action.ROUTE))
# R02 § IV.2 : « E x N » partout, « E x C » et « E x P » dans le lot M4 seulement.
CONVERT_EMIGRATIONS = frozenset((Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS))
EMIGRATIONS = frozenset((Action.EMIGRATE,)) | CONVERT_EMIGRATIONS
# Lot R4 (R02 § VI.5.1 p. 32) : robots transformés en x/2 VC, VI ou VP au poids 3, en x/12 industries au
# poids 6 ; chaque ordre porte le nombre x de robots, multiple du diviseur (NBL-D78).
ROBOT_TRANSFORMS = MappingProxyType({
    Action.ROBOTS_TO_VC: ("vc", 2), Action.ROBOTS_TO_VI: ("vi", 2), Action.ROBOTS_TO_VP: ("vp", 2),
    Action.ROBOTS_TO_INDUSTRY: ("industries", 12),
})
ROBOT_ACTIONS = frozenset(ROBOT_TRANSFORMS) | {Action.BUILD_ROBOTS}
# NBL-D369 : ordres d'un monde qui exigent sa possession dès l'ouverture (poids 1 à 6, et tirs de ses protections).
OPENING_WORLD_ORDERS = (BUILD_ACTIONS | frozenset(ALL_RESEARCH_ACTIONS) | INDUSTRY_ACTIONS | frozenset(WORLD_PROBES)
                        | EMIGRATIONS | ROBOT_ACTIONS | BATTERY_FIRES
                        | {Action.SUPPRESS_AMBUSH, Action.SPY, Action.RAISE_POPULATION_CAP, Action.EMIGRATE_ROBOTS})


@dataclass(frozen=True)
class Profile:
    rules: str = "classique-2002/1.0"
    slice: str = "coloniser-n/1"
    chose: bool = False
    show_foreign_scores: bool = False
    variants: tuple[str, ...] = ()


CONSTRUCTION_PROFILE = Profile(slice="construction-vc/1")
PROBE_PROFILE = Profile(slice="sondage-vc/1")
TRANSFER_PROFILE = Profile(slice="transferts-flottes/1")
DUEL_PROFILE = Profile(slice="duel-tour/1")
SHIPYARD_PROFILE = Profile(slice="construction-vaisseaux/1")
ROUTE_PROFILE = Profile(slice="trajet-ordinaire/1")
COMPLETION_PROFILE = Profile(slice="fin-pilote-sans-tresors/1")
MINING_PROFILE = Profile(slice="mines-ordinaires/1")
LOGISTICS_PROFILE = Profile(slice="logistique-mp/1")
WORLD_TRANSFERS_PROFILE = Profile(slice="transferts-ordinaires/1")
RADAR_PROFILE = Profile(slice="radar-ordinaire/1")
RESEARCH_PROFILE = Profile(slice="recherche-dep-car/1")
ORDINARY_PILOT_PROFILE = Profile(slice="pilote-ordinaire/2")
INDUSTRY_PROFILE = Profile(slice="industries-ordinaires/1")
POPULATION_PROFILE = Profile(slice="plafond-population/1")
COMBAT_RESEARCH_PROFILE = Profile(slice="recherche-att-def/1")
OBSERVATION_RESEARCH_PROFILE = Profile(slice="recherche-rad-ali/1")
COMBAT_CHAINS_PROFILE = Profile(slice="combat-chaines/1")
CAPTURE_PROFILE = Profile(slice="capture-ordinaire/1")
FLEE_PROFILE = Profile(slice="fuite-directe/1")
BLOCKADE_PROFILE = Profile(slice="blocage-industriel/1")
EXTENDED_PILOT_PROFILE = Profile(slice="pilote-ordinaire/3")
PROTECTION_FIRE_PROFILE = Profile(slice="tirs-protections/1")
PROBE_SURPLUS_PROFILE = Profile(slice="sondage-cargaison/2")
CONCENTRATED_FIRE_PROFILE = Profile(slice="tirs-concentres/1")
MINING_CONVENTIONS_PROFILE = Profile(slice="mines-conventions/1")
MINING_PILOT_PROFILE = Profile(slice="pilote-ordinaire/4")
FLEET_DESTRUCTION_PROFILE = Profile(slice="flottes-videes/1")
FLEET_AMBUSH_PROFILE = Profile(slice="embuscade-orbite/1")
AMBUSH_SUPPRESSION_PROFILE = Profile(slice="annulation-embuscade/1")
COMBAT_PILOT_PROFILE = Profile(slice="pilote-ordinaire/5")
MIXED_PROTECTIONS_PROFILE = Profile(slice="tirs-protections-mixtes/1")
WORLD_NAMING_PROFILE = Profile(slice="nommage-mondes/1")
MINING_WORKFORCE_PROFILE = Profile(slice="mines-population-locale/1")
BLACK_HOLE_EMIGRATION_PROFILE = Profile(slice="emigration-trou-noir/1")
BLACK_HOLE_TRAVERSAL_PROFILE = Profile(slice="traversee-trou-noir/1")
MERCHANT_TRADE_PROFILE = Profile(slice="marchand-livraisons/1")
TRADE_PILOT_PROFILE = Profile(slice="pilote-ordinaire/6")
MERCHANT_CONVERSION_PROFILE = Profile(slice="marchand-transformation-vt/1")
EMPTY_FLEET_CAPTURE_PROFILE = Profile(slice="capture-enveloppes/1")
PROTECTION_PROBE_PROFILE = Profile(slice="sondage-protections/1")
PROBE_CAPTURE_PILOT_PROFILE = Profile(slice="pilote-ordinaire/7")
MERCHANT_FLEET_CONVERSION_PROFILE = Profile(slice="marchand-transformation-vt-flottes/1")
MERCHANT_WORLD_CONVERSION_PROFILE = Profile(slice="marchand-transformation-vt-mondes/1")
WORLD_PLUNDER_PROFILE = Profile(slice="pillage-ordinaire/1")
PIRACY_PROFILE = Profile(slice="piratage-automatique/1")
PIRATE_PLUNDER_PROFILE = Profile(slice="pillage-du-pirate/1")
PUBLISHED_NAMES_PROFILE = Profile(slice="noms-connus/1")
FROZEN_NAMES_PROFILE = Profile(slice="noms-geles/1")
FLEET_GIFT_PROFILE = Profile(slice="cadeaux-flottes/1")
PLUNDER_DECLARATIONS_PROFILE = Profile(slice="declarations-pilleurs/1")
CARGO_OWNERSHIP_PROFILE = Profile(slice="cargaison-changement-proprietaire/1")
CONTESTED_PLUNDER_PROFILE = Profile(slice="pillages-concurrents/1")
WORLD_GIFT_PROFILE = Profile(slice="cadeaux-mondes/1")
NEUTRAL_MINES_PROFILE = Profile(slice="neutralisation-mines/1")
NEUTRAL_PROTECTED_ENVELOPES_PROFILE = Profile(slice="enveloppes-protections-neutres/1")

ARMED_NEUTRALS_PROFILE = Profile(slice="flottes-neutres-armees/1")
MP_LOADING_RIGHTS_PROFILE = Profile(slice="droits-chargement-mp/1")
ALI_INTELLIGENCE_PROFILE = Profile(slice="renseignements-ali/1")
STATIC_TREASURES_PROFILE = Profile(slice="tresors-statiques/1")
TERMINAL_TREASURES_PROFILE = Profile(slice="tresors-statiques/2")
TREASURE_FAMILIES_PROFILE = Profile(slice="tresors-statiques/3")
WORLD_CAPTURE_TREASURES_PROFILE = Profile(slice="tresors-capture-monde/1")
WORLD_GIFT_TREASURES_PROFILE = Profile(slice="tresors-cadeau-monde/1")
TREASURE_UNLOAD_PROFILE = Profile(slice="tresors-dechargement/1")
TREASURE_TRANSFER_PROFILE = Profile(slice="tresors-transferts/1")
TREASURE_DIRECT_MOVE_PROFILE = Profile(slice="tresors-trajet-direct/1")
FLEET_GIFT_TREASURES_PROFILE = Profile(slice="tresors-cadeau-flotte/1")
DEPLETED_FLEET_TREASURES_PROFILE = Profile(slice="tresors-flotte-videe/1")
EMPTY_FLEET_CAPTURE_TREASURES_PROFILE = Profile(slice="tresors-capture-flotte-vide/1")
TREASURE_WEB_PROFILE = Profile(slice="tresors-web/1")
TREASURE_ROUTE_PROFILE = Profile(slice="tresors-trajets-ordinaires/1")
TREASURE_PIRACY_PROFILE = Profile(slice="tresors-piratage/1")
MERCHANT_RELOAD_PROFILE = Profile(slice="marchand-livraisons-reprises/1")
TREASURE_BLACK_HOLE_PROFILE = Profile(slice="tresors-traversee-trou-noir/1")
MP_CONTENTION_PROFILE = Profile(slice="chargements-mp-concurrents/1")
MP_LOAD_REPORT_PROFILE = Profile(slice="rapport-chargements-mp/1")
# Lot « Alliances » (NBL-D170) : base `rapport-chargements-mp/1`, déclarations « A : j » et « E : j » et leurs effets.
ALLIANCES_PROFILE = Profile(slice="alliances/1")
EXPLORER_DISCOVERY_PROFILE = Profile(slice="explorateur-decouvertes/1")
EXPLORER_MEVA_PROFILE = Profile(slice="explorateur-meva/1")
EXPLORER_MEVA_MINES_PROFILE = Profile(slice="explorateur-meva-mines/1")
MISSIONARY_POSSESSION_PROFILE = Profile(slice="missionnaire-possession/1")
MISSIONARY_CONVERTS_PROFILE = Profile(slice="missionnaire-convertis/1")
MISSIONARY_CONVERSION_PROFILE = Profile(slice="missionnaire-conversion/1")
MISSIONARY_EMIGRATION_PROFILE = Profile(slice="missionnaire-emigration/1")
MISSIONARY_DECONVERSION_PROFILE = Profile(slice="missionnaire-deconversion/1")
MISSIONARY_PENALTIES_PROFILE = Profile(slice="missionnaire-penalites/1")
MISSIONARY_JIHAD_PROFILE = Profile(slice="missionnaire-jihad/1")
# Lot C5 de la cargaison de populations (NBL-D130) : base `missionnaire-jihad/1`, maillon C1 et C2.
MISSIONARY_CARGO_PROFILE = Profile(slice="missionnaire-cargaison/1")
ROBOTRON_DESTRUCTIONS_PROFILE = Profile(slice="robotron-destructions/1")
ROBOTRON_COMBAT_PROFILE = Profile(slice="robotron-combat/1")
ROBOTRON_ROBOTS_PROFILE = Profile(slice="robotron-robots/1")
ROBOTRON_CONSTRUCTION_PROFILE = Profile(slice="robotron-construction/1")
ROBOTRON_ATTACK_PROFILE = Profile(slice="robotron-attaque/1")
ROBOTRON_EMIGRATION_PROFILE = Profile(slice="robotron-emigration/1")
ROBOTRON_BOMB_PROFILE = Profile(slice="robotron-bombe/1")
# Lot C1 de la mécanique commune (docs/cargaison-populations.md) : base `robotron-bombe/1`.
POPULATION_CARGO_PROFILE = Profile(slice="cargaison-populations/1")
# Lot C3 : déclarations CP/DP, monde d'autrui et chargements concurrents (NBL-D119), base `cargaison-populations/1`.
POPULATION_RIGHTS_PROFILE = Profile(slice="cargaison-populations/2")
# Lot C4 : déchargement sur un monde sans population, prise du monde (NBL-D125), base `cargaison-populations/2`.
POPULATION_CAPTURE_PROFILE = Profile(slice="cargaison-populations/3")
# Lot R8 du Robotron (NBL-D136) : base `cargaison-populations/3`, robots transportés.
ROBOT_CARGO_PROFILE = Profile(slice="robotron-cargaison/1")
# Lot R9 du Robotron (NBL-D145) : base `robotron-cargaison/1`, tirs sur les populations et les industries.
WORLD_FIRE_PROFILE = Profile(slice="robotron-tirs/1")
# Lot « Martyrs » (NBL-D179) : base `missionnaire-cargaison/1`, tirs sur les populations et les industries, martyrs.
MISSIONARY_WORLD_FIRE_PROFILE = Profile(slice="missionnaire-tirs/1")
# Lot S1 (NBL-D268) : partie complète, les sept classes réunies ; tête commune des quatre chaînes
# (principale, Missionnaire, Robotron, Explorateur). Non lançable et corrigé sur place jusqu'à la fin du lot S4.
COMPLETE_PROFILE = Profile(slice="complet/1")
# Mode CRUEL (NBL-D468) : les règles de `complet/1`, sans les ordres de diplomatie.
CRUEL_PROFILE = Profile(slice="cruel/1")
# R02 § VI.6.2 : P met en valeur la population, CM la capacité minière.
MEVA_EFFECTS = ("P", "CM")


def complete_supported(profile: Profile) -> bool:
    """Lot S1 (NBL-D268) : profil de partie complète `complet/1`, tête commune des quatre chaînes.

    Vrai dans `complet/1` et dans `cruel/1`, qui en suit toutes les règles (NBL-D468). Il est en tête de `alliances_supported`, `missionary_world_fire_supported`,
    `robotron_world_fire_supported` et `explorer_meva_mines_supported` : tous les prédicats de ces chaînes
    deviennent vrais dans ce profil, et dans lui seul. Une branche qui supposait une seule chaîne, et une levée
    résolue pour la partie complète, sont gardées par ce prédicat au site même ; ailleurs, rien ne change.
    """
    return profile in (COMPLETE_PROFILE, CRUEL_PROFILE)


def diplomacy_supported(profile: Profile) -> bool:
    """Faux dans `cruel/1` seul : ni déclarations, ni cadeaux, ni flotte en paix, ni échanges entre joueurs (NBL-D469)."""
    return profile != CRUEL_PROFILE


def alliances_supported(profile: Profile) -> bool:
    """Lot « Alliances » (NBL-D170) : « A : j », « E : j » et leurs effets (R02 § VII.3.1 p. 42)."""
    return profile == ALLIANCES_PROFILE or complete_supported(profile)


def mp_load_report_supported(profile: Profile) -> bool:
    return profile == MP_LOAD_REPORT_PROFILE or alliances_supported(profile)


def mp_contention_supported(profile: Profile) -> bool:
    return profile == MP_CONTENTION_PROFILE or mp_load_report_supported(profile)


def treasure_black_hole_supported(profile: Profile) -> bool:
    return profile == TREASURE_BLACK_HOLE_PROFILE or mp_contention_supported(profile)


def merchant_reload_supported(profile: Profile) -> bool:
    return profile == MERCHANT_RELOAD_PROFILE or treasure_black_hole_supported(profile)


def treasure_piracy_supported(profile: Profile) -> bool:
    return profile == TREASURE_PIRACY_PROFILE or merchant_reload_supported(profile)


def treasure_route_supported(profile: Profile) -> bool:
    return profile == TREASURE_ROUTE_PROFILE or treasure_piracy_supported(profile)


def treasure_ambush_supported(profile: Profile) -> bool:
    """Lot Q, bloc D (Q26, NBL-D247) : porteur de trésor pris en embuscade sur son trajet, là où le trajet d'un porteur
    est admis (`treasure_route_supported`) ; avant, `contenant_de_tresor_non_statique`."""
    return treasure_route_supported(profile)


def treasure_web_supported(profile: Profile) -> bool:
    return profile == TREASURE_WEB_PROFILE or treasure_route_supported(profile)


def treasure_empty_fleet_capture_supported(profile: Profile) -> bool:
    return profile == EMPTY_FLEET_CAPTURE_TREASURES_PROFILE or treasure_web_supported(profile)


def treasure_fleet_depletion_supported(profile: Profile) -> bool:
    return profile == DEPLETED_FLEET_TREASURES_PROFILE or treasure_empty_fleet_capture_supported(profile)


def treasure_fleet_gift_supported(profile: Profile) -> bool:
    return profile == FLEET_GIFT_TREASURES_PROFILE or treasure_fleet_depletion_supported(profile)


def treasure_direct_move_supported(profile: Profile) -> bool:
    return profile == TREASURE_DIRECT_MOVE_PROFILE or treasure_fleet_gift_supported(profile)


def treasure_transfer_supported(profile: Profile) -> bool:
    return profile == TREASURE_TRANSFER_PROFILE or treasure_direct_move_supported(profile)


def treasure_unload_supported(profile: Profile) -> bool:
    return profile == TREASURE_UNLOAD_PROFILE or treasure_transfer_supported(profile)


def treasure_world_gift_supported(profile: Profile) -> bool:
    return profile == WORLD_GIFT_TREASURES_PROFILE or treasure_unload_supported(profile)


def treasure_world_capture_supported(profile: Profile) -> bool:
    return profile == WORLD_CAPTURE_TREASURES_PROFILE or treasure_world_gift_supported(profile)


def treasure_families_supported(profile: Profile) -> bool:
    return profile == TREASURE_FAMILIES_PROFILE or treasure_world_capture_supported(profile)


def treasure_collections_supported(profile: Profile) -> bool:
    return profile == TERMINAL_TREASURES_PROFILE or treasure_families_supported(profile)


def static_treasures_supported(profile: Profile) -> bool:
    # Ces profils gardent un catalogue de trésors figé et des supports contrôlés.
    return profile == STATIC_TREASURES_PROFILE or treasure_collections_supported(profile)


def ali_intelligence_supported(profile: Profile) -> bool:
    return profile == ALI_INTELLIGENCE_PROFILE or static_treasures_supported(profile)


def mp_loading_rights_supported(profile: Profile) -> bool:
    return profile == MP_LOADING_RIGHTS_PROFILE or ali_intelligence_supported(profile)


def armed_neutrals_supported(profile: Profile) -> bool:
    return profile == ARMED_NEUTRALS_PROFILE or mp_loading_rights_supported(profile)


def neutral_protected_envelopes_supported(profile: Profile) -> bool:
    return profile == NEUTRAL_PROTECTED_ENVELOPES_PROFILE or armed_neutrals_supported(profile)


def neutral_mines_supported(profile: Profile) -> bool:
    return profile == NEUTRAL_MINES_PROFILE or neutral_protected_envelopes_supported(profile)


def world_gift_supported(profile: Profile) -> bool:
    return profile == WORLD_GIFT_PROFILE or neutral_mines_supported(profile)


def contested_plunder_supported(profile: Profile) -> bool:
    return profile == CONTESTED_PLUNDER_PROFILE or world_gift_supported(profile)


def cargo_ownership_supported(profile: Profile) -> bool:
    return profile == CARGO_OWNERSHIP_PROFILE or contested_plunder_supported(profile)


def plunder_declarations_supported(profile: Profile) -> bool:
    return profile == PLUNDER_DECLARATIONS_PROFILE or cargo_ownership_supported(profile)


def fleet_gift_supported(profile: Profile) -> bool:
    return profile == FLEET_GIFT_PROFILE or plunder_declarations_supported(profile)


def frozen_names_supported(profile: Profile) -> bool:
    return profile == FROZEN_NAMES_PROFILE or fleet_gift_supported(profile)


def published_names_supported(profile: Profile) -> bool:
    return profile == PUBLISHED_NAMES_PROFILE or frozen_names_supported(profile)


def pirate_plunder_supported(profile: Profile) -> bool:
    return profile == PIRATE_PLUNDER_PROFILE or published_names_supported(profile)


def piracy_supported(profile: Profile) -> bool:
    return profile == PIRACY_PROFILE or pirate_plunder_supported(profile)


def world_plunder_supported(profile: Profile) -> bool:
    return profile == WORLD_PLUNDER_PROFILE or piracy_supported(profile)


def merchant_world_conversion_supported(profile: Profile) -> bool:
    return profile == MERCHANT_WORLD_CONVERSION_PROFILE or world_plunder_supported(profile)


def merchant_fleet_conversion_supported(profile: Profile) -> bool:
    return profile == MERCHANT_FLEET_CONVERSION_PROFILE or merchant_world_conversion_supported(profile)


def protection_probe_supported(profile: Profile) -> bool:
    return (profile in (PROTECTION_PROBE_PROFILE, PROBE_CAPTURE_PILOT_PROFILE)
            or merchant_fleet_conversion_supported(profile))


def empty_fleet_capture_supported(profile: Profile) -> bool:
    return profile == EMPTY_FLEET_CAPTURE_PROFILE or protection_probe_supported(profile)


def merchant_conversion_supported(profile: Profile) -> bool:
    return profile == MERCHANT_CONVERSION_PROFILE or empty_fleet_capture_supported(profile)


def merchant_trade_supported(profile: Profile) -> bool:
    return profile in (MERCHANT_TRADE_PROFILE, TRADE_PILOT_PROFILE) or merchant_conversion_supported(profile)


def black_hole_traversal_supported(profile: Profile) -> bool:
    return profile == BLACK_HOLE_TRAVERSAL_PROFILE or merchant_trade_supported(profile)


def black_hole_emigration_supported(profile: Profile) -> bool:
    return profile == BLACK_HOLE_EMIGRATION_PROFILE or black_hole_traversal_supported(profile)


def mining_workforce_supported(profile: Profile) -> bool:
    return profile == MINING_WORKFORCE_PROFILE or black_hole_emigration_supported(profile)


def local_mining_workforce_supported(profile: Profile) -> bool:
    """NBL-D13 : main-d'œuvre locale de la mine et activité enregistrée.

    T09z-e reprend D13 sans passer par `mining_workforce_supported`, dont la
    chaîne activerait aussi le nommage, les protections mixtes, etc. Le lot M3
    (`missionnaire-conversion/1`) le reprend de même.
    """
    return (mining_workforce_supported(profile) or explorer_meva_mines_supported(profile)
            # Lot M3 : une mine prise par conversion ne doit pas sortir de la tranche au tour suivant.
            or missionary_conversion_supported(profile))


def world_naming_supported(profile: Profile) -> bool:
    return profile == WORLD_NAMING_PROFILE or mining_workforce_supported(profile)


def mixed_protection_fire_supported(profile: Profile) -> bool:
    return profile == MIXED_PROTECTIONS_PROFILE or world_naming_supported(profile)


def ambush_suppression_supported(profile: Profile) -> bool:
    return profile in (AMBUSH_SUPPRESSION_PROFILE, COMBAT_PILOT_PROFILE) or mixed_protection_fire_supported(profile)


def fleet_ambush_supported(profile: Profile) -> bool:
    return profile == FLEET_AMBUSH_PROFILE or ambush_suppression_supported(profile)


def fleet_destruction_supported(profile: Profile) -> bool:
    return profile == FLEET_DESTRUCTION_PROFILE or fleet_ambush_supported(profile)


def mining_conventions_supported(profile: Profile) -> bool:
    # Lot M3 : `missionnaire-conversion/1` se greffe sur `mines-conventions/1`.
    # Lot R2 : `robotron-combat/1` aussi.
    return (profile in (MINING_CONVENTIONS_PROFILE, MINING_PILOT_PROFILE) or fleet_destruction_supported(profile)
            or missionary_conversion_supported(profile) or robotron_combat_supported(profile))


def concentrated_fire_supported(profile: Profile) -> bool:
    return profile == CONCENTRATED_FIRE_PROFILE or mining_conventions_supported(profile)


def probe_surplus_supported(profile: Profile) -> bool:
    return profile == PROBE_SURPLUS_PROFILE or concentrated_fire_supported(profile)


def protection_fire_supported(profile: Profile) -> bool:
    return profile == PROTECTION_FIRE_PROFILE or probe_surplus_supported(profile)


def blockade_supported(profile: Profile) -> bool:
    return profile in (BLOCKADE_PROFILE, EXTENDED_PILOT_PROFILE) or protection_fire_supported(profile)


def mine_blockade_supported(profile: Profile) -> bool:
    """NBL-D51 et NBL-D55 : blocage IV.7 d'une mine industrielle possédée.

    Tout profil qui relève le blocage industriel (`blocage-industriel/1` et ses
    successeurs, `missionnaire-conversion/1` compris) relève aussi celui d'une
    mine, au lieu du refus `blocage_industriel_minier_hors_tranche`. Seuls des
    tours autrefois refusés changent : un tour déjà résolu reste identique.
    Sans D13, l'instantané suivant admet l'activité ainsi bloquée.
    """
    return blockade_supported(profile)


def blockade_retake_supported(profile: Profile) -> bool:
    """NBL-D50 et NBL-D55 : relevé du blocage repris aux étapes de capture et de piratage.

    Un monde qui change de propriétaire ou d'orbite à l'une de ces étapes
    automatiques reprend son relevé pour la seule activité de la mise au point,
    au lieu du refus `blocage_industriel_variable_hors_tranche`. Mêmes profils
    que le blocage.
    """
    return blockade_supported(profile)


def blockade_follow_supported(profile: Profile) -> bool:
    """NBL-D103 : relevé du blocage repris après chaque phase du tour (lot P2).

    Le budget des UP reste engagé au poids 1 ; le relevé est repris, pour la
    seule activité de la mise au point, chaque fois que l'orbite, le
    propriétaire, la défense ou la population d'un site change (arrivée,
    départ, tir, construction, sondage, transfert, émigration…), au lieu des
    refus `blocage_industriel_variable_hors_tranche` et
    `emigration_et_blocage_hors_tranche`. Mêmes profils que le blocage. Un tour
    déjà résolu donne le même résultat.
    """
    return blockade_supported(profile)


def mine_workforce_settlement_supported(profile: Profile) -> bool:
    """NBL-D13 et NBL-D89 : industries actives d'une mine selon sa main-d'œuvre, à la mise au point.

    Les profils dotés de D13 (`local_mining_workforce_supported`) et, depuis le
    lot P4 (NBL-D89), tout profil du blocage industriel : `blocage-industriel/1`
    et chaque profil qui en reprend le blocage, Robotron compris. L'extraction
    part de la population nette (émigration et naissances comprises) moins les
    ouvriers des autres tâches ; l'extraction se retire aussi des industries
    actives. Cela remplace les refus `industrie_et_main_d_oeuvre_miniere_hors_tranche`,
    `emigration_et_mine_hors_tranche` et `croissance_et_main_d_oeuvre_miniere_hors_tranche`.
    Un tour déjà résolu donne le même résultat. Sans D13 propre au profil, le
    rapport ne publie pas l'activité et elle ne limite pas le budget du tour suivant.
    """
    return local_mining_workforce_supported(profile) or blockade_supported(profile)


def capture_fallback_supported(profile: Profile) -> bool:
    """Lot P3 de la parité (NBL-D105) : règles complètes de capture là seulement où la base refuse.

    Tout profil de la capture ordinaire (`capture-ordinaire/1` et chaque profil qui la
    reprend). À l'étape de capture, un monde que la base refuse suit, lui seul, les règles
    déjà retenues ailleurs : enveloppes vides selon D15 (`capture-enveloppes/1`), protections
    du neutre comptées comme un camp (`enveloppes-protections-neutres/1`), mine disputée
    neutralisée (`neutralisation-mines/1`, comme NBL-D52 pour M3). Cela remplace les refus
    `enveloppe_tierce_sur_monde_protege_hors_tranche`, `enveloppe_plusieurs_camps_hors_tranche`,
    `posture_enveloppe_capturee_hors_tranche`, `enveloppe_monde_sans_population_hors_tranche`,
    `enveloppe_protection_neutre_hors_tranche` et `neutralisation_miniere_hors_tranche`. Un
    monde que la base classe garde son issue ; la projection des rencontres reste celle du
    profil (`empty_fleet_capture_supported`). Sans effet là où le profil porte déjà ces règles.
    """
    return capture_supported(profile)


def mine_capture_fallback_supported(profile: Profile) -> bool:
    """Lot P5 de la parité (NBL-D106) : D09 là où la base refuse la prise d'une mine.

    Tout profil doté de mines (`mining_supported`). Là où D09 manque (`mines-ordinaires/1` à
    `combat-chaines/1`, `capture-ordinaire/1`, `fuite-directe/1`, `blocage-industriel/1`,
    `pilote-ordinaire/3`, `tirs-concentres/1`, `tirs-protections/1`, `sondage-cargaison/2`), une mine
    prise à l'étape de capture ou par émigration suit `mines-conventions/1` : compteur du preneur à 1,
    capacité acquise et stock conservés, ni croissance ni extraction au tour de la prise ; une mine
    disputée est neutralisée (NBL-D105). Cela remplace `capture_ordinaire_de_mine_hors_tranche` et
    `compteur_capture_miniere_hors_tranche`. Sans effet là où le profil porte déjà D09.
    """
    return mining_supported(profile)


def mine_workforce_fallback_supported(profile: Profile) -> bool:
    """Lot P5 de la parité (NBL-D106) : NBL-D89 hors blocage.

    Tout profil doté de mines. Ceux qui n'ont ni D13 ni le blocage (`mines-ordinaires/1` à
    `combat-chaines/1`, `capture-ordinaire/1`, `fuite-directe/1`) comptent à la mise au point la
    main-d'œuvre d'une mine selon D13, comme `mine_workforce_settlement_supported` depuis le lot P4,
    au lieu des refus `industrie_et_main_d_oeuvre_miniere_hors_tranche`,
    `emigration_et_mine_hors_tranche` et `croissance_et_main_d_oeuvre_miniere_hors_tranche`. Le
    rapport ne publie toujours pas l'activité et elle ne limite pas le budget. Sans effet ailleurs.
    """
    return mining_supported(profile)


def blockade_fallback_supported(profile: Profile) -> bool:
    """Lot P5 de la parité (NBL-D106) : blocage IV.7 de `blocage-industriel/1` là où la base refuse.

    `capture-ordinaire/1` et `fuite-directe/1` relèvent le blocage industriel avec les règles
    de `blocage-industriel/1` (`_blockade_rules`), au lieu du refus
    `blocage_production_hors_tranche`. Sans effet dans les profils qui ont déjà le blocage.
    """
    return capture_supported(profile)


def empty_fleet_fallback_supported(profile: Profile) -> bool:
    """Lot P5 de la parité (NBL-D107) : D15 pour une enveloppe sur un monde protégé, hors capture.

    Dans les profils où les enveloppes vides sont neutralisées sans capture
    (`construction_supported` sans `capture_supported`), une enveloppe sur un monde protégé suit
    D15 au lieu du refus `capture_de_flotte_vide_sur_monde_protege` : les VI et VP du monde sont
    le seul camp en guerre ; l'enveloppe passe au propriétaire du monde, ou devient neutre sur un
    monde neutre. Sans posture de guerre dans ces profils, elle reste en paix (NBL-D107).
    """
    return construction_supported(profile)


def _blockade_rules(profile: Profile) -> Profile:
    """Profil dont le blocage industriel s'applique : `blocage-industriel/1` pour `capture-ordinaire/1`
    et `fuite-directe/1` (NBL-D106), le profil lui-même ailleurs."""
    if blockade_fallback_supported(profile) and not blockade_supported(profile):
        return BLOCKADE_PROFILE
    return profile


# NBL-D160 (lot P7) : motif d'issue d'un ordre de production que le budget du poids 1 ne couvre plus.
HIDDEN_BUDGET_REFUSAL = "budget_du_poids_1_insuffisant"


def hidden_blockade_supported(profile: Profile) -> bool:
    """Lot Q, bloc F (Q41) : part du blocage industriel dans `hidden_budget_supported`, lue par l'aperçu."""
    return capture_supported(profile) and blockade_supported(_blockade_rules(profile))


def hidden_budget_supported(profile: Profile) -> bool:
    """NBL-D160 (lot P7) : exécution partielle d'un budget réduit après le rapport.

    Profils où le budget du poids 1 peut être plus bas que celui que l'instantané décrit : le blocage
    industriel (`blockade_supported`, `capture-ordinaire/1` et `fuite-directe/1` compris depuis NBL-D106)
    et la surpopulation d'ouverture (`population_supported`). Quand les dépenses d'un monde tiennent dans le
    budget d'ouverture mais plus dans celui du poids 1, les ordres s'exécutent par poids, puis dans l'ordre
    de saisie (NBL-D40), et ceux qui ne tiennent plus sont refusés (`HIDDEN_BUDGET_REFUSAL`), au lieu du refus
    `budget_de_production_insuffisant` du tour entier. Un tour déjà résolu donne le même résultat.
    """
    return population_supported(profile) or hidden_blockade_supported(profile)


def combat_fallback_supported(profile: Profile) -> bool:
    """Lot P8 de la parité (NBL-D163 à NBL-D168) : règles complètes du combat là seulement où le profil refuse.

    Tout profil doté des tirs de flotte (`duel_supported`). Au poids 14, une situation que le profil refusait suit :

    - NBL-D163 (classe (a)) : les chaînes, cycles et tirs concentrés (`combat-chaines/1`, D11 de
      `tirs-concentres/1`), la flotte vidée par un tir ou en fuite (`flottes-videes/1`), la fuite d'un saut direct
      (`fuite-directe/1`) et la répartition D12 des protections mixtes (`tirs-protections-mixtes/1`), au lieu de
      `combat_multilateral_hors_tranche`, `tirs_concentres_hors_tranche`, `combat_flotte_detruite_hors_tranche`,
      `fuite_flotte_detruite_hors_tranche`, `fuite_combat_hors_tranche` et
      `repartition_protections_mixtes_hors_tranche` ;
    - NBL-D164 : un tir dont la flotte tireuse ou la cible n'a aucun vaisseau au poids 14 est sans effet sur sa
      cible, motivé (`flotte_vide`, `cible_vide`), au lieu de `combat_flotte_vide_hors_tranche` ; le tir d'une flotte
      armée sur une cible vide reste une agression (il déclenche les tirs conditionnels), celui d'une flotte vide non ;
    - NBL-D165 : une flotte qui quitte son monde par un trajet fuit comme par un saut direct (§ VII.1.6), aussi sous
      plusieurs tirs ou quand son tireur est visé, au lieu de `fuite_combat_hors_tranche` et
      `fuite_combat_non_isole_hors_tranche` ;
    - NBL-D166 : un trajet par un monde dont les protections sont visées au même tour lit l'état d'après ces tirs,
      au lieu de `traversee_monde_vise_hors_tranche` ;
    - NBL-D167 : une flotte vidée par une embuscade est immobilisée au monde de l'embuscade (§ VII.1.5), au lieu de
      `embuscade_flotte_detruite_hors_tranche` ;
    - NBL-D168 : plusieurs tirs sur les protections d'un même monde suivent D11, D12, puis le prorata de NBL-D60,
      au lieu de `tirs_concentres_protections_hors_tranche`.

    Un tour que le profil résolvait donne le même résultat : chaque règle ne joue que là où il levait.
    """
    return duel_supported(profile)


def flee_supported(profile: Profile) -> bool:
    return profile == FLEE_PROFILE or blockade_supported(profile)


def capture_supported(profile: Profile) -> bool:
    return profile == CAPTURE_PROFILE or flee_supported(profile)


def combat_chains_supported(profile: Profile) -> bool:
    return profile == COMBAT_CHAINS_PROFILE or capture_supported(profile)


def observation_research_supported(profile: Profile) -> bool:
    return profile == OBSERVATION_RESEARCH_PROFILE or combat_chains_supported(profile)


def combat_research_supported(profile: Profile) -> bool:
    return profile == COMBAT_RESEARCH_PROFILE or observation_research_supported(profile)


def population_supported(profile: Profile) -> bool:
    return profile == POPULATION_PROFILE or combat_research_supported(profile)


def industry_supported(profile: Profile) -> bool:
    return profile == INDUSTRY_PROFILE or population_supported(profile)


def research_supported(profile: Profile) -> bool:
    return profile in (RESEARCH_PROFILE, ORDINARY_PILOT_PROFILE) or industry_supported(profile)


def radar_supported(profile: Profile) -> bool:
    return profile == RADAR_PROFILE or research_supported(profile)


def world_transfers_supported(profile: Profile) -> bool:
    return profile == WORLD_TRANSFERS_PROFILE or radar_supported(profile)


def logistics_supported(profile: Profile) -> bool:
    return profile == LOGISTICS_PROFILE or world_transfers_supported(profile)


def route_supported(profile: Profile) -> bool:
    return (profile in (ROUTE_PROFILE, COMPLETION_PROFILE)
            or missionary_possession_supported(profile) or robotron_destructions_supported(profile)
            or explorer_discovery_supported(profile) or logistics_supported(profile))


def missionary_possession_supported(profile: Profile) -> bool:
    """Premier lot du Missionnaire : 5 points par monde possédé (R02 § VI.4, NBL-D45).

    Conversion, Jihad, martyrs et pénalités de combat restent hors tranche.
    Le profil reprend les trajets ordinaires, où toutes les flottes sont en paix.
    Le lot M2 (`missionnaire-convertis/1`) le prolonge sans autre mécanique.
    """
    return profile == MISSIONARY_POSSESSION_PROFILE or missionary_converts_supported(profile)


def missionary_converts_supported(profile: Profile) -> bool:
    """Lot M2 : convertis dans l'état, capture par conversion complète et points.

    R02 § III.1.5, § VI.4 et § VI.4.2, NBL-D46 et NBL-D47. Pas de conversion
    automatique (M3), ni d'ordres E x C / E x P (M4). Ce profil ne rejoint
    aucun autre maillon que celui de M1.
    """
    return profile == MISSIONARY_CONVERTS_PROFILE or missionary_conversion_supported(profile)


def missionary_conversion_supported(profile: Profile) -> bool:
    """Lot M3 : conversion automatique et conflit de Foi (R02 § VI.4.2, § VIII.1).

    Le profil reprend M1 et M2 sur la base de `mines-conventions/1`, la plus
    petite qui admet des flottes en guerre (§ VII.3.4 p. 43) avec le blocage
    IV.7 et la capture d'une mine selon D09. Capture par conversion et capture
    ordinaire selon NBL-D48 (enveloppes selon D15), mondes de Foi selon NBL-D52
    (D15 et neutralisation d'une mine disputée), mines et relevé du blocage
    selon NBL-D50, blocage d'une mine selon NBL-D51, main-d'œuvre minière D13,
    visibilité selon NBL-D49.
    Jihad, martyrs, pénalités de combat et déconversion restent hors tranche ;
    E x C et E x P sont raccordés par le lot M4, qui reprend tout ce profil.
    """
    return profile == MISSIONARY_CONVERSION_PROFILE or missionary_emigration_supported(profile)


def missionary_emigration_supported(profile: Profile) -> bool:
    """Lot M4 : émigration de convertis « E x C » et « E x P » (R02 § IV.2 pp. 14–15).

    Le profil reprend M3 sans autre mécanique. Les convertis émigrés restent à
    leur Foi, qui est réputée avoir émigré pour la capture au poids 5 ; « E x P »
    se répartit au prorata selon NBL-D53 ; des convertis d'une autre Foi arrivés
    au poids 5 entrent dans le conflit de Foi de l'étape « Conversion » (NBL-D54).
    Les chargements et déchargements de populations restent hors tranche : la
    base ne transporte aucune population dans les flottes. Le lot M5 reprend
    tout ce profil.
    """
    return profile == MISSIONARY_EMIGRATION_PROFILE or missionary_deconversion_supported(profile)


def missionary_deconversion_supported(profile: Profile) -> bool:
    """Lot M5 : déchargement de PC et déconversion (R02 § VI.4.3 p. 31, § VIII.1 p. 46).

    Le profil reprend M4 et y raccorde l'ordre « F_f D (x) PC » au poids 9 :
    déchargement sur tout monde ordinaire (NBL-D56), une chance sur deux par PC
    de déconvertir un converti, tirée PC par PC (NBL-D57), et règles complètes
    de capture de D52 sur tous les mondes (NBL-D58). Les points du Marchand
    restent hors tranche : la base n'admet pas le Marchand. Le lot M6 reprend
    tout ce profil.
    """
    return profile == MISSIONARY_DECONVERSION_PROFILE or missionary_penalties_supported(profile)


def missionary_penalties_supported(profile: Profile) -> bool:
    """Lot M6 : tirs du Missionnaire et pénalités de destruction (R02 § VI.4 p. 29).

    Le profil reprend M5 et admet les tirs directs, conditionnels et sur
    protections du Missionnaire. Il perd 1 point par vaisseau qu'il détruit en
    combat (NBL-D59) ; dans un tir concentré, les pertes communes sont réparties
    entre tireurs au prorata de leur puissance exacte (NBL-D60). Le Jihad n'existe
    pas dans ce profil, l'exception « sauf Jihad » ne s'y applique donc jamais.
    Aucun ordre de la base ne tue de population ni ne détruit d'industrie : les
    martyrs et le tir sélectif des VP restent hors tranche (NBL-D61). Le lot M7
    reprend tout ce profil.
    """
    return profile == MISSIONARY_PENALTIES_PROFILE or missionary_jihad_supported(profile)


def missionary_jihad_supported(profile: Profile) -> bool:
    """Lot M7 : le Jihad (R02 § VI.4 et § VI.4.1 p. 29, § VIII.1 pp. 46–47).

    Le profil reprend M6 et raccorde l'ordre « J:j » au poids 1 (NBL-D62), le
    +4 en ATT contre la cible au-delà du maximum (NBL-D63), les 2 points par
    vaisseau détruit en Jihad sans pénalité D59 (NBL-D64) et les compteurs de
    corruption des mondes, publiés au Missionnaire (NBL-D65). Martyrs,
    populations, industries et bombe restent hors tranche (NBL-D66). Le lot C5 (`missionnaire-cargaison/1`)
    reprend tout ce profil.
    """
    return profile == MISSIONARY_JIHAD_PROFILE or missionary_population_cargo_supported(profile)


def missionary_population_cargo_supported(profile: Profile) -> bool:
    """Lot C5 (`missionnaire-cargaison/1`) : maillon de la chaîne du Missionnaire qui reprend M7 (NBL-D130).

    Seul prédicat de chaîne du lot : il fait reprendre au profil tout `missionnaire-jihad/1` et rend vrai
    `population_cargo_supported` (lots C1 et C2, sans C3 ni C4) ; la mécanique propre au lot est lue par
    `convert_cargo_supported`.
    """
    return profile == MISSIONARY_CARGO_PROFILE or missionary_world_fire_supported(profile)


def missionary_world_fire_supported(profile: Profile) -> bool:
    """Lot « Martyrs » (`missionnaire-tirs/1`) : maillon de la chaîne du Missionnaire qui reprend C5 (NBL-D179).

    Seul prédicat de chaîne du lot ; il rend vrais `world_fire_supported` (mécanique du lot R9) et
    `world_fire_martyrs_supported` (convertis d'un monde tués par un tir, martyrs et points).
    """
    return profile == MISSIONARY_WORLD_FIRE_PROFILE or complete_supported(profile)


def world_fire_martyrs_supported(profile: Profile) -> bool:
    """Lot « Martyrs » : « F_f * P » sur un monde qui porte des convertis (R02 § VII.1.1 p. 36, § VI.4 p. 29).

    Perte de populations partagée au prorata N / C (NBL-D53, `_split_cargo_loss`), chaque catégorie entre les
    tireurs au prorata de leur puissance (NBL-D60) (NBL-D179) ; 2 points par martyr à la Foi, sauf tué par sa Foi ou
    par la cible de son Jihad (NBL-D180) ; Missionnaire tireur −1 par population ou industrie détruite, +2 en Jihad
    ou sur un monde corrompu par sa cible, Empereur et Antiquaire −1 par population (NBL-D181) ; monde vidé neutre,
    sans convertis (NBL-D182). Plusieurs Foi sur le monde au poids 14 : hors tranche (NBL-D183).
    """
    return missionary_world_fire_supported(profile)


def convert_cargo_supported(profile: Profile) -> bool:
    """Lot C5 : convertis transportés, « C x C », « D x C », « C x P », « D x P » (R02 § V.3, § VI.4, § VIII.1).

    Seul un Missionnaire charge ses convertis, depuis son propre monde (« Un missionnaire est le seul à pouvoir
    charger ses convertis ») ; il les décharge sur son propre monde au poids 5, où ils arrivent comme des
    convertis émigrés de sa Foi (NBL-D54, NBL-D131). « C x P » et « D x P » gardent le rapport N / C au prorata de
    NBL-D53 (NBL-D132). Les convertis à bord ne convertissent pas, ne comptent pas pour les points et ne sont pas
    déconvertis (NBL-D133). Au combat, la perte de populations se partage au prorata N / C ; les convertis tués
    sont des martyrs (2 points à leur Foi, sauf tués par la cible de son Jihad) et des populations détruites pour
    le tireur (NBL-D134). Mondes d'autrui, mondes neutres, déclarations « CP » et « DP » restent hors tranche
    (NBL-D135).
    """
    return missionary_population_cargo_supported(profile)


def robotron_destructions_supported(profile: Profile) -> bool:
    """Lot R1 du Robotron : admission et 2 points par vaisseau détruit (R02 § VI.5 p. 31, NBL-D67).

    Le profil reprend les trajets ordinaires (`trajet-ordinaire/1`) et n'ajoute
    aucun ordre. Le Robotron y tire comme les autres classes ; chaque VC ou VT
    que son tir isolé détruit au poids 14 lui rapporte 2 points. Robots, attaque
    de robots, robotisation, bombe, populations et industries détruites restent
    hors tranche : la base n'a ni robots ni ordre qui tue une population.
    Comme `missionary_possession_supported`, ce prédicat est le premier maillon
    de la chaîne du Robotron : chaque lot suivant y ajoute son propre prédicat
    (`... or robotron_<lot>_supported(profile)`), qui reprend tout ce profil ;
    le code teste toujours le prédicat, jamais le profil lui-même.
    """
    return profile == ROBOTRON_DESTRUCTIONS_PROFILE or robotron_combat_supported(profile)


def robotron_combat_supported(profile: Profile) -> bool:
    """Lot R2 du Robotron : combats sur la base `mines-conventions/1` (R02 § VI.5 p. 31, § VII.1).

    Le profil reprend R1 sur la base de `mines-conventions/1`, comme M3 pour le
    Missionnaire : flottes en guerre, capture ordinaire, tirs concentrés (D11),
    tirs sur protections, industries. Le Robotron gagne 2 points par vaisseau
    qu'il détruit : sa part d'une perte commune suit NBL-D68 (`split_grouped_loss`
    de D60), les VI et VP qu'il détruit comptent comme vaisseaux (NBL-D69). Le
    dépôt refuse ce que la base ne sait pas résoudre et que le joueur peut
    prévoir (NBL-D70, `combat_guard`). Robots, bombe, populations et industries
    détruites restent hors tranche. Le lot R3 reprend tout ce profil.
    """
    return profile == ROBOTRON_COMBAT_PROFILE or robotron_robots_supported(profile)


def crossed_routes_supported(profile: Profile) -> bool:
    """Trajets croisés : le mouvement d'un autre joueur vers un monde traversé, ou à travers lui, n'est pas une
    interaction (R02 § VII.1.5 p. 40 : une flotte qui se déplace ne fait pas d'embuscade).

    Lot K (NBL-D206) : profils de la garde NBL-D70 (`robotron_combat_supported`). Lot L (NBL-D208) : profils lançables
    sans embuscade de la chaîne des trajets ordinaires (`trajet-ordinaire/1` à `pilote-ordinaire/4`, et
    `robotron-destructions/1` qui reprend `trajet-ordinaire/1`) et tous les profils à embuscade
    (`fleet_ambush_supported`, dont v6, v7, `rapport-chargements-mp/1`, trésors, piratage et alliances), où s'y ajoute le départ d'une flotte d'un autre camp qui se trouvait sur le monde traversé
    (`plan_fleet_ambushes`). Hors périmètre : la chaîne du Missionnaire (conversion, Jihad), les Explorateurs
    (découvertes) et les maillons non lançables sans embuscade, qui lèvent comme avant.
    """
    return (robotron_combat_supported(profile) or fleet_ambush_supported(profile)
            or robotron_destructions_supported(profile)
            or profile in (ROUTE_PROFILE, COMPLETION_PROFILE, CAPTURE_PROFILE, EXTENDED_PILOT_PROFILE,
                           MINING_CONVENTIONS_PROFILE, MINING_PILOT_PROFILE))


def robotron_robots_supported(profile: Profile) -> bool:
    """Lot R3 du Robotron : robots dans l'état du monde (R02 § III.1.5, § IV.4, § VI.5, § VII.4).

    Le profil reprend R2 (et sa garde du dépôt, NBL-D70) sans ordre nouveau. Les
    robots sont amorcés par l'instantané (`Snapshot.robots`, mondes robotisés) :
    la population d'un tel monde est entièrement faite de robots (`P=25R`), qui
    ne croissent pas (NBL-D72), font fonctionner industries et mines (NBL-D73),
    rapportent 20 points par tour au Robotron qui possède le monde, et à lui seul
    (NBL-D74), sont publiés avec la population (NBL-D75), ne meurent pas de
    surpopulation, ne sont pas pris par la capture ordinaire et n'émigrent ni ne
    reçoivent d'émigrants dans ce lot (NBL-D76). Construction, transformation,
    attaque et émigration de robots restent hors tranche (R4 à R6). Le lot R4
    reprend tout ce profil.
    """
    return profile == ROBOTRON_ROBOTS_PROFILE or robotron_construction_supported(profile)


def robotron_construction_supported(profile: Profile) -> bool:
    """Lot R4 du Robotron : construction et transformation de robots (R02 § VI.5.1 p. 32, § VIII.1).

    Le profil reprend R3 et raccorde « M_m C x R » (1 UP par robot, poids 3, robots comptés au
    poids 5) et « M_m T x R F_f | VI | VP » (x/2 vaisseaux, poids 3) et « M_m T x R I » (x/12
    industries, poids 6). Le Robotron seul les donne, sur un monde robotisé qu'il possède : robots et
    humains ne coexistent pas (§ III.1.5 p. 8, NBL-D77) ; x est un multiple du diviseur (NBL-D78) ;
    budget et main-d'œuvre suivent NBL-D79 ; un monde n'est jamais vidé (NBL-D80). Attaque,
    émigration, chargement de robots et bombe restent hors tranche (R5 à R8). Le lot R5 reprend tout
    ce profil.
    """
    return profile == ROBOTRON_CONSTRUCTION_PROFILE or robotron_attack_supported(profile)


def robotron_attack_supported(profile: Profile) -> bool:
    """Lot R5 du Robotron : attaque de robots « F_f T x R » (R02 § VI.5.1 pp. 31–32, § VII.4, § VIII.1).

    Le profil reprend R4 et raccorde l'attaque de robots au poids 14 : la flotte transforme x/2 VC en x
    robots lancés sur son monde d'orbite, après les tirs et les déplacements ; un robot tue 4 populations
    et 4 populations tuent un robot, à l'arrondi inférieur (NBL-D82) ; s'il reste des robots, le Robotron
    prend le monde avec ses protections, même sous des vaisseaux en guerre ; contre des robots, le plus
    grand nombre l'emporte (NBL-D83) ; 2 points par population humaine tuée (NBL-D84) ; VC perdus d'abord
    sous le feu, agression pour le tir conditionnel (NBL-D85). L'ensemble des mondes robotisés varie
    désormais (NBL-D87). Émigration et chargement de robots, bombe et tirs sur les populations restent
    hors tranche (R6 à R9). Le lot R6 reprend tout ce profil.
    """
    return profile == ROBOTRON_ATTACK_PROFILE or robotron_emigration_supported(profile)


def robotron_emigration_supported(profile: Profile) -> bool:
    """Lot R6 du Robotron : émigration de robots « M_m E x R M_n » (R02 § IV.2 p. 15, § VII.4 p. 44, § VIII.1).

    Le profil reprend R5 et raccorde l'émigration de robots au poids 5, « traitée comme une attaque de
    robots » : le propriétaire d'un monde robotisé, quelle que soit sa classe, y émigre des robots à 1 UP
    par robot (NBL-D90), sans vider son monde (NBL-D91) ; sur son propre monde robotisé, ils s'ajoutent ;
    sur un monde neutre, ils le prennent avec ses protections s'il en reste après l'échange de NBL-D82
    (NBL-D92) ; un monde humain, propre ou d'autrui, un monde robotisé d'autrui et les mines restent hors
    tranche (NBL-D93) ; les robots émigrés ne travaillent pas au tour de leur arrivée (NBL-D94).
    Chargement de robots, bombe et tirs sur les populations restent hors tranche (R7 à R9). Le lot R7
    reprend tout ce profil.
    """
    return profile == ROBOTRON_EMIGRATION_PROFILE or robotron_bomb_supported(profile)


def robotron_bomb_supported(profile: Profile) -> bool:
    """Lot R7 du Robotron : la Bombe, « F_f C BOMBE » et « F_f L BOMBE » (R02 § VII.1.4 p. 39, § VIII.1).

    Le profil reprend R6. Toute classe admise (Empereur, Antiquaire, Robotron) construit une bombe au
    poids 15 en transformant 25 VC d'une flotte, qui la transporte ensuite (une seule par flotte, NBL-D96),
    et la largue au poids 14 sur son monde d'orbite par un ordre exclusif, même vide (NBL-D97) : toute
    population, robots compris, est tuée, industries, VI, VP et MP disparaissent, le plafond tombe à 0 et
    le monde devient neutre, marqué « bombé » ; les flottes en orbite ne subissent rien (NBL-D98). Le
    Robotron gagne 200 points par bombe larguée, plus 2 par population humaine, industrie, VI et VP
    détruits ; tout autre joueur perd 100 points par bombe et 1 par population humaine qu'elle détruit
    (NBL-D99). La bombe se voit sur la flotte et
    le monde bombé à qui les voit (NBL-D100). Mines, bombes de plusieurs joueurs ou bombe et attaque de
    robots sur un même monde restent hors tranche (NBL-D101).
    """
    return profile == ROBOTRON_BOMB_PROFILE or robotron_population_cargo_supported(profile)


def robotron_population_cargo_supported(profile: Profile) -> bool:
    """Lot C1 (`cargaison-populations/1`) : maillon de la chaîne du Robotron qui reprend R7 (NBL-D108).

    Seul prédicat de chaîne du lot : il fait reprendre au profil tout `robotron-bombe/1`. La mécanique
    elle-même est lue par `population_cargo_supported`, qu'un futur maillon du Missionnaire pourra
    rendre vrai sans passer par la chaîne du Robotron. Le lot C3 (`cargaison-populations/2`) reprend tout ce
    profil.
    """
    return profile == POPULATION_CARGO_PROFILE or robotron_population_rights_supported(profile)


def robotron_population_rights_supported(profile: Profile) -> bool:
    """Lot C3 (`cargaison-populations/2`) : maillon de la chaîne du Robotron qui reprend C1 et C2 (NBL-D119).

    Comme `robotron_population_cargo_supported`, seul prédicat de chaîne du lot ; la mécanique est lue par
    `population_rights_supported`. Le lot C4 (`cargaison-populations/3`) reprend tout ce profil.
    """
    return profile == POPULATION_RIGHTS_PROFILE or robotron_population_capture_supported(profile)


def robotron_population_capture_supported(profile: Profile) -> bool:
    """Lot C4 (`cargaison-populations/3`) : maillon de la chaîne du Robotron qui reprend C1 à C3 (NBL-D125).

    Seul prédicat de chaîne du lot ; la mécanique est lue par `population_capture_supported`. Le lot R8
    (`robotron-cargaison/1`) reprend tout ce profil.
    """
    return profile == POPULATION_CAPTURE_PROFILE or robotron_robot_cargo_supported(profile)


def robotron_robot_cargo_supported(profile: Profile) -> bool:
    """Lot R8 (`robotron-cargaison/1`) : maillon de la chaîne du Robotron qui reprend C1 à C4 (NBL-D136).

    Seul prédicat de chaîne du lot ; la mécanique est lue par `robot_cargo_supported`. Le lot R9
    (`robotron-tirs/1`) reprend tout ce profil.
    """
    return profile == ROBOT_CARGO_PROFILE or robotron_world_fire_supported(profile)


def robotron_world_fire_supported(profile: Profile) -> bool:
    """Lot R9 (`robotron-tirs/1`) : maillon de la chaîne du Robotron qui reprend R8 (NBL-D145).

    Seul prédicat de chaîne du lot ; la mécanique est lue par `world_fire_supported`.
    """
    return profile == WORLD_FIRE_PROFILE or complete_supported(profile)


def world_fire_supported(profile: Profile) -> bool:
    """Lot R9 : « F_f * P » et « F_f * I », tirs d'une flotte sur les populations et les industries de son monde
    d'orbite (R02 § VII.1.1 p. 36, § VII.1.2 p. 37, § VII.4 p. 44, § VI.5 p. 31, § VIII.1 p. 47).

    Toute classe admise (Empereur, Antiquaire, Robotron) tire, d'une flotte non vide, sur le monde d'un autre
    joueur au poids 14 (NBL-D145, NBL-D148). VP puis populations (humains ou robots), ou VI puis industries,
    comptent comme des VC du propriétaire ; plusieurs tireurs suivent D11 et NBL-D60 (NBL-D146, NBL-D147). Un monde
    dont toute la population est tuée devient neutre et quitte l'ensemble robotisé (NBL-D149). Points : au
    Robotron 2 par population humaine, par industrie, par VP ou VI détruits ; à l'Empereur et à l'Antiquaire −1 par
    population humaine ; aucun point pour un robot (NBL-D150). Mines, monde neutre, tir sur les protections et sur
    les populations ou les industries d'un même monde, convertis et martyrs restent hors tranche (NBL-D151).
    """
    return robotron_world_fire_supported(profile) or missionary_world_fire_supported(profile)


def robot_cargo_supported(profile: Profile) -> bool:
    """Lot R8 : robots transportés, « F_f C (x) R » et « F_f D (x) R » (R02 § V.3, § IV.2, § VI.5.1, § VIII.1).

    Le propriétaire d'un monde robotisé, quelle que soit sa classe, charge au poids 13 ses robots, après les MP
    puis les non-convertis, dans la place commune, le monde gardant un robot (NBL-D137). Il les décharge au
    poids 5 sur un monde dont il est propriétaire ou déchargeur déclaré (« DP »), ou sur un monde neutre sans
    population ; les robots déchargés sont des robots émigrés, traités comme une attaque de robots : renfort de
    son monde robotisé, prise d'un monde vide, échange d'un robot contre 4 populations sur un monde humain et
    duel contre les robots d'un monde robotisé d'autrui, avec prise du monde s'il reste des robots (NBL-D138).
    Au combat, la perte de populations se partage au prorata entre non-convertis et robots ; aucun point pour
    des robots détruits (NBL-D139). Humains et robots arrivant sur un même monde, robots de plusieurs joueurs et
    mines restent hors tranche (NBL-D140).
    """
    return robotron_robot_cargo_supported(profile)


def population_capture_supported(profile: Profile) -> bool:
    """Lot C4 : déchargement de non-convertis sur un monde sans population, qui le prend (R02 § V.3 p. 24).

    « soit être en présence d'un monde n'ayant aucune population (ni même un robot). Dans ce dernier cas, le
    monde sera capturé » : un monde neutre sans population au poids 5 (avant les arrivées) reçoit les
    non-convertis de tout joueur ; comptés comme des émigrés (§ VIII.1 p. 46), ils prennent le monde comme une
    émigration : seul arrivant ou arrivant le plus nombreux, égalité neutre (§ IV.2 p. 15, § VII.4 p. 44), avec
    ses protections, même limite d'arrivée (NBL-D126). Un monde neutre peuplé reste fermé au déchargement
    (`dechargement_sur_monde_neutre_peuple`, « ne peut donc pas servir d'arme pour envahir »). Mines, et robots
    émigrés au même tour sur le même monde, restent hors tranche (NBL-D127, NBL-D128).
    """
    return robotron_population_capture_supported(profile)


def population_rights_supported(profile: Profile) -> bool:
    """Lot C3 : déclarations « CP : j », « NCP : j », « DP : j », « NDP : j » et monde d'autrui (R02 § V.3,
    § VII.3.3, § VIII.1).

    Le propriétaire d'un monde déclare un joueur chargeur ou déchargeur de populations au poids 1 ; le droit vaut
    sur tous ses mondes, dès ce poids et jusqu'à son retrait (NBL-D120). Le chargeur déclaré charge au poids 13 des
    non-convertis du monde d'autrui ; le déchargeur déclaré y décharge au poids 5, compté comme une émigration
    vers ce monde (NBL-D121). Plusieurs flottes, d'un ou de plusieurs joueurs, se partagent la population
    chargeable d'un monde (sa population moins un habitant) au prorata des demandes, comme les MP (NBL-D29,
    NBL-D122). Le registre des droits reste privé (NBL-D123) ; un monde neutre ne donne aucun droit (prise
    d'un monde sans population par déchargement : lot C4, `population_capture_supported`).
    """
    return robotron_population_rights_supported(profile)


def population_cargo_supported(profile: Profile) -> bool:
    """Lot C1 : cargaison de non-convertis « F_f C (x) N » et « F_f D (x) N » (R02 § V.3, § VIII.1).

    Le propriétaire d'une flotte charge au poids 13, après les MP, des non-convertis de son propre monde
    ordinaire, sans le vider, dans la place laissée par les MP (VC : 1, VT : CAR) ; il les décharge au
    poids 5 sur son propre monde, où ils comptent comme des émigrés (NBL-D108 à NBL-D110). Les
    populations transportées ne travaillent, ne croissent ni ne comptent pour l'Empereur (NBL-D111) ; seul
    le propriétaire de la flotte voit sa cargaison (NBL-D112). Lot C2, sur place (NBL-D114) : une flotte
    chargée combat, sa défense comptant MP et populations, et la cargaison que sa place ne tient plus est
    perdue, MP d'abord (NBL-D115) ; les populations détruites comptent pour le tireur (NBL-D116) ; elle sonde
    et cède des vaisseaux tant que les restants gardent sa cargaison (NBL-D117). Mondes d'autrui ou neutres,
    déclarations CP/DP, convertis, robots, mines, mondes robotisés, attaque de robots et bombe d'une flotte
    chargée restent hors tranche, refusés au dépôt quand le joueur peut les prévoir (NBL-D113).
    """
    return robotron_population_cargo_supported(profile) or missionary_population_cargo_supported(profile)


def explorer_meva_mines_supported(profile: Profile) -> bool:
    """T09z-e : effet capacité minière, mines possédées et compteurs (D08, D09, D37, D41 à D44).

    Ce profil ne passe pas par `mining_conventions_supported`, dont la chaîne
    activerait aussi les tirs concentrés, la capture, la recherche, etc.
    """
    return profile == EXPLORER_MEVA_MINES_PROFILE or complete_supported(profile)


def explorer_meva_supported(profile: Profile) -> bool:
    """T09z-c : ordre MEVA, pertes, points, compteur E et effet population."""
    return profile == EXPLORER_MEVA_PROFILE or explorer_meva_mines_supported(profile)


def explorer_discovery_supported(profile: Profile) -> bool:
    """T09z : localisations, observations et PE de l'Explorateur."""
    return profile == EXPLORER_DISCOVERY_PROFILE or explorer_meva_supported(profile)


def terminal_turn_supported(profile: Profile) -> bool:
    return (profile in (COMPLETION_PROFILE, ORDINARY_PILOT_PROFILE, EXTENDED_PILOT_PROFILE,
                        MINING_PILOT_PROFILE, COMBAT_PILOT_PROFILE, TRADE_PILOT_PROFILE, PROBE_CAPTURE_PILOT_PROFILE)
            or treasure_collections_supported(profile))


def mining_supported(profile: Profile) -> bool:
    return profile == MINING_PROFILE or logistics_supported(profile) or explorer_meva_mines_supported(profile)


def shipyard_supported(profile: Profile) -> bool:
    return profile == SHIPYARD_PROFILE or mining_supported(profile) or route_supported(profile)


def duel_supported(profile: Profile) -> bool:
    return profile == DUEL_PROFILE or shipyard_supported(profile)


def transfer_supported(profile: Profile) -> bool:
    return profile == TRANSFER_PROFILE or duel_supported(profile)


def probe_supported(profile: Profile) -> bool:
    return profile == PROBE_PROFILE or transfer_supported(profile)


@lru_cache(maxsize=None)  # Interrogée à chaque monde et à chaque flotte ; la chaîne qui suit compte plus de cent profils.
def construction_supported(profile: Profile) -> bool:
    return profile == CONSTRUCTION_PROFILE or probe_supported(profile)


def profile_supported(profile: Profile) -> bool:
    return profile == Profile() or construction_supported(profile)


def action_supported(profile: Profile, action: Action) -> bool:
    if action in DIPLOMATIC_ACTIONS and not diplomacy_supported(profile):
        return False
    if action in COMPLETE_ACTIONS:
        return complete_supported(profile)
    if action in POPULATION_DECLARATIONS:
        return population_rights_supported(profile)
    if action in CONVERT_CARGO_ACTIONS:
        return convert_cargo_supported(profile)
    if action in ROBOT_CARGO_ACTIONS:
        return robot_cargo_supported(profile)
    if action in WORLD_FIRE_ACTIONS:
        return world_fire_supported(profile)
    if action in POPULATION_CARGO_ACTIONS:
        return population_cargo_supported(profile)
    if action in ROBOT_ACTIONS:
        return robotron_construction_supported(profile)
    if action is Action.ROBOT_ATTACK:
        return robotron_attack_supported(profile)
    if action is Action.EMIGRATE_ROBOTS:
        return robotron_emigration_supported(profile)
    if action in (Action.DROP_BOMB, Action.BUILD_BOMB):
        return robotron_bomb_supported(profile)
    if action is Action.DECLARE_JIHAD:
        return missionary_jihad_supported(profile)
    if action is Action.UNLOAD_PC:
        return missionary_deconversion_supported(profile)
    if action in CONVERT_EMIGRATIONS:
        return missionary_emigration_supported(profile)
    if action is Action.MEVA:
        return explorer_meva_supported(profile)
    if action in ALLIANCE_DECLARATIONS:
        return alliances_supported(profile)
    if action in MP_LOADING_DECLARATIONS:
        return mp_loading_rights_supported(profile)
    if action in PLUNDER_DECLARATIONS:
        return plunder_declarations_supported(profile)
    if action is Action.GIFT_FLEET:
        return fleet_gift_supported(profile)
    if action is Action.GIFT_WORLD:
        return world_gift_supported(profile)
    if action is Action.UNLOAD_TREASURE:
        return treasure_unload_supported(profile)
    if action is Action.LOAD_TREASURE:
        return treasure_transfer_supported(profile)
    if action is Action.PLUNDER_WORLD:
        return world_plunder_supported(profile)
    if action in (Action.CONVERT_VI_TO_VT_ON_FLEET, Action.CONVERT_VP_TO_VT_ON_FLEET):
        return merchant_world_conversion_supported(profile)
    if action is Action.CONVERT_VC_TO_VT_ON_FLEET:
        return merchant_fleet_conversion_supported(profile)
    if action is Action.CONVERT_VC_TO_VT:
        return merchant_conversion_supported(profile)
    if action is Action.NAME_WORLD:
        return world_naming_supported(profile)
    if action is Action.SUPPRESS_AMBUSH:
        return ambush_suppression_supported(profile)
    if action in POSTURES:
        return capture_supported(profile)
    if action in RESEARCH_ACTIONS:
        return research_supported(profile)
    if action in COMBAT_RESEARCH_ACTIONS:
        return combat_research_supported(profile)
    if action in OBSERVATION_RESEARCH_ACTIONS:
        return observation_research_supported(profile)
    if action in INDUSTRY_ACTIONS:
        return industry_supported(profile)
    if action is Action.RAISE_POPULATION_CAP:
        return population_supported(profile)
    if action is Action.FIRE_PROTECTIONS:
        return protection_fire_supported(profile)
    if action in COMBAT_ACTIONS:
        return duel_supported(profile)
    if action in MP_ACTIONS:
        return logistics_supported(profile)
    if action is Action.ROUTE:
        return route_supported(profile)
    if action in FLEET_TRANSFER_TYPES:
        return transfer_supported(profile)
    if action in VESSEL_TRANSFERS and action is not Action.VP_TO_VI:
        return world_transfers_supported(profile)
    if action is Action.PROBE_VC:
        return probe_supported(profile)
    if action in WORLD_PROBES:
        return protection_probe_supported(profile)
    if action is Action.BUILD_VC:
        return construction_supported(profile)
    if action in BUILD_ACTIONS:
        return shipyard_supported(profile)
    return profile_supported(profile) and CATALOGUE[action].supported


def probe_cargo_supported(vc: int, vt: int, cargo_mp: int, probes: int) -> bool:
    # La tranche traite le cas sans surplus sur la capacité minimale attestée.
    # Elle n'alloue pas les MP aux VC envoyés et ne simule pas une perte de cargo.
    return cargo_mp <= vc - probes + vt


@dataclass(frozen=True)
class Order:
    id: str
    player: str  # Pseudonyme unique dans la partie pilote, pas un compte.
    action: Action
    subject: str
    target: Optional[str] = None
    amount: Optional[int] = None


@dataclass(frozen=True)
class RouteOrder(Order):
    path: tuple[str, ...] = ()  # Mondes atteints, sans la position initiale.


@dataclass(frozen=True)
class WorldNameOrder(Order):
    name: str = ""  # Libellé d'un monde. Le sujet reste son identifiant de carte.


EngineOrder = Union[Order, RouteOrder, WorldNameOrder]


@dataclass(frozen=True)
class Player:
    id: str
    role: str
    ali: int
    rad: int
    dep: int
    car: int
    score: int = 0


@dataclass(frozen=True)
class CombatPlayer(Player):
    """Niveaux explicites propres à la tranche de combat."""

    att: int = 1
    defence: int = 1


@dataclass(frozen=True)
class ResearchPlayer(CombatPlayer):
    """Crédit privé par technologie. DEP et CAR portent les niveaux acquis."""

    dep_credit: int = 0
    car_credit: int = 0


@dataclass(frozen=True)
class CombatResearchPlayer(ResearchPlayer):
    """Le crédit ATT et DEF s'ajoute seulement dans le nouveau profil."""

    att_credit: int = 0
    def_credit: int = 0


@dataclass(frozen=True)
class ObservationResearchPlayer(CombatResearchPlayer):
    """Crédits d'observation privés, indépendants des capacités publiées."""

    rad_credit: int = 0
    ali_credit: int = 0


def _combat_player_type(profile: Profile):
    if observation_research_supported(profile):
        return ObservationResearchPlayer
    if combat_research_supported(profile):
        return CombatResearchPlayer
    return ResearchPlayer if research_supported(profile) else CombatPlayer


@dataclass(frozen=True)
class World:
    id: str
    links: tuple[str, ...]
    coordinates: tuple[int, int]
    owner: Optional[str]
    population: int
    cap: int
    industries: int
    mp: int
    mining_capacity: int
    vp: int
    vi: int = 0
    active: Optional[int] = None  # Recalculé à la mise au point.
    kind: str = "ordinaire"


@dataclass(frozen=True)
class MiningWorld(World):
    """Monde minier ordinaire dont le propriétaire a un compteur attesté."""

    possession_turns: int = 0


@dataclass(frozen=True)
class NamedWorld(World):
    """Monde ordinaire non minier dont le libellé n’est jamais l’identifiant."""

    name: str = ""


@dataclass(frozen=True)
class PlunderedWorld(World):
    """Historique du monde, distinct de l'ancienneté d'un propriétaire."""

    plunder_count: int = 0
    plunder_countdown: int = 0


@dataclass(frozen=True)
class PlunderedMiningWorld(MiningWorld, PlunderedWorld):
    pass


@dataclass(frozen=True)
class PlunderedNamedWorld(NamedWorld, PlunderedWorld):
    pass


@dataclass(frozen=True)
class NamedMiningWorld(MiningWorld, NamedWorld):
    """NBL-D333 (`complet/1`) : mine possédée qui porte un nom (R02 § III.1.1)."""


@dataclass(frozen=True)
class PlunderedNamedMiningWorld(MiningWorld, NamedWorld, PlunderedWorld):
    """NBL-D333 (`complet/1`) : monde minier nommé et pillé."""


EngineWorld = Union[World, MiningWorld, NamedWorld, PlunderedWorld, PlunderedMiningWorld, PlunderedNamedWorld,
                    NamedMiningWorld, PlunderedNamedMiningWorld]
# (mine possédée, nommé, pillé) : classe d'un monde.
_WORLD_TYPES = MappingProxyType({
    (False, False, False): World, (True, False, False): MiningWorld, (False, True, False): NamedWorld,
    (False, False, True): PlunderedWorld, (True, False, True): PlunderedMiningWorld,
    (False, True, True): PlunderedNamedWorld, (True, True, False): NamedMiningWorld,
    (True, True, True): PlunderedNamedMiningWorld,
})


def retyped_world(world, *, mining=None, named=None, plundered=None, **changes):
    """NBL-D333 : le monde dans la classe demandée ; une qualité non précisée est gardée (nom, compteur de possession,
    historique de pillage). `changes` : valeurs des champs nouveaux ou changés."""
    kinds = tuple(isinstance(world, kind) if asked is None else asked for asked, kind in
                  ((mining, MiningWorld), (named, NamedWorld), (plundered, PlunderedWorld)))
    target = _WORLD_TYPES[kinds]
    data = {field.name: getattr(world, field.name) for field in fields(target) if hasattr(world, field.name)}
    return target(**{**data, **changes})


@dataclass(frozen=True)
class Fleet:
    id: str
    owner: Optional[str]  # None identifie une enveloppe neutre dans la tranche T02.
    world: str
    vc: int
    vt: int
    cargo_mp: int
    peaceful: bool = True


@dataclass(frozen=True)
class Converts:
    """Convertis d'une seule Foi sur un monde (R02 § III.1.5 et § VI.4.2).

    `faith` est l'identifiant du Missionnaire ; les autres populations du
    monde sont des non-convertis. Profil `missionnaire-convertis/1` seulement.
    """

    world: str
    faith: str
    count: int


@dataclass(frozen=True)
class BombLedger:
    """Lot R7 : bombes de la galaxie (R02 § VII.1.4 p. 39 et notations p. 49).

    `fleets` : flottes qui transportent une bombe (`F#102`), une au plus chacune (NBL-D96), quel que soit
    leur propriétaire, neutre compris ; `worlds` : mondes détruits par la bombe « au moins une fois »
    (`M#28`). Triés, sans doublon. Profil `robotron-bombe/1` seulement.
    """

    fleets: tuple[str, ...] = ()
    worlds: tuple[str, ...] = ()


@dataclass(frozen=True)
class PopulationCargo:
    """Lot C1 : non-convertis transportés par une flotte (R02 § V.3 p. 23, `F_98 "Miria" [7N]=6T`).

    `count` : au moins 1 ; une flotte sans population n'a pas d'entrée. Profil
    `cargaison-populations/1` seulement (NBL-D108).
    """

    fleet: str
    count: int


@dataclass(frozen=True)
class ConvertCargo:
    """Lot C5 : convertis transportés par une flotte (R02 § V.3 p. 23, `F_189 "Miria" [2,7N,3C,2R]`).

    Une seule Foi par flotte, celle de son propriétaire, seul à pouvoir charger ses convertis (NBL-D131) ;
    `count` au moins 1. Profil `missionnaire-cargaison/1` seulement (NBL-D130).
    """

    fleet: str
    faith: str
    count: int


@dataclass(frozen=True)
class RobotCargo:
    """Lot R8 : robots transportés par une flotte (R02 § V.3 p. 23, `F_189 "Miria" [2,7N,3C,2R]`).

    Les robots appartiennent au propriétaire de la flotte, qui les a chargés sur son propre monde robotisé
    (NBL-D137) ; `count` au moins 1. Profil `robotron-cargaison/1` seulement (NBL-D136).
    """

    fleet: str
    count: int


@dataclass(frozen=True)
class Snapshot:
    game: str
    turn: int
    revision: str
    profile: Profile
    final_turn: int
    players: tuple[Union[Player, CombatPlayer, ResearchPlayer, CombatResearchPlayer, ObservationResearchPlayer], ...]
    worlds: tuple[EngineWorld, ...]
    fleets: tuple[Fleet, ...]
    # Le constructeur d'instantané de confiance doit déclarer tout état/effet
    # hors DTO (trésors, populations converties, pillages, diplomatie, etc.).
    other_mechanics: tuple[str, ...] = ()
    plunder_grants: Optional[tuple[tuple[str, str], ...]] = None
    mp_loading_grants: Optional[tuple[tuple[str, str], ...]] = None
    treasures: Optional[tuple[EngineTreasure, ...]] = None
    exploration: Optional[Union[MevaMinesLedger, MevaLedger, ExplorationLedger]] = None
    converts: Optional[tuple[Converts, ...]] = None  # Triés par monde, profil M2 seulement.
    jihad: Optional[JihadLedger] = None  # Lot M7 : Jihad et compteurs de corruption.
    # Lot R3 : mondes robotisés, triés ; leur population est entièrement faite de robots (`P=25R`).
    robots: Optional[tuple[str, ...]] = None
    bombs: Optional[BombLedger] = None  # Lot R7 : flottes porteuses et mondes bombés.
    # Lot C1 : populations transportées, triées par flotte (NBL-D108).
    population_cargo: Optional[tuple[PopulationCargo, ...]] = None
    # Lot C3 : droits en vigueur (déclarant, bénéficiaire) de « CP : j » et de « DP : j », triés (NBL-D120).
    population_loading_grants: Optional[tuple[tuple[str, str], ...]] = None
    population_unloading_grants: Optional[tuple[tuple[str, str], ...]] = None
    # Lot C5 : convertis transportés, triés par flotte (NBL-D130).
    convert_cargo: Optional[tuple[ConvertCargo, ...]] = None
    # Lot R8 : robots transportés, triés par flotte (NBL-D136).
    robot_cargo: Optional[tuple[RobotCargo, ...]] = None
    # Lot « Alliances » (NBL-D171) : alliances en vigueur (déclarant, allié), triées, `alliances/1` seulement.
    alliance_grants: Optional[tuple[tuple[str, str], ...]] = None


@dataclass(frozen=True)
class FrozenOrders:
    game: str
    turn: int
    revision: str
    orders: tuple[EngineOrder, ...]


@dataclass(frozen=True)
class FrozenOrdersWithNames(FrozenOrders):
    name_binding: NamesFreeze


class InvalidTurn(ValueError):
    """Entrée incohérente, sans résultat officiel."""

    def __init__(self, reason: str, conflicts: tuple[tuple[str, ...], ...] = ()):
        super().__init__(reason)
        self.conflicts = conflicts


class UnsupportedScenario(ValueError):
    """Règle applicable au scénario mais hors tranche."""


@dataclass(frozen=True)
class PhaseFrame:
    phase: str
    worlds: tuple[EngineWorld, ...]
    fleets: tuple[Fleet, ...]


@dataclass(frozen=True)
class Outcome:
    id: str
    player: str
    phase: str
    applied: bool
    reason: Optional[str] = None


@dataclass(frozen=True)
class BlackHoleOutcome:
    id: str
    player: str
    phase: str
    applied: bool
    passage: BlackHolePassage
    reason: Optional[str] = None


@dataclass(frozen=True)
class MpLoadOutcome:
    id: str
    player: str
    phase: str
    applied: bool
    amount: int
    reason: Optional[str] = None

    def __post_init__(self):
        if (self.phase != "13" or type(self.amount) is not int or self.amount < 0
                or self.applied != bool(self.amount) or (self.reason is None) != self.applied):
            raise ValueError("chargement_mp_resultat_invalide")


@dataclass(frozen=True)
class Event:
    phase: str
    kind: str
    subject: str
    player: Optional[str] = None
    target: Optional[str] = None
    amount: Optional[int] = None


DrawKey = tuple[str, int, str, str, str, int]
DrawSource = Callable[[DrawKey, int], int]


@dataclass(frozen=True)
class Draw:
    key: DrawKey
    bound: int  # Intervalle [0, bound).
    value: int
    version: str = "tirage-injecte/1"


@dataclass(frozen=True)
class Score:
    player: str
    total: int
    motives: tuple[tuple[str, int], ...]

    @property
    def delta(self) -> int:
        return sum(points for _, points in self.motives)


@dataclass(frozen=True)
class Resolution:
    """Ne jamais servir directement cette structure à un joueur."""

    game: str
    turn: int
    revision: str
    profile: Profile
    players: tuple[Union[Player, CombatPlayer, ResearchPlayer, CombatResearchPlayer, ObservationResearchPlayer], ...]
    phases: tuple[PhaseFrame, ...]
    outcomes: tuple[Union[Outcome, BlackHoleOutcome, MpLoadOutcome], ...]
    events: tuple[Event, ...]
    draws: tuple[Draw, ...]
    scores: tuple[Score, ...]
    plunder_grants: Optional[tuple[tuple[str, str], ...]] = None
    mp_loading_grants: Optional[tuple[tuple[str, str], ...]] = None
    treasures: Optional[tuple[EngineTreasure, ...]] = None
    exploration: Optional[Union[MevaMinesLedger, MevaLedger, ExplorationLedger]] = None
    converts: Optional[tuple[Converts, ...]] = None  # État final du profil M2.
    jihad: Optional[JihadLedger] = None  # Lot M7 : registre après la mise au point.
    robots: Optional[tuple[str, ...]] = None  # Lot R3 : mondes robotisés après la mise au point.
    bombs: Optional[BombLedger] = None  # Lot R7 : bombes après la mise au point.
    population_cargo: Optional[tuple[PopulationCargo, ...]] = None  # Lot C1 : après la mise au point.
    # Lot C3 : droits « CP : j » et « DP : j » après le poids 1 (NBL-D120).
    population_loading_grants: Optional[tuple[tuple[str, str], ...]] = None
    population_unloading_grants: Optional[tuple[tuple[str, str], ...]] = None
    convert_cargo: Optional[tuple[ConvertCargo, ...]] = None  # Lot C5 : après la mise au point.
    robot_cargo: Optional[tuple[RobotCargo, ...]] = None  # Lot R8 : après la mise au point.
    # Lot « Alliances » (NBL-D171) : alliances après le poids 1.
    alliance_grants: Optional[tuple[tuple[str, str], ...]] = None
    surveys: tuple[Survey, ...] = ()  # NBL-D364 : relevés des espions du tour, complets.

    def phase(self, label: str) -> PhaseFrame:
        return next(frame for frame in self.phases if frame.phase == label)

    @property
    def final(self) -> PhaseFrame:
        return self.phase("mise_au_point")

    def score(self, player: str) -> Score:
        return next(score for score in self.scores if score.player == player)


def _label(value):
    return type(value) is str and bool(value.strip())


def _natural(value):
    return type(value) is int and value >= 0


def order_shape(order: Order) -> bool:
    if not isinstance(order, Order) or not isinstance(order.action, Action):
        return False
    if not all(_label(s) for s in (order.id, order.player, order.subject)):
        return False
    if order.action is Action.ROUTE:
        return (type(order) is RouteOrder and order.target is None and order.amount is None
                and type(order.path) is tuple and len(order.path) >= 2 and all(map(_label, order.path)))
    if order.action is Action.NAME_WORLD:
        return (type(order) is WorldNameOrder and order.target is None and order.amount is None
                and valid_world_name(order.name))
    if isinstance(order, (RouteOrder, WorldNameOrder)):
        return False
    if order.action in DIRECTIONAL_DECLARATIONS or order.action is Action.DECLARE_JIHAD:
        return order.subject == order.player and _label(order.target) and order.amount is None
    if order.action is Action.SUPPRESS_AMBUSHES:
        return (type(order) is Order and order.subject == order.player and order.target is None
                and order.amount is None)
    if order.action is Action.SPY:
        return (type(order) is Order and order.target in SPY_CATEGORIES
                and _natural(order.amount) and order.amount > 0)
    if order.action in BATTERY_FLEET_FIRES:
        return type(order) is Order and _label(order.target) and order.amount is None
    if order.action is Action.GIFT_WORLD:
        return _label(order.target) and order.amount is None
    if order.action is Action.UNLOAD_TREASURE:
        return type(order) is Order and order.target is None and order.amount is None
    if order.action is Action.LOAD_TREASURE:
        return type(order) is Order and _label(order.target) and order.amount is None
    if (order.action in POSTURES or order.action in (Action.SUPPRESS_AMBUSH, Action.PLUNDER_WORLD)
            or order.action in PROTECTION_FIRES or order.action in WORLD_FIRE_ACTIONS
            or order.action in BATTERY_POPULATION_FIRES):
        return order.target is None and order.amount is None
    if order.action in CARGO_ACTIONS or order.action in POPULATION_CARGO_ACTIONS:
        return (order.target is None and (order.amount is None or _natural(order.amount) and order.amount > 0)
                and (order.action in CARGO_ACTIONS or type(order) is Order))
    if order.action in VESSEL_TRANSFERS:
        if not _natural(order.amount) or not order.amount:
            return False
        rule = VESSEL_TRANSFERS[order.action]
        return order.target is None if rule.destination_world or rule.same_fleet else _label(order.target)
    if order.action in ROBOT_ACTIONS:
        # Lot R4 : « M_m T x R F_f » vise une flotte ; les autres ordres de robots, le monde seul.
        return (type(order) is Order and _natural(order.amount) and order.amount > 0
                and (_label(order.target) if order.action is Action.ROBOTS_TO_VC else order.target is None))
    if (order.action in ALL_RESEARCH_ACTIONS or order.action in INDUSTRY_ACTIONS
            or order.action is Action.RAISE_POPULATION_CAP):
        return order.target is None and _natural(order.amount) and order.amount > 0
    if order.action in BUILD_ACTIONS or order.action in EMIGRATIONS or order.action is Action.EMIGRATE_ROBOTS:
        if not _natural(order.amount) or not order.amount:
            return False
        if order.action in WORLD_BUILD_TYPES:
            return order.target is None
        return _label(order.target)
    if order.action in (Action.PROBE_VC, Action.MOVE) or order.action in WORLD_PROBES:
        return _label(order.target) and order.amount is None
    if order.action is Action.MEVA:
        return (type(order) is Order and order.target in MEVA_EFFECTS
                and _natural(order.amount) and order.amount > 0)
    # Le profil de combat vérifie la cible flotte lors de ses gardes.
    # Les anciens lots gardent leur diagnostic d'exclusivité avant le refus.
    # Les autres actions ne sont reconnues que pour compter l'exclusivité.
    return True


def plunder_conflicts(orders: tuple[Order, ...]) -> tuple[tuple[str, ...], ...]:
    by_actor_world = defaultdict(list)
    for order in orders:
        if order.action is Action.PLUNDER_WORLD:
            by_actor_world[order.player, order.subject].append(order.id)
    return tuple(sorted(tuple(sorted(ids)) for ids in by_actor_world.values() if len(ids) > 1))


def declaration_conflicts(orders: tuple[Order, ...]) -> tuple[tuple[str, ...], ...]:
    per_target = defaultdict(lambda: defaultdict(list))
    for order in orders:
        if order.action in DIRECTIONAL_DECLARATIONS:
            family = ("pi" if order.action in PLUNDER_DECLARATIONS else "cp" if order.action in
                      POPULATION_LOADING_DECLARATIONS else "dp" if order.action in POPULATION_UNLOADING_DECLARATIONS
                      else "a" if order.action in ALLIANCE_DECLARATIONS else "mp")
            per_target[order.player, order.target, family][order.action].append(order.id)
    return tuple(sorted(tuple(sorted(ident for group in actions.values() for ident in group))
                        for actions in per_target.values() if len(actions) > 1))


def world_gift_conflicts(orders: tuple[Order, ...]) -> tuple[tuple[str, ...], ...]:
    by_actor_world = defaultdict(list)
    for order in orders:
        if order.action is Action.GIFT_WORLD:
            by_actor_world[order.player, order.subject].append(order.id)
    return tuple(sorted(tuple(sorted(ids)) for ids in by_actor_world.values() if len(ids) > 1))


def treasure_unload_conflicts(orders: tuple[Order, ...]) -> tuple[tuple[str, ...], ...]:
    by_actor_treasure = defaultdict(list)
    for order in orders:
        if order.action is Action.UNLOAD_TREASURE:
            by_actor_treasure[order.player, order.subject].append(order.id)
    return tuple(sorted(tuple(sorted(ids)) for ids in by_actor_treasure.values() if len(ids) > 1))


def treasure_load_conflicts(orders: tuple[Order, ...]) -> tuple[tuple[str, ...], ...]:
    by_actor_treasure = defaultdict(list)
    for order in orders:
        if order.action is Action.LOAD_TREASURE:
            by_actor_treasure[order.player, order.subject].append(order.id)
    return tuple(sorted(tuple(sorted(ids)) for ids in by_actor_treasure.values() if len(ids) > 1))


def exclusive_conflicts(orders: tuple[Order, ...], *, by_author=False) -> tuple[tuple[str, ...], ...]:
    """Au plus un ordre exclusif par flotte et, sur un monde, par groupe de vaisseaux de protection (VI, VP)."""
    by_fleet = defaultdict(list)
    for order in orders:
        # NBL-D398 (`by_author`, `complet/1`) : une flotte prise ce tour peut porter un ordre de l'ancien et du nouveau
        # propriétaire.
        author = order.player if by_author else None
        if order.action in BATTERY_FIRES:
            by_fleet[author, order.subject, BATTERY_FLEET_FIRES.get(order.action, "vp")].append(order.id)
        elif CATALOGUE[order.action].exclusive:
            by_fleet[author, order.subject].append(order.id)
    return tuple(sorted(tuple(sorted(ids)) for ids in by_fleet.values() if len(ids) > 1))


def _index(records, kind):
    if not isinstance(records, tuple) or any(not isinstance(record, kind) for record in records):
        raise InvalidTurn(f"types_invalides:{kind.__name__}")
    if any(not _label(record.id) for record in records):
        raise InvalidTurn(f"identifiant_invalide:{kind.__name__}")
    indexed = {record.id: record for record in sorted(records, key=lambda r: r.id)}
    if len(indexed) != len(records):
        raise InvalidTurn(f"identifiant_duplique:{kind.__name__}")
    return indexed


def valid_plunder_grants(profile, players, grants) -> bool:
    return _valid_grant_pairs(plunder_declarations_supported(profile), players, grants)


def valid_mp_loading_grants(profile, players, grants) -> bool:
    return _valid_grant_pairs(mp_loading_rights_supported(profile), players, grants)


def valid_alliance_grants(profile, players, grants) -> bool:
    """Lot « Alliances » (NBL-D171) : paires (déclarant, allié) triées, `None` hors de `alliances/1`."""
    return _valid_grant_pairs(alliances_supported(profile), players, grants)


def valid_population_grants(profile, players, grants) -> bool:
    """Lot C3 : registre « CP : j » ou « DP : j », paires (déclarant, bénéficiaire) triées, `None` hors du profil."""
    return _valid_grant_pairs(population_rights_supported(profile), players, grants)


def _valid_grant_pairs(supported, players, grants) -> bool:
    if not supported:
        return grants is None
    return (type(grants) is tuple and all(
        type(pair) is tuple and len(pair) == 2 and all(_label(p) and p in players for p in pair)
        and pair[0] != pair[1] for pair in grants
    ) and grants == tuple(sorted(set(grants))))


ANY_OWNED = "tout_monde_possede"


def _converts_exceptions(profile, released=ANY_OWNED) -> dict:
    """NBL-D320, NBL-D377 : arguments facultatifs de `check_converts`, présents dans `complet/1` seulement."""
    return {"plunder_exception": True, "released": released} if complete_supported(profile) else {}


def check_converts(converts, players, worlds, *, plunder_exception=False, released=None) -> dict[str, tuple[str, int]]:
    """Invariants des convertis du profil M2 ; rend {monde: (Foi, convertis)}.

    R02 § VI.4.2 p. 30 : une seule Foi reste sur un monde, et un monde
    entièrement converti passe au Missionnaire de cette Foi. Un instantané qui
    montre un tel monde à un autre propriétaire est donc incohérent.

    `plunder_exception` (facultatif, `complet/1`, NBL-D320) : R02 § VI.2.1 p. 27, « il est donc possible qu'un monde
    pillé devienne entièrement converti […]. A la fin du tour, ce monde, bien qu'entièrement converti,
    n'appartiendra pas au missionnaire ». Seul un monde pillé au tour même (délai `Pi` de 4) est admis ainsi ;
    l'étape de capture du tour suivant le donne à sa Foi.

    `released` (`complet/1`, NBL-D377) : mondes offerts au poids 17 du tour résolu, admis de même ; l'instantané ne
    dit pas quel monde a été offert, et y admet donc tout monde possédé (`ANY_OWNED`).
    """
    if type(converts) is not tuple or any(type(entry) is not Converts for entry in converts):
        raise InvalidTurn("convertis_invalides")
    idents = [entry.world for entry in converts]
    if any(type(ident) is not str for ident in idents) or idents != sorted(set(idents)):
        # Trié par monde, une seule entrée (donc une seule Foi) par monde.
        raise InvalidTurn("convertis_non_tries_ou_plusieurs_fois")
    index = {}
    for entry in converts:
        world = worlds.get(entry.world)
        if world is None or world.kind != "ordinaire":
            raise InvalidTurn("convertis_monde_invalide")
        faith = players.get(entry.faith) if type(entry.faith) is str else None
        if faith is None or faith.role != "missionnaire":
            raise InvalidTurn("convertis_foi_invalide")
        if type(entry.count) is not int or not 0 < entry.count <= world.population:
            raise InvalidTurn("convertis_nombre_invalide")
        if entry.count == world.population and world.owner != entry.faith and not (
                plunder_exception and getattr(world, "plunder_countdown", 0) == 4) and not (
                world.owner is not None and released is not None and (released is ANY_OWNED or entry.world in released)):
            raise InvalidTurn("monde_entierement_converti_non_capture")
        index[entry.world] = (entry.faith, entry.count)
    return index


MAX_MINING_CAPACITY = 10  # R02 § III.1.6 p. 8 : « La production maximale de MP que peut atteindre un monde est de 10 ».


def check_robots(robots, worlds, *, mines=False) -> frozenset[str]:
    """Invariants des mondes robotisés du lot R3 ; rend leur ensemble.

    R02 § III.1.5 pp. 7–8 : robots et populations humaines ne coexistent pas ;
    la population d'un monde robotisé est donc entièrement faite de robots
    (`[P=25R(167)]`), au moins un. § VII.4 p. 44 : un monde sans population est
    neutre ; un monde robotisé neutre n'apparaît qu'avec les conflits de robots
    (lots R5 et R6) et reste hors tranche ici.
    """
    if type(robots) is not tuple or any(type(ident) is not str for ident in robots):
        raise InvalidTurn("robots_invalides")
    if list(robots) != sorted(set(robots)):
        raise InvalidTurn("robots_non_tries_ou_plusieurs_fois")
    for ident in robots:
        world = worlds.get(ident)
        if world is None or world.kind != "ordinaire":
            raise InvalidTurn("robots_monde_invalide")
        if not _natural(world.population) or not world.population:
            raise InvalidTurn("robots_monde_sans_population")
        if world.owner is None:
            raise UnsupportedScenario("monde_robotise_neutre_hors_tranche")
        if (not mines and world.mining_capacity and world.industries
                and world.population < world.industries + MAX_MINING_CAPACITY):
            # NBL-D76 : les robots ne croissent pas (NBL-D72) quand la capacité minière, elle, monte
            # jusqu'à 10 ; sans D13, la base lèverait un jour sans ordre
            # (`industrie_et_main_d_oeuvre_miniere_hors_tranche`). Une mine industrielle robotisée
            # garde donc assez de robots pour ses industries et l'extraction maximale. `mines` (`complet/1`,
            # NBL-D348) : D13 partage les robots entre l'extraction et les industries, sans réserve.
            raise UnsupportedScenario("mine_robotisee_main_d_oeuvre_hors_tranche")
    return frozenset(robots)


def check_bombs(ledger, worlds, fleets) -> BombLedger:
    """Invariants du registre des bombes du lot R7 ; le rend.

    R02 § VII.1.4 p. 39 : « La flotte transporte alors la bombe » (une au plus, NBL-D96) ; notations p. 49 :
    `F#102` (la flotte transporte la bombe), `M#28` (monde détruit par la bombe « au moins une fois »).
    Une flotte porteuse existe, quel que soit son propriétaire ; un monde bombé est un monde ordinaire.
    """
    if (type(ledger) is not BombLedger or type(ledger.fleets) is not tuple or type(ledger.worlds) is not tuple
            or any(type(ident) is not str for ident in ledger.fleets + ledger.worlds)):
        raise InvalidTurn("bombes_invalides")
    for idents in (ledger.fleets, ledger.worlds):
        if list(idents) != sorted(set(idents)):
            raise InvalidTurn("bombes_non_triees_ou_plusieurs_fois")
    if any(ident not in fleets for ident in ledger.fleets):
        raise InvalidTurn("bombe_flotte_inconnue")
    if any(ident not in worlds or worlds[ident].kind != "ordinaire" for ident in ledger.worlds):
        raise InvalidTurn("monde_bombe_invalide")
    return ledger


def check_population_cargo(cargo, players, fleets, carriers=frozenset()) -> dict[str, int]:
    """Invariants de la cargaison de populations du lot C1 ; rend {flotte: non-convertis}.

    R02 § IV.3.5 p. 18 et § V.3 p. 23 : MP et populations partagent la place de la flotte (1 par VC, CAR
    par VT, CAR de son propriétaire). Une flotte chargée a un propriétaire ; elle ne porte pas de bombe dans
    ce lot (NBL-D113).
    """
    if type(cargo) is not tuple or any(type(entry) is not PopulationCargo or type(entry.fleet) is not str
                                       or type(entry.count) is not int for entry in cargo):
        raise InvalidTurn("cargaison_populations_invalide")
    idents = [entry.fleet for entry in cargo]
    if idents != sorted(set(idents)):
        raise InvalidTurn("cargaison_populations_non_triee_ou_plusieurs_fois")
    for entry in cargo:
        fleet = fleets.get(entry.fleet)
        if fleet is None:
            raise InvalidTurn("cargaison_populations_flotte_inconnue")
        if entry.count < 1 or fleet.owner not in players:
            raise InvalidTurn("cargaison_populations_invalide")
        if fleet.cargo_mp + entry.count > fleet.vc + fleet.vt * players[fleet.owner].car:
            raise InvalidTurn("cargaison_populations_au_dela_de_la_capacite")
        if entry.fleet in carriers:  # `carriers` vide dans `complet/1` (NBL-D368).
            raise UnsupportedScenario("cargaison_populations_et_bombe_hors_tranche")
    return {entry.fleet: entry.count for entry in cargo}


def check_convert_cargo(cargo, players, fleets, population=MappingProxyType({})) -> dict[str, int]:
    """Invariants des convertis transportés du lot C5 ; rend {flotte: convertis}.

    R02 § V.3 p. 23 : « Un missionnaire est le seul à pouvoir charger ses convertis » ; la Foi des convertis
    d'une flotte est donc celle de son propriétaire, un Missionnaire (NBL-D131). MP, non-convertis
    (`population`, rendu par `check_population_cargo`) et convertis partagent la place de la flotte.
    """
    if type(cargo) is not tuple or any(type(entry) is not ConvertCargo or type(entry.fleet) is not str
                                       or type(entry.faith) is not str or type(entry.count) is not int
                                       for entry in cargo):
        raise InvalidTurn("cargaison_convertis_invalide")
    idents = [entry.fleet for entry in cargo]
    if idents != sorted(set(idents)):
        raise InvalidTurn("cargaison_convertis_non_triee_ou_plusieurs_fois")
    for entry in cargo:
        fleet = fleets.get(entry.fleet)
        if fleet is None:
            raise InvalidTurn("cargaison_convertis_flotte_inconnue")
        owner = players.get(fleet.owner) if fleet.owner is not None else None
        if entry.count < 1 or owner is None or owner.role != "missionnaire" or entry.faith != owner.id:
            raise InvalidTurn("cargaison_convertis_invalide")
        if fleet.cargo_mp + population.get(entry.fleet, 0) + entry.count > fleet.vc + fleet.vt * owner.car:
            raise InvalidTurn("cargaison_populations_au_dela_de_la_capacite")
    return {entry.fleet: entry.count for entry in cargo}


def check_robot_cargo(cargo, players, fleets, population=MappingProxyType({}), carriers=frozenset()) -> dict[str, int]:
    """Invariants des robots transportés du lot R8 ; rend {flotte: robots}.

    R02 § V.3 p. 23 : MP, non-convertis (`population`, rendu par `check_population_cargo`) et robots partagent la
    place de la flotte (« Les MP et les populations ont un encombrement de 1 »). Une flotte chargée a un
    propriétaire et ne porte pas de bombe (NBL-D113, NBL-D136).
    """
    if type(cargo) is not tuple or any(type(entry) is not RobotCargo or type(entry.fleet) is not str
                                       or type(entry.count) is not int for entry in cargo):
        raise InvalidTurn("cargaison_robots_invalide")
    idents = [entry.fleet for entry in cargo]
    if idents != sorted(set(idents)):
        raise InvalidTurn("cargaison_robots_non_triee_ou_plusieurs_fois")
    for entry in cargo:
        fleet = fleets.get(entry.fleet)
        if fleet is None:
            raise InvalidTurn("cargaison_robots_flotte_inconnue")
        owner = players.get(fleet.owner) if fleet.owner is not None else None
        if entry.count < 1 or owner is None:
            raise InvalidTurn("cargaison_robots_invalide")
        if fleet.cargo_mp + population.get(entry.fleet, 0) + entry.count > fleet.vc + fleet.vt * owner.car:
            raise InvalidTurn("cargaison_populations_au_dela_de_la_capacite")
        if entry.fleet in carriers:  # `carriers` vide dans `complet/1` (NBL-D368).
            raise UnsupportedScenario("cargaison_populations_et_bombe_hors_tranche")
    return {entry.fleet: entry.count for entry in cargo}


_checked_snapshots = WeakValueDictionary()  # id → instantané admis ; l'entrée disparaît avec lui, l'id ne ressert donc pas.


def _check_snapshot(state):
    """Contrôle un instantané, une seule fois par objet : il est immuable et rouvrir une partie les présente tous de nouveau."""
    if _checked_snapshots.get(id(state)) is state and state is not None:
        return _index(state.players, Player), _index(state.worlds, World), _index(state.fleets, Fleet)
    indexes = _control_snapshot(state)
    _checked_snapshots[id(state)] = state
    return indexes


def _control_snapshot(state):
    if not isinstance(state, Snapshot):
        raise InvalidTurn("instantane_invalide")
    if not profile_supported(state.profile):
        raise UnsupportedScenario("profil_ou_variante_hors_tranche")
    if state.other_mechanics:
        raise UnsupportedScenario("mecanismes_hors_tranche:" + ",".join(state.other_mechanics))
    if not all(_label(v) for v in (state.game, state.revision)):
        raise InvalidTurn("identite_instantane_invalide")
    if not all(_natural(v) and v > 0 for v in (state.turn, state.final_turn)):
        raise InvalidTurn("numero_de_tour_invalide")
    if state.turn > state.final_turn or (state.turn == state.final_turn
                                         and not terminal_turn_supported(state.profile)):
        raise UnsupportedScenario("fin_de_partie")
    players = _index(state.players, Player)
    worlds = _index(state.worlds, World)
    fleets = _index(state.fleets, Fleet)
    if not players or not worlds:
        raise InvalidTurn("instantane_vide")
    if not valid_plunder_grants(state.profile, players, state.plunder_grants):
        raise InvalidTurn("declarations_pilleurs_invalides")
    if not valid_mp_loading_grants(state.profile, players, state.mp_loading_grants):
        raise InvalidTurn("declarations_chargeurs_mp_invalides")
    if not valid_alliance_grants(state.profile, players, state.alliance_grants):
        raise InvalidTurn("declarations_allies_invalides")
    if not all(valid_population_grants(state.profile, players, grants)
               for grants in (state.population_loading_grants, state.population_unloading_grants)):
        raise InvalidTurn("declarations_chargeurs_populations_invalides")
    if not robotron_robots_supported(state.profile) and state.robots is not None:
        raise UnsupportedScenario("robots_hors_tranche")
    # Lot R3 (NBL-D76) : les robots dépassent le plafond sans limite ni surpopulation.
    robotized = frozenset(state.robots) if type(state.robots) is tuple else frozenset()
    allowed_radar = (0, 1, 2, 3) if radar_supported(state.profile) else (1,)
    for player in players.values():
        if (player.role not in INDUSTRY_ROLES
                and not (merchant_trade_supported(state.profile) and player.role == "marchand")
                and not (piracy_supported(state.profile) and player.role == "pirate")
                and not (explorer_discovery_supported(state.profile) and player.role == "explorateur")
                and not (missionary_possession_supported(state.profile) and player.role == "missionnaire")
                and not (robotron_destructions_supported(state.profile) and player.role == "robotron")):
            raise UnsupportedScenario("classe_hors_tranche")
        if player.rad not in allowed_radar or (not ali_intelligence_supported(state.profile) and player.ali not in (0, 1)):
            raise UnsupportedScenario("niveau_rad_ou_ali_hors_tranche")
        if not all(_natural(v) for v in (player.rad, player.ali, player.dep, player.car)):
            raise InvalidTurn("technologie_invalide")
        if player.car < 1 or type(player.score) is not int:
            raise InvalidTurn("joueur_invalide")
        if duel_supported(state.profile):
            expected = _combat_player_type(state.profile)
            if type(player) is not expected or not valid_combat_levels(player):
                raise InvalidTurn("technologie_de_combat_invalide")
            if isinstance(player, ResearchPlayer):
                try:
                    validate_research(player, with_combat=isinstance(player, CombatResearchPlayer),
                                      with_observation=expected is ObservationResearchPlayer)
                except ValueError as error:
                    raise InvalidTurn("technologie_de_recherche_invalide") from error
        elif isinstance(player, CombatPlayer):
            raise UnsupportedScenario("technologie_de_combat_hors_tranche")
    for world in worlds.values():
        black_hole = world.kind == "trou_noir" and probe_supported(state.profile)
        if world.kind != "ordinaire" and not black_hole:
            raise UnsupportedScenario("monde_special")
        if world.owner is not None and world.owner not in players:
            raise InvalidTurn("proprietaire_de_monde_inconnu")
        quantities = (world.population, world.cap, world.industries, world.mp,
                      world.mining_capacity, world.vp, world.vi)
        if not all(_natural(v) for v in quantities):
            raise InvalidTurn("quantite_de_monde_invalide")
        if black_hole and (world.owner is not None or any(quantities)):
            raise InvalidTurn("trou_noir_non_vide")
        if world.mining_capacity > 10:
            raise InvalidTurn("capacite_miniere_invalide")
        if isinstance(world, PlunderedWorld):
            if not world_plunder_supported(state.profile) or world.kind != "ordinaire":
                raise UnsupportedScenario("historique_de_pillage_hors_tranche")
            if (not _natural(world.plunder_count) or not world.plunder_count
                    or not _natural(world.plunder_countdown) or world.plunder_countdown > 4):
                raise InvalidTurn("historique_de_pillage_invalide")
        if isinstance(world, NamedWorld):
            if (not world_naming_supported(state.profile) or world.kind != "ordinaire"
                    or world.mining_capacity and not complete_supported(state.profile)):  # NBL-D333
                raise UnsupportedScenario("nommage_monde_hors_tranche")
            if not valid_world_name(world.name):
                raise InvalidTurn("nom_de_monde_invalide")
        if world.population > world.cap and world.id not in robotized:
            if not population_supported(state.profile):
                raise UnsupportedScenario("surpopulation_initiale")
            if world.population - world.cap > MAX_ARRIVAL_EXCESS and not complete_supported(state.profile):  # NBL-D461.
                raise UnsupportedScenario("surpopulation_initiale_hors_limite")
            if world.mining_capacity and not complete_supported(state.profile):  # NBL-D349
                raise UnsupportedScenario("surpopulation_et_mine_hors_tranche")
        if world.owner is not None and world.population == 0:
            raise InvalidTurn("monde_possede_sans_population")
        if world.owner is not None and world.mining_capacity:
            if not mining_supported(state.profile):
                raise UnsupportedScenario("extraction_et_compteurs_monde_minier_deja_possede")
            if not isinstance(world, MiningWorld):
                raise InvalidTurn("compteur_mine_requis")
        if isinstance(world, MiningWorld):
            if not mining_supported(state.profile):
                raise UnsupportedScenario("compteur_mine_hors_tranche")
            if world.owner is None or not world.mining_capacity or not _natural(world.possession_turns):
                raise InvalidTurn("compteur_mine_invalide")
            if world.active is not None:
                maximum = min(world.industries, world.population, world.mp)
                if local_mining_workforce_supported(state.profile):
                    if not _natural(world.active) or world.active > maximum:
                        raise InvalidTurn("industrie_active_miniere_invalide")
                elif world.active != maximum and not (
                        # NBL-D55 et NBL-D89 : dans un profil du blocage sans D13, l'activité publiée
                        # par la mise au point précédente (blocage et main-d'œuvre de la mine retirés)
                        # peut être inférieure au maximum. Elle ne limite pas le budget du tour.
                        # NBL-D106 : de même dans `capture-ordinaire/1` et `fuite-directe/1`, hors blocage.
                        (mine_blockade_supported(state.profile)
                         or mine_workforce_fallback_supported(state.profile))
                        and _natural(world.active) and world.active <= maximum):
                    raise UnsupportedScenario("industrie_active_miniere_initiale_hors_tranche")
        if (not isinstance(world.coordinates, tuple) or len(world.coordinates) != 2
                or not all(_natural(v) for v in world.coordinates)):
            raise InvalidTurn("coordonnees_invalides")
        if (not isinstance(world.links, tuple) or not 1 <= len(world.links) <= 8
                or any(not _label(link) for link in world.links)
                or len(set(world.links)) != len(world.links)
                or any(link == world.id or link not in worlds for link in world.links)):
            raise InvalidTurn("liaison_invalide")
    if any(world.id not in worlds[link].links for world in worlds.values() for link in world.links):
        raise InvalidTurn("liaison_non_reciproque")
    for fleet in fleets.values():
        if fleet.world not in worlds:
            raise InvalidTurn("position_de_flotte_inconnue")
        if worlds[fleet.world].kind == "trou_noir":
            raise UnsupportedScenario("flotte_sur_trou_noir_hors_tranche")
        if fleet.owner is None and construction_supported(state.profile):
            if (fleet.peaceful is not False or not all(_natural(v) for v in (fleet.vc, fleet.vt, fleet.cargo_mp))
                    or fleet.cargo_mp or (fleet.vc or fleet.vt) and not armed_neutrals_supported(state.profile)):
                raise UnsupportedScenario("flotte_neutre_non_vide_ou_en_paix")
            continue
        stance_allowed = fleet.peaceful is True or capture_supported(state.profile) and fleet.peaceful is False
        if fleet.owner not in players or not stance_allowed:
            raise UnsupportedScenario("flotte_neutre_ou_en_guerre")
        if not all(_natural(v) for v in (fleet.vc, fleet.vt, fleet.cargo_mp)):
            raise InvalidTurn("quantite_de_flotte_invalide")
        if not (fleet.vc + fleet.vt) and not construction_supported(state.profile):
            raise UnsupportedScenario("capture_de_flotte_vide")
        if fleet.cargo_mp > fleet.vc + fleet.vt * players[fleet.owner].car:
            raise InvalidTurn("cargaison_hors_capacite")
    if not valid_inventory(state.treasures, enabled=static_treasures_supported(state.profile)):
        raise InvalidTurn("inventaire_de_tresors_invalide")
    if explorer_discovery_supported(state.profile):
        try:
            check_ledger(state.exploration,
                         explorers={p.id for p in players.values() if p.role == "explorateur"},
                         ordinary_worlds={w.id for w in worlds.values() if w.kind == "ordinaire"},
                         players=players.keys(), worlds=worlds.keys(),
                         meva=explorer_meva_supported(state.profile),
                         mines=explorer_meva_mines_supported(state.profile),
                         owners={w.id: w.owner for w in worlds.values()},
                         neutral=complete_supported(state.profile))
        except ValueError as error:
            raise InvalidTurn(str(error)) from error
        if explorer_meva_mines_supported(state.profile) and any(
                not worlds[ident].mining_capacity and advance >= 7 for ident, _, advance in state.exploration.mining):
            # Sur une capacité nulle, un compteur de 7 aurait déjà donné la capacité 1.
            raise InvalidTurn("avance_miniere_meva_invalide")
    elif state.exploration is not None:
        raise UnsupportedScenario("registre_exploration_hors_tranche")
    if missionary_converts_supported(state.profile):
        check_converts(state.converts, players, worlds, **_converts_exceptions(state.profile))
    elif state.converts is not None:
        raise UnsupportedScenario("convertis_hors_tranche")
    if robotron_robots_supported(state.profile):
        check_robots(state.robots, worlds, mines=complete_supported(state.profile))
        if complete_supported(state.profile) and {c.world for c in state.converts} & set(state.robots):
            raise InvalidTurn("convertis_sur_monde_robotise")  # NBL-D334, NBL-D335.
    if robotron_bomb_supported(state.profile):
        check_bombs(state.bombs, worlds, fleets)
    elif state.bombs is not None:
        raise UnsupportedScenario("bombes_hors_tranche")
    if population_cargo_supported(state.profile):
        carriers = (frozenset() if state.bombs is None or complete_supported(state.profile)  # NBL-D368
                    else frozenset(state.bombs.fleets))
        population = check_population_cargo(state.population_cargo, players, fleets, carriers)
        if convert_cargo_supported(state.profile):
            check_convert_cargo(state.convert_cargo, players, fleets, population)
        if robot_cargo_supported(state.profile):
            check_robot_cargo(state.robot_cargo, players, fleets, population, carriers)
    elif state.population_cargo is not None:
        raise UnsupportedScenario("cargaison_populations_hors_tranche")
    if state.convert_cargo is not None and not convert_cargo_supported(state.profile):
        raise UnsupportedScenario("cargaison_convertis_hors_tranche")
    if state.robot_cargo is not None and not robot_cargo_supported(state.profile):
        raise UnsupportedScenario("cargaison_robots_hors_tranche")
    if missionary_jihad_supported(state.profile):
        try:
            check_jihad_ledger(state.jihad, {p.id: p.role for p in players.values()}, worlds,
                               last_turn=state.turn - 1)
        except JihadLedgerError as error:
            raise InvalidTurn(str(error)) from error
    elif state.jihad is not None:
        raise UnsupportedScenario("jihad_hors_tranche")
    for item in state.treasures or ():
        if item.location is TreasureLocation.WORLD:
            holder = worlds.get(item.holder)
            if holder is None:
                raise InvalidTurn("contenant_de_tresor_inconnu")
            if holder.kind != "ordinaire":
                raise UnsupportedScenario("contenant_de_tresor_hors_tranche")
        else:
            holder = fleets.get(item.holder)
            if holder is None:
                raise InvalidTurn("contenant_de_tresor_inconnu")
    # Vérifier l'état d'ouverture. Le profil de capture revérifie l'éligibilité
    # des familles avec le détenteur final avant d'attribuer les points.
    if state.treasures:
        families_supported = treasure_families_supported(state.profile)
        if collection_outside_slice(
            state.treasures, players, worlds, families_supported=families_supported,
            museums_supported=treasure_collections_supported(state.profile),
        ):
            raise UnsupportedScenario("famille_de_tresors_hors_tranche" if families_supported
                                      else "collection_de_tresors_hors_tranche")
    return players, worlds, fleets


def _ordered_batch(state, batch, players):
    if not isinstance(batch, FrozenOrders) or (batch.game, batch.turn, batch.revision) != (
        state.game, state.turn, state.revision
    ):
        raise InvalidTurn("lot_non_rattache_a_l_instantane")
    if frozen_names_supported(state.profile):
        if not isinstance(batch, FrozenOrdersWithNames) or type(batch.name_binding) is not NamesFreeze:
            raise InvalidTurn("noms_geles_requis")
        batch.name_binding.verify(players.keys(), game=state.game, turn=state.turn)
    elif isinstance(batch, FrozenOrdersWithNames):
        raise InvalidTurn("noms_geles_hors_profil")
    if not isinstance(batch.orders, tuple) or not all(map(order_shape, batch.orders)):
        raise InvalidTurn("ordre_mal_forme")
    orders = tuple(sorted(batch.orders, key=lambda o: o.id))
    if len({o.id for o in orders}) != len(orders):
        raise InvalidTurn("identifiant_ordre_duplique")
    conflicts = exclusive_conflicts(orders, by_author=complete_supported(state.profile))
    if conflicts:
        raise InvalidTurn("ordres_exclusifs", conflicts)
    if any(not action_supported(state.profile, o.action) for o in orders):
        raise UnsupportedScenario("ordre_hors_tranche")
    if repeated_logistics(tuple(o for o in orders if o.action in CARGO_ACTIONS)):
        raise UnsupportedScenario("ordres_mp_multiples_hors_tranche")
    if repeated_population_orders(orders, pairs=complete_supported(state.profile)):
        # Lot C1 : un chargement et un déchargement de populations au plus par flotte et par tour.
        raise InvalidTurn("ordres_populations_multiples")
    if any(o.player not in players for o in orders):
        raise InvalidTurn("joueur_d_ordre_inconnu")
    return orders


def repeated_population_orders(orders, *, pairs=False) -> tuple[tuple[str, ...], ...]:
    """Lots C1 et C5 : ordres de populations d'une même flotte au même poids (un chargement, un déchargement).

    Lot C5 (NBL-D132) : « C x N », « C x C » et « C x P » d'une même flotte se cumulent dans un seul ordre
    « C x P » ; la flotte n'en donne qu'un par tour, de même au déchargement. Sans le lot C5, seuls
    « C x N » (poids 13) et « D x N » (poids 5) existent : même regroupement que par action.

    `pairs` (`complet/1`, NBL-D400) : une flotte peut donner « C x N » et « C x C », ou « D x N » et « D x C ».
    """
    groups = defaultdict(list)
    for o in orders:
        if o.action in POPULATION_CARGO_ACTIONS:
            groups[CATALOGUE[o.action].phase, o.subject].append(o)
    allowed = ({Action.LOAD_POPULATION, Action.LOAD_CONVERTS}, {Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS})
    return tuple(sorted(tuple(sorted(o.id for o in group)) for group in groups.values()
                        if len(group) > 1 and not (pairs and len(group) == 2 and {o.action for o in group} in allowed)))


def _opening_treasure_unload(state: Snapshot, player: str, item_id: str) -> Optional[EngineTreasure]:
    if not treasure_unload_supported(state.profile) or not _label(player) or not _label(item_id):
        return None
    item = next((piece for piece in state.treasures or () if piece.id == item_id), None)
    if item is None or item.location is not TreasureLocation.FLEET:
        return None
    fleet = next((f for f in state.fleets if f.id == item.holder and f.owner == player), None)
    if fleet is None or not any(w.id == fleet.world and w.kind == "ordinaire" for w in state.worlds):
        return None
    return replace(item, location=TreasureLocation.WORLD, holder=fleet.world)


def treasure_unload_available(state: Snapshot, player: str, item_id: str) -> bool:
    """Contrôle privé à l'ouverture, sans révéler la cause d'un refus."""
    return _opening_treasure_unload(state, player, item_id) is not None


def _plan_treasure_unloads(state, orders):
    conflicts = treasure_unload_conflicts(orders)
    if conflicts:
        raise InvalidTurn("dechargements_tresor_multiples", conflicts)
    planned = []
    for order in orders:
        if order.action is Action.UNLOAD_TREASURE:
            placed = _opening_treasure_unload(state, order.player, order.subject)
            if placed is None:
                raise InvalidTurn("tresor_a_decharger_indisponible")
            planned.append((order, placed))
    return tuple(planned)


def plan_treasure_loads(treasures, worlds, fleets, orders, roles=None) -> tuple[tuple[Order, Optional[EngineTreasure]], ...]:
    """Plan privé du poids 12, lu avant toute attribution de ce poids."""
    loads = sorted((order for order in orders if order.action is Action.LOAD_TREASURE), key=lambda o: o.id)
    by_actor_treasure = Counter((order.player, order.subject) for order in loads)
    pieces = {piece.id: piece for piece in treasures or ()}
    return tuple((
        order,
        load_treasure_piece(pieces.get(order.subject), order.player, order.target, worlds, fleets, roles)
        if by_actor_treasure[order.player, order.subject] == 1 else None,
    ) for order in loads)


def _check_orders(state, orders, players, worlds, fleets, *, blockades=None, opening=None, positions=None):
    """Contrôles du lot sur l'état du poids 1. Rend `(émigrations par monde, refus du budget)`.

    Le second terme (NBL-D160, lot P7) donne, par identifiant d'ordre, le motif `HIDDEN_BUDGET_REFUSAL` des ordres
    que le budget du poids 1 ne couvre plus alors que le budget d'ouverture (`opening`) les couvrait ; il est vide
    quand `opening` vaut `None` (profils sans la règle) et quand tout tient dans le budget.
    """
    conflicts = plunder_conflicts(orders)
    if conflicts:
        raise InvalidTurn("pillages_multiples_meme_monde", conflicts)
    conflicts = world_gift_conflicts(orders)
    if conflicts:
        raise InvalidTurn("cadeaux_monde_multiples", conflicts)
    emigration = Counter()
    emigration_targets = {(o.player, o.target) for o in orders
                          if o.action in EMIGRATIONS or o.action is Action.EMIGRATE_ROBOTS}
    probes = Counter()
    world_probes = Counter()
    graph = {w.id: w.links for w in worlds.values()} if route_supported(state.profile) else {}
    robotized = frozenset(state.robots) if robotron_construction_supported(state.profile) else frozenset()
    attackers = defaultdict(set)  # Lot R5 : joueurs qui lancent des robots sur chaque monde.
    # Lot R7 : flottes porteuses à l'ouverture, joueurs qui larguent une bombe sur chaque monde, constructeurs.
    carriers = frozenset(state.bombs.fleets) if robotron_bomb_supported(state.profile) else frozenset()
    bombers, bomb_builders = defaultdict(set), set()
    # Lot R6 : joueurs qui émigrent des robots, ou des populations, vers chaque monde au poids 5.
    robot_senders, human_senders = defaultdict(set), defaultdict(set)
    for o in orders:
        if (o.action in POSTURES or o.action in DIRECTIONAL_DECLARATIONS
                or o.action in (Action.SUPPRESS_AMBUSH, Action.SUPPRESS_AMBUSHES,
                                Action.DECLARE_JIHAD)):  # Déclarations du poids 1.
            continue
        if o.action is Action.GIFT_FLEET:
            if not _label(o.target) or o.amount is not None:
                raise InvalidTurn("ordre_de_cadeau_invalide")
            continue  # La propriété qui fait foi est celle du poids 17.
        if o.action is Action.GIFT_WORLD:
            continue  # Le monde doit appartenir à l'auteur au poids 17.
        if o.action is Action.UNLOAD_TREASURE:
            continue  # Déjà contrôlé à l'ouverture par le plan privé du poids 10.
        if o.action is Action.LOAD_TREASURE:
            continue  # La détention et les flottes du poids 12 ne sont pas anticipées.
        if o.action is Action.NAME_WORLD:
            if o.subject not in worlds:
                raise InvalidTurn("monde_a_nommer_indisponible")
        elif o.action is Action.PLUNDER_WORLD:
            if players[o.player].role == "pirate" and not pirate_plunder_supported(state.profile):
                raise UnsupportedScenario("pillage_du_pirate_hors_tranche")
            if o.subject not in worlds or worlds[o.subject].kind != "ordinaire":
                raise InvalidTurn("monde_a_piller_indisponible")
        elif o.action is Action.PROBE_VC:
            fleet = fleets.get(o.subject)
            if fleet is None or fleet.owner != o.player or o.target not in worlds[fleet.world].links:
                raise InvalidTurn("sondage_flotte_ou_liaison_invalide")
            probes[fleet.id] += 1
        elif o.action in WORLD_PROBES:
            world = worlds.get(o.subject)
            if world is None or world.owner != o.player or o.target not in world.links:
                raise InvalidTurn("sondage_monde_ou_liaison_invalide")
            world_probes[world.id, WORLD_PROBES[o.action]] += 1
        elif o.action in BUILD_ACTIONS:
            source = worlds.get(o.subject)
            if source is None or source.owner != o.player:
                raise InvalidTurn("construction_source_ou_flotte_invalide")
            if o.action in FLEET_BUILD_TYPES:
                fleet = fleets.get(o.target)
                # NBL-D384 : dans `complet/1`, toute flotte en orbite, celle d'un autre joueur ou du neutre comprise.
                if (fleet is None or fleet.world != source.id
                        or fleet.owner != o.player and not complete_supported(state.profile)):
                    raise InvalidTurn("construction_source_ou_flotte_invalide")
        elif o.action in ALL_RESEARCH_ACTIONS:
            source = worlds.get(o.subject)
            if source is None or source.owner != o.player:
                raise InvalidTurn("recherche_monde_non_possede")
        elif o.action is Action.SPY:
            source = worlds.get(o.subject)
            if source is None or source.owner != o.player:
                raise InvalidTurn("espionnage_monde_non_possede")
        elif o.action is Action.RAISE_POPULATION_CAP:
            world = worlds.get(o.subject)
            if world is None or world.owner != o.player:
                raise InvalidTurn("agrandissement_monde_non_possede")
        elif o.action in INDUSTRY_ACTIONS:
            world = worlds.get(o.subject)
            if world is not None and world.owner is None and (o.player, world.id) in emigration_targets:
                raise UnsupportedScenario("capture_et_industrie_hors_tranche")
            if world is None or world.owner != o.player:
                raise InvalidTurn("industrie_monde_non_possede")
        elif o.action in ROBOT_ACTIONS:
            world = worlds.get(o.subject)
            if world is None or world.owner != o.player:
                raise InvalidTurn("robots_monde_non_possede")
            if players[o.player].role != "robotron":
                # R02 § III.1.5 p. 8 et § VI.5.1 p. 32 : seul le Robotron construit ou transforme des robots.
                raise InvalidTurn("robots_reserves_au_robotron")
            if world.id not in robotized and not (o.action is Action.BUILD_ROBOTS and complete_supported(state.profile)):
                # NBL-D389 : dans `complet/1`, des robots se construisent sur son monde humain, qu'ils attaquent.
                # NBL-D77 : robots et humains ne coexistent pas (§ III.1.5 p. 8) ; un monde humain
                # n'est robotisé qu'en détruisant d'abord sa population (attaque, lot R5).
                raise InvalidTurn("robots_monde_humain")
            if o.action is not Action.BUILD_ROBOTS:
                _, divisor = ROBOT_TRANSFORMS[o.action]
                if o.amount % divisor:
                    raise InvalidTurn("robots_quantite_non_multiple")  # NBL-D78.
                if o.action is Action.ROBOTS_TO_VC:
                    fleet = fleets.get(o.target)
                    if (fleet is None or fleet.world != world.id
                            or fleet.owner != o.player and not complete_supported(state.profile)):  # NBL-D384
                        raise InvalidTurn("construction_source_ou_flotte_invalide")
        elif o.action is Action.EMIGRATE_ROBOTS:
            # Lot R6 (R02 § IV.2 p. 15, § VII.4 p. 44, § VIII.1 p. 46) : « M_m E x R M_n », 1 UP par robot
            # (NBL-D90) ; la population d'un monde robotisé n'est faite que de robots (§ III.1.5 p. 8).
            source = worlds.get(o.subject)
            if source is None or source.owner != o.player or o.target not in source.links:
                raise InvalidTurn("emigration_source_ou_liaison_invalide")
            if source.id not in robotized:
                raise InvalidTurn("emigration_robots_monde_humain")
            target = worlds[o.target]
            if target.kind == "trou_noir":
                raise UnsupportedScenario("emigration_trou_noir_hors_tranche")
            if (blockades is not None and not blockade_follow_supported(_blockade_rules(state.profile))
                    and (o.subject in blockades.budgets or o.target in blockades.budgets)):
                # Avant NBL-D103 seulement : le relevé suit désormais la population émigrée.
                raise UnsupportedScenario("emigration_et_blocage_hors_tranche")
            complete = complete_supported(state.profile)  # NBL-D348, NBL-D350 : mines et mondes d'autrui.
            if not complete and (source.mining_capacity or isinstance(source, MiningWorld)
                    or target.mining_capacity or isinstance(target, MiningWorld)):
                # NBL-D93 : réserve de NBL-D76, compteurs D08 et D09 ; comme l'attaque (NBL-D83).
                raise UnsupportedScenario("emigration_robots_mine_hors_tranche")
            if not complete and target.owner == o.player and target.id not in robotized:
                # NBL-D93 : conflit entre ses robots et ses propres humains au poids 5.
                raise UnsupportedScenario("emigration_robots_monde_humain_hors_tranche")
            if not complete and target.owner not in (None, o.player):
                # NBL-D93 : monde humain ou robotisé d'un autre joueur, pris au poids 5 avant ses ordres.
                raise UnsupportedScenario("emigration_robots_monde_d_autrui_hors_tranche")
            robot_senders[target.id].add(o.player)
            emigration[o.subject] += o.amount
        elif o.action in EMIGRATIONS:
            source = worlds.get(o.subject)
            if source is None or source.owner != o.player or o.target not in source.links:
                raise InvalidTurn("emigration_source_ou_liaison_invalide")
            if worlds[o.target].kind != "trou_noir":
                human_senders[o.target].add(o.player)
            if worlds[o.target].kind == "trou_noir" and not black_hole_emigration_supported(state.profile):
                raise UnsupportedScenario("emigration_trou_noir_hors_tranche")
            if (blockades is not None and not blockade_follow_supported(_blockade_rules(state.profile))
                    and (o.subject in blockades.budgets or o.target in blockades.budgets)):
                # Avant NBL-D103 seulement : le relevé suit désormais la population émigrée.
                raise UnsupportedScenario("emigration_et_blocage_hors_tranche")
            emigration[o.subject] += o.amount
        elif world_transfers_supported(state.profile) and o.action in VESSEL_TRANSFERS:
            rule = VESSEL_TRANSFERS[o.action]
            if rule.merchant_only and players[o.player].role != "marchand":
                raise InvalidTurn("transformation_vt_non_autorisee")
            _check_transfer_endpoints(o, rule, worlds, fleets,
                                      allow_neutral_receiver=(armed_neutrals_supported(state.profile)
                                                              and o.action in FLEET_TRANSFER_TYPES),
                                      anyone=complete_supported(state.profile))
        elif o.action == Action.VP_TO_VI:
            if o.subject not in worlds:
                raise InvalidTurn("monde_de_transfert_inconnu")
        elif o.action is Action.MEVA:
            fleet = fleets.get(o.subject)
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("flotte_non_possedee")
            if players[o.player].role != "explorateur":
                raise InvalidTurn("meva_reservee_a_l_explorateur")
            if worlds[fleet.world].kind != "ordinaire":
                raise InvalidTurn("meva_monde_invalide")
            if o.target == "CM" and not explorer_meva_mines_supported(state.profile):
                raise UnsupportedScenario("meva_capacite_miniere_hors_tranche")
        elif o.action is Action.ROBOT_ATTACK:
            # Lot R5 (R02 § VI.5.1 pp. 31–32) : « F_f T x R », la flotte transforme x/2 VC en x robots
            # lancés sur son monde d'orbite au poids 14 (NBL-D85).
            fleet = fleets.get(o.subject)
            if (type(o) is not Order or o.target is not None or not _natural(o.amount) or not o.amount):
                raise InvalidTurn("ordre_mal_forme")
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("attaque_robots_flotte_invalide")
            if players[o.player].role != "robotron":
                # § VI.5 p. 31 : l'attaque de robots est la propriété spéciale du Robotron.
                raise InvalidTurn("attaque_robots_reservee_au_robotron")
            if o.amount % 2:
                raise InvalidTurn("robots_quantite_non_multiple")  # NBL-D85, comme NBL-D78.
            world = worlds[fleet.world]
            if ((world.mining_capacity or isinstance(world, MiningWorld))
                    and not complete_supported(state.profile)):  # NBL-D348
                # NBL-D83 : compteurs D08 et D09, réserve de NBL-D76 ; hors du lot R5.
                raise UnsupportedScenario("attaque_robots_mine_hors_tranche")
            # Lot I (NBL-D201) : plusieurs joueurs qui lancent des robots sur un même monde au même tour ne lèvent
            # plus `attaques_robots_concurrentes_hors_tranche` (NBL-D86) ; le conflit se résout au poids 14
            # (`_resolve_robot_attacks`).
            attackers[world.id].add(o.player)
        elif o.action in (Action.DROP_BOMB, Action.BUILD_BOMB):
            # Lot R7 (R02 § VII.1.4 p. 39) : « F_f L BOMBE » au poids 14, « F_f C BOMBE » au poids 15, sans
            # cible ni quantité, sur une flotte de l'auteur (NBL-D96, NBL-D97).
            fleet = fleets.get(o.subject)
            if type(o) is not Order or o.target is not None or o.amount is not None:
                raise InvalidTurn("ordre_mal_forme")
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("bombe_flotte_invalide")
            if o.action is Action.BUILD_BOMB:
                if o.subject in bomb_builders:
                    raise InvalidTurn("constructions_de_bombe_multiples")
                bomb_builders.add(o.subject)
            elif o.subject not in carriers:
                # Une bombe construite au poids 15 ne se largue qu'à un tour suivant (§ VIII.1 p. 47).
                raise InvalidTurn("bombe_absente")
            else:
                world = worlds[fleet.world]
                if (world.mining_capacity or isinstance(world, MiningWorld)) and not complete_supported(state.profile):
                    # NBL-D101 : compteurs D08 et D09 et capacité minière d'un monde rasé non tranchés ailleurs que dans
                    # `complet/1` (NBL-D337 : la mine devient neutre et garde sa capacité).
                    raise UnsupportedScenario("bombe_mine_hors_tranche")
                bombers[world.id].add(o.player)
        elif o.action in WORLD_FIRE_ACTIONS:
            # Lot R9 (R02 § VII.1.1 p. 36) : « F_f * P » et « F_f * I » sur le monde d'orbite de sa flotte. La
            # possession du monde se lit au poids 14 (NBL-D148) ; mines hors tranche (NBL-D151).
            fleet = fleets.get(o.subject)
            world = worlds[fleet.world] if fleet is not None else None
            if type(o) is not Order or o.target is not None or o.amount is not None:
                raise InvalidTurn("ordre_mal_forme")
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("tir_monde_ou_orbite_invalide")
            if (world.kind != "ordinaire" or (world.mining_capacity or isinstance(world, MiningWorld))
                    and not complete_supported(state.profile)):  # NBL-D348
                raise UnsupportedScenario("tir_monde_mine_hors_tranche")
        elif o.action in BATTERY_FIRES:
            # NBL-D359 : la possession du monde et le nombre de VI ou de VP se lisent au poids 14.
            world, target = worlds.get(o.subject), fleets.get(o.target)
            if world is None or world.kind != "ordinaire" or o.action in BATTERY_FLEET_FIRES and (
                    target is None or target.world != world.id or target.owner == o.player):
                raise InvalidTurn("tir_protections_du_monde_invalide")
        elif o.action in PROTECTION_FIRES:
            fleet = fleets.get(o.subject)
            world = worlds[fleet.world] if fleet is not None else None
            if (fleet is None or fleet.owner != o.player or world.kind != "ordinaire"
                    or not complete_supported(state.profile) and (  # NBL-D347, NBL-D348, NBL-D440
                        world.owner == o.player or world.mining_capacity or world.owner is None)):
                raise InvalidTurn("tir_protections_ou_orbite_invalide")
            if players[o.player].role == "missionnaire" and not missionary_penalties_supported(state.profile):
                # Lot M3 : détruire des protections coûte aussi des points au
                # Missionnaire (R02 § VI.4 p. 29), décompte raccordé par le lot M6.
                raise UnsupportedScenario("tir_du_missionnaire_hors_tranche")
        elif o.action in COMBAT_ACTIONS:
            if not _label(o.target) or o.amount is not None:
                raise InvalidTurn("ordre_mal_forme")
            attacker, target = fleets.get(o.subject), fleets.get(o.target)
            if (attacker is None or attacker.owner != o.player or target is None
                    or target.owner is None and not complete_supported(state.profile)  # NBL-D347
                    or target.owner == attacker.owner or target.world != attacker.world):
                raise InvalidTurn("tir_flottes_ou_orbite_invalide")
            if players[o.player].role == "missionnaire" and not missionary_penalties_supported(state.profile):
                # R02 § VI.4 p. 29 : chaque destruction coûte un point au
                # Missionnaire, sauf en Jihad. Décompte raccordé par le lot M6.
                raise UnsupportedScenario("tir_du_missionnaire_hors_tranche")
        elif o.action in FLEET_TRANSFER_TYPES:
            donor, receiver = fleets.get(o.subject), fleets.get(o.target)
            if (donor is None or donor.owner != o.player or receiver is None or receiver.owner is None
                    or donor.id == receiver.id or donor.world != receiver.world):
                raise InvalidTurn("transfert_flottes_ou_orbite_invalide")
        elif o.action in CARGO_ACTIONS or o.action in POPULATION_CARGO_ACTIONS:
            fleet = fleets.get(o.subject)
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("logistique_flotte_non_possedee")
        elif o.action is Action.ROUTE:
            fleet = fleets.get(o.subject)
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("flotte_non_possedee")
            if not research_supported(state.profile) and len(o.path) > players[o.player].dep:
                raise InvalidTurn("dep_insuffisant")
            if not connected_path(fleet.world, o.path, graph):
                raise InvalidTurn("trajet_liaison_invalide")
            if (any(worlds[step].kind == "trou_noir" for step in o.path)
                    and not complete_supported(state.profile)):  # NBL-D367.
                raise UnsupportedScenario("traversee_trou_noir_hors_tranche")
        else:
            fleet = fleets.get(o.subject)
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("flotte_non_possedee")
            if o.target not in worlds[fleet.world].links:
                raise UnsupportedScenario("deplacement_hors_saut_direct")
            if worlds[o.target].kind == "trou_noir" and not black_hole_traversal_supported(state.profile):
                raise UnsupportedScenario("traversee_trou_noir_hors_tranche")
            if players[o.player].dep < 1:
                raise InvalidTurn("dep_insuffisant")
    for ident, required in probes.items():
        fleet = fleets[ident]
        if required > fleet.vc:
            raise InvalidTurn("vc_de_sondage_insuffisants")
        if (not probe_surplus_supported(state.profile)
                and not probe_cargo_supported(fleet.vc, fleet.vt, fleet.cargo_mp, required)):
            raise UnsupportedScenario("cargaison_sondage_hors_tranche")
    for (ident, ship), required in world_probes.items():
        if required > getattr(worlds[ident], ship):
            raise InvalidTurn(f"{ship}_de_sondage_insuffisants")
    # Lot H (NBL-D199) : un tir sur les protections et un tir sur les populations ou les industries d'un même monde
    # ne lèvent plus `tir_monde_et_protections_hors_tranche` (NBL-D151). Les protections sont détruites d'abord
    # (R02 § VIII.1 p. 47, « phase 1 ») ; le tir sur le monde est calculé ensuite sur les VP ou VI restants.
    for ident, players_here in sorted(bombers.items()):
        # NBL-D101 : bombe et attaque de robots d'un même joueur sur un même monde au même tour (refusées au dépôt).
        # Lot Q, bloc C (Q19, NBL-D223, NBL-D239) : les bombes de plusieurs joueurs (destructions partagées) et la
        # bombe d'un joueur avec l'attaque de robots d'un autre (bombe d'abord, robots ensuite sur le monde rasé) ne
        # lèvent plus `bombes_concurrentes_hors_tranche` ni `bombe_et_attaque_robots_hors_tranche`.
        if players_here & attackers.get(ident, set()):
            raise UnsupportedScenario("bombe_et_attaque_robots_hors_tranche")
    for o in orders:
        if o.action is Action.BUILD_BOMB and o.subject in carriers:
            # NBL-D96 : une flotte transporte une bombe au plus ; celle qu'elle largue au poids 14 est partie.
            if not any(d.action is Action.DROP_BOMB and d.subject == o.subject for d in orders):
                raise InvalidTurn("bombe_deja_transportee")
    for ident, senders in sorted(robot_senders.items()):
        # NBL-D93 : au poids 5, des robots ne rencontrent ni des populations émigrées au même tour ni les robots
        # d'un autre joueur. Lot J (NBL-D203, NBL-D204) : sur un monde neutre, les robots de plusieurs joueurs
        # s'affrontent d'abord (A4), puis attaquent toute la population, celle émigrée au même tour comprise. Lot Q,
        # bloc C (Q14, NBL-D234) : de même sur un monde possédé ou robotisé (populations d'abord, NBL-D236 pour un monde
        # robotisé). Reste levé : un joueur qui y envoie à la fois des robots et des populations (refusé au dépôt).
        if senders & human_senders[ident]:
            raise UnsupportedScenario("emigrations_robots_concurrentes_hors_tranche"
                                      if len(senders | human_senders[ident]) > 1
                                      else "emigration_robots_et_populations_hors_tranche")
    robot_balance(orders, worlds, emptying=complete_supported(state.profile))
    # Coûts en UP des ordres de chaque monde (`production_claims`), contre le budget du poids 1.
    claims = production_claims(orders, worlds, players)
    budgets = {subject: weight_one_budget(state.profile, worlds[subject],
                                          blockades.budgets.get(subject) if blockades is not None else None)
               for subject in claims}
    try:
        refusals = budget_refusals(claims, budgets, opening, positions)
    except InvalidTurn:
        reason = ("budget_d_emigration_insuffisant" if state.profile == Profile()
                  else "budget_de_production_insuffisant")
        raise InvalidTurn(reason) from None
    return emigration, refusals


def production_claims(orders, worlds, players) -> dict[str, list]:
    """NBL-D160 (lot P7) : `{monde: [(ordre, coût en UP), …]}` des ordres qui dépensent le budget d'un monde.

    Mêmes coûts que le contrôle du lot (`_check_orders`) : constructions, recherche et robots au poids 3, plafond de
    population au poids 4, émigrations au poids 5, industries au poids 6. `worlds` : état du poids 1.
    """
    claims = defaultdict(list)
    for o in orders:
        if (o.action in BUILD_ACTIONS or o.action in ALL_RESEARCH_ACTIONS or o.action in EMIGRATIONS
                or o.action in (Action.BUILD_ROBOTS, Action.EMIGRATE_ROBOTS, Action.SPY)):
            cost = o.amount
        elif o.action is Action.RAISE_POPULATION_CAP:
            cost = plan_capacity(worlds[o.subject].cap, o.amount).production_units
        elif o.action is Action.BUILD_INDUSTRY:
            cost = industry_cost(players[o.player].role, o.amount, conversion=False)
        else:
            continue
        claims[o.subject].append((o, cost))
    return claims


def weight_one_budget(profile: Profile, world: World, blocked=None) -> int:
    """Budget des UP d'un monde : le relevé du blocage s'il y en a un, sinon `min(industries, population, MP)`."""
    budget = blocked.available if blocked is not None else min(world.industries, world.population, world.mp)
    if local_mining_workforce_supported(profile) and isinstance(world, MiningWorld) and world.active is not None:
        # Le décompte de la mise au point précédente limite le budget d'ouverture.
        budget = min(budget, world.active)
    return budget


def opening_budgets(state: Snapshot) -> dict[str, int]:
    """NBL-D160 (lot P7) : budget des UP de chaque monde possédé tel que l'instantané le décrit.

    `min(industries, population, MP)`, limité par l'activité de la mise au point précédente là où D13 la fait
    compter, comme au poids 1 ; mais avant les pertes de la surpopulation d'ouverture, tirées au sort, et sans le
    blocage industriel, que la posture cachée des flottes adverses décide au poids 1 (R02 § IV.7, § VIII.1).
    """
    return {w.id: weight_one_budget(state.profile, w) for w in state.worlds if w.owner is not None}


def budget_refusals(claims, budgets, opening, positions) -> dict[str, str]:
    """NBL-D160 (lot P7) : ordres de production que le budget du poids 1 ne couvre plus.

    `claims` : `{monde: [(ordre, coût en UP), …]}` ; `budgets` : budget engagé au poids 1 (blocage et
    surpopulation d'ouverture compris) ; `opening` : budget d'ouverture (`opening_budgets`), ou `None` hors de la
    règle ; `positions` : rang de chaque ordre dans le lot gelé. Un monde dont les dépenses dépassent le budget
    d'ouverture (ou tout budget, hors de la règle) lève `InvalidTurn` : le dépôt l'aurait refusé. Sinon, ses ordres
    s'exécutent par poids croissant (R02 § VIII.1), puis, à poids égal, dans l'ordre de saisie (NBL-D40) ; un ordre
    qui dépasse le reste est refusé en entier, sans dépense, et les suivants sont encore examinés.
    """
    refusals = {}
    for subject in sorted(claims):
        items = claims[subject]
        required, budget = sum(cost for _, cost in items), budgets[subject]
        if required <= budget:
            continue
        if opening is None or required > opening.get(subject, 0):
            raise InvalidTurn("budget_de_production_insuffisant")
        spent = 0
        for o, cost in sorted(items, key=lambda item: (int(CATALOGUE[item[0].action].phase), positions[item[0].id])):
            if spent + cost > budget:
                refusals[o.id] = HIDDEN_BUDGET_REFUSAL
            else:
                spent += cost
    return refusals


def robot_balance(orders, worlds, *, emptying=False) -> dict[str, tuple[int, int, int]]:
    """Lot R4 : robots transformés au poids 3, construits (arrivés au poids 5) et transformés au poids 6.

    R02 § VIII.1 pp. 46–47 : constructions et transformations en VC, VI, VP au poids 3, robots
    construits « comptés comme étant émigrés » au poids 5, industries au poids 6. Les transformations
    du poids 3 puisent dans les robots de l'ouverture, celles du poids 6 dans ceux du poids 5
    (construits compris) ; le monde garde au moins un robot à chaque poids (NBL-D80). Rend
    `{monde: (poids 3, construits, poids 6)}`.

    Lot R6 (NBL-D91) : les robots émigrés « E x R » partent au poids 5 des robots restés après le poids 3,
    avant toute arrivée ; le monde de départ en garde au moins un. Les robots émigrés vers un monde propre
    y sont disponibles au poids 6, comme les robots construits.
    """
    balance, departed, arrived = {}, Counter(), Counter()
    for o in orders:
        if o.action is Action.EMIGRATE_ROBOTS:
            departed[o.subject] += o.amount
            arrived[o.target] += o.amount
            balance.setdefault(o.subject, (0, 0, 0))
            continue
        if o.action not in ROBOT_ACTIONS:
            continue
        early, built, late = balance.get(o.subject, (0, 0, 0))
        if o.action is Action.BUILD_ROBOTS:
            built += o.amount
        elif o.action is Action.ROBOTS_TO_INDUSTRY:
            late += o.amount
        else:
            early += o.amount
        balance[o.subject] = (early, built, late)
    for ident, (early, built, late) in sorted(balance.items()):
        population = worlds[ident].population
        gone = early + departed[ident]
        if gone > population or not emptying and late > population - gone + built + arrived[ident]:  # NBL-D443 au poids 6.
            raise InvalidTurn("robots_insuffisants")
        if emptying:
            continue  # NBL-D351 (`complet/1`) : le monde vidé par les ordres de son propriétaire devient neutre.
        if departed[ident] and gone == population:
            # NBL-D91 : comme NBL-D80, un monde robotisé n'est jamais vidé par ses propres ordres.
            raise UnsupportedScenario("monde_vide_apres_emigration_de_robots_hors_tranche")
        if early == population or late == population - gone + built + arrived[ident]:
            # § VII.4 p. 44 : un monde sans population est neutre ; la base ne vide pas un monde possédé.
            raise UnsupportedScenario("monde_vide_apres_transformation_hors_tranche")
    return balance


def _check_transfer_endpoints(order, rule, worlds, fleets, *, allow_neutral_receiver=False, anyone=False) -> None:
    """`anyone` (`complet/1`, NBL-D449) : toute flotte en orbite reçoit des vaisseaux, quel que soit leur type."""
    if rule.source_world:
        source = worlds.get(order.subject)
        if source is None or source.kind != "ordinaire":
            raise InvalidTurn("transfert_vaisseaux_ou_orbite_invalide")
        orbit = source.id
    else:
        source = fleets.get(order.subject)
        if source is None or source.owner != order.player:
            raise InvalidTurn("transfert_vaisseaux_ou_orbite_invalide")
        orbit = source.world
    if not rule.destination_world and not rule.same_fleet:
        receiver = fleets.get(order.target)
        if (receiver is None or receiver.world != orbit or not rule.source_world and receiver.id == source.id
                or not anyone and (receiver.owner is None and not allow_neutral_receiver
                                   or rule.merchant_only and receiver.owner != order.player)):
            raise InvalidTurn("transfert_vaisseaux_ou_orbite_invalide")


def _fleet_transfers(orders, fleets, outcome, events) -> None:
    withdrawals = defaultdict(Counter)
    deliveries = defaultdict(Counter)
    # Toutes les disponibilités sont lues avant tout apport de poids 11.
    for order in orders:
        ship = FLEET_TRANSFER_TYPES.get(order.action)
        if ship is None:
            continue
        source = fleets[order.subject]
        if getattr(source, ship) < order.amount:
            outcome(order, f"{ship}_insuffisants")
            continue
        withdrawals[source.id][ship] += order.amount
        deliveries[order.target][ship] += order.amount
        outcome(order)
        events.append(Event("11", f"transfert_{ship}", source.id, order.player, order.target, order.amount))

    for ident, totals in sorted(withdrawals.items()):
        fleet = fleets[ident]
        vc, vt = fleet.vc - totals["vc"], fleet.vt - totals["vt"]
        if min(vc, vt) < 0:
            raise UnsupportedScenario("conflit_de_ressource_transfert_flotte")
        if fleet.cargo_mp > vc + vt:
            raise UnsupportedScenario("cargaison_transfert_hors_tranche")
        fleets[ident] = replace(fleet, vc=vc, vt=vt)
    for ident, totals in sorted(deliveries.items()):
        fleet = fleets[ident]
        fleets[ident] = replace(fleet, vc=fleet.vc + totals["vc"], vt=fleet.vt + totals["vt"])


def _legacy_weight_eleven(orders, worlds, fleets, outcome, events, *, transfer_fleets):
    """Conserve l'ancienne tranche VP→VI et des transferts entre flottes."""
    transfers = Counter()
    for o in orders:
        if o.action != Action.VP_TO_VI:
            continue
        w = worlds[o.subject]
        if w.owner != o.player:
            outcome(o, "possession_requise")
        elif w.vp < o.amount:
            outcome(o, "vp_insuffisants")
        else:
            transfers[w.id] += o.amount
            outcome(o)
            events.append(Event("11", "transfert_vp_vi", w.id, o.player, amount=o.amount))
    for ident, amount in transfers.items():
        w = worlds[ident]
        if amount > w.vp:
            raise UnsupportedScenario("conflit_de_ressource_transfert")
        worlds[ident] = replace(w, vp=w.vp - amount, vi=w.vi + amount)
    if transfer_fleets:
        _fleet_transfers(orders, fleets, outcome, events)


def _ordinary_weight_eleven(orders, worlds, fleets, players, outcome, events, *, accept_neutral=False, living=None):
    """`living` (`complet/1`, NBL-D376) : cargaisons vivantes ; la cargaison excédentaire d'une flotte qui cède ou
    transforme des vaisseaux est perdue, une fois tous les transferts, simultanés, effectués."""
    try:
        worlds, fleets, attempts = plan_vessel_transfers(orders, VESSEL_TRANSFERS, worlds, fleets, players,
                                                         accept_neutral=accept_neutral, overflow=living is not None)
    except TransferOutsideSlice as error:
        raise UnsupportedScenario(str(error)) from error
    for attempt in attempts:
        order = attempt.order
        outcome(order, attempt.reason)
        if attempt.reason is None:
            rule = VESSEL_TRANSFERS[order.action]
            target = None if rule.source_world and rule.destination_world else attempt.destination
            events.append(Event("11", rule.event, order.subject, order.player, target, attempt.amount))
    if living is not None:
        for ident in sorted({a.order.subject for a in attempts
                             if a.reason is None and not VESSEL_TRANSFERS[a.order.action].source_world}):
            _trim_cargo("11", ident, fleets, players[fleets[ident].owner].car, events, living, "transfert")
    return worlds, fleets


def _neutralize_empty_fleets(worlds, fleets, events, *, fallback=False) -> None:
    # VII.4 : les VI et VP comptent comme vaisseaux en guerre. Les autres
    # rapports de force/captures de flottes sont exclus de la tranche.
    for fleet in fleets.values():
        if fleet.vc + fleet.vt:
            continue
        world = worlds[fleet.world]
        if world.vp or world.vi:
            if not fallback:
                raise UnsupportedScenario("capture_de_flotte_vide_sur_monde_protege")
            # NBL-D107 (lot P5) : D15. Toutes les flottes de ces profils sont en paix : les VI et VP
            # du monde sont le seul camp en guerre (§ VII.4 p. 44) ; le neutre en est un (NBL-D105).
            # L'enveloppe passe au propriétaire du monde, ou devient neutre et en guerre (§ VII.2).
            # Prise par un joueur, elle reste en paix : ces profils n'ont pas de posture de guerre.
            if fleet.owner != world.owner:
                fleets[fleet.id] = replace(fleet, owner=world.owner, peaceful=world.owner is not None)
                events.append(Event("capture", "neutralisation_flotte_vide", fleet.id, fleet.owner, world.id)
                              if world.owner is None else
                              Event("capture", "capture_flotte_vide", fleet.id, world.owner, world.id))
            continue
        if fleet.owner is not None:
            # VII.2 : une flotte neutre est toujours en guerre, mais ici sans vaisseau.
            fleets[fleet.id] = replace(fleet, owner=None, peaceful=False)
            events.append(Event("capture", "neutralisation_flotte_vide", fleet.id, fleet.owner, world.id))


def _apply_mp_orders(orders, action, worlds, fleets, players, outcome, events, *, loading_grants=None,
                     allocate=None, report_loads=False, occupied=None, partial=False) -> None:
    selected = tuple(o for o in orders if o.action is action)
    loading = action is Action.LOAD_MP
    try:
        planned = plan_mp(selected, worlds, fleets, players, loading=loading, loading_grants=loading_grants,
                          allocate=allocate, occupied=occupied, partial=partial)
    except LogisticsOutsideSlice as error:
        raise UnsupportedScenario(str(error)) from error
    for entry in planned:
        order = entry.order
        if report_loads:
            outcome(order, entry.refusal, loaded_mp=entry.amount)
        else:
            outcome(order, entry.refusal)
        if entry.refusal is not None:
            continue
        fleet, world = fleets[order.subject], worlds[entry.world]
        delta = entry.amount if loading else -entry.amount
        fleets[fleet.id] = replace(fleet, cargo_mp=fleet.cargo_mp + delta)
        worlds[world.id] = replace(world, mp=world.mp - delta)
        events.append(Event(CATALOGUE[action].phase, "chargement_mp" if loading else "dechargement_mp",
                            fleet.id, order.player, world.id, entry.amount))


def _apply_industries(orders, worlds, players, workers, outcome, events, *, conversion, owned=False):
    action = Action.CONVERT_VI_TO_INDUSTRY if conversion else Action.BUILD_INDUSTRY
    costs = tuple((o, industry_cost(players[o.player].role, o.amount, conversion=conversion))
                  for o in orders if o.action is action)
    if owned:
        # NBL-D351 (`complet/1`) : monde pris ou vidé au poids 5, ses VI ne sont plus à l'auteur au poids 6.
        for o, _ in costs:
            if worlds[o.subject].owner != o.player:
                outcome(o, "possession_requise")
        costs = tuple((o, cost) for o, cost in costs if worlds[o.subject].owner == o.player)
    if conversion:
        required = Counter()
        for o, cost in costs:
            required[o.subject] += cost
        if any(worlds[ident].vi < total for ident, total in required.items()):
            raise InvalidTurn("vi_de_conversion_insuffisants")
    for o, cost in costs:
        world = worlds[o.subject]
        changes = {"industries": world.industries + o.amount}
        if conversion:
            changes["vi"] = world.vi - cost
        else:
            changes["mp"] = world.mp - cost
            workers[world.id] += cost
        worlds[world.id] = replace(world, **changes)
        outcome(o)
        phase = CATALOGUE[o.action].phase
        events.append(Event(phase, o.action.value, world.id, o.player, amount=o.amount))


def _opening_population(state, worlds, draw, events, converts=None, robotized=frozenset()):
    for ident, world in worlds.items():
        if world.population <= world.cap or ident in robotized:
            # Lot R3 (R02 § III.1.5 p. 7, légende p. 52 « P=50R(26) ») : pas de surpopulation pour les robots.
            continue
        faith, converted = (converts or {}).get(ident, (None, 0))

        def mortality(kind, index, bound):
            # Sans convertis, aucun tirage de catégorie : clés historiques inchangées.
            # Lot M3 : R02 § IV.6 p. 21, la catégorie de chaque excédentaire est
            # tirée au prorata N / C avant sa chance sur deux de mourir.
            label = "surpopulation" if kind == "survie" else "surpopulation_categorie"
            key = (state.game, state.turn, "initialisation", label, ident, index)
            return draw(key, bound)

        if complete_supported(state.profile):
            loss = shared_opening_losses(world.population, converted, world.cap, mortality)
        else:
            loss = opening_losses(world.population - converted, converted, world.cap, mortality)
        lost = loss.nonconverted + loss.converted
        if not lost:
            continue
        survivors = world.population - lost
        # VII.4 : un monde sans population est neutre, indépendamment des VI/VP.
        owner = world.owner if survivors else None
        worlds[ident] = replace(world, population=survivors, owner=owner)
        events.append(Event("initialisation", "mortalite_surpopulation", ident, world.owner, amount=lost))
        if loss.converted:
            if converted - loss.converted:
                converts[ident] = (faith, converted - loss.converted)
            else:
                del converts[ident]
            events.append(Event("initialisation", "mortalite_convertis", ident, faith, amount=loss.converted))


def _settle_arrival(state, ident, present, events, draw) -> tuple[str, int]:
    """NBL-D474 (`complet/1`) : des convertis de plusieurs Foi réunis par une arrivée se départagent aussitôt."""
    from .conversion import resolve_faith  # Le module importe ce moteur.

    key = (state.game, state.turn, "5", "conflit_de_foi", ident, 0)
    outcome = resolve_faith(present, sum(present.values()), key, draw, original=True)
    events.append(Event("5", "conflit_de_foi", ident, outcome.winner, amount=outcome.converts))
    for loser in sorted(present):
        if loser != outcome.winner and present[loser]:
            events.append(Event("5", "convertis_perdus", ident, loser, outcome.winner, present[loser]))
    return outcome.winner, outcome.converts


def _apply_conversion(state, worlds, fleets, players, converts, events, draw, contested=None,
                      robotized=frozenset(), shields=False) -> None:
    """Étape « Conversion » de R02 § VIII.1 p. 47, après les combats et avant la capture.

    R02 § VI.4.2 pp. 30–31 et § VII.3.4 p. 43 : chaque converti et chaque VC
    d'une flotte en guerre d'un Missionnaire convertit 0,25 population, même
    chez un allié ; les flottes en paix, les VT et les VI ne convertissent pas.
    Plusieurs Foi : conflit A3 sur les potentiels, sans tenir compte de la
    population ; seule la Foi gagnante garde des convertis.
    Lot M4 (NBL-D54) : `contested` donne, par monde, les convertis de chaque Foi
    présents après l'émigration du poids 5 quand il y en a plusieurs ; ils
    entrent dans ce même conflit, comme des convertis existants.
    `robotized` (facultatif, `complet/1`, NBL-D335) : un robot ne se convertit pas (« population n'ayant pas encore trouvé
    la Foi », § VI.4.2 p. 30) ; sur un monde robotisé, les VC en guerre d'un Missionnaire sont sans effet, sans tirage.
    `shields` (`complet/1`, NBL-D355) : les VP d'un monde du Missionnaire convertissent aussi sa population (« chaque VC
    en guerre (sauf les VI) », § VI.4.2 p. 30).
    """
    from .conversion import resolve_faith, round_converts  # Le module importe ce moteur.

    contested = contested or {}
    units = defaultdict(Counter)
    for ident, (faith, count) in converts.items():
        units[ident][faith] += count
    for ident, present in contested.items():
        units[ident].update(present)
    for fleet in fleets.values():
        owner = players.get(fleet.owner) if fleet.owner is not None else None
        if owner is not None and owner.role == "missionnaire" and not fleet.peaceful and fleet.vc:
            units[fleet.world][owner.id] += fleet.vc
    if shields:
        for world in worlds.values():
            owner = players.get(world.owner) if world.owner is not None else None
            if owner is not None and owner.role == "missionnaire" and world.vp and world.population:
                units[world.id][owner.id] += world.vp
    for ident in sorted(units):
        world = worlds[ident]
        if ident in robotized:
            continue
        if world.kind != "ordinaire" or not world.population:
            if ident in contested:
                # Inatteignable : les arrivées du poids 5 peuplent un monde ordinaire et
                # rien ne le dépeuple avant cette étape. Sans cette garde, les convertis
                # en conflit disparaîtraient sans événement.
                raise UnsupportedScenario("conflit_de_foi_sans_population_hors_tranche")
            continue
        before_faith, before = converts.get(ident, (None, 0))
        present = contested.get(ident) or Counter({before_faith: before} if before_faith else {})
        potentials = {}
        for faith in sorted(units[ident]):
            existing = present[faith]
            whole = units[ident][faith] // 4
            if len(units[ident]) == 1 and existing + whole >= world.population:
                # Foi seule et monde déjà entièrement convertible : aucun tirage utile.
                gained = whole
            else:
                key = (state.game, state.turn, "conversion", "arrondi_conversion", f"{ident}:{faith}", 0)
                gained, _ = round_converts(units[ident][faith], key, draw)
            potentials[faith] = existing + gained
        contenders = {faith: potential for faith, potential in potentials.items() if potential}
        if not contenders:
            continue
        key = (state.game, state.turn, "conversion", "conflit_de_foi", ident, 0)
        outcome = resolve_faith(contenders, world.population, key, draw, original=complete_supported(state.profile))
        winner, count = outcome.winner, outcome.converts
        if len(contenders) > 1:
            events.append(Event("conversion", "conflit_de_foi", ident, winner, amount=count))
            for loser in sorted(present):
                if loser != winner and present[loser]:
                    # Les convertis de la Foi perdante redeviennent des non-convertis.
                    events.append(Event("conversion", "convertis_perdus", ident, loser, winner, present[loser]))
        previous = present[winner]
        if count > previous:
            events.append(Event("conversion", "conversion", ident, winner, amount=count - previous))
        converts[ident] = (winner, count)


def _apply_deconversion(state, orders, worlds, fleets, converts, contested, outcome, events, draw) -> None:
    """Poids 9 et « Résolution des déchargements de PC » (lot M5, R02 § VIII.1 p. 46).

    R02 § V.3 p. 24 et § VI.4.3 p. 31 : « F_f D (x) PC » décharge x MP de la
    cargaison, toute la cargaison restante sans x, sur le monde d'orbite, quel
    qu'il soit (NBL-D56). Les PC sont consommés, jamais ajoutés au stock. Chaque
    PC a une chance sur deux de déconvertir un converti (NBL-D57) : les PC d'un
    monde sont numérotés dans l'ordre des identifiants de flotte, un tirage de
    borne 2 par PC (succès sur 0), clé `(partie, tour, "9", "deconversion", monde,
    rang)`, jusqu'à ce qu'il n'y ait plus de converti. Si plusieurs Foi sont
    présentes (arrivées du poids 5, NBL-D54), le converti déconverti est tiré
    uniformément parmi les convertis restants (clé `deconversion_foi`, même rang).
    """
    by_world = defaultdict(list)
    for order in orders:
        if order.action is not Action.UNLOAD_PC:
            continue
        fleet = fleets[order.subject]
        amount = fleet.cargo_mp if order.amount is None else order.amount
        if complete_supported(state.profile):
            amount = min(amount, fleet.cargo_mp)  # NBL-D376 : reste après un sondage.
        if amount > fleet.cargo_mp:
            # Refusé au dépôt avec le même code (cargaison connue, MP du poids 8, sondage).
            raise UnsupportedScenario("cargaison_pc_insuffisante")
        if not amount:
            outcome(order, "aucun_pc_a_decharger")
            continue
        fleets[fleet.id] = replace(fleet, cargo_mp=fleet.cargo_mp - amount)
        outcome(order)
        events.append(Event("9", "dechargement_pc", fleet.id, order.player, fleet.world, amount))
        by_world[fleet.world].append((fleet.id, order.player, amount))
    for ident, unloads in sorted(by_world.items()):
        if ident in contested:
            present = Counter(contested.pop(ident))
        elif ident in converts:
            faith, count = converts.pop(ident)
            present = Counter({faith: count})
        else:
            present = Counter()
        lost = Counter()
        rank = 0
        for fleet_id, player, amount in sorted(unloads):
            effective = 0
            for _ in range(amount):
                remaining = sum(present.values())
                if not remaining:
                    break  # PC sans converti : perdus sans tirage, résultat certain.
                success = draw((state.game, state.turn, "9", "deconversion", ident, rank), 2) == 0
                if success:
                    faiths = sorted(f for f, n in present.items() if n)
                    faith = faiths[0]
                    if len(faiths) > 1:
                        pick = draw((state.game, state.turn, "9", "deconversion_foi", ident, rank), remaining)
                        for faith in faiths:
                            if pick < present[faith]:
                                break
                            pick -= present[faith]
                    present[faith] -= 1
                    lost[faith] += 1
                    effective += 1
                rank += 1
            if effective:
                # Trace interne pour un futur décompte du Marchand (R02 § VI.7), non publiée.
                events.append(Event("9", "pc_efficaces", fleet_id, player, ident, effective))
        for faith in sorted(lost):
            events.append(Event("9", "deconversion", ident, faith, amount=lost[faith]))
        left = Counter({faith: n for faith, n in present.items() if n})
        if len(left) > 1:
            contested[ident] = left
        elif left:
            converts[ident] = next(iter(left.items()))


def destruction_penalties(destructions, players, jihad_targets=MappingProxyType({})) -> Counter:
    """Lot M6 : −1 point par vaisseau, population ou industrie détruit en combat (R02 § VI.4 p. 29).

    `destructions` contient des entrées (auteur, unité, joueur visé, cible,
    nombre[, monde du tir]) ; le monde du tir, ajouté par M7, n'est pas lu ici.
    Seuls les Missionnaires perdent des points (NBL-D59). `jihad_targets`
    nomme la cible du Jihad de chaque Missionnaire (M7) : une destruction de
    cette cible ne coûte rien ici. Dans M7, la résolution a déjà retiré toutes
    les destructions en Jihad, y compris celles sur un monde corrompu, qui
    rapportent 2 points (NBL-D64) ; la table sert de garde. Dans M6, elle est
    toujours vide.
    """
    penalties = Counter()
    for author, _, victim, _, count, *_ in destructions:
        if players[author].role != "missionnaire" or not count:
            continue
        if victim is not None and jihad_targets.get(author) == victim:
            continue
        penalties[author] -= count
    return penalties


# Lot S1-b (PC6) : évènements publiés d'une destruction par les robots ou par la bombe, et leur nature au barème.
EVENT_DESTRUCTIONS = MappingProxyType({
    "populations_tuees": ("robots", "populations"),
    "populations_comptees": ("robots", "populations"),
    "populations_tuees_par_bombe": ("bombe", "populations"),
    "industries_detruites_par_bombe": ("bombe", "industries"),
    "protections_detruites_par_bombe": ("bombe", "vaisseaux"),
})


def destruction_site_corrupted(records, owners):
    """NBL-D64 : `corrupted(cible, monde)` lu sur les compteurs d'ouverture et les propriétaires du poids 14."""
    return lambda aim, site: is_corrupted(records.get(site), owners.get(site), aim)


def complete_destructions(entries, events) -> list:
    """Lot S1-b (PC6) : destructions des tirs, embuscades et cargaisons (`entries`), puis, dans l'ordre du journal,
    celles des robots (poids 5 et 14 : `populations_tuees`, auteur le propriétaire des robots, victime le propriétaire
    du monde) et des bombes (auteur le largueur, victime le propriétaire du monde bombé). Partagé avec le point de
    reprise."""
    out = list(entries)
    for e in events:
        if e.phase == "5" and e.kind == "populations_tuees":
            continue  # NBL-D465 : `populations_comptees` les remplace.
        found = EVENT_DESTRUCTIONS.get(e.kind)
        if found is not None and e.amount and e.player is not None:
            out.append(Destruction(e.player, found[0], found[1], e.amount, e.target, e.subject))
    return out


def _complete_destruction_scores(entries, events, players, aims, records, owners, bomb_owners):
    """Lot S1-b (PC6, PC7, NBL-D282 à NBL-D284) : barème croisé unique de `complet/1`.

    Décide le Jihad de chaque destruction (`holy_destruction`), ajoute une trace interne non publiée par destruction
    (`bareme:<moyen>:<nature>[:jihad]`, monde, auteur, victime, nombre), et rend les comptes que la publication des
    motifs lit : (vaisseaux, populations, industries du Robotron, bombes comptées, populations détruites des autres
    classes, Jihad et pénalités du Missionnaire)."""
    roles = {p.id: p.role for p in players.values()}
    corrupted = destruction_site_corrupted(records, owners)
    decided = [replace(e, holy=holy_destruction(e, roles[e.author], aims, corrupted))
               for e in complete_destructions(entries, events)]
    for e in decided:
        events.append(Event("14", trace_kind(e), e.site, e.author, e.victim, e.count))
    drops = [Drop(e.player, e.target, bomb_owners.get(e.target),
                  e.player in aims and corrupted(aims[e.player], e.target))
             for e in events if e.kind == "largage_bombe"]
    motives = destruction_motives(decided, drops, roles, aims)
    gains, kills, industries, dropped, losses, holy, penalties = (Counter() for _ in range(7))
    for player, found in motives.items():
        if roles[player] == "robotron":
            gains[player] = found["vaisseaux_detruits"]
            kills[player] = found["populations_detruites"]
            industries[player] = found["industries_detruites"]
            dropped[player] = found["bombes_larguees"] // BOMB_POINTS
        else:
            dropped[player] = found.get("bombes_larguees", 0) // BOMB_PENALTY
            losses[player] = found.get("populations_detruites", 0)
            holy[player] = found.get("destructions_en_jihad", 0)
            penalties[player] = found.get("destructions_en_combat", 0)
    return gains, kills, industries, dropped, losses, holy, penalties


def _share_down(numerator: int, denominator: int) -> int:
    """Part des convertis, arrondie vers le bas (NBL-D445, `complet/1`)."""
    return numerator // denominator


def _half_down(numerator: int, denominator: int) -> int:
    """Arrondi au plus proche, la demi-unité vers le bas (NBL-D53)."""
    whole, rest = divmod(numerator, denominator)
    return whole + (2 * rest > denominator)


def emigration_parts(claims, nonconverted: int, converted: int, *, down: bool = False) -> dict[str, tuple[int, int]]:
    """Lot M4 : part (non-convertis, convertis) des départs d'un seul monde au poids 5.

    R02 § IV.2 pp. 14–15 : « E x N » n'emmène que des non-convertis, « E x C »
    que des convertis (de la seule Foi du monde) ; « E x P » se répartit au
    prorata de ce qui reste au monde après les deux autres, comme « C x P » de
    § V.3 (NBL-D53) : la part convertie cumulée des ordres « E x P » du monde,
    pris dans l'ordre de leurs identifiants (`claims` est déjà trié), est
    arrondie au plus proche, la demi-unité allant aux non-convertis. Le total ne
    dépend que de la somme ; le cumul par identifiant décide seul quel ordre
    porte un converti arrondi. Fonction pure, partagée par la résolution et par
    l'aperçu (`knowledge.validate`), qui l'évalue sur les cas de surpopulation.
    """
    explicit_n = sum(o.amount for o in claims if o.action is Action.EMIGRATE)
    explicit_c = sum(o.amount for o in claims if o.action is Action.EMIGRATE_CONVERTS)
    if explicit_n > nonconverted:
        raise UnsupportedScenario("emigration_non_convertis_insuffisants")
    if explicit_c > converted:
        raise UnsupportedScenario("emigration_convertis_insuffisants")
    pool_n, pool_c = nonconverted - explicit_n, converted - explicit_c
    if sum(o.amount for o in claims if o.action is Action.EMIGRATE_POPULATIONS) > pool_n + pool_c:
        raise UnsupportedScenario("emigration_populations_insuffisantes")
    parts = {}
    cumulative = taken = 0
    for o in claims:
        if o.action is Action.EMIGRATE:
            parts[o.id] = (o.amount, 0)
        elif o.action is Action.EMIGRATE_CONVERTS:
            parts[o.id] = (0, o.amount)
        else:
            if down:  # NBL-D445 : vers le bas, sur ce qui reste après chaque ordre.
                share = pool_c * o.amount // (pool_n + pool_c) if pool_n + pool_c else 0
                parts[o.id] = (o.amount - share, share)
                pool_n, pool_c = pool_n - o.amount + share, pool_c - share
                continue
            cumulative += o.amount
            share = _half_down(cumulative * pool_c, pool_n + pool_c)
            parts[o.id] = (o.amount - (share - taken), share - taken)
            taken = share
    return parts


def _emigration_splits(orders, worlds, converts, *, down=False) -> dict[str, tuple[int, int]]:
    """Lot M4 : `emigration_parts` de chaque monde de départ, sur l'état du poids 5.

    Les quantités sont déjà contrôlées au dépôt avec le pire cas de surpopulation.
    """
    by_subject = defaultdict(list)
    for o in orders:
        if o.action in EMIGRATIONS:
            by_subject[o.subject].append(o)
    splits = {}
    for subject, claims in sorted(by_subject.items()):
        converted = converts.get(subject, (None, 0))[1] if converts is not None else 0
        splits.update(emigration_parts(claims, worlds[subject].population - converted, converted, down=down))
    return splits


def _start_mine_possession(world, turns=1):
    # D09 : la capacité acquise reste au monde, pas l'ancienneté du précédent propriétaire.
    # NBL-D386 (`complet/1`) : le compteur du nouveau propriétaire repart de 0 (`turns`).
    return retyped_world(world, mining=True, possession_turns=turns)


def _remove_mine_possession(world):
    # Le stock, la capacité acquise, le nom et l'historique Pi appartiennent au monde.
    return retyped_world(world, mining=False)


def _follow_mines(worlds, owners, taken) -> None:
    """NBL-D348 (`complet/1`) : le compteur d'une mine suit son propriétaire après une émigration, un tir, des robots ou
    une mort de surpopulation. Neutre, elle n'en a plus ; prise (`taken`, ou autre propriétaire qu'avant, `owners`),
    il repart à 0 (NBL-D386)."""
    for ident, world in worlds.items():
        if not world.mining_capacity:
            continue
        if world.owner is None:
            if isinstance(world, MiningWorld):
                worlds[ident] = _remove_mine_possession(world)
        elif not isinstance(world, MiningWorld) or ident in taken or world.owner != owners[ident]:
            worlds[ident] = _start_mine_possession(world, 0)


def _apply_capture(worlds, fleets, events, *, capture_mines=False, complete_envelopes=False,
                   neutralize_mines=False, neutral_protected_envelopes=False, armed_neutrals=False,
                   on_world_capture=None, on_empty_fleet_attribution=None, converted_worlds=frozenset(),
                   faith_worlds=frozenset(), fallback=False, alliances=frozenset(), possession=1):
    # `possession` : compteur d'une mine prise.
    try:
        planned = plan_ordinary_capture(worlds, fleets, capture_mines=capture_mines,
                                        complete_envelopes=complete_envelopes, neutralize_mines=neutralize_mines,
                                        neutral_protected_envelopes=neutral_protected_envelopes,
                                        armed_neutrals=armed_neutrals, converted_worlds=converted_worlds,
                                        faith_worlds=faith_worlds, fallback=fallback, alliances=alliances)
    except CaptureOutsideSlice as error:
        raise UnsupportedScenario(str(error)) from error
    captured = set()
    for world, decision in planned:
        if world.id in converted_worlds:
            # NBL-D48 : un monde entièrement converti appartient déjà à sa Foi ;
            # la capture ordinaire ne le prend ni ne le neutralise.
            pass
        elif decision.world_owner != world.owner:
            captured.add(world.id)
            changed = replace(world, owner=decision.world_owner)
            if capture_mines and world.mining_capacity:
                changed = (_remove_mine_possession(changed) if changed.owner is None
                           else _start_mine_possession(changed, possession))
            worlds[world.id] = changed
            if decision.world_reason is WorldCaptureReason.CAPTURE:
                if on_world_capture is not None and decision.world_owner is not None:
                    on_world_capture(world, changed)
                events.append(Event("capture", "capture_ordinaire", world.id, decision.world_owner, world.owner))
            else:
                events.append(Event("capture", "neutralisation_monde_dispute", world.id, world.owner))
        for envelope in decision.empty_fleets:
            fleet = fleets[envelope.id]
            if fleet.owner != envelope.owner:
                # D15 : une nouvelle possession ne reprend pas la paix de
                # l'ancien propriétaire. Sans changement, garder la posture.
                attributed = replace(fleet, owner=envelope.owner, peaceful=False)
                fleets[fleet.id] = attributed
                if on_empty_fleet_attribution is not None:
                    on_empty_fleet_attribution(fleet, attributed)
                event = (Event("capture", "neutralisation_flotte_vide", fleet.id, fleet.owner, world.id)
                         if envelope.owner is None else
                         Event("capture", "capture_flotte_vide", fleet.id, envelope.owner, world.id))
                events.append(event)
    return captured


def _apply_world_names(initial_worlds, worlds, frozen_orders, events, outcome, *, mines=False):
    """Noms du poids 16 (R02 § III.1.1 : « Seul le propriétaire d'un monde peut le nommer » ; « Chaque ordre de ce type
    annule et remplace le précédent »). `mines` (facultatif, `complet/1`, NBL-D333) : une mine se nomme aussi."""
    declared = tuple(o for o in frozen_orders if o.action is Action.NAME_WORLD)
    if not declared:
        return
    opening = {w.id: w.owner for w in initial_worlds}
    winners = {}
    # Le gel conserve le tuple déposé; le tri technique du moteur ne décide pas du dernier nom.
    for order in declared:
        world = worlds[order.subject]
        facts = WorldAtWeight16(opening[world.id], world.owner)
        if not facts.may_name(order.player):
            continue
        if world.kind != "ordinaire" or world.mining_capacity and not mines:
            raise UnsupportedScenario("nommage_monde_hors_tranche")
        winners[world.id] = order.id
    for order in sorted(declared, key=lambda o: o.id):
        world = worlds[order.subject]
        if world.owner != order.player:
            outcome(order, "nommage_monde_non_possede")
        elif winners[world.id] != order.id:
            outcome(order, "nommage_remplace")
        else:
            worlds[world.id] = retyped_world(world, named=True, name=order.name)
            outcome(order)
            events.append(Event("16", "nommage_monde", world.id, order.player))


def _shed_people(fleet, living, room) -> tuple[int, int, int]:
    """NBL-D367, NBL-D368 (`complet/1`) : retire des registres `living` (non-convertis, convertis, robots à bord) ce qui
    ne tient plus dans les `room` places que les MP leur laissent, au prorata (NBL-D342), et rend les pertes."""
    held = tuple(cargo.get(fleet.id, 0) for cargo in living)
    excess = sum(held) - room
    if excess <= 0:
        return 0, 0, 0
    lost = split_mixed_loss(excess, held)
    for cargo, amount in zip(living, lost):
        if amount:
            cargo[fleet.id] -= amount
    return lost


def _trim_cargo(phase, ident, fleets, car, events, living, cause="transformation") -> None:
    """NBL-D350, NBL-D376 (`complet/1`) : les MP qui ne tiennent plus dans une flotte dont des vaisseaux se sont
    transformés (ou, selon `cause`, sont partis en sondage, en transfert ou en MEVA) sont perdues, comme les populations
    et robots à bord (`living`, NBL-D368), chacun au prorata (NBL-D464)."""
    fleet = fleets[ident]
    lost = ownership_cargo_overflow(fleet, car, sum(cargo.get(fleet.id, 0) for cargo in living), shared=True)
    room = fleet.vc + fleet.vt * car - (fleet.cargo_mp - lost)
    for kind, amount in zip(("n", "c", "r"), _shed_people(fleet, living, room)):
        if amount:
            events.append(Event(phase, f"perte_{kind}_{cause}", fleet.id, fleet.owner, amount=amount))
    if lost:
        fleets[fleet.id] = replace(fleet, cargo_mp=fleet.cargo_mp - lost)
        events.append(Event(phase, f"perte_mp_{cause}", fleet.id, fleet.owner, amount=lost))


def _resolve_robot_attacks(attacks, before_attack, worlds, fleets, robotized, captured, events, outcome, deferred=None, *,
                           cars=None, living=()):
    """Lot R5 : robots lancés au poids 14 et conflits sur chaque monde (R02 § VI.5.1 pp. 31–32, § VII.4).

    Chaque flotte transforme x/2 VC en x robots ; les VC qu'elle a perdus sous le feu du même poids sont
    pris d'abord sur ceux qui devaient se transformer (NBL-D85). Les robots d'un même joueur sur un monde
    s'additionnent (NBL-D86). Sur un monde humain ou vide, chaque robot tue 4 populations et 4 populations
    tuent un robot (arrondi inférieur, NBL-D82) ; contre les robots d'un autre propriétaire, le plus grand
    nombre l'emporte avec la différence (A4 en duel). S'il reste des robots, le monde est robotisé et passe
    au Robotron avec ses protections, même sous des vaisseaux en guerre ; un monde vidé devient neutre
    (§ VII.4 p. 44, NBL-D83). Rend les mondes robotisés et les points (2 par population humaine tuée,
    NBL-D84) de chaque Robotron.

    Lot Q, bloc C (Q18, NBL-D238) : une flotte vidée de ses VT par les tirs après avoir transformé tous ses VC lance ses
    robots et reste vide. (Q17, NBL-D237) : le conflit A4 des attaques concurrentes joue sur tout monde, tel qu'il est au
    moment du conflit. (Q19, NBL-D239) : `deferred` (facultatif), dictionnaire des mondes bombés au même tour ; leurs
    conflits ne sont pas résolus ici : `deferred[monde]` reçoit les forces lancées, pour `_resolve_deferred_attacks`
    après les bombes.

    `cars` (`complet/1`, NBL-D350) : CAR de chaque joueur ; la flotte peut porter une cargaison, l'excédent est perdu ;
    `living` : registres des populations et robots à bord.
    """
    launched = defaultdict(int)
    forces = defaultdict(Counter)
    for o in sorted(attacks, key=lambda o: o.id):
        before, now = before_attack[o.subject], fleets[o.subject]
        robots = 2 * max(0, o.amount // 2 - (before.vc - now.vc))
        if not robots and not (now.vc + now.vt):
            # Lot H (NBL-D198) : la flotte vidée par les tirs du poids 14 (d'un autre joueur : le dépôt refuse
            # l'attaque qui vide sa propre flotte) ne lance aucun robot ; l'ordre est sans effet, motif `flotte_vide`,
            # comme le saut d'une flotte vidée (« Reste-t-il des vaisseaux à la flotte ? », R02 § VIII.1 p. 47).
            outcome(o, "flotte_vide")
            continue
        if not robots:
            # Lot Q (NBL-D222) : les VC à transformer sont tous détruits par les tirs du poids 14 (NBL-D85), mais la
            # flotte garde des vaisseaux. Aucun robot n'est lancé : l'ordre est sans effet, motif
            # `vc_d_attaque_insuffisants` (« Pas assez de VC sur la flotte à la phase 14 »), sans `attaque_robots`
            # ni conflit, au lieu d'une issue appliquée avec 0 robot.
            outcome(o, "vc_d_attaque_insuffisants")
            continue
        fleets[now.id] = replace(now, vc=now.vc - robots // 2)
        outcome(o)
        events.append(Event("14", "attaque_robots", o.subject, o.player, now.world, robots))
        if cars is not None:
            _trim_cargo("14", o.subject, fleets, cars[o.player], events, living)
        launched[now.world] += robots
        forces[now.world][o.player] += robots
    robotized = set(robotized)
    kills = Counter()
    for ident, robots in sorted(launched.items()):
        if not robots:
            continue
        if deferred is not None and ident in deferred:
            deferred[ident] = Counter(forces[ident])
            continue
        _robot_attack_conflict(ident, forces[ident], worlds, robotized, captured, events, kills, up=cars is not None)
    return frozenset(robotized), kills


def _robots_lost(humans, robots, up, home=False) -> int:
    """Robots détruits par des populations : un pour 4 (NBL-D82) ; `complet/1` (`up`) : le reste en détruit un (NBL-D397).
    """
    return min(robots, (humans + 2) // 4 if home else (humans + 3) // 4 if up else humans // 4)


def _robot_attack_conflict(ident, forces, worlds, robotized, captured, events, kills, *, up=False) -> None:
    """Conflit des robots lancés au poids 14 sur un monde : A4 entre plusieurs joueurs (NBL-D201), sinon l'attaque
    seule (`_robot_assault`). Lot Q, bloc C (Q17, NBL-D237) : sans condition sur le monde (robots changés aux poids
    précédents, tir sur ses populations), lu tel qu'il est au moment du conflit."""
    if len(forces) > 1:
        _concurrent_robot_attacks(ident, forces, worlds, robotized, captured, events, kills, up=up)
    else:
        (player, robots), = forces.items()
        _robot_assault(ident, robots, player, worlds, robotized, captured, events, kills,
                       "14", "monde_vide_apres_attaque", up=up)


def _resolve_deferred_attacks(deferred, worlds, robotized, captured, events, *, up=False) -> tuple:
    """Lot Q, bloc C (Q19, NBL-D223, NBL-D239) : conflits des attaques de robots sur les mondes bombés au même tour.

    R02 § VIII.1 p. 47 : la bombe est un acte de combat appliqué avec les dégâts du poids 14 (« Résolution des
    combats »), les conflits des attaques de robots viennent après (« Résolution des conflits issus des attaques de
    robots »). Les robots lancés arrivent donc sur le monde rasé (neutre, sans population ni robots) : conflit A4 s'ils
    viennent de plusieurs joueurs, puis prise du monde vide par les survivants (§ VII.4). Rend l'ensemble robotisé et
    les points (aucun humain tué)."""
    robotized, kills = set(robotized), Counter()
    for ident, forces in sorted(deferred.items()):
        if forces:
            _robot_attack_conflict(ident, forces, worlds, robotized, captured, events, kills, up=up)
    return frozenset(robotized), kills


# Revue du lot I (NBL-D201) : évènements du poids 14 qui changent les populations d'un monde avant le conflit.
_FIRE_ON_WORLD = frozenset(("tir_populations", "robots_detruits_par_tir", "populations_tuees_par_tir",
                            "monde_vide_apres_tir", "robots_detruits_par_bombe"))


def robot_clash_disturbed(ident, prior) -> bool:
    """Revue du lot I (NBL-D201) : le conflit A4 des attaques concurrentes ne joue pas sur ce monde.

    `prior` : évènements publiés avant le premier `attaque_robots` du poids 14 (ceux des poids précédents, puis ceux
    du poids 14 jusqu'aux robots lancés). Vrai si un évènement d'un poids précédent porte sur les robots ou la
    possession du monde (sujet ou cible : type contenant « robot », `capture_*`, `populations_tuees`,
    `monde_vide_apres_*` — robotisation, déchargement, émigration, capture de robots), ou si le monde subit au poids
    14 un tir sur ses populations (ou une bombe sur ses robots).

    Lot Q, bloc C (Q17, NBL-D237) : ne fait plus lever la résolution ; gardé comme diagnostic des mondes touchés avant le conflit.
    """
    for e in prior:
        if ident not in (e.subject, e.target):
            continue
        if e.phase == "14":
            if e.kind in _FIRE_ON_WORLD:
                return True
        elif ("robot" in e.kind or e.kind.startswith(("capture", "monde_vide_apres"))
              or e.kind == "populations_tuees"):
            return True
    return False


def robot_attack_clash(forces, world_owner=None, world_robots=0):
    """Lot I (NBL-D201) : conflit A4 des attaques de robots concurrentes d'un monde, et évènements de pertes.

    `forces` : `{joueur: robots lancés}` (deux joueurs au moins) ; sur un monde robotisé, `world_owner` et
    `world_robots` ajoutent les robots du propriétaire (à ses robots lancés s'il attaque aussi). Le plus nombreux garde
    sa force moins la somme des autres (`clash_robots`, A4) ; à égalité en tête ou sans survivant, aucun. Rend
    `(vainqueur, survivants, pertes)`, `pertes` : `[(joueur, adversaire, robots détruits)]` dans l'ordre des joueurs,
    l'adversaire étant la plus forte des autres forces (à égalité, le premier nom).
    """
    from .conversion import clash_robots  # T07 ; import local, `conversion` dépend de ce module.

    total = Counter({player: robots for player, robots in forces.items()})
    if world_owner is not None and world_robots:
        total[world_owner] += world_robots
    clash = clash_robots(dict(total))
    losses = []
    for player in sorted(total):
        lost = total[player] - (clash.robots if player == clash.winner else 0)
        if lost:
            rival = min((p for p in total if p != player), key=lambda p: (-total[p], p))
            losses.append((player, rival, lost))
    return clash.winner, clash.robots, losses


def _concurrent_robot_attacks(ident, forces, worlds, robotized, captured, events, kills, phase="14",
                              emptied="monde_vide_apres_attaque", *, up=False):
    """Lot I (NBL-D201) : attaques de robots de plusieurs joueurs sur un même monde au même tour.

    Les robots lancés s'affrontent d'abord entre eux, simultanément, comme des forces de robots concurrentes (A4,
    R02 § VI.5.1 p. 32 : « celui qui a le plus de robots l'emporte ») ; sur un monde robotisé, les robots du
    propriétaire sont une force de plus. Monde robotisé : le vainqueur garde la différence et prend le monde ; sans
    vainqueur, le monde devient neutre et vide (A4). Monde humain ou vide : les robots survivants du vainqueur
    attaquent ensuite les populations comme une attaque seule (`_robot_assault`) ; sans survivant, il ne se passe rien.

    Lot Q, bloc C (Q14, NBL-D234) : même conflit au poids 5 (`phase` "5", `emptied` : nom de l'évènement d'un monde
    vidé) pour les robots de plusieurs joueurs arrivés sur un monde possédé ou robotisé. Rend le vainqueur (ou `None`).
    """
    w = worlds[ident]
    owned = ident in robotized
    winner, survivors, losses = robot_attack_clash(forces, w.owner if owned else None, w.population if owned else 0)
    for player, rival, lost in losses:
        events.append(Event(phase, "robots_detruits", ident, player, rival, lost))
    if not owned:
        if survivors:
            _robot_assault(ident, survivors, winner, worlds, robotized, captured, events, kills, phase, emptied, up=up)
        return winner if survivors else None
    if survivors:
        if w.owner != winner:
            captured.add(ident)
            events.append(Event(phase, "capture_robots", ident, winner, w.owner))
        worlds[ident] = replace(w, owner=winner, population=survivors)
        return winner
    robotized.discard(ident)
    leader = min(forces, key=lambda p: (-forces[p], p))
    events.append(Event(phase, emptied, ident, leader, w.owner))
    worlds[ident] = replace(w, owner=None, population=0)
    return None


def _robot_assault(ident, robots, player, worlds, robotized, captured, events, kills, phase, emptied, *,
                   up=False, home=False) -> None:
    """Robots d'un joueur arrivés sur un monde : conflit de l'attaque de robots (lot R5), partagé avec le lot R8.

    Lot R5 (poids 14, `phase` "14") ; lot R8 (poids 5, robots déchargés « traités comme une attaque de robots »,
    § IV.2 p. 15, NBL-D138). Sur son monde robotisé, renfort ; contre les robots d'un autre propriétaire, le plus
    grand nombre l'emporte avec la différence (A4 en duel) ; sur un monde humain ou vide, chaque robot tue 4
    populations et 4 populations tuent un robot (`_robots_lost`, NBL-D82). S'il reste des robots, le monde est
    robotisé et passe au joueur avec ses protections ; un monde vidé devient neutre (`emptied` : nom de
    l'évènement). `robotized` (ensemble) et `kills` (2 points par population humaine tuée) changent sur place.
    """
    from .conversion import clash_robots  # T07 ; import local, `conversion` dépend de ce module.

    w = worlds[ident]
    if ident in robotized and w.owner == player:
        # § VI.5.1 p. 32 : « augmenter le nombre de robots qu'il possède sur un monde ».
        worlds[ident] = replace(w, population=w.population + robots)
        events.append(Event(phase, "renfort_robots", ident, player, amount=robots))
        return
    if ident in robotized:
        # § VI.5.1 p. 32 : « celui qui a le plus de robots l'emporte » et garde la différence.
        clash = clash_robots({player: robots, w.owner: w.population})
        events.append(Event(phase, "robots_detruits", ident, w.owner, player, min(robots, w.population)))
        events.append(Event(phase, "robots_detruits", ident, player, w.owner, min(robots, w.population)))
        owner, population = clash.winner, clash.robots
    else:
        # § VI.5.1 p. 31 : « 1 robot tue 4 populations et réciproquement 4 populations tuent 1 robot ».
        killed, lost = min(w.population, 4 * robots), _robots_lost(w.population, robots, up, home)
        kills[player] += 2 * killed
        if killed:
            events.append(Event(phase, "populations_tuees", ident, player, w.owner, killed))
        if lost:
            events.append(Event(phase, "robots_detruits", ident, player, w.owner, lost))
        if robots > lost:
            owner, population = player, robots - lost
        elif w.population > killed:
            # « Si ce sont les populations qui restent, il ne se passe rien » (§ VI.5.1 p. 32) : les
            # humains survivants restent humains, même sur un monde du Robotron (NBL-D83).
            worlds[ident] = replace(w, population=w.population - killed)
            return
        else:
            owner, population = None, 0
    if population and owner == player:
        robotized.add(ident)
        if w.owner != player:
            captured.add(ident)
            events.append(Event(phase, "capture_robots", ident, player, w.owner))
        elif phase == "5":
            # Lot R8 (NBL-D138) : son propre monde humain robotisé par ses robots déchargés.
            events.append(Event(phase, "robotisation_par_dechargement", ident, player))
    elif not population:
        robotized.discard(ident)
        events.append(Event(phase, emptied, ident, player, w.owner))
    worlds[ident] = replace(w, owner=owner if population else None, population=population)


def _humans_on_robots(ident, humans, worlds, robotized, events, kills, built=None, overflow=True, *, mines=False):
    """Lot Q, bloc C (Q16, NBL-D223, NBL-D236) : humains émigrés au poids 5 vers un monde robotisé.

    R02 § V.3 p. 24 (« Il en va de même si des populations humaines sont déchargées sur un monde robotisé ») et
    § VI.5.1 p. 31 : les humains arrivés (de tous les émigrants, additionnés) affrontent les robots du monde, comme une
    attaque : 1 robot tue 4 populations, 4 populations tuent 1 robot (`_robots_lost`, NBL-D397). Les robots
    construits au poids 3 sur ce monde (`built`, « comptés comme étant émigrés », § VIII.1 p. 46) arrivent d'abord
    (`arrivee_robots_construits`) et se battent avec les autres. S'il reste des robots, le monde reste robotisé à son
    propriétaire ; s'il reste des humains, il reste à son propriétaire (§ IV.2 p. 14 : « il ne sera pas capturé, il
    restera à son ancien propriétaire »), avec ces humains, et quitte l'ensemble robotisé ; s'il ne reste rien, il
    devient neutre et vide (NBL-D83). Évènements : `populations_tuees` et `robots_detruits` du poids 5 (monde,
    propriétaire des robots, sans cible). `kills` reçoit 2 points par humain tué, au propriétaire des robots (Robotron
    +2, Empereur et Antiquaire −1, NBL-D219). Rend l'ensemble robotisé.
    """
    w = worlds[ident]
    if not mines and (w.mining_capacity or isinstance(w, MiningWorld)):  # `mines` : `complet/1`, NBL-D348.
        # Main-d'œuvre et compteurs d'une mine robotisée (NBL-D76, D08, D13) : non tranchés ici.
        raise UnsupportedScenario("emigration_vers_monde_robotise_hors_tranche")
    if built is not None and built.get(ident):
        worlds[ident] = w = replace(w, population=w.population + built[ident])
        events.append(Event("5", "arrivee_robots_construits", ident, w.owner, amount=built.pop(ident)))
    robots = w.population
    killed, lost = min(humans, 4 * robots), _robots_lost(humans, robots, mines)
    if killed:
        kills[w.owner] += 2 * killed
        events.append(Event("5", "populations_tuees", ident, w.owner, None, killed))
    if lost:
        events.append(Event("5", "robots_detruits", ident, w.owner, None, lost))
    if robots > lost:
        worlds[ident] = replace(w, population=robots - lost)
        return frozenset(robotized)
    left = humans - killed
    if left > w.cap and not mines and (not overflow or left - w.cap > MAX_ARRIVAL_EXCESS):  # NBL-D461.
        raise UnsupportedScenario("surpopulation_a_l_arrivee")
    worlds[ident] = replace(w, owner=w.owner if left else None, population=left)
    return frozenset(robotized) - {ident}


def _act_thing(state, treasures, worlds, fleets, players, robotized, converts, draw, events, living):
    """NBL-D467 : la Chose agit au poids 15, puis les mondes et les cargaisons qu'elle a changés redeviennent cohérents."""
    before = dict(worlds)
    piece = _thing_turn.find(treasures)
    if piece is None:
        return treasures, {}
    advanced = {ident for ident, _, advance in state.exploration.mining if advance >= 7} if state.exploration else ()
    cars = {ident: player.car for ident, player in players.items()}
    owner = (fleets if piece.location is TreasureLocation.FLEET else worlds)[piece.holder].owner
    treasures, points = _thing_turn.act(
        treasures, worlds, fleets, players, robotized,
        lambda step, bound: draw((state.game, state.turn, "15", _thing_turn.DRAW, step, 0), bound),
        lambda kind, subject, player, target, amount: events.append(Event("15", kind, subject, player, target, amount)))
    for ident, world in worlds.items():
        if world == before[ident]:
            continue
        # La capacité va de 0 à 10. Une mine avancée de sept tours par une MEVA a déjà gagné son premier point : elle le garde.
        world = replace(world, mining_capacity=min(10, max(world.mining_capacity, int(ident in advanced))))
        if converts and ident in converts:
            faith, count = converts[ident]
            if world.population < count:
                converts.pop(ident)
                if world.population:
                    converts[ident] = (faith, world.population)
        if not world.population:
            world = replace(world, owner=None)
        if not world.mining_capacity and isinstance(world, MiningWorld):
            world = _remove_mine_possession(world)
        worlds[ident] = world
    _follow_mines(worlds, {ident: world.owner for ident, world in before.items()}, frozenset())
    for ident in sorted(fleets):
        holder = fleets[ident].owner
        if holder is not None and players[holder].car < cars[holder]:
            _trim_cargo("15", ident, fleets, players[holder].car, events, living, "la_chose")
    return treasures, {owner: points}


def _credit_arrival_kills(events, start, exposed, garrisons, forces, home) -> None:
    """NBL-D465 (`complet/1`, code d'origine) : populations tuées au poids 5 qui comptent pour les points de chaque joueur
    dont les robots se battent, `populations_comptees`, au lieu de toutes celles que publie `populations_tuees`.

    `exposed` : populations de chaque monde, arrivées comprises ; `garrisons` et `forces` : robots déjà sur le monde et
    robots arrivés, par joueur. Chacun compte la part de ses robots, arrondie vers le bas ; quand les robots l'emportent,
    ceux que les populations ont détruits ne comptent plus, sauf sur
    son propre monde (`home`)."""
    killed = Counter()
    for e in events[start:]:
        if e.kind == "populations_tuees":
            killed[e.subject] += e.amount
    for ident, dead in sorted(killed.items()):
        robots = garrisons.get(ident, Counter()) + forces.get(ident, Counter())
        total, people = sum(robots.values()), exposed[ident]
        fallen = (people + 3) // 4
        for player, count in sorted(robots.items(), key=lambda item: item[0] or ""):
            if total > fallen and ident not in home:
                count -= (2 * count * fallen + total) // (2 * total)
            share = dead * count // total
            if player is not None and share:
                events.append(Event("5", "populations_comptees", ident, player, amount=share))


def _robot_meetings(robots_in, forces, incoming, arriving, worlds, robotized, senders=None) -> frozenset:
    """Lot J (NBL-D204) : mondes où arrivent au poids 5 des robots et des populations, admis ou levés (NBL-D140).

    Admis : un monde neutre et humain (ou vide) avant les arrivées, où n'arrivent ni convertis (`arriving`) ni
    populations d'un joueur qui y envoie aussi des robots. Sinon `emigration_robots_et_populations_hors_tranche`.

    Lot Q, bloc C (Q14, NBL-D234) : aussi un monde possédé ou robotisé (populations d'abord, puis les robots).
    Restent levés (Q15, NBL-D235) : des convertis arrivés, ou un joueur qui y envoie robots et populations.

    `senders` (facultatif, `complet/1`, NBL-D334) : `{monde: joueurs qui y envoient des populations}`. Les convertis
    arrivés sont admis (NBL-D235) ; `incoming` les compte à leur Foi, qui n'est pas forcément le joueur qui les envoie :
    seul lève encore un joueur qui envoie lui-même robots et populations (PC20).
    """
    meetings = set(robots_in) & set(incoming)
    for ident in sorted(meetings):
        if senders is not None:
            if set(forces.get(ident, ())) & senders.get(ident, set()):
                raise UnsupportedScenario("emigration_robots_et_populations_hors_tranche")
        elif arriving.get(ident) or set(forces.get(ident, ())) & set(incoming[ident]):
            raise UnsupportedScenario("emigration_robots_et_populations_hors_tranche")
    return frozenset(meetings)


def robot_emigration_clash(ident, forces, events) -> tuple:
    """Lot J (NBL-D203) : conflit A4 des robots de plusieurs joueurs arrivés sur un monde neutre au poids 5.

    Même conflit que les attaques concurrentes (`robot_attack_clash`, NBL-D201) : le plus nombreux garde sa force moins
    la somme des autres ; à égalité en tête ou sans survivant, aucun. Publie les pertes (`robots_detruits` du poids 5,
    adversaire = la plus forte des autres forces) et rend `(vainqueur, survivants)`.
    """
    winner, survivors, losses = robot_attack_clash(dict(forces))
    for player, rival, lost in losses:
        events.append(Event("5", "robots_detruits", ident, player, rival, lost))
    return winner, survivors


def _resolve_robot_emigrations(robots_in, robot_sender, worlds, robotized, captured, events, kills, landings=frozenset(),
                               landing_kills=None, forces=None, meetings=frozenset(), neutral=None, built=None, *,
                               assault=False, home_built=frozenset()):
    """Lot R6 : robots émigrés au poids 5, « traités comme une attaque de robots » (R02 § IV.2 p. 15, § VII.4 p. 44).

    `_check_orders` n'admet que deux arrivées : un monde robotisé du même propriétaire, où les robots
    s'ajoutent sans plafond ni conflit (NBL-D92, NBL-D76), et un monde neutre, où chaque robot tue 4
    populations et 4 populations tuent un robot, à l'arrondi inférieur (NBL-D82) : s'il reste des robots, le
    propriétaire du monde de départ prend le monde avec ses protections, même sous des vaisseaux en guerre ;
    sinon le monde reste neutre, avec les populations qui restent ou vide. Rend l'ensemble robotisé ; ajoute à
    `kills` 2 points par population tuée, comptés au seul Robotron (NBL-D84).

    Lot R8 (NBL-D138) : `landings`, mondes où des robots sont déchargés au poids 5 ; sur un monde humain, propre ou
    d'autrui (déchargeur déclaré), ou robotisé d'autrui, les robots arrivés (déchargés et émigrés du même joueur)
    suivent le conflit de l'attaque de robots (`_robot_assault`). `landing_kills` reçoit à part les populations
    humaines tuées dans ces conflits (NBL-D142 : −1 point par population à l'Empereur et à l'Antiquaire).

    Lot J (NBL-D203) : `forces` (facultatif), `{monde: {joueur: robots arrivés}}`. Sur un monde neutre où arrivent
    les robots de plusieurs joueurs (émigrés ou déchargés), les forces s'affrontent d'abord, simultanément, selon le
    conflit A4 (`robot_emigration_clash`) ; les robots survivants du vainqueur sont ensuite traités comme une
    émigration seule ; sans survivant, il ne se passe rien. Sur un autre monde, la levée de NBL-D93 demeure.

    Lot J (NBL-D204) : `meetings` (facultatif), mondes neutres où arrivent aussi des populations au poids 5 (déjà
    ajoutées à `worlds`, avec la capture par émigration de § IV.2). Les robots arrivés (après le conflit A4 s'ils
    viennent de plusieurs joueurs) y suivent le conflit de l'attaque de robots contre toute la population du monde
    (`_robot_assault`, § VII.4 p. 44) ; `landing_kills` ne reçoit les populations tuées que si le vainqueur a
    déchargé des robots sur ce monde (NBL-D142).

    Lot Q, bloc C (Q14, NBL-D234) : `neutral` (facultatif), mondes neutres et sans robots avant les arrivées. Sur un
    autre monde (possédé, humain ou robotisé) où arrivent les robots de plusieurs joueurs, ils s'affrontent selon le
    conflit A4 des attaques concurrentes (`_concurrent_robot_attacks` au poids 5) : sur un monde robotisé, ses robots
    (avec ceux construits au poids 3, `built`, comptés comme émigrés, § VIII.1 p. 46) sont la force de son
    propriétaire ; sur un monde humain, les survivants du vainqueur attaquent ensuite toute sa population. Sans
    `neutral`, la levée de NBL-D93 demeure. Un monde de `meetings` qui n'est pas dans `neutral` (populations d'un autre
    joueur arrivées sur un monde possédé) suit l'attaque de robots contre toute sa population, comme NBL-D204.

    `assault` (`complet/1`, NBL-D350) : des robots émigrés seuls vers un monde possédé l'attaquent comme des robots
    déchargés (« traités comme une attaque de robots », § VII.4 p. 44).
    """
    robotized = set(robotized)
    for ident, robots in sorted(robots_in.items()):
        w, player = worlds[ident], robot_sender[ident]
        emptied = ("monde_vide_apres_dechargement_de_robots" if ident in landings
                   else "monde_vide_apres_emigration_de_robots")
        if neutral is not None and ident not in neutral and forces is not None and len(forces.get(ident, ())) > 1:
            # Lot Q, bloc C (Q14) : robots de plusieurs joueurs sur un monde possédé ou robotisé.
            if built and built.get(ident) and ident in robotized:
                worlds[ident] = w = replace(w, population=w.population + built[ident])
                events.append(Event("5", "arrivee_robots_construits", ident, w.owner, amount=built.pop(ident)))
            here = Counter()
            winner = _concurrent_robot_attacks(ident, forces[ident], worlds, robotized, captured, events, here,
                                               "5", emptied, up=assault)
            kills.update(here)
            if landing_kills is not None and any(e.kind == "dechargement_robots" and e.target == ident
                                                 and e.player == winner for e in events):
                landing_kills.update({who: points // 2 for who, points in here.items() if points})
            continue
        if forces is not None and len(forces.get(ident, ())) > 1:
            # Monde neutre lu avant les arrivées : `meetings` l'a déjà vérifié avant les populations arrivées.
            if ident not in meetings and (w.owner is not None or ident in robotized):
                raise UnsupportedScenario("emigrations_robots_concurrentes_hors_tranche")
            player, robots = robot_emigration_clash(ident, forces[ident], events)
            if not robots:
                continue
        if ident in meetings:
            here = Counter()
            _robot_assault(ident, robots, player, worlds, robotized, captured, events, here,
                           "5", "monde_vide_apres_emigration_de_robots" if neutral is None or ident in neutral
                           else emptied, up=assault, home=ident in home_built)
            kills.update(here)
            if landing_kills is not None and any(e.kind == "dechargement_robots" and e.target == ident
                                                 and e.player == player for e in events):
                landing_kills.update({who: points // 2 for who, points in here.items() if points})
            continue
        if ident in robotized and w.owner == player:
            worlds[ident] = replace(w, population=w.population + robots)
            events.append(Event("5", "renfort_robots", ident, player, amount=robots))
            continue
        if (w.owner is not None or ident in robotized) and (assault or ident in landings):
            if built and built.get(ident) and ident in robotized:
                # Lot Q (NBL-D266) : les robots que son propriétaire a construits au poids 3 sont comptés comme
                # émigrés (§ VIII.1 p. 46) et défendent le monde avec les siens, même contre un seul attaquant, comme
                # contre plusieurs (NBL-D234) ; ils arrivent avant le conflit.
                worlds[ident] = w = replace(w, population=w.population + built[ident])
                events.append(Event("5", "arrivee_robots_construits", ident, w.owner, amount=built.pop(ident)))
            here = Counter()
            _robot_assault(ident, robots, player, worlds, robotized, captured, events, here,
                           "5", emptied, up=assault, home=ident in home_built)
            kills.update(here)
            if landing_kills is not None:
                landing_kills.update({who: points // 2 for who, points in here.items() if points})
            continue
        if w.owner is not None or ident in robotized:  # Contrôlé par `_check_orders` (NBL-D93).
            raise UnsupportedScenario("emigration_robots_monde_d_autrui_hors_tranche")
        killed, lost = min(w.population, 4 * robots), _robots_lost(w.population, robots, assault, home=ident in home_built)
        if killed:
            kills[player] += 2 * killed
            events.append(Event("5", "populations_tuees", ident, player, None, killed))
        if lost:
            events.append(Event("5", "robots_detruits", ident, player, None, lost))
        if robots > lost:
            # § VII.4 p. 44 : « Le monde ne peut être capturé que si les robots émigrés détruisent toute la
            # population et qu'au moins un robot survit. Et cela même si d'autres joueurs ont des vaisseaux en
            # guerre sur ce monde. »
            worlds[ident] = replace(w, owner=player, population=robots - lost)
            robotized.add(ident)
            captured.add(ident)
            events.append(Event("5", "capture_robots", ident, player))
        else:
            worlds[ident] = replace(w, population=w.population - killed)
            if killed == w.population:
                events.append(Event("5", "monde_vide_apres_emigration_de_robots", ident, player))
    return frozenset(robotized)


BOMB_COST_VC = 25  # R02 § VII.1.4 p. 39 : « il faut transformer 25 VC se trouvant sur une flotte en bombe ».
BOMB_POINTS, BOMB_PENALTY = 200, -100  # § VI.5 p. 31 ; § VII.1.4 p. 39.


def bomb_shares(droppers, totals) -> tuple:
    """Lot Q, bloc C (Q19, NBL-D223, NBL-D239) : part de chaque joueur des destructions d'un monde bombé plusieurs fois.

    `droppers` : `[(flotte, joueur)]` des bombes larguées sur le monde ; `totals` : `{nature: destructions}`. Chaque
    nature se partage à parts égales entre les flottes (`split_grouped_loss` à puissances égales : parties entières,
    puis restes dans l'ordre des flottes), puis les parts d'un même joueur s'additionnent. Rend
    `((joueur, première flotte, {nature: part}), …)` dans l'ordre des premières flottes. Partagé avec le point de
    reprise.
    """
    from ._combat_turn import split_grouped_loss  # import local, comme `clash_robots`.

    fleets = sorted(droppers)
    split = {kind: split_grouped_loss(count, tuple((f, 1) for f, _ in fleets)) if count else {}
             for kind, count in totals.items()}
    out = {}
    for fleet, player in fleets:
        if player not in out:
            out[player] = (player, fleet, dict.fromkeys(totals, 0))
        for kind in totals:
            out[player][2][kind] += split[kind].get(fleet, 0)
    return tuple(out.values())


def _unplundered(world):
    """NBL-D319 : « Un monde bombé est considéré comme vierge de pillage » (R02 § VII.1.4 p. 39).

    Rend le monde sans son historique de pillage (rang et délai `Pi`), dans la classe correspondante.
    """
    if not isinstance(world, PlunderedWorld):
        return world
    return retyped_world(world, plundered=False)


def _resolve_bombs(orders, worlds, fleets, players, robotized, carriers, bombed_worlds, events, outcome,
                   dropped, kills, gains, industry_kills, human_losses, *, virgin=False):
    """Lot R7 : bombes larguées au poids 14 (R02 § VII.1.4 p. 39). Rend l'ensemble robotisé.

    Chaque flotte porteuse qui largue perd sa bombe, même vide ou détruite au même poids (« il n'est pas
    possible d'empêcher une flotte de larguer sa bombe même en tirant dessus », NBL-D97). Le monde d'orbite
    est « entièrement détruit » une fois, quel que soit le nombre de bombes : « Toute vie qui s'y trouvait est
    entièrement et instantanément tuée » (humains et robots), « les industries retombent à zéro, les VP et VI
    disparaissent et la limite de population devient 0. Seuls les éventuels trésors […] restent » (MP
    comprises, NBL-D98) ; « le monde devient forcément neutre » et porte la marque des mondes bombés.
    Points (NBL-D99) : chaque bombe compte dans `dropped` ; au Robotron, 2 points par population humaine
    (`kills`), par VI ou VP (`gains`, avec la trace `destruction_du_robotron`) et par industrie
    (`industry_kills`) détruites ; les robots détruits ne comptent pas (NBL-D84). Aux autres classes
    (Empereur, Antiquaire), −1 point par population humaine que leur bombe détruit (`human_losses`).

    Lot Q, bloc C (Q19, NBL-D223, NBL-D239) : bombes de plusieurs joueurs sur un même monde. Chacune est larguée et
    compte (`dropped`) ; les destructions, comptées une fois, se partagent à parts égales entre les flottes qui
    larguent (`bomb_shares` : parties entières, puis restes dans l'ordre des flottes), puis par joueur : un groupe
    d'évènements par joueur (dans l'ordre de sa première flotte), chacun de sa part. Avec un seul joueur, inchangé.

    `virgin` (facultatif, `complet/1`, NBL-D319) : le monde bombé perd son historique de pillage (« vierge de
    pillage ») et, si c'est une mine, son compteur de possession (NBL-D337) ; ailleurs bombe, pillage et mine ne se
    rencontrent pas.
    """
    hit, droppers = {}, defaultdict(list)
    for o in orders:
        if o.action is not Action.DROP_BOMB:
            continue
        f = fleets[o.subject]
        carriers.discard(f.id)
        dropped[o.player] += 1
        hit.setdefault(f.world, (o.player, f.id))
        droppers[f.world].append((f.id, o.player))
        outcome(o)
        events.append(Event("14", "largage_bombe", f.id, o.player, f.world))
    robotized = set(robotized)
    for ident, (player, unit) in sorted(hit.items()):
        w = worlds[ident]
        robots = w.population if ident in robotized else 0
        humans = w.population - robots
        ships = w.vi + w.vp
        if len({p for _, p in droppers[ident]}) > 1:
            player = min(droppers[ident])[1]  # Q19 : `monde_bombe` au nom de la première flotte, comme les parts.
        events.append(Event("14", "monde_bombe", ident, player, w.owner, w.population))
        if len({p for _, p in droppers[ident]}) > 1:
            parts = bomb_shares(droppers[ident], {"humans": humans, "robots": robots, "industries": w.industries,
                                                  "ships": ships, "mp": w.mp})
        else:
            parts = ((player, unit, {"humans": humans, "robots": robots, "industries": w.industries, "ships": ships,
                                     "mp": w.mp}),)
        for player, unit, part in parts:
            for kind, amount in (("populations_tuees_par_bombe", part["humans"]),
                                 ("robots_detruits_par_bombe", part["robots"]),
                                 ("industries_detruites_par_bombe", part["industries"]),
                                 ("protections_detruites_par_bombe", part["ships"]),
                                 ("mp_detruites_par_bombe", part["mp"])):
                if amount:
                    events.append(Event("14", kind, ident, player, w.owner, amount))
            if players[player].role != "robotron":
                # Empereur et Antiquaire (R02 § VI.1 p. 27, § VI.3 p. 28) : « Il perd un point par population
                # (convertie ou non convertie) détruite » ; lecture active (celles que sa bombe détruit, comme
                # NBL-D59), NBL-D99.
                human_losses[player] -= part["humans"]
            else:
                kills[player] += 2 * part["humans"]
                industry_kills[player] += 2 * part["industries"]
                if part["ships"]:
                    gains[player] += 2 * part["ships"]
                    # Trace interne, non publiée, comme les tirs (NBL-D67 à NBL-D69).
                    events.append(Event("14", "destruction_du_robotron", unit, player, ident, part["ships"]))
        # NBL-D337 : une mine bombée devient neutre comme une mine neutralisée ; le nom demeure (`cap=0` est la limite de
        # population). NBL-D388 : sa capacité minière tombe à 0. Ailleurs que dans `complet/1`, aucune mine n'est bombée.
        worlds[ident] = replace(retyped_world(w, mining=False, plundered=False, mining_capacity=0) if virgin else w,
                                owner=None, population=0, cap=0, industries=0, vi=0, vp=0, mp=0)
        robotized.discard(ident)
        bombed_worlds.add(ident)
    return frozenset(robotized)


def _build_bombs(orders, fleets, players, carriers, events, outcome, *, complete=False, living=()):
    """Lot R7 : « F_f C BOMBE » au poids 15, après les combats (R02 § VII.1.4 p. 39, § VIII.1 p. 47, NBL-D96).

    La flotte transforme 25 de ses VC du poids 15 en une bombe qu'elle transporte ensuite ; avec moins de 25
    VC (pertes au combat comprises), rien n'est construit. Une flotte que la construction viderait, ou dont
    la cargaison dépasserait la place restante, est hors tranche (enveloppe D15, délestage D19). `complete`
    (`complet/1`, NBL-D350) : la flotte vidée porte sa bombe (§ VII.1.4 : « une flotte vide (sans vaisseaux) ») et suit
    l'étape de capture ; la cargaison excédentaire est perdue (`living` : populations et robots à bord, NBL-D368).
    """
    for o in orders:
        if o.action is not Action.BUILD_BOMB:
            continue
        f = fleets[o.subject]
        if f.vc < BOMB_COST_VC:
            outcome(o, "vc_insuffisants_au_poids_15")
            continue
        after = replace(f, vc=f.vc - BOMB_COST_VC)
        if not complete and not after.vc + after.vt:
            raise UnsupportedScenario("bombe_flotte_videe_hors_tranche")
        if not complete and after.cargo_mp > after.vc + after.vt * players[o.player].car:
            raise UnsupportedScenario("bombe_cargaison_hors_tranche")
        fleets[f.id] = after
        carriers.add(f.id)
        outcome(o)
        events.append(Event("15", "construction_bombe", f.id, o.player, f.world))
        if complete:
            _trim_cargo("15", o.subject, fleets, players[o.player].car, events, living)


def _allies_by_declarant(grants):
    """Lot « Alliances » (NBL-D174) : {déclarant : alliés qu'il a déclarés}, pour les tirs conditionnels."""
    allies = defaultdict(list)
    for declarant, ally in grants or ():
        allies[declarant].append(ally)
    return MappingProxyType({declarant: tuple(sorted(group)) for declarant, group in allies.items()})


def _resolve_directional_declarations(state, batch, orders, players, events, outcomes):
    from .declarations import (
        DeclarationAction, DeclarationBatch, DeclarationOrder, DeclarationState, Permission, resolve_declarations_v1,
    )

    prior_grants = frozenset(
        (declarant, recipient, permission)
        for permission, pairs in ((Permission.PLUNDER, state.plunder_grants),
                                  (Permission.LOAD_MP, state.mp_loading_grants),
                                  (Permission.ALLIANCE, state.alliance_grants))
        for declarant, recipient in (pairs or ())
    )
    prior = DeclarationState(state.game, state.turn - 1, frozenset(players), prior_grants)
    declarations = tuple(
        DeclarationOrder(order.id, order.player, DeclarationAction(order.action.value), order.target)
        # Les déclarations de populations (lot C3) ont leur propre résolution (NBL-D120).
        for order in orders if order.action in PLUNDER_DECLARATIONS | MP_LOADING_DECLARATIONS | ALLIANCE_DECLARATIONS
    )
    result = resolve_declarations_v1(prior, DeclarationBatch(state.game, state.turn, declarations),
                                     batch.name_binding.reports)
    outcomes.extend(result.outcomes)
    changes = {
        Permission.PLUNDER: (Action.REVOKE_PLUNDERER, Action.DECLARE_PLUNDERER),
        Permission.LOAD_MP: (Action.REVOKE_LOAD_MP, Action.GRANT_LOAD_MP),
        Permission.LOAD_POPULATION: (Action.REVOKE_LOAD_POPULATION, Action.GRANT_LOAD_POPULATION),
        Permission.UNLOAD_POPULATION: (Action.REVOKE_UNLOAD_POPULATION, Action.GRANT_UNLOAD_POPULATION),
        Permission.ALLIANCE: (Action.DECLARE_ENEMY, Action.DECLARE_ALLY),
    }
    events.extend(Event("1", changes[change.permission][change.enabled].value, change.target, change.declarant)
                  for change in result.changes)
    mp_pairs = (tuple(sorted(result.state.pairs(Permission.LOAD_MP)))
                if mp_loading_rights_supported(state.profile) else None)
    # Lot « Alliances » (NBL-D171) : registre directionnel, `None` hors de `alliances/1`.
    alliance_pairs = (tuple(sorted(result.state.pairs(Permission.ALLIANCE)))
                      if alliances_supported(state.profile) else None)
    return tuple(sorted(result.state.pairs(Permission.PLUNDER))), mp_pairs, alliance_pairs


def _resolve_population_declarations(state, orders, players, events, outcomes):
    """Lot C3, poids 1 : « CP : j », « NCP : j », « DP : j », « NDP : j » (R02 § VII.3.3 p. 42, NBL-D120).

    Primitive `declarations-r02/1` sans rubrique des noms (la base du Robotron n'en a pas) : la cible est un
    autre participant, rencontré d'après le dépôt. Les droits sont « immédiatement actifs » (§ VIII.1 p. 46) et
    persistent jusqu'à leur retrait ; rend les registres (chargeurs, déchargeurs) après le poids 1.
    """
    from .declarations import (
        DeclarationAction, DeclarationBatch, DeclarationOrder, DeclarationState, Permission,
        resolve_declarations_among_players,
    )

    registers = ((Permission.LOAD_POPULATION, state.population_loading_grants),
                 (Permission.UNLOAD_POPULATION, state.population_unloading_grants))
    prior = DeclarationState(state.game, state.turn - 1, frozenset(players), frozenset(
        (declarant, recipient, permission) for permission, pairs in registers for declarant, recipient in pairs))
    declarations = tuple(
        DeclarationOrder(order.id, order.player, DeclarationAction(order.action.value), order.target)
        for order in orders if order.action in POPULATION_DECLARATIONS
    )
    result = resolve_declarations_among_players(prior, DeclarationBatch(state.game, state.turn, declarations))
    outcomes.extend(result.outcomes)
    changes = {
        Permission.LOAD_POPULATION: (Action.REVOKE_LOAD_POPULATION, Action.GRANT_LOAD_POPULATION),
        Permission.UNLOAD_POPULATION: (Action.REVOKE_UNLOAD_POPULATION, Action.GRANT_UNLOAD_POPULATION),
    }
    # Traces internes, non publiées : seul l'auteur reçoit le résultat de sa déclaration (NBL-D123).
    events.extend(Event("1", changes[change.permission][change.enabled].value, change.target, change.declarant)
                  for change in result.changes)
    return tuple(tuple(sorted(result.state.pairs(permission))) for permission, _ in registers)


def _apply_world_plunder(state, worlds, orders, players, events, outcome, *, effective_pi=frozenset(), priority_draw=None,
                         converts=None, robotized=None):
    """Pillages du poids 16 (R02 § V.2 pp. 22–23, § VI.2.1 pp. 27–28 ; D16, D17, NBL-D16, NBL-D20).

    `converts` et `robotized` (facultatifs, `complet/1`, NBL-D320) : registre des convertis `{monde: (Foi, nombre)}`,
    mis à jour sur place, et mondes robotisés du poids 16. « Les robots ne comptent pas comme des populations dans ce
    cas et ne disparaissent donc pas » : un monde robotisé est pillé (rang, délai, points) sans perte. « Sur un monde
    possédant des convertis, la disparition des populations se fait au prorata du rapport entre les convertis et les
    non-convertis » : la part convertie de la perte suit l'arrondi de NBL-D53 (`_split_cargo_loss`, demi-unité aux
    non-convertis). Le monde rendu entièrement converti par le pillage reste à son propriétaire ce tour (l'étape de
    capture est passée). Sans ces paramètres, rien ne change.
    """
    plundered = set()
    points = Counter()
    candidates = tuple(o for o in orders if o.action is Action.PLUNDER_WORLD)
    opening = {w.id: w.owner for w in state.worlds}
    reasons = {}
    eligible = defaultdict(list)
    for order in candidates:
        world = worlds[order.subject]
        countdown = getattr(world, "plunder_countdown", 0)
        is_pirate = players[order.player].role == "pirate"
        facts = WorldAtWeight16(opening[world.id], world.owner)
        # NBL-D453 (`complet/1`) : l'ancien propriétaire déclaré pilleur peut être de toute classe.
        parameters = {"is_pirate": is_pirate or complete_supported(state.profile), "effective_pi": effective_pi}
        if not facts.may_plunder(order.player, **parameters):
            reasons[order.id] = "pillage_monde_non_possede"
        elif not replace(facts, prior_plunder_countdown=countdown).may_plunder(order.player, **parameters):
            reasons[order.id] = "pillage_monde_en_recuperation"
        else:
            eligible[world.id].append(order)
    for world_id, group in sorted(eligible.items()):
        if len(group) < 2:
            continue
        if priority_draw is None:
            raise UnsupportedScenario("pillages_concurrents_hors_tranche")
        # Au plus un ordre par auteur et par monde a déjà été vérifié.
        # Ni les identifiants d'ordre ni leur rang de dépôt n'indexent le tirage.
        contenders = sorted(group, key=lambda order: order.player)
        key = (state.game, state.turn, "16", "priorite_pillage", world_id, 0)
        winner = contenders[priority_draw(key, len(contenders))]
        for loser in contenders:
            if loser.id != winner.id:
                reasons[loser.id] = "pillage_non_prioritaire"
    for order in candidates:
        if order.id in reasons:
            outcome(order, reasons[order.id])
            continue
        world = worlds[order.subject]
        is_pirate = players[order.player].role == "pirate"
        lost = 0 if robotized is not None and world.id in robotized else ordinary_plunder_loss(world.population)
        if converts is not None and world.id in converts and lost:
            faith, converted = converts[world.id]
            lost_converts = _split_cargo_loss(lost, world.population - converted, converted)[1]
            if lost_converts < converted:
                converts[world.id] = (faith, converted - lost_converts)
            else:
                del converts[world.id]
        count = getattr(world, "plunder_count", 0) + 1
        changes = dict(population=world.population - lost, plunder_countdown=4, plunder_count=count)
        worlds[world.id] = retyped_world(world, plundered=True, **changes)
        plundered.add(world.id)
        # NBL-D459 (`complet/1`, code d'origine) : les autres classes perdent la moitié du barème du Pirate.
        points[order.player] += (pirate_plunder_points(count) if is_pirate
                                 else -(pirate_plunder_points(count) // 2) if complete_supported(state.profile) else -40)
        outcome(order)
        events.append(Event("16", "pillage_monde", world.id, order.player, amount=lost))
    return plundered, points


def _apply_piracy(worlds, fleets, players, events, *, lose_excess=False, on_capture=None, alliances=frozenset(),
                  people=MappingProxyType({})):
    # `people` : populations à bord, {flotte: nombre}, qui partagent la place des MP (NBL-D341).
    # Lot « Alliances » (NBL-D176) : le Pirate ne prend pas les flottes de ses alliés ; elles comptent contre lui.
    captures = (plan_piracy(worlds, fleets, players, alliances=alliances) if alliances
                else plan_piracy(worlds, fleets, players))
    excess = {fleet_id: ownership_cargo_overflow(fleets[fleet_id], players[pirate].car, people.get(fleet_id, 0),
                                                 shared=bool(people))
              for fleet_id, pirate in captures}
    if not lose_excess and any(excess.values()):
        raise UnsupportedScenario("cargaison_piratage_hors_tranche")
    for fleet_id, pirate in captures:
        fleet = fleets[fleet_id]
        lost = excess[fleet_id]
        after = replace(fleet, owner=pirate, peaceful=False, cargo_mp=fleet.cargo_mp - lost)
        if on_capture is not None:
            on_capture(fleet, after)
        fleets[fleet_id] = after
        events.append(Event("piratage", "piratage_flotte", fleet_id, pirate, fleet.owner))
        if lost:
            events.append(Event("piratage", "perte_mp_changement_proprietaire", fleet_id, pirate, amount=lost))


def _weight_twelve_meva(state, orders, positions, worlds, fleets, players, outcome, events, draw, living=None):
    """R02 § VI.6.2 et VIII.1 (poids 12), NBL-D31, D35 et D40.

    Les VC sont comptés au poids 12, après sondages, constructions et
    transferts. D40 : les MEVA d'une flotte s'exécutent dans l'ordre de
    saisie (`positions`, rang dans le lot gelé). Un ordre qui demande plus
    que les VC restants est refusé sans perte, les suivants sont examinés.
    Renvoie le registre avant observations et les points de chaque Explorateur.
    `living` (`complet/1`, NBL-D376) : la cargaison qui ne tient plus après les MEVA est perdue.
    """
    from .meva import MevaSacrifice, settle_meva_from_exploration_count

    by_fleet = defaultdict(list)
    for o in orders:
        if o.action is Action.MEVA:
            by_fleet[o.subject].append(o)
    refusals, sacrifices = {}, defaultdict(list)
    for ident in sorted(by_fleet):
        fleet = fleets.get(ident)
        spent = 0
        # NBL-D451 (`complet/1`) : au plus les places restantes du monde et les VC de la flotte ; le reste demeure à bord.
        places = None if living is None or fleet is None else max(0, 8 - dict(state.exploration.counts)[fleet.world])
        for o in sorted(by_fleet[ident], key=lambda order: positions[order.id]):
            if fleet is None or fleet.owner != o.player:
                refusals[o.id] = "flotte_meva_indisponible_au_poids_12"
            elif places is not None:
                amount = min(o.amount, places, fleet.vc - spent)
                if amount:
                    spent += amount
                    sacrifices[fleet.world].append(MevaSacrifice(o.player, ident, o.target, amount))
                else:
                    refusals[o.id] = "vc_meva_insuffisants_au_poids_12" if places else "monde_deja_mis_en_valeur"
            elif spent + o.amount > fleet.vc:
                refusals[o.id] = "vc_meva_insuffisants_au_poids_12"
            else:
                spent += o.amount
                sacrifices[fleet.world].append(MevaSacrifice(o.player, ident, o.target, o.amount))
        if spent:
            remaining = fleet.vc - spent
            if living is None and fleet.cargo_mp > remaining + fleet.vt * players[fleet.owner].car:
                raise UnsupportedScenario("cargaison_et_meva_hors_tranche")
            fleets[ident] = replace(fleet, vc=remaining)
            events.append(Event("12", "sacrifice_meva", ident, fleet.owner, fleet.world, amount=spent))
            if living is not None:
                _trim_cargo("12", ident, fleets, players[fleet.owner].car, events, living, "meva")
    for o in orders:
        if o.action is Action.MEVA:
            outcome(o, refusals.get(o.id))

    mines = explorer_meva_mines_supported(state.profile)
    if mines:
        mining = {ident: (owner, advance) for ident, owner, advance in state.exploration.mining}
    counts, growth = dict(state.exploration.counts), dict(state.exploration.growth)
    points = Counter()
    for ident in sorted(sacrifices):
        counted = settle_meva_from_exploration_count(
            state.game, state.turn, ident, counts[ident], tuple(sacrifices[ident]), draw)
        award = counted.award
        if award.mining:
            if not mines:
                raise UnsupportedScenario("meva_capacite_miniere_hors_tranche")
            owner = worlds[ident].owner
            if complete_supported(state.profile):
                # NBL-D390 : l'avance s'ajoute quel que soit le propriétaire, neutre compris ; la mise au point la règle.
                _, advance = mining.get(ident, (owner, 0))
                mining[ident] = (owner, advance + 3 * award.mining)
            elif owner is not None:
                # R02 § VI.6.2 : chaque effet CM avance de trois tours la prochaine
                # augmentation, pour le propriétaire courant. NBL-D41 : sur un monde
                # neutre l'avance est perdue, la MEVA reste comptée dans E et notée.
                # NBL-D44 : après une prise du poids 5, l'avance profite au preneur ;
                # celle d'un ancien propriétaire ne lui est jamais transmise.
                # Défensif : le registre d'ouverture ne porte que le propriétaire courant,
                # et l'émigration ne prend que des mondes neutres.
                previous_owner, advance = mining.get(ident, (owner, 0))
                if previous_owner != owner:
                    advance = 0
                mining[ident] = (owner, advance + 3 * award.mining)
        points.update(dict(award.points))
        counts[ident] = counted.count_after_meva
        if award.population:
            # Effets permanents : +5 au maximum de population et +2,5 % de croissance par VC.
            world = worlds[ident]
            worlds[ident] = replace(world, cap=world.cap + 5 * award.population)
            growth[ident] = growth.get(ident, 0) + award.population
        events.append(Event("12", "mise_en_valeur", ident, amount=award.population + award.mining))
    ledger = replace(state.exploration, counts=tuple(sorted(counts.items())), growth=tuple(sorted(growth.items())))
    if mines:
        ledger = replace(ledger, mining=tuple((ident, owner, advance)
                                              for ident, (owner, advance) in sorted(mining.items())))
    return ledger, points


POPULATION_CARGO_SHRINK = "cargaison_de_populations_hors_tranche"
MARTYR_POINTS = 2  # R02 § VI.4 p. 29 : « 2 points par martyr » (lot C5, NBL-D134).
POPULATION_CARGO_CONTENTION = "chargements_populations_concurrents_hors_tranche"
POPULATION_CARGO_LOSS = "cargaison_populations_et_perte_de_vaisseaux_hors_tranche"


def population_cargo_holds(fleets, players, cargo) -> dict[str, tuple[int, int, int, int]]:
    """Lot C2 (NBL-D117) : (VC, VT, MP + populations, CAR) de chaque flotte chargée de populations.

    Données propres de l'auteur à l'ouverture : instantané à la résolution, rapport publié et fiche au dépôt.
    """
    return {ident: (fleets[ident].vc, fleets[ident].vt, fleets[ident].cargo_mp + count,
                    players[fleets[ident].owner].car)
            for ident, count in cargo.items() if count and ident in fleets}


def population_cargo_refusals(orders, positions, loaded, carriers, holds=None, *,
                              contention=True, mixed=False) -> dict[str, tuple[str, ...]]:
    """Lots C1 et C2 (NBL-D113, NBL-D117) : ordres hors tranche d'après les seules flottes de l'auteur et ses ordres.

    Partagé par la résolution et le dépôt (même fonction, mêmes codes). `positions` : monde d'orbite de
    chaque flotte à l'ouverture (inchangé jusqu'au poids 14) ; `loaded` : flottes qui transportent des
    populations à l'ouverture ; `carriers` : flottes qui portent une bombe à l'ouverture ; `holds` :
    `population_cargo_holds` des flottes chargées, ou `None` quand la CAR de l'auteur n'est pas connue
    (aperçu sans la fiche : la place n'est alors pas jugée, le dépôt la juge).

    - `cargaison_de_populations_hors_tranche` : une flotte chargée à l'ouverture sonde (poids 2) ou cède
      des vaisseaux (poids 11) au-delà de ce que sa place permet : MP et populations de l'ouverture
      supérieures à la place des vaisseaux restants, VC et VT retirés par le lot, à la CAR de l'ouverture
      (NBL-D117) ; une flotte chargée à l'ouverture ou qui charge au poids 13 lance des robots (poids 14)
      ou construit la bombe (poids 15) ; une flotte porteuse de bombe charge des populations. Depuis le
      lot C2, une flotte chargée tire et peut être visée (NBL-D115).
    - `chargements_populations_concurrents_hors_tranche` : un même joueur charge des populations sur un
      même monde avec deux flottes ou plus (partage du stock de population, lot C3) ; `contention=False` dans
      `cargaison-populations/2`, où le stock est partagé (NBL-D122).

    `mixed` (`complet/1`, NBL-D368) : robots lancés, bombe et cargaison vivante vont ensemble sur une flotte ;
    un sondage ou une cession qui réduit la place perd l'excédent (NBL-D376).
    """
    loading = {o.subject for o in orders if o.action in POPULATION_LOADS}
    refused = defaultdict(set)
    by_site = defaultdict(list)
    withdrawn, shrinking = defaultdict(Counter), defaultdict(set)
    for o in orders:
        a = o.action
        transfer = VESSEL_TRANSFERS.get(a)
        if ((a is Action.PROBE_VC or transfer is not None and not transfer.source_world) and o.subject in loaded):
            amount = 1 if a is Action.PROBE_VC else o.amount
            ship = "vc" if a is Action.PROBE_VC else transfer.source_ship
            withdrawn[o.subject][ship] += amount if type(amount) is int and amount > 0 else 0
            shrinking[o.subject].add(o.id)
        if not mixed and ((a in (Action.ROBOT_ATTACK, Action.BUILD_BOMB) and o.subject in (loaded | loading))
                          or (a in POPULATION_LOADS and o.subject in carriers)):
            refused[POPULATION_CARGO_SHRINK].add(o.id)
        if a in POPULATION_LOADS and o.subject in positions:
            by_site[o.player, positions[o.subject]].append(o.id)
    if holds is not None and not mixed:
        for ident, ids in shrinking.items():
            vc, vt, total, car = holds[ident]
            room = max(0, vc - withdrawn[ident]["vc"]) + max(0, vt - withdrawn[ident]["vt"]) * car
            if total > room:
                refused[POPULATION_CARGO_SHRINK].update(ids)
    for ids in by_site.values():
        if contention and len(ids) > 1:
            refused[POPULATION_CARGO_CONTENTION].update(ids)
    return {code: tuple(sorted(ids)) for code, ids in sorted(refused.items())}


def _follow_population_cargo(cargo, owners, fleets, players) -> None:
    """Lots C1 et C2 : une flotte chargée de populations garde son propriétaire et la place de sa cargaison.

    Garde interne, que les règles rendent inatteignable : sondages et cessions sont bornés par la place
    (`population_cargo_refusals`, NBL-D117), les pertes du combat déchargent la cargaison excédentaire
    (NBL-D115), et une flotte qui garde des vaisseaux n'est jamais capturée (§ VII.4 p. 44, flottes vides
    seulement).
    """
    for ident, count in cargo.items():
        if not count:
            continue
        fleet = fleets.get(ident)
        if (fleet is None or fleet.owner != owners[ident]
                or fleet.cargo_mp + count > fleet.vc + fleet.vt * players[fleet.owner].car):
            raise UnsupportedScenario(POPULATION_CARGO_LOSS)


def _cargo_right(world, player, grants, own_refusal, foreign_refusal):
    """§ V.3 p. 24 : le propriétaire du monde, ou le joueur qu'il a déclaré (lot C3, `grants`, NBL-D121).

    Rend le refus motivé, ou `None`. Sans registre (`cargaison-populations/1`), seul le propriétaire. Un monde
    neutre ne donne aucun droit (déchargement sur un monde sans population : lot C4).
    """
    if world.owner == player:
        return None
    if grants is None or world.owner is None:
        return own_refusal
    return None if (world.owner, player) in grants else foreign_refusal


def _landing_room(world, incoming, robotized=frozenset()) -> int:
    """NBL-D446 (`complet/1`) : places d'un monde pour des populations déchargées, jusqu'à son plafond + 10."""
    present = 0 if world.id in robotized else world.population
    return max(0, world.cap + MAX_ARRIVAL_EXCESS - present - sum(incoming.get(world.id, {}).values()))


def _unload_populations(orders, worlds, fleets, cargo, robotized, incoming, outcome, events, grants=None, *,
                        capture=False, mines=False) -> set:
    """Lot C1, poids 5 : « F_f D (x) N », compté comme une émigration (NBL-D110).

    Lot C3 : aussi sur le monde d'un joueur qui a déclaré l'auteur déchargeur (« DP : j »), où les non-convertis
    déchargés sont des émigrés de l'auteur vers ce monde (NBL-D121).

    Lot C4 (`capture`, NBL-D125, NBL-D126) : aussi sur un monde neutre sans population au poids 5, lue avant
    toute arrivée de ce poids (émigrations et déchargements sont simultanés) ; les non-convertis rejoignent les
    arrivées et la résolution de l'émigration attribue le monde. Un monde neutre peuplé : refus motivé
    `dechargement_sur_monde_neutre_peuple`. Rend les mondes où des non-convertis ont été déchargés.
    """
    landed = set()
    for o in orders:
        if o.action is not Action.UNLOAD_POPULATION:
            continue
        fleet = fleets[o.subject]
        world = worlds[fleet.world]
        # § V.3 p. 24 : propriétaire, déchargeur déclaré ou monde vide (lot C4). Sans le lot C4, un monde perdu à
        # l'ouverture (surpopulation d'un plafond nul) ne reçoit rien ; la cargaison reste à bord.
        if capture and world.owner is None:
            # « soit être en présence d'un monde n'ayant aucune population (ni même un robot). Dans ce dernier
            # cas, le monde sera capturé » ; « Le déchargement ne peut donc pas servir d'arme pour envahir ».
            denied = "dechargement_sur_monde_neutre_peuple" if world.population else None
        else:
            denied = _cargo_right(world, o.player, grants, "possession_au_poids_5_requise",
                                  "autorisation_dechargement_populations_requise")
        if denied is not None:
            outcome(o, denied)
            continue
        if world.mining_capacity and not mines:
            raise UnsupportedScenario("cargaison_populations_et_mine_hors_tranche")
        if world.id in robotized and not mines:  # `complet/1` : ils combattent les robots (NBL-D401).
            # § V.3 p. 24 : « Il en va de même si des populations humaines sont déchargées sur un monde robotisé ».
            raise UnsupportedScenario("dechargement_sur_monde_robotise_hors_tranche")
        carried = cargo.get(fleet.id, 0)
        amount = carried if o.amount is None else min(o.amount, carried) if mines else o.amount  # NBL-D376.
        if amount > carried:
            raise InvalidTurn("cargaison_populations_insuffisante")
        if not amount:
            outcome(o, "aucune_population_a_decharger")
            continue
        if mines:
            amount = min(amount, _landing_room(world, incoming, robotized))
            if not amount:
                outcome(o, "monde_surpeuple")
                continue
        cargo[fleet.id] = carried - amount
        # § VIII.1 p. 46 : « Les populations et robots déchargés par les flottes sont comptées comme des
        # populations émigrées » ; même limite d'arrivée (§ IV.6 p. 21, plafond + 10).
        incoming[world.id][o.player] += amount
        landed.add(world.id)
        outcome(o)
        events.append(Event("5", "dechargement_populations", fleet.id, o.player, world.id, amount))
    return landed


def _load_populations(orders, worlds, fleets, players, cargo, owners, robotized, outcome, events, *,
                      grants=None, allocate=None, robots=None, mines=False) -> None:
    """Lot C1, poids 13 : « F_f C (x) N » depuis son propre monde, après les MP (NBL-D109).

    Lot C3 : aussi depuis le monde d'un joueur qui a déclaré l'auteur chargeur (« CP : j ») ; les demandes de
    toutes les flottes d'un monde se partagent sa population chargeable (population − 1) au prorata, par joueur
    puis par flotte, comme les MP (`allocate`, NBL-D29, NBL-D122). Demande = min(x, place après les MP).
    Résultats et événements suivent l'ordre du lot, comme au lot C1. Lot R8 : `robots`, robots à bord, qui
    occupent aussi la place (NBL-D137).
    """
    refusals, wanted = {}, defaultdict(dict)  # wanted : {monde: {ordre: demande}}
    loads = tuple(o for o in orders if o.action is Action.LOAD_POPULATION)
    for o in loads:
        fleet = fleets[o.subject]
        world = worlds[fleet.world]
        denied = _cargo_right(world, o.player, grants, "possession_au_poids_13_requise",
                              "autorisation_chargement_populations_requise")
        if denied is not None:
            refusals[o.id] = denied  # § V.3 p. 24 : « il faut être propriétaire du monde » ou chargeur déclaré.
            continue
        if world.mining_capacity and not mines:
            raise UnsupportedScenario("cargaison_populations_et_mine_hors_tranche")
        if world.id in robotized:
            refusals[o.id] = "aucun_non_converti_sur_monde_robotise"  # Robots : « C x R », lot R8.
            continue
        room = fleet.vc + fleet.vt * players[o.player].car - fleet.cargo_mp - cargo.get(fleet.id, 0)
        if robots is not None:
            room -= robots.get(fleet.id, 0)
        # NBL-D109 : x est un plafond (« Charge x (le plus possible) »).
        request = min(room, o.amount if o.amount is not None else room)
        if request <= 0:
            refusals[o.id] = "aucune_population_chargeable"
            continue
        wanted[world.id][o.id] = request
    granted = {}
    subjects = {o.id: (o.player, o.subject) for o in loads}
    for ident, requests in sorted(wanted.items()):
        stock = max(0, worlds[ident].population - (not mines))  # NBL-D109 : un habitant reste, sauf NBL-D447.
        if sum(requests.values()) <= stock:
            granted.update(requests)
        elif allocate is None:
            # `cargaison-populations/1` : un seul chargement par monde (`population_cargo_refusals`, NBL-D113).
            if len(requests) > 1:
                raise UnsupportedScenario(POPULATION_CARGO_CONTENTION)
            granted.update({order_id: stock for order_id in requests})
        else:
            by_player = defaultdict(dict)  # {joueur: {flotte: demande}} ; une flotte charge une fois par tour.
            for order_id, request in requests.items():
                player, fleet_id = subjects[order_id]
                by_player[player][fleet_id] = request
            totals = {player: sum(parts.values()) for player, parts in by_player.items()}
            shares = allocate("chargements_populations_joueurs", ident, stock, totals)
            by_fleet = {}
            for player, parts in sorted(by_player.items()):
                by_fleet.update(parts if shares[player] == totals[player] else
                                allocate(f"chargements_populations_flottes/{player}", ident, shares[player], parts))
            granted.update({order_id: by_fleet[subjects[order_id][1]] for order_id in requests})
    for o in loads:
        amount = granted.get(o.id, 0)
        if not amount:
            outcome(o, refusals.get(o.id, "aucune_population_chargeable"))
            continue
        fleet = fleets[o.subject]
        world = worlds[fleet.world]
        cargo[fleet.id] = cargo.get(fleet.id, 0) + amount
        owners[fleet.id] = fleet.owner
        worlds[world.id] = replace(world, population=world.population - amount)
        outcome(o)
        events.append(Event("13", "chargement_populations", fleet.id, o.player, world.id, amount))


def _faiths_present(ident, converts, contested) -> Counter:
    """Convertis de chaque Foi présents sur un monde en cours de tour (lots M4 et M5 : `contested` après le poids 5)."""
    if ident in contested:
        return Counter(contested[ident])
    if ident in converts:
        faith, count = converts[ident]
        return Counter({faith: count})
    return Counter()


def _store_faiths(ident, present, converts, contested) -> None:
    """Range les convertis restants d'un monde : une Foi dans `converts`, plusieurs dans `contested`."""
    converts.pop(ident, None)
    contested.pop(ident, None)
    left = Counter({faith: n for faith, n in present.items() if n})
    if len(left) > 1:
        contested[ident] = left
    elif left:
        converts[ident] = next(iter(left.items()))


def _unload_missionary_cargo(orders, worlds, fleets, cargo, aboard, incoming, arriving, outcome, events, *,
                             mines=False, grants=None, robotized=frozenset()) -> None:
    """Lot C5, poids 5 : « F_f D (x) N », « F_f D (x) C » et « F_f D (x) P » sur son propre monde (NBL-D131).

    § V.3 p. 24 : il faut être propriétaire du monde (déchargeur déclaré et monde vide : lots C3 et C4, hors de
    ce profil, NBL-D135). § VIII.1 p. 46 : « Les populations et robots déchargés par les flottes sont comptées comme
    des populations émigrées » : non-convertis et convertis rejoignent les arrivées du monde (même limite plafond
    + 10) ; les convertis restent à la Foi de la flotte, son propriétaire, comme des convertis émigrés (NBL-D54).
    « D x P » garde le rapport N / C de la cargaison, au prorata de NBL-D53 (NBL-D132). `cargo` : non-convertis
    à bord ; `aboard` : convertis à bord.

    `complet/1` (`grants`, NBL-D396) : aussi chez un joueur qui a déclaré l'auteur déchargeur, et sur un monde neutre
    sans population, pris par la Foi des convertis comme par une émigration (NBL-D126).
    """
    for o in orders:
        if o.action not in POPULATION_UNLOADS:
            continue
        fleet = fleets[o.subject]
        world = worlds[fleet.world]
        if grants is not None and world.owner is None:
            denied = "dechargement_sur_monde_neutre_peuple" if world.population else None
        else:
            denied = _cargo_right(world, o.player, grants, "possession_au_poids_5_requise",
                                  "autorisation_dechargement_populations_requise")
        if denied is not None:
            outcome(o, denied)
            continue
        if world.mining_capacity and not mines:
            raise UnsupportedScenario("cargaison_populations_et_mine_hors_tranche")
        nonconverted, converted = cargo.get(fleet.id, 0), aboard.get(fleet.id, 0)
        pool = (nonconverted if o.action is Action.UNLOAD_POPULATION
                else converted if o.action is Action.UNLOAD_CONVERTS else nonconverted + converted)
        amount = pool if o.amount is None else min(o.amount, pool) if mines else o.amount  # NBL-D376.
        if amount > pool:
            raise InvalidTurn("cargaison_convertis_insuffisante" if o.action is Action.UNLOAD_CONVERTS
                              else "cargaison_populations_insuffisante")
        if not amount:
            outcome(o, "aucun_converti_a_decharger" if o.action is Action.UNLOAD_CONVERTS
                    else "aucune_population_a_decharger")
            continue
        if mines:
            amount = min(amount, _landing_room(world, incoming, robotized))
            if not amount:
                outcome(o, "monde_surpeuple")
                continue
        if o.action is Action.UNLOAD_POPULATION:
            out_n, out_c = amount, 0
        elif o.action is Action.UNLOAD_CONVERTS:
            out_n, out_c = 0, amount
        else:
            out_c = (_share_down if mines else _half_down)(amount * converted, nonconverted + converted)
            out_n = amount - out_c
        cargo[fleet.id] = nonconverted - out_n
        aboard[fleet.id] = converted - out_c
        incoming[world.id][o.player] += amount
        if out_c:
            arriving[world.id][o.player] += out_c
        outcome(o)
        if out_n:
            events.append(Event("5", "dechargement_populations", fleet.id, o.player, world.id, out_n))
        if out_c:
            events.append(Event("5", "dechargement_convertis", fleet.id, o.player, world.id, out_c))


def _shares_of_faithful_loads(orders, worlds, fleets, players, cargo, aboard, robots, converts, contested, robotized,
                              grants, allocate) -> dict:
    """NBL-D396 : `{(monde, joueur): (non-convertis, convertis)}`, au plus ce que chaque joueur peut charger.

    Seulement pour un monde où plusieurs joueurs chargent. Les parts sont fixées d'avance, même quand le monde suffit
    à tous : la part de convertis d'un « C x P » ne dépend pas des chargements déjà servis. En cas de manque, la
    population chargeable (population − 1), puis ses non-convertis, se partagent au prorata des demandes, comme
    NBL-D122. Les convertis d'une Foi n'ont qu'un seul demandeur, son Missionnaire.
    """
    by_world = defaultdict(lambda: defaultdict(list))
    for o in orders:
        if o.action not in POPULATION_LOADS:
            continue
        world = worlds[fleets[o.subject].world]
        if world.id not in robotized and _cargo_right(world, o.player, grants, "refus", "refus") is None:
            by_world[world.id][o.player].append(o)
    limits = {}
    for ident, by_player in sorted(by_world.items()):
        if len(by_player) < 2:
            continue
        world = worlds[ident]
        present = _faiths_present(ident, converts, contested)
        nonconverted, stock = world.population - sum(present.values()), world.population  # NBL-D447.
        total, plain = {}, {}
        for player, loads in sorted(by_player.items()):
            missionary = players[player].role == "missionnaire"
            free, own = nonconverted, present[player] if missionary else 0
            asked_n = asked_c = 0
            aboard_now = Counter()  # Déjà demandé par la même flotte (NBL-D400).
            for o in loads:
                if o.action is Action.LOAD_CONVERTS and not missionary:
                    continue
                fleet = fleets[o.subject]
                room = (fleet.vc + fleet.vt * players[player].car - fleet.cargo_mp - cargo.get(fleet.id, 0)
                        - aboard.get(fleet.id, 0) - robots.get(fleet.id, 0) - aboard_now[fleet.id])
                pool_n, pool_c = ((free, 0) if o.action is Action.LOAD_POPULATION
                                  else (0, own) if o.action is Action.LOAD_CONVERTS else (free, own))
                request = max(0, min(room, pool_n + pool_c, stock - asked_n - asked_c,
                                     *(() if o.amount is None else (o.amount,))))
                taken_c = _share_down(request * pool_c, pool_n + pool_c) if request else 0
                aboard_now[fleet.id] += request
                free, own = free - (request - taken_c), own - taken_c
                asked_n, asked_c = asked_n + request - taken_c, asked_c + taken_c
            total[player], plain[player] = asked_n + asked_c, asked_n
        whole = (total if sum(total.values()) <= stock
                 else allocate("chargements_foi_joueurs", ident, stock, {p: n for p, n in total.items() if n}))
        # Part de convertis de chaque joueur, au rapport de sa demande ; la demi-unité aux non-convertis (NBL-D53).
        faithful = {p: _half_down(whole.get(p, 0) * (n - plain[p]), n) if n else 0 for p, n in total.items()}
        wanted = {p: whole.get(p, 0) - n for p, n in faithful.items()}
        humans = (wanted if sum(wanted.values()) <= nonconverted
                  else allocate("chargements_foi_non_convertis", ident, nonconverted,
                                {p: n for p, n in wanted.items() if n}))
        limits.update({(ident, p): (humans.get(p, 0), faithful[p]) for p in by_player})
    return limits


def _load_missionary_cargo(orders, worlds, fleets, players, cargo, aboard, owners, converts, contested, outcome,
                           events, robots=None, robotized=None, mines=False, grants=None, allocate=None) -> None:
    """Lot C5, poids 13 : « F_f C (x) N », « F_f C (x) C » et « F_f C (x) P » depuis son propre monde (NBL-D131).

    Après les MP (§ VIII.1 p. 47), dans la place restante ; x est un plafond (NBL-D109) ; le monde garde un
    habitant. « Un missionnaire est le seul à pouvoir charger ses convertis » (§ V.3 p. 24) : « C x C » est
    réservé au Missionnaire, qui ne charge que des convertis de sa Foi ; « C x P » prend non-convertis et
    convertis de sa Foi au prorata de NBL-D53, jamais les convertis d'une autre Foi (NBL-D132). Un seul joueur,
    le propriétaire, charge sur un monde (pas de déclaration dans ce profil, NBL-D135), une flotte au plus
    (`population_cargo_refusals`) : pas de partage.

    `complet/1` (`grants`, NBL-D396) : aussi chez un joueur qui a déclaré l'auteur chargeur ; quand plusieurs joueurs
    chargent sur un même monde, chacun est borné par sa part (`_shares_of_faithful_loads`).
    """
    limits = (_shares_of_faithful_loads(orders, worlds, fleets, players, cargo, aboard, robots or {}, converts,
                                        contested, robotized or frozenset(), grants, allocate)
              if grants is not None else {})
    for o in orders:
        if o.action not in POPULATION_LOADS:
            continue
        fleet = fleets[o.subject]
        world = worlds[fleet.world]
        denied = _cargo_right(world, o.player, grants, "possession_au_poids_13_requise",
                              "autorisation_chargement_populations_requise")
        if denied is not None:
            outcome(o, denied)
            continue
        if world.mining_capacity and not mines:
            raise UnsupportedScenario("cargaison_populations_et_mine_hors_tranche")
        missionary = players[o.player].role == "missionnaire"
        if o.action is Action.LOAD_CONVERTS and not missionary:
            outcome(o, "convertis_reserves_au_missionnaire")
            continue
        if robotized is not None and world.id in robotized:
            # Lot S1 (NBL-D280) : un monde robotisé n'a ni non-convertis ni convertis (« C x R », lot R8).
            outcome(o, "aucun_non_converti_sur_monde_robotise")
            continue
        present = _faiths_present(world.id, converts, contested)
        free = world.population - sum(present.values())
        own = present[o.player] if missionary else 0
        limit = limits.get((world.id, o.player))
        if limit is not None:
            free, own = limit  # Sa part, au lieu de tout ce que porte le monde.
        pool_n, pool_c = ((free, 0) if o.action is Action.LOAD_POPULATION
                          else (0, own) if o.action is Action.LOAD_CONVERTS else (free, own))
        room = (fleet.vc + fleet.vt * players[o.player].car - fleet.cargo_mp
                - cargo.get(fleet.id, 0) - aboard.get(fleet.id, 0))
        if robots is not None:
            room -= robots.get(fleet.id, 0)  # Lot S1 (NBL-D280) : robots à bord, même place (§ V.3 p. 23).
        request = min(room, pool_n + pool_c, world.population - (grants is None))  # NBL-D447.
        if o.amount is not None:
            request = min(request, o.amount)
        if request <= 0:
            outcome(o, "aucun_converti_chargeable" if o.action is Action.LOAD_CONVERTS
                    else "aucune_population_chargeable")
            continue
        taken_c = (_half_down if grants is None else _share_down)(request * pool_c, pool_n + pool_c)
        taken_n = request - taken_c
        if limit is not None:
            limits[world.id, o.player] = (free - taken_n, own - taken_c)
        cargo[fleet.id] = cargo.get(fleet.id, 0) + taken_n
        aboard[fleet.id] = aboard.get(fleet.id, 0) + taken_c
        owners[fleet.id] = fleet.owner
        worlds[world.id] = replace(world, population=world.population - request)
        if taken_c:
            present[o.player] -= taken_c
            _store_faiths(world.id, present, converts, contested)
        outcome(o)
        if taken_n:
            events.append(Event("13", "chargement_populations", fleet.id, o.player, world.id, taken_n))
        if taken_c:
            events.append(Event("13", "chargement_convertis", fleet.id, o.player, world.id, taken_c))


def _split_cargo_loss(lost, nonconverted, converted) -> tuple[int, int]:
    """Lot C5 (NBL-D134) : populations perdues au combat, (non-convertis, convertis), au prorata de NBL-D53.

    § VI.4.2 p. 30 : les VP « peuvent tirer sélectivement sur les convertis ou les non-convertis, ce qu'une flotte
    ne peut pas faire » ; la perte d'une cargaison se répartit donc sans choix, au rapport N / C, la demi-unité
    aux non-convertis.
    """
    taken_c = _half_down(lost * converted, nonconverted + converted) if lost else 0
    return lost - taken_c, taken_c


def split_faith_loss(lost, present) -> Counter:
    """NBL-D334 (PC14) : `lost` convertis tués parmi ceux de chaque Foi présente (`{Foi: convertis}`).

    Au prorata, aux plus forts restes ; à égalité, la Foi qui a le plus de convertis, puis l'ordre des joueurs. Avec une
    seule Foi, toute la perte est la sienne.
    """
    total = sum(present.values())
    if not lost:
        return Counter()
    shares = {faith: divmod(lost * n, total) for faith, n in present.items() if n}
    out = Counter({faith: whole for faith, (whole, _) in shares.items()})
    order = sorted(shares, key=lambda faith: (-shares[faith][1], -present[faith], faith))
    for faith in order[:lost - sum(out.values())]:
        out[faith] += 1
    return +out


# Populations humaines tuées par des robots (poids 5 et 14) ou par une bombe (poids 14) : moyen des évènements de Foi.
_FAITH_KILLS = MappingProxyType({"populations_tuees": "robots", "populations_tuees_par_bombe": "bombe"})


def faith_death_events(kills, humans, present, droppers, jihads) -> list:
    """NBL-D334, NBL-D336 (`complet/1`) : convertis d'un monde tués par des robots ou par des bombes, et martyrs.

    `kills` : évènements `populations_tuees` ou `populations_tuees_par_bombe` d'un même monde et d'une même étape ;
    `humans` : population humaine du monde avant eux ; `present` : `{Foi: convertis}`, modifié sur place ;
    `droppers` : `[(flotte, joueur)]` des bombes larguées sur le monde.
    Robots : la perte se partage entre non-convertis et convertis au prorata, demi-unité aux non-convertis
    (`_split_cargo_loss`, NBL-D53, NBL-D235). Bombe : tous les convertis meurent ; ils se partagent à parts égales entre
    les flottes qui larguent, comme les autres destructions (`bomb_shares`, NBL-D239). Entre plusieurs Foi :
    `split_faith_loss`. Chaque part donne `convertis_tues_par_<moyen>` (monde, auteur, Foi) puis, si la mort est un
    martyre (R02 § VI.4 p. 29 : tué par un autre joueur, qui n'est pas la cible du Jihad de la Foi),
    `martyrs_<moyen>` (monde, Foi, auteur).
    """
    from ._world_fire_turn import is_martyrdom  # Import local, comme `clash_robots`.

    held = sum(present.values())
    means, phase, ident = _FAITH_KILLS[kills[0].kind], kills[0].phase, kills[0].subject
    lost = _split_cargo_loss(sum(e.amount for e in kills), humans - held, held)[1]
    if means == "bombe":
        parts = [(player, part["converts"]) for player, _, part in bomb_shares(droppers, {"converts": lost})]
    else:
        parts = [(kills[0].player, lost)]
    found = []
    for author, count in parts:
        taken = split_faith_loss(count, present)
        present.subtract(taken)
        for faith, n in sorted(taken.items()):
            found.append(Event(phase, f"convertis_tues_par_{means}", ident, author, faith, n))
            if is_martyrdom(faith, author, jihads):
                found.append(Event(phase, f"martyrs_{means}", ident, faith, author, n))
    return found


def _apply_faith_deaths(events, start, humans, converts, contested, jihads, martyrs) -> None:
    """NBL-D334, NBL-D336 : registre des convertis après les tués des évènements `events[start:]`, monde par monde.

    `humans` : `{monde: population humaine avant ces tués}`. Ajoute les évènements de `faith_death_events` après tous
    ceux de l'étape et les martyrs de chaque Foi à `martyrs`.
    """
    kills, droppers = defaultdict(list), defaultdict(list)
    for e in events[start:]:
        if e.kind in _FAITH_KILLS:
            kills[e.subject].append(e)
        elif e.kind == "largage_bombe":
            droppers[e.target].append((e.subject, e.player))
    for ident, found in kills.items():
        present = _faiths_present(ident, converts, contested)
        if not present:
            continue
        deaths = faith_death_events(found, humans[ident], present, droppers[ident], jihads)
        _store_faiths(ident, present, converts, contested)
        events.extend(deaths)
        for e in deaths:
            if e.kind.startswith("martyrs_"):
                martyrs[e.player] += e.amount


def _unload_robots(orders, worlds, fleets, carried, robots_in, robot_sender, landings, outcome, events,
                   grants=None, forces=None, *, mines=False) -> None:
    """Lot R8, poids 5 : « F_f D (x) R », compté comme une émigration de robots (§ VIII.1 p. 46, NBL-D138).

    § V.3 p. 24 : il faut être propriétaire du monde, déchargeur déclaré (« DP : j », lot C3) ou « en présence d'un
    monde n'ayant aucune population (ni même un robot) », qui est alors capturé ; un monde neutre peuplé refuse
    (`dechargement_sur_monde_neutre_peuple`). Possession lue au poids 5 avant toute arrivée, comme au lot C4. Les
    robots déchargés rejoignent les robots émigrés du même joueur vers ce monde (`robots_in`, « Les robots
    appartiennent au propriétaire du monde d'où il vient » : ici le propriétaire de la flotte) ; `landings`
    reçoit le monde, où ils suivent le conflit de l'attaque de robots (`_resolve_robot_emigrations`). Robots de
    deux joueurs sur un même monde : hors tranche (NBL-D140), sauf sur un monde neutre (lot J, NBL-D203 : conflit A4
    des robots arrivés). `carried` : robots à bord ; `forces` (facultatif) : robots arrivés par monde et par joueur.
    """
    for o in orders:
        if o.action is not Action.UNLOAD_ROBOTS:
            continue
        fleet = fleets[o.subject]
        world = worlds[fleet.world]
        if world.owner is None:
            denied = "dechargement_sur_monde_neutre_peuple" if world.population else None
        else:
            denied = _cargo_right(world, o.player, grants, "possession_au_poids_5_requise",
                                  "autorisation_dechargement_populations_requise")
        if denied is not None:
            outcome(o, denied)
            continue
        if not mines and (world.mining_capacity or isinstance(world, MiningWorld)):
            raise UnsupportedScenario("cargaison_populations_et_mine_hors_tranche")
        aboard = carried.get(fleet.id, 0)
        amount = aboard if o.amount is None else min(o.amount, aboard) if mines else o.amount  # NBL-D376.
        if amount > aboard:
            raise InvalidTurn("cargaison_robots_insuffisante")
        if not amount:
            outcome(o, "aucun_robot_a_decharger")
            continue
        if robot_sender.get(world.id, o.player) != o.player and forces is None:
            # Lot Q, bloc C (Q14, NBL-D234) : avec `forces`, robots de plusieurs joueurs sur tout monde (A4).
            raise UnsupportedScenario("emigrations_robots_concurrentes_hors_tranche")
        carried[fleet.id] = aboard - amount
        robots_in[world.id] += amount
        if forces is not None:
            forces[world.id][o.player] += amount
        robot_sender[world.id] = o.player
        landings.add(world.id)
        outcome(o)
        events.append(Event("5", "dechargement_robots", fleet.id, o.player, world.id, amount))


def _load_robots(orders, worlds, fleets, players, people, carried, owners, robotized, outcome, events, *,
                 mines=False, grants=None, allocate=None) -> None:
    """Lot R8, poids 13 : « F_f C (x) R » depuis son propre monde robotisé, après les MP et les non-convertis.

    § V.3 p. 24 : « Pour charger une cargaison, il faut être propriétaire du monde » ; une déclaration de chargeur
    de populations n'ouvre que les non-convertis (NBL-D137). Dans la place restante (`people` : non-convertis à
    bord, `carried` : robots à bord), x étant un plafond (NBL-D109) ; le monde garde un robot (comme NBL-D91).
    Plusieurs flottes du propriétaire sur un même monde chargent dans l'ordre du lot.

    `complet/1` (`grants`, NBL-D396) : la déclaration de chargeur ouvre aussi les robots, au seul Robotron ; quand plusieurs joueurs
    demandent plus que le monde ne peut donner, chacun est borné par sa part au prorata, comme NBL-D122.
    """
    def room_of(o, fleet):
        return (fleet.vc + fleet.vt * players[o.player].car - fleet.cargo_mp - people.get(fleet.id, 0)
                - carried.get(fleet.id, 0))

    asked, limits = defaultdict(Counter), {}
    for o in orders if grants is not None else ():
        world = worlds[fleets[o.subject].world] if o.action is Action.LOAD_ROBOTS else None
        if (world is not None and world.id in robotized
                and _cargo_right(world, o.player, grants, "refus", "refus") is None):  # NBL-D448 : toutes les classes.
            room = room_of(o, fleets[o.subject])
            asked[world.id][o.player] += max(0, room if o.amount is None else min(room, o.amount))
    for ident, demands in sorted(asked.items()):
        stock = worlds[ident].population  # NBL-D447.
        demands = {p: min(n, stock) for p, n in demands.items() if n}
        if len(demands) > 1 and sum(demands.values()) > stock:
            limits.update({(ident, p): n for p, n in allocate("chargements_robots_joueurs", ident, stock,
                                                               demands).items()})
    for o in orders:
        if o.action is not Action.LOAD_ROBOTS:
            continue
        fleet = fleets[o.subject]
        world = worlds[fleet.world]
        denied = _cargo_right(world, o.player, grants, "possession_au_poids_13_requise",
                              "autorisation_chargement_populations_requise")
        if denied is not None:
            outcome(o, denied)
            continue
        if not mines and (world.mining_capacity or isinstance(world, MiningWorld)):
            raise UnsupportedScenario("cargaison_populations_et_mine_hors_tranche")
        if world.id not in robotized:
            outcome(o, "aucun_robot_sur_monde_humain")
            continue
        if grants is None and world.owner != o.player and players[o.player].role != "robotron":  # NBL-D448.
            outcome(o, "robots_d_autrui_reserves_au_robotron")
            continue
        limit = limits.get((world.id, o.player))
        request = min(room_of(o, fleet), world.population - (grants is None))  # NBL-D447.
        if limit is not None:
            request = min(request, limit)
        if o.amount is not None:
            request = min(request, o.amount)
        if request <= 0:
            outcome(o, "aucun_robot_chargeable")
            continue
        if limit is not None:
            limits[world.id, o.player] = limit - request
        carried[fleet.id] = carried.get(fleet.id, 0) + request
        owners[fleet.id] = fleet.owner
        worlds[world.id] = replace(world, population=world.population - request)
        outcome(o)
        events.append(Event("13", "chargement_robots", fleet.id, o.player, world.id, request))


def _load_complete_cargo(orders, worlds, fleets, players, cargo, aboard, robots, owners, converts, contested,
                         robotized, outcome, events, grants, allocate) -> None:
    """Lot S1 (NBL-D280), poids 13 de `complet/1` : chaque chargement de populations suit la règle de sa chaîne.

    R02 § VIII.1 p. 47 : « Populations (N, C, R) » après les MP. « C x N » sur un monde sans convertis suit C1 à C3
    (propriétaire ou chargeur déclaré, partage au prorata, NBL-D109, NBL-D121, NBL-D122) ; « C x C », « C x P », et
    « C x N » sur son propre monde où vivent des convertis suivent C5 (NBL-D131, NBL-D132) ; « C x R » suit R8
    (NBL-D137), après les humains. Une même place commune : chaque règle retire les trois cargaisons à bord. La
    déclaration de chargeur ouvre toutes ces règles (NBL-D396) ; un monde où l'un des ordres suit C5 et où plusieurs
    joueurs chargent suit C5 en entier, pour un seul partage.
    """
    crowd = defaultdict(set)
    for o in orders:
        if o.action in POPULATION_LOADS and o.action is not Action.LOAD_ROBOTS:
            crowd[fleets[o.subject].world].add(o.player)
    shared = {fleets[o.subject].world for o in orders if o.action in (Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS)
              and len(crowd[fleets[o.subject].world]) > 1}

    def faithful(o):
        world = worlds[fleets[o.subject].world]
        return world.id not in robotized and (
            world.id in shared or bool(sum(_faiths_present(world.id, converts, contested).values())))

    plain, missionary = [], []
    for o in orders:
        if o.action is Action.LOAD_POPULATION and not faithful(o):
            plain.append(o)
        elif o.action in (Action.LOAD_POPULATION, Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS):
            missionary.append(o)
    others = Counter(aboard)
    others.update(robots)
    _load_populations(tuple(plain), worlds, fleets, players, cargo, owners, robotized, outcome, events,
                      grants=grants, allocate=allocate, robots=dict(others), mines=True)  # NBL-D348
    _load_missionary_cargo(tuple(missionary), worlds, fleets, players, cargo, aboard, owners, converts, contested,
                           outcome, events, robots=robots, robotized=robotized, mines=True, grants=grants,
                           allocate=allocate)
    people = Counter(cargo)
    people.update(aboard)
    _load_robots(orders, worlds, fleets, players, dict(people), robots, owners, robotized, outcome, events,
                 mines=True, grants=grants, allocate=allocate)


def _unload_complete_cargo(orders, worlds, fleets, cargo, aboard, robots, robotized, incoming, arriving, robots_in,
                           robot_sender, landings, forces, outcome, events, grants) -> None:
    """Lot S1 (NBL-D280), poids 5 de `complet/1` : chaque déchargement suit la règle de sa chaîne.

    « D x C » et « D x P » suivent C5 (son propre monde, NBL-D131, déchargeur déclaré ou monde vide, NBL-D396) ;
    « D x N » suit C1 à C4 (propriétaire, déchargeur déclaré, monde vide pris, NBL-D110, NBL-D121, NBL-D126) ;
    « D x R » suit R8 (NBL-D138). Des humains déchargés sur un monde robotisé combattent les robots avec les émigrés
    (`_humans_on_robots`, NBL-D236, NBL-D401).
    """
    faith = tuple(o for o in orders if o.action in (Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS))
    _unload_missionary_cargo(faith, worlds, fleets, cargo, aboard, incoming, arriving, outcome, events, mines=True,
                             grants=grants, robotized=robotized)
    _unload_populations(orders, worlds, fleets, cargo, robotized, incoming, outcome, events, grants, capture=True,
                        mines=True)
    _unload_robots(orders, worlds, fleets, robots, robots_in, robot_sender, landings, outcome, events, grants, forces,
                   mines=True)


def resolve_turn(state: Snapshot, batch: FrozenOrders, source: DrawSource) -> Resolution:
    """Résout un tour, ou lève sans résultat partiel.

    La partie appelle `fallback.resolve_turn`, qui rend sans effet, dans `complet/1`, un ordre non prévu (NBL-D339)."""
    players, worlds, fleets = _check_snapshot(state)
    orders = _ordered_batch(state, batch, players)
    # Lot M2 : {monde: (Foi, convertis)}. Les autres populations sont non converties.
    converts = (check_converts(state.converts, players, worlds, **_converts_exceptions(state.profile))
                if missionary_converts_supported(state.profile) else None)
    # Lot R3 : mondes robotisés de l'ouverture. Aucun ordre du profil n'en crée ni n'en retire :
    # ni attaque, ni émigration de robots (R5, R6), ni capture (NBL-D76). Lot R4 : la construction et
    # la transformation changent leurs robots, jamais l'ensemble (NBL-D77, NBL-D80).
    robots = check_robots(state.robots, worlds, mines=complete_supported(state.profile)) if robotron_robots_supported(state.profile) else None
    robotized = robots or frozenset()
    # Lot R7 : flottes porteuses de bombe et mondes bombés à l'ouverture (`check_bombs` au contrôle d'instantané).
    bomb_enabled = robotron_bomb_supported(state.profile)
    carriers = set(state.bombs.fleets) if bomb_enabled else set()
    bombed_worlds = set(state.bombs.worlds) if bomb_enabled else set()
    bombs_dropped, industry_kills, human_losses = Counter(), Counter(), Counter()
    # Lot C1 : non-convertis transportés à l'ouverture (`check_population_cargo` au contrôle d'instantané),
    # et propriétaire de chaque flotte chargée, suivi à chaque phase avec la place (NBL-D113, NBL-D117).
    cargo_enabled = population_cargo_supported(state.profile)
    population_cargo = {e.fleet: e.count for e in state.population_cargo} if cargo_enabled else {}
    # Lot C5 (NBL-D130) : convertis à bord, de la Foi du propriétaire de la flotte (`check_convert_cargo`).
    convert_enabled = convert_cargo_supported(state.profile)
    aboard = {e.fleet: e.count for e in state.convert_cargo} if convert_enabled else {}
    # Lot R8 (NBL-D136) : robots à bord, du propriétaire de la flotte (`check_robot_cargo`).
    robot_enabled = robot_cargo_supported(state.profile)
    robot_cargo = {e.fleet: e.count for e in state.robot_cargo} if robot_enabled else {}
    cargo_owners = {ident: fleets[ident].owner for ident in (*population_cargo, *aboard, *robot_cargo)}

    def carried_people():
        # Lot C5 : non-convertis et convertis transportés, ensemble dans la place et la défense (§ VII.1.2 p. 37).
        # Lot R8 : robots aussi (« Les MP et les populations ont un encombrement de 1 », § V.3 p. 23).
        if not aboard and not robot_cargo:
            return population_cargo
        people = Counter(population_cargo)
        people.update(aboard)
        people.update(robot_cargo)
        return dict(people)

    def hand_over_cargo(phase):
        # NBL-D341 (PC24), dans `complet/1` : les populations à bord suivent la flotte piratée ou offerte. Une flotte ne
        # porte que des convertis de la Foi de son propriétaire : ceux d'un autre redeviennent non convertis. Ce qui
        # dépasse la place du preneur, une fois les MP perdus, est perdu au prorata, sans destruction comptée.
        for ident, count in sorted(carried_people().items()):
            fleet = fleets[ident]
            if not count or fleet.owner == cargo_owners[ident]:
                continue
            cargo_owners[ident] = fleet.owner
            lapsed = aboard.pop(ident, 0)
            if lapsed:
                population_cargo[ident] = population_cargo.get(ident, 0) + lapsed
                events.append(Event(phase, "convertis_a_bord_sans_foi", ident, fleet.owner, amount=lapsed))
            lost = max(0, fleet.cargo_mp + count - (fleet.vc + fleet.vt * players[fleet.owner].car))
            shares = _split_cargo_loss(lost, population_cargo.get(ident, 0), robot_cargo.get(ident, 0))
            for cargo, amount, kind in zip((population_cargo, robot_cargo), shares, ("populations", "robots")):
                if amount:
                    cargo[ident] -= amount
                    events.append(Event(phase, f"perte_{kind}_changement_proprietaire", ident, fleet.owner,
                                        amount=amount))

    martyrs = Counter()  # Lot C5 (NBL-D134) : 2 points par martyr, à sa Foi (R02 § VI.4 p. 29).
    # Lot C2 (NBL-D116) : populations transportées que chaque tireur détruit au poids 14.
    cargo_kills = Counter()
    # Lot M7 : registre du Jihad, même contrôle des déclarations qu'au dépôt (NBL-D62).
    jihad_enabled = missionary_jihad_supported(state.profile)
    ledger = state.jihad if jihad_enabled else None
    if jihad_enabled:
        conflicts = jihad_conflicts(orders, Action.DECLARE_JIHAD)
        if conflicts:
            raise InvalidTurn("declarations_de_jihad_multiples", conflicts)
        roles = {p.id: p.role for p in players.values()}
        for o in orders:
            if o.action is Action.DECLARE_JIHAD:
                refusal = declaration_refusal(ledger, roles, state.turn, o.player, o.target)
                if refusal is not None:
                    raise InvalidTurn(refusal)
    unloads = _plan_treasure_unloads(state, orders) if treasure_unload_supported(state.profile) else ()
    treasures = state.treasures
    phases, events, outcomes, draws = [], [], [], []
    construction_workers = Counter()
    builders = {}  # Constructeur des robots de chaque monde (NBL-D389).
    transformed, opening_robots = Counter(), robotized  # NBL-D444 : robots transformés au poids 3 ; mondes robotisés d'ouverture.
    built_robots = Counter()  # Lot R4 : robots construits au poids 3, comptés comme émigrés au poids 5.
    suppressed_ambushes = {}
    truces = set()  # NBL-D362 : auteurs de « Z », dont aucun vaisseau n'embusque ce tour.
    blockades = None
    # T09z-e : D08 et D09 sans la chaîne de profils de `mining_conventions_supported`.
    mine_conventions = mining_conventions_supported(state.profile) or explorer_meva_mines_supported(state.profile)
    # T09z-e : D13 sans la chaîne de `mining_workforce_supported`. NBL-D89 : à la mise au point,
    # aussi dans les profils du blocage industriel.
    local_mining_workforce = (mine_workforce_settlement_supported(state.profile)
                              # NBL-D106 (lot P5) : aussi hors blocage, dans `capture-ordinaire/1` et `fuite-directe/1`.
                              or mine_workforce_fallback_supported(state.profile))
    # NBL-D106 (lot P5) : D09 pour la prise d'une mine là où le profil ne la portait pas (la base refusait).
    capture_mines = mine_conventions or mine_capture_fallback_supported(state.profile)
    # NBL-D383 à NBL-D396 (`complet/1`) : règles du moteur original, relevées sur ses archives.
    original = complete_supported(state.profile)
    taken_mine = 0 if original else 1  # NBL-D386 : compteur d'une mine au tour de sa prise.
    # NBL-D106 (lot P5) : blocage IV.7 de `blocage-industriel/1` dans `capture-ordinaire/1` et `fuite-directe/1`.
    blockade_rules = _blockade_rules(state.profile)
    trade_markets = {}
    stocks_before_deliveries = None
    plunder_grants = mp_loading_grants = None
    # Lot « Alliances » (NBL-D171) : registre de l'ouverture, puis après le poids 1 ; `allied` en lit les paires.
    alliance_grants = state.alliance_grants
    # Lot C3 (NBL-D120) : droits « CP : j » et « DP : j » de l'ouverture, puis après le poids 1.
    rights_enabled = population_rights_supported(state.profile)
    population_grants = ((state.population_loading_grants, state.population_unloading_grants)
                         if rights_enabled else (None, None))

    # Un contenant doit rester stable à chaque phase, pas seulement au bilan.
    # Vérifier aussi les trajets et conversions avant simulation : plusieurs
    # étapes dans la même phase pourraient annuler leur effet visible.
    treasure_world_capture = treasure_world_capture_supported(state.profile)
    treasure_direct_move = treasure_direct_move_supported(state.profile)
    treasure_routes = treasure_route_supported(state.profile)
    treasure_black_holes = treasure_black_hole_supported(state.profile)
    treasure_depletion = treasure_fleet_depletion_supported(state.profile)
    attributable_carriers = set()
    # NBL-D338 : dans `complet/1`, un trésor suit toujours son support (monde ou flotte), quel que soit l'ordre ou
    # l'étape qui en change le propriétaire, l'orbite ou les coques ; aucun repère n'est tenu. Les profils antérieurs
    # gardent leurs repères, qui lèvent hors des cas qu'ils traitent.
    anchored_treasures = not complete_supported(state.profile)
    guarded_treasures = (treasures or ()) if anchored_treasures else ()
    treasure_holders = holder_fingerprints(guarded_treasures, worlds, fleets)
    treasure_fleets = {ident for (location, ident) in treasure_holders if location is TreasureLocation.FLEET}

    def supported_treasure_move(order):
        if not treasure_direct_move:
            return False
        origin = worlds[fleets[order.subject].world]
        if order.action is Action.ROUTE:
            # Laisser le validateur de trajet signaler les étapes inconnues
            # comme des liaisons invalides, y compris pour un porteur initial.
            return (treasure_routes and origin.kind == "ordinaire"
                    and all(worlds[step].kind == "ordinaire" for step in order.path if step in worlds))
        if order.action is not Action.MOVE:
            return False
        target = worlds.get(order.target)
        return (target is not None and origin.kind == "ordinaire"
                and (target.kind == "ordinaire" or treasure_black_holes and target.kind == "trou_noir")
                and target.id in origin.links)

    def advance_treasure_orbit(order, fleet, destination, *, ambush=None):
        key = (TreasureLocation.FLEET, fleet.id)
        anchor = treasure_holders.get(key)
        if anchor is None:
            return
        if (not supported_treasure_move(order) or anchor != (fleet.owner, fleet.world, fleet.vc, fleet.vt)
                or ambush is not None and not treasure_ambush_supported(state.profile)):
            raise UnsupportedScenario("contenant_de_tresor_non_statique")
        if ambush is not None:
            # Lot Q, bloc D (Q26, NBL-D247) : l'embuscade est un tir (§ VII.1.5 p. 40) ; comme pour la perte de
            # coques sous le feu (`accept_treasure_fleet_depletion`), les pièces restent à bord, sans place (D14), et
            # la flotte vidée, immobilisée au monde de l'embuscade (NBL-D167), devient une enveloppe attribuable.
            hulls = ambush.survivor
            if not (hulls.vc + hulls.vt):
                if not treasure_depletion:
                    raise UnsupportedScenario("contenant_de_tresor_non_statique")
                attributable_carriers.add(fleet.id)
            treasure_holders[key] = (anchor[0], destination, hulls.vc, hulls.vt)
            return
        # Le déplacement attesté ne change que l'orbite du support.
        treasure_holders[key] = (anchor[0], destination, *anchor[2:])

    def accept_treasure_black_hole(order, before, after, passage):
        key = (TreasureLocation.FLEET, before.id)
        anchor = treasure_holders.get(key)
        if anchor is None:
            return
        vc = before.vc - passage.vc_lost
        vt = before.vt - passage.vt_lost
        mp = min(before.cargo_mp, vc + vt * players[before.owner].car)
        destination = worlds.get(passage.exit)
        if (not treasure_black_holes or not supported_treasure_move(order)
                or anchor != (before.owner, before.world, before.vc, before.vt)
                or passage.fleet != before.id or passage.entrance != order.target
                or destination is None or destination.kind != "ordinaire"
                or not 0 <= vc <= before.vc or not 0 <= vt <= before.vt
                or passage.mp_lost != before.cargo_mp - mp
                or after != replace(before, world=passage.exit, vc=vc, vt=vt, cargo_mp=mp)):
            raise UnsupportedScenario("contenant_de_tresor_non_statique")
        # D14 conserve l'enveloppe et applique les règles d'attribution à la
        # sortie. Les trésors n'occupent aucune place, même sans coque.
        treasure_holders[key] = (before.owner, passage.exit, vc, vt)
        if not (vc or vt):
            attributable_carriers.add(before.id)

    if treasure_fleets:
        for order in orders:
            transfer = VESSEL_TRANSFERS.get(order.action)
            if ((order.action in MOVEMENTS and order.subject in treasure_fleets
                 and not supported_treasure_move(order))
                    or (transfer is not None and (
                        (not transfer.source_world and order.subject in treasure_fleets)
                        or (not transfer.destination_world and order.target in treasure_fleets)))):
                raise UnsupportedScenario("contenant_de_tresor_non_statique")

    def accept_treasure_world_capture(before, after):
        # La capture avance uniquement le repère du monde attribué.
        # Le poids 17 ne peut l'avancer de nouveau que si son profil le permet.
        key = (TreasureLocation.WORLD, before.id)
        if before.kind == "ordinaire" and before.population > 0 and treasure_holders.get(key) == (before.owner,):
            treasure_holders[key] = (after.owner,)

    def accept_treasure_fleet_depletion(before, after, damage):
        if not anchored_treasures or not (before.vc + before.vt) or after.vc + after.vt:
            return
        key = (TreasureLocation.FLEET, before.id)
        if (treasure_holders.get(key) != (before.owner, before.world, before.vc, before.vt)
                or (damage.vc_lost, damage.vt_lost, damage.cargo_lost)
                != (before.vc, before.vt, before.cargo_mp)
                or after != replace(before, vc=0, vt=0, cargo_mp=0)):
            raise UnsupportedScenario("contenant_de_tresor_non_statique")
        # Seule la disparition de toutes les coques, attestée par les tirs,
        # fait évoluer ici le repère ; la flotte et les pièces restent en orbite.
        treasure_holders[key] = (before.owner, before.world, 0, 0)
        attributable_carriers.add(before.id)

    def accept_treasure_envelope_attribution(before, after):
        if before.id not in attributable_carriers:
            return
        key = (TreasureLocation.FLEET, before.id)
        if (before.vc or before.vt or before.cargo_mp
                or treasure_holders.get(key) != (before.owner, before.world, 0, 0)
                or after != replace(before, owner=after.owner, peaceful=False)):
            raise UnsupportedScenario("contenant_de_tresor_non_statique")
        treasure_holders[key] = (after.owner, before.world, 0, 0)

    def accept_treasure_piracy(before, after):
        key = (TreasureLocation.FLEET, before.id)
        anchor = treasure_holders.get(key)
        if anchor is None:
            return
        pirate = players.get(after.owner)
        if (anchor != (before.owner, before.world, before.vc, before.vt)
                or pirate is None or pirate.role != "pirate" or pirate.id == before.owner
                or worlds[before.world].kind != "ordinaire"):
            raise UnsupportedScenario("contenant_de_tresor_non_statique")
        people = carried_people().get(before.id, 0) if complete_supported(state.profile) else 0
        mp = before.cargo_mp - ownership_cargo_overflow(before, pirate.car, people, shared=bool(people))
        if after != replace(before, owner=pirate.id, peaceful=False, cargo_mp=mp):
            raise UnsupportedScenario("contenant_de_tresor_non_statique")
        # R02 VI.2.2 : le Pirate prend le même support avec son contenu.
        # D19 ne déleste que les MP excédentaires, pas les pièces.
        treasure_holders[key] = (pirate.id, *anchor[1:])

    def frame(label):
        if cargo_owners:
            _follow_population_cargo(carried_people(), cargo_owners, fleets, players)
        if treasure_holders and holder_fingerprints(guarded_treasures, worlds, fleets) != treasure_holders:
            raise UnsupportedScenario("contenant_de_tresor_non_statique")
        if blockades is not None and label != "mise_au_point":
            try:
                if blockade_follow_supported(blockade_rules):
                    # NBL-D103 : le relevé suit chaque phase ; le budget du poids 1 reste engagé.
                    blockades.follow(worlds, fleets)
                else:
                    blockades.require_stable(worlds, fleets)
            except BlockadeOutsideSlice as error:
                raise UnsupportedScenario(str(error)) from error
        phases.append(PhaseFrame(label, tuple(worlds.values()), tuple(fleets.values())))

    def outcome(order, reason=None, *, loaded_mp=None):
        phase = CATALOGUE[order.action].phase
        if loaded_mp is None:
            outcomes.append(Outcome(order.id, order.player, phase, reason is None, reason))
        else:
            outcomes.append(MpLoadOutcome(order.id, order.player, phase, reason is None, loaded_mp, reason))

    def draw(key, bound):
        try:
            value = source(key, bound)
        except LookupError as exc:
            raise InvalidTurn(f"tirage_manquant:{key}") from exc
        if type(value) is not int or not 0 <= value < bound:
            raise InvalidTurn(f"tirage_hors_borne:{key}")
        draws.append(Draw(key, bound, value))
        return value

    def guard_blockade():
        # Avant NBL-D106 seulement : `capture-ordinaire/1` et `fuite-directe/1` relèvent désormais le blocage.
        if capture_supported(state.profile) and not blockade_supported(blockade_rules):
            try:
                guard_industrial_blockade(worlds, fleets)
            except CaptureOutsideSlice as error:
                raise UnsupportedScenario(str(error)) from error

    conversion_enabled = missionary_conversion_supported(state.profile)
    if population_supported(state.profile):
        _opening_population(state, worlds, draw, events, converts if conversion_enabled else None, robotized)
        if complete_supported(state.profile):  # NBL-D349 : une mine dont toute la population meurt devient neutre.
            _follow_mines(worlds, {ident: w.owner for ident, w in worlds.items()}, ())
            # NBL-D369 : un monde que sa surpopulation vide est neutre avant le poids 1, ses ordres sont sans effet.
            emptied = {w.id for w in state.worlds if w.owner is not None and worlds[w.id].owner is None}
            void = {o.id for o in orders if o.subject in emptied and o.action in OPENING_WORLD_ORDERS
                    and o.action is not Action.SUPPRESS_AMBUSH}  # NBL-D437 : « Z m » vaut sur tout monde.
            for o in orders:
                if o.id in void:
                    outcome(o, "possession_requise")
            orders = tuple(o for o in orders if o.id not in void)
        frame("initialisation")
    if capture_supported(state.profile):
        if plunder_declarations_supported(state.profile):
            plunder_grants, mp_loading_grants, alliance_grants = _resolve_directional_declarations(
                state, batch, orders, players, events, outcomes)
        if rights_enabled:
            population_grants = _resolve_population_declarations(state, orders, players, events, outcomes)
        conflicts = posture_conflicts(orders, POSTURES)
        if conflicts:
            raise InvalidTurn("postures_incompatibles", conflicts)
        for order in orders:
            if order.action is Action.SUPPRESS_AMBUSH:
                world = worlds.get(order.subject)
                if complete_supported(state.profile) and world is not None:
                    # NBL-D437 : l'ordre retient les seuls vaisseaux de son auteur, sur n'importe quel monde.
                    suppressed_ambushes[world.id] = suppressed_ambushes.get(world.id, frozenset()) | {order.player}
                    outcome(order)
                    events.append(Event("1", "annulation_embuscade", world.id, order.player))
                    continue
                if world is None or world.kind != "ordinaire" or world.owner != order.player:
                    raise InvalidTurn("annulation_embuscade_monde_non_possede")
                suppressed_ambushes[world.id] = order.player
                outcome(order)
                events.append(Event("1", "annulation_embuscade", world.id, order.player))
                continue
            if order.action is Action.SUPPRESS_AMBUSHES:
                # NBL-D362 (§ VII.1.5 p. 40, « Z ») : tous ses mondes, et ses flottes où qu'elles soient.
                truces.add(order.player)
                for world in worlds.values():
                    if complete_supported(state.profile):
                        break  # NBL-D437 : `truces` retient toutes ses forces, et elles seules.
                    if world.kind == "ordinaire" and world.owner == order.player:
                        suppressed_ambushes[world.id] = order.player
                outcome(order)
                events.append(Event("1", "annulation_embuscades", order.player, order.player))
                continue
            if order.action not in POSTURES:
                continue
            fleet = fleets.get(order.subject)
            if fleet is None or fleet.owner != order.player:
                raise InvalidTurn("posture_flotte_non_possedee")
            fleets[fleet.id] = replace(fleet, peaceful=POSTURES[order.action])
            outcome(order)
            events.append(Event("1", order.action.value, fleet.id, order.player))
        if jihad_enabled:
            # R02 § VIII.1 p. 46 : les déclarations « sont immédiatement actives » ;
            # la nouvelle annule la précédente (§ VI.4.1, NBL-D62).
            for order in orders:
                if order.action is Action.DECLARE_JIHAD:
                    ledger = declare(ledger, order.player, order.target, state.turn)
                    outcome(order)
                    events.append(Event("1", "declaration_jihad", order.player, order.player, order.target))
        if blockade_supported(blockade_rules):
            try:
                # NBL-D51 et NBL-D55 : le blocage d'une mine industrielle est relevé aussi.
                # Lot « Alliances » (NBL-D172) : le registre n'est passé que dans `alliances/1` (signature inchangée
                # ailleurs, y compris pour les doublures des mesures antérieures).
                blockades = (BlockadeWindow(worlds, fleets) if alliance_grants is None
                             else BlockadeWindow(worlds, fleets, alliances=frozenset(alliance_grants)))
            except BlockadeOutsideSlice as error:
                raise UnsupportedScenario(str(error)) from error
            for ident, capacity in blockades.budgets.items():
                if capacity.blocked:
                    events.append(Event("1", "blocage_industriel", ident, worlds[ident].owner,
                                        amount=capacity.blocked))
        frame("1")
    guard_blockade()
    # NBL-D160 (lot P7) : budget d'ouverture et ordre de saisie (rang dans le lot gelé, comme NBL-D40).
    opening = opening_budgets(state) if hidden_budget_supported(state.profile) else None
    positions = {o.id: rank for rank, o in enumerate(batch.orders)}
    if original:
        from ._order_fit import fit_orders

        budgets = {ident: weight_one_budget(state.profile, w, blockades.budgets.get(ident) if blockades is not None else None)
                   for ident, w in worlds.items()}
        orders, unfit = fit_orders(orders, worlds, fleets, players, converts, robotized, budgets, positions)  # NBL-D443
        for o in batch.orders:
            if o.id in unfit:
                outcome(o, unfit[o.id])
    expenses, refused = _check_orders(state, orders, players, worlds, fleets, blockades=blockades,
                                      opening=opening, positions=positions)
    if refused:
        # Les ordres refusés sont retirés du lot pour tout le tour ; le reste est contrôlé de nouveau, sans eux.
        for o in orders:
            if o.id in refused:
                outcome(o, refused[o.id])
        orders = tuple(o for o in orders if o.id not in refused)
        expenses, refused = _check_orders(state, orders, players, worlds, fleets, blockades=blockades,
                                          opening=opening, positions=positions)
        if refused:  # Défensif : le reste tient dans le budget du poids 1 par construction.
            raise InvalidTurn("budget_de_production_insuffisant")
    if cargo_enabled:
        people = carried_people()
        cargo_refusals = population_cargo_refusals(orders, {f.id: f.world for f in fleets.values()},
                                                   frozenset(i for i, n in people.items() if n), frozenset(carriers),
                                                   population_cargo_holds(fleets, players, people),
                                                   contention=not rights_enabled,
                                                   mixed=complete_supported(state.profile))
        if cargo_refusals:
            raise UnsupportedScenario(next(iter(cargo_refusals)))
    for o in orders:
        if o.action in EMIGRATIONS and robotized:
            # NBL-D76 : « E x N » ne part pas d'un monde robotisé (« E x R » est le lot R6) ; des humains
            # arrivés sur un monde robotisé s'entre-tueraient avec les robots (§ VI.5.1, lots R5 et R6).
            if o.subject in robotized:
                if robotron_emigration_supported(state.profile):
                    # Lot R6 (NBL-D90) : la population d'un monde robotisé n'est faite que de robots, qui
                    # émigrent par « E x R » ; « E x N » n'y trouve aucune population non convertie.
                    raise InvalidTurn("emigration_non_convertis_monde_robotise")
                raise UnsupportedScenario("emigration_de_robots_hors_tranche")
            if o.target in robotized and not robotron_emigration_supported(state.profile):
                # Lot Q, bloc C (Q16, NBL-D223, NBL-D236) : depuis R6, les humains arrivés affrontent les robots
                # du monde au poids 5 (`_humans_on_robots`) ; avant R6 (R3 à R5), la levée demeure.
                raise UnsupportedScenario("emigration_vers_monde_robotise_hors_tranche")

    # Poids 2 : le vaisseau est consommé avant les constructions, sans mouvement.
    if probe_supported(state.profile):
        losses = Counter()
        trim = probe_surplus_supported(state.profile)
        for order in orders:
            if order.action is Action.PROBE_VC:
                fleet = fleets[order.subject]
                vc = fleet.vc - 1
                cargo = fleet.cargo_mp
                if trim and not complete_supported(state.profile):
                    # D10 : utiliser le CAR du poids 2, avant toute recherche.
                    cargo = min(cargo, vc + fleet.vt * players[order.player].car)
                    losses[fleet.id] += fleet.cargo_mp - cargo
                fleets[fleet.id] = replace(fleet, vc=vc, cargo_mp=cargo)
                outcome(order)
                events.append(Event("2", "sondage_vc", fleet.id, order.player, order.target, 1))
            elif order.action in WORLD_PROBES:
                world = worlds[order.subject]
                ship = WORLD_PROBES[order.action]
                worlds[world.id] = replace(world, **{ship: getattr(world, ship) - 1})
                outcome(order)
                events.append(Event("2", f"sondage_{ship}", world.id, order.player, order.target, 1))
        if complete_supported(state.profile):  # NBL-D376 : tous les sondages partis, MP puis cargaison vivante.
            for fleet_id in sorted({o.subject for o in orders if o.action is Action.PROBE_VC}):
                _trim_cargo("2", fleet_id, fleets, players[fleets[fleet_id].owner].car, events,
                            (population_cargo, aboard, robot_cargo), "sondage")
        for fleet_id, amount in sorted(losses.items()):
            if amount:
                events.append(Event("2", "perte_mp_sondage", fleet_id, fleets[fleet_id].owner, amount=amount))
        frame("2")

    # Poids 3 : le budget commun a déjà été contrôlé sur l'état de départ.
    # Construction et recherche dépensent des UP sans retirer de population.
    if construction_supported(state.profile):
        if research_supported(state.profile):
            try:
                players.update(advance_research(
                    players, ((o.player, ALL_RESEARCH_ACTIONS[o.action], o.amount)
                              for o in orders if o.action in ALL_RESEARCH_ACTIONS),
                    with_ali_intelligence=ali_intelligence_supported(state.profile),
                ))
            except ResearchOutsideSlice as error:
                raise UnsupportedScenario(str(error)) from error
            # Le parcours a été vérifié avant la recherche, mais pas son DEP.
            if any(o.action is Action.ROUTE and len(o.path) > players[o.player].dep for o in orders):
                raise InvalidTurn("dep_insuffisant")
        for order in orders:
            if (order.action not in BUILD_ACTIONS and order.action not in ALL_RESEARCH_ACTIONS
                    and order.action is not Action.SPY):
                continue
            world = worlds[order.subject]
            world = replace(world, mp=world.mp - order.amount)
            construction_workers[world.id] += order.amount
            if order.action in FLEET_BUILD_TYPES:
                field = FLEET_BUILD_TYPES[order.action]
                fleet = fleets[order.target]
                fleets[fleet.id] = replace(fleet, **{field: getattr(fleet, field) + order.amount})
                event = f"construction_{field}"
            elif order.action in ALL_RESEARCH_ACTIONS:
                event = f"recherche_{ALL_RESEARCH_ACTIONS[order.action].value.lower()}"
            elif order.action is Action.SPY:
                event = "espionnage"
            else:
                field = WORLD_BUILD_TYPES[order.action]
                world = replace(world, **{field: getattr(world, field) + order.amount})
                event = f"construction_{field}"
            worlds[world.id] = world
            outcome(order)
            events.append(Event("3", event, world.id, order.player, order.target, order.amount))
        for order in orders:
            # Lot R4 (R02 § VI.5.1 p. 32) : 1 UP par robot construit ; x robots donnent x/2 VC, VI ou VP.
            if order.action is Action.BUILD_ROBOTS:
                world = worlds[order.subject]
                worlds[world.id] = replace(world, mp=world.mp - order.amount)
                construction_workers[world.id] += order.amount
                built_robots[world.id] += order.amount
                builders[world.id] = order.player
            elif order.action in ROBOT_TRANSFORMS and order.action is not Action.ROBOTS_TO_INDUSTRY:
                transformed[order.subject] += order.amount
                field, divisor = ROBOT_TRANSFORMS[order.action]
                world = worlds[order.subject]
                made = order.amount // divisor
                if order.action is Action.ROBOTS_TO_VC:
                    fleet = fleets[order.target]
                    fleets[fleet.id] = replace(fleet, vc=fleet.vc + made)
                    world = replace(world, population=world.population - order.amount)
                else:
                    world = replace(world, population=world.population - order.amount,
                                    **{field: getattr(world, field) + made})
                worlds[world.id] = world
            else:
                continue
            outcome(order)
            events.append(Event("3", order.action.value, order.subject, order.player, order.target, order.amount))
        frame("3")

    if population_supported(state.profile):
        for order in orders:
            if order.action is not Action.RAISE_POPULATION_CAP:
                continue
            world = worlds[order.subject]
            plan = plan_capacity(world.cap, order.amount)
            worlds[world.id] = replace(world, cap=plan.new_cap, mp=world.mp - plan.production_units)
            construction_workers[world.id] += plan.production_units
            outcome(order)
            events.append(Event("4", order.action.value, world.id, order.player, amount=order.amount))
        frame("4")

    owners_before_five = {ident: w.owner for ident, w in worlds.items()}
    # Poids 5 : réserver tous les départs puis agréger les apports par joueur.
    incoming = defaultdict(Counter)
    # Lot M4 : part non convertie et part convertie de chaque départ (NBL-D53).
    # La Foi des convertis est réputée avoir émigré (R02 § IV.2 p. 15).
    emigration_enabled = missionary_emigration_supported(state.profile)
    splits = _emigration_splits(orders, worlds, converts, down=original) if emigration_enabled else {}
    arriving = defaultdict(Counter)
    departed = Counter()
    robots_in, robot_sender = Counter(), {}  # Lot R6 : robots émigrés vers chaque monde, et leur propriétaire.
    robot_forces = defaultdict(Counter)  # Lot J (NBL-D203) : robots arrivés par monde et par joueur.
    robot_meetings = frozenset()  # Lot J (NBL-D204) : mondes neutres où arrivent des robots et des populations.
    robot_landings = set()  # Lot R8 : mondes où des robots sont déchargés.
    for o in orders:
        if o.action is Action.EMIGRATE_ROBOTS:
            # R02 § VIII.1 p. 46 : « Les robots appartiennent au propriétaire du monde d'où il vient ».
            robots_in[o.target] += o.amount
            robot_sender[o.target] = o.player
            robot_forces[o.target][o.player] += o.amount
            events.append(Event("5", "emigration_robots", o.subject, o.player, o.target, o.amount))
            outcome(o)
            continue
        if o.action not in EMIGRATIONS:
            continue
        nonconverted, converted = splits.get(o.id, (o.amount, 0))
        faith = converts[o.subject][0] if converted else None
        departed[o.subject] += converted
        if worlds[o.target].kind == "trou_noir":
            # R02 IV.2 p.15 : aucun arrivant, ni ici ni sur un autre monde.
            # La trace interne n'est pas une arrivée utilisable pour la projection.
            events.append(Event("5", "emigration_perdue", o.subject, o.player, o.target, o.amount))
        else:
            if nonconverted:
                incoming[o.target][o.player] += nonconverted
            if converted:
                incoming[o.target][faith] += converted
                arriving[o.target][faith] += converted
            events.append(Event("5", "emigration", o.subject, o.player, o.target, o.amount))
            if converted:
                events.append(Event("5", "emigration_convertis", o.subject, faith, o.target, converted))
        outcome(o)
    for subject, count in sorted(departed.items()):
        if count:
            faith, present = converts[subject]
            if present > count:
                converts[subject] = (faith, present - count)
            else:
                del converts[subject]
    if converts and not emigration_enabled:
        for subject, cost in sorted(expenses.items()):
            # NBL-D46 : l'ordre raccordé est « E x N » et n'emmène que des
            # non-convertis. E x C / E x P attendent le lot M4. Déjà refusé au dépôt.
            if subject in converts and cost > worlds[subject].population - converts[subject][1]:
                raise UnsupportedScenario("emigration_de_convertis_hors_tranche")
    for subject, cost in expenses.items():
        w = worlds[subject]
        worlds[subject] = replace(w, population=w.population - cost, mp=w.mp - cost)
    if complete_supported(state.profile):
        # Lot S1 (NBL-D280) : dans `complet/1`, les trois cargaisons se déchargent chacune par sa règle, au lieu de la
        # seule règle du Missionnaire (qui prenait « D x R » pour « D x P ») : convertis et « D x P » (C5), puis
        # non-convertis avec les déclarations et la prise d'un monde vide (C1 à C4), puis robots (R8).
        _unload_complete_cargo(orders, worlds, fleets, population_cargo, aboard, robot_cargo, robotized, incoming,
                               arriving, robots_in, robot_sender, robot_landings, robot_forces, outcome, events,
                               frozenset(population_grants[1]))
    elif convert_enabled:
        # Lot C5 : non-convertis et convertis déchargés sur son propre monde (NBL-D131).
        _unload_missionary_cargo(orders, worlds, fleets, population_cargo, aboard, incoming, arriving, outcome, events)
    elif cargo_enabled:
        capture_enabled = population_capture_supported(state.profile)
        landed = _unload_populations(orders, worlds, fleets, population_cargo, robotized, incoming, outcome, events,
                                     frozenset(population_grants[1]) if rights_enabled else None,
                                     capture=capture_enabled)
        if robot_enabled:
            # Lot R8 (NBL-D138) : robots déchargés, comptés comme des robots émigrés de l'auteur.
            _unload_robots(orders, worlds, fleets, robot_cargo, robots_in, robot_sender, robot_landings, outcome,
                           events, frozenset(population_grants[1]), robot_forces)
    if set(robots_in) & set(incoming):
        # NBL-D140 : humains (émigrés ou déchargés) et robots arrivant sur un même monde, conflit de NBL-D93 et
        # NBL-D128 (non-convertis déchargés « comptées comme des populations émigrées », § VIII.1 p. 46) ; résolu sur
        # un monde neutre par le lot J (NBL-D204), levé ailleurs.
        human_senders = None
        if complete_supported(state.profile):
            # NBL-D334 : convertis arrivés avec les robots d'autres joueurs (NBL-D235).
            human_senders = defaultdict(set)
            for o in orders:
                if o.action in EMIGRATIONS:
                    human_senders[o.target].add(o.player)
            for e in events:
                if e.phase == "5" and e.kind in ("dechargement_populations", "dechargement_convertis"):
                    human_senders[e.target].add(e.player)
        robot_meetings = _robot_meetings(robots_in, robot_forces, incoming, arriving, worlds, robotized,
                                         *(() if human_senders is None else (human_senders,)))
    # Lot Q, bloc C (Q14, NBL-D234) : mondes neutres et sans robots avant les arrivées (règles du lot J).
    robot_neutral = frozenset(i for i in robots_in if worlds[i].owner is None and i not in robotized)
    captured = set()
    humans_on_robots = {}  # Lot Q, bloc C (Q16, NBL-D236) : humains arrivés sur un monde robotisé.
    for target, by_player in sorted(incoming.items()):
        w = worlds[target]
        if target in robotized:
            # `resolve` ne laisse passer que les profils de l'émigration de robots (R6 et suivants) ; le monde,
            # robotisé, a un propriétaire (`monde_robotise_neutre_hors_tranche`) : aucune capture par émigration.
            humans_on_robots[target] = sum(by_player.values())
            continue
        population = w.population + sum(by_player.values())
        if population > w.cap:
            # NBL-D461 (`complet/1`, code d'origine) : l'émigration ne connaît pas de limite d'arrivée.
            if not population_supported(state.profile) or (population - w.cap > MAX_ARRIVAL_EXCESS
                                                           and not complete_supported(state.profile)):
                raise UnsupportedScenario("surpopulation_a_l_arrivee")
            if w.mining_capacity and not complete_supported(state.profile):  # NBL-D349
                raise UnsupportedScenario("surpopulation_et_mine_hors_tranche")
        largest = max(by_player.values())
        leaders = [p for p, n in by_player.items() if n == largest]
        owner = w.owner
        if owner is None and len(leaders) == 1:
            if mining_supported(state.profile) and not capture_mines and w.mining_capacity:
                raise UnsupportedScenario("compteur_capture_miniere_hors_tranche")
            owner = leaders[0]
            captured.add(w.id)
            events.append(Event("5", "capture_emigration", w.id, owner))
        changed = replace(w, owner=owner, population=population)
        worlds[target] = (_start_mine_possession(changed, taken_mine)
                          if capture_mines and w.mining_capacity and owner != w.owner else changed)
    # Lot M4 : les convertis arrivés rejoignent ceux de leur Foi. Plusieurs Foi
    # présentes attendent le conflit de l'étape « Conversion » (NBL-D54), sauf dans `complet/1` (NBL-D474).
    contested = {}

    def robots_lose(ident) -> bool:
        """Dans l'original, les Foi se départagent avant de compter les morts si les humains l'emportent, sinon jamais."""
        humans, robots = worlds[ident].population, robots_in[ident] + built_robots[ident]
        if ident in robotized:
            humans, robots = humans_on_robots[ident], robots + humans
        return 4 * robots < humans

    for target, faiths in sorted(arriving.items()):
        present = Counter(faiths)
        if target in converts:
            faith, count = converts.pop(target)
            present[faith] += count
        if len(present) == 1:
            converts[target] = next(iter(present.items()))
        elif complete_supported(state.profile) and robots_lose(target):
            converts[target] = _settle_arrival(state, target, present, events, draw)
        else:
            contested[target] = present
    faith_deaths = complete_supported(state.profile) and converts is not None  # NBL-D334
    emigration_kills, landing_kills = Counter(), Counter()
    arriving_built = Counter(built_robots)  # Lot Q, bloc C : robots construits pas encore arrivés.
    before_robots = before_kills = len(events)
    exposed = {ident: humans_on_robots.get(ident, 0) if ident in robotized else w.population for ident, w in worlds.items()}
    garrisons = {ident: Counter({worlds[ident].owner: worlds[ident].population + built_robots[ident]}) for ident in robotized}
    for target, humans in sorted(humans_on_robots.items()):
        robotized = _humans_on_robots(target, humans, worlds, robotized, events, emigration_kills, arriving_built,
                                      population_supported(state.profile), mines=complete_supported(state.profile))
        robots = robotized
    if faith_deaths:
        _apply_faith_deaths(events, before_robots, humans_on_robots, converts, contested, jihad_targets(ledger), martyrs)
    home_built = frozenset()
    if complete_supported(state.profile):
        # NBL-D389 : des robots construits sur son monde humain l'attaquent, comme des robots déchargés (NBL-D138).
        home_built = frozenset(set(arriving_built) - set(robotized) - set(robots_in))  # NBL-D397 : arrondi inférieur.
        for ident in sorted(set(arriving_built) - set(robotized)):
            count, builder = arriving_built.pop(ident), builders[ident]
            robots_in[ident] += count
            robot_forces[ident][builder] += count
            robot_sender[ident] = builder
    if robots_in:
        before_robots = len(events)
        humans_here = {ident: worlds[ident].population for ident in robots_in if ident not in robotized}
        robotized = _resolve_robot_emigrations(robots_in, robot_sender, worlds, robotized, captured, events,
                                               emigration_kills, frozenset(robot_landings), landing_kills,
                                               robot_forces, robot_meetings, robot_neutral, arriving_built,
                                               assault=complete_supported(state.profile), home_built=home_built)
        robots = robotized
        if faith_deaths:
            _apply_faith_deaths(events, before_robots, humans_here, converts, contested, jihad_targets(ledger), martyrs)
    if complete_supported(state.profile):
        for target in sorted(contested):  # Des humains restent après une victoire des robots : NBL-D474 vaut aussi pour eux.
            converts[target] = _settle_arrival(state, target, contested[target], events, draw)
        contested.clear()
        _credit_arrival_kills(events, before_kills, exposed, garrisons, robot_forces, home_built)
    for ident, count in sorted(arriving_built.items()):
        # R02 § VIII.1 p. 46 : « Les robots qui ont été construits en 3. sont également comptés comme
        # étant émigrés » ; sur un monde robotisé du constructeur, ils s'ajoutent à ses robots, sans
        # plafond (NBL-D76) ni conflit (NBL-D77).
        world = worlds[ident]
        worlds[ident] = replace(world, population=world.population + count)
        events.append(Event("5", "arrivee_robots_construits", ident, world.owner, amount=count))
    if complete_supported(state.profile):
        # NBL-D351 : « Un monde sans population est toujours neutre » (R02 § VII.4 p. 44), y compris vidé par son
        # propriétaire. NBL-D348 : compteurs des mines.
        for ident, w in worlds.items():
            if w.owner is not None and not w.population:
                worlds[ident] = replace(w, owner=None)
                robotized = frozenset(robotized) - {ident}
                events.append(Event("5", "monde_vide_apres_emigration", ident, w.owner))
        robots = robotized
        _follow_mines(worlds, owners_before_five, captured)
    if any(w.owner is not None and w.population == 0 for w in worlds.values()):
        raise UnsupportedScenario("monde_vide_apres_emigration")
    # NBL-D444 (`complet/1`) : qui a travaillé peut partir ensuite ; les autres restent libres pour l'extraction. Des robots
    # qui viennent de prendre un monde humain n'extraient pas ce tour.
    for ident in home_built - set(robotized):
        transformed[ident] += humans_here[ident] - worlds[ident].population  # Les morts ont pu travailler avant.
    # Ceux qui ont construit les robots d'un monde qu'ils vident restent comptés libres, sauf les constructeurs.
    crews = {ident: humans_here[ident] + built_robots[ident] if ident in home_built and ident in robotized
             else 0 if ident in robots_in and ident in robotized and ident not in opening_robots
             else w.population + transformed[ident] for ident, w in worlds.items()} if original else {}
    frame("5")
    guard_blockade()

    if industry_supported(state.profile):
        _apply_industries(orders, worlds, players, construction_workers, outcome, events, conversion=False)
        # NBL-D154 : des robots déchargés par un autre joueur (« D x R », poids 5) peuvent en laisser moins que
        # n'en demandent les « T x R I » du monde. L'ordre devenu impossible ne s'exécute pas (motif, sans effet) ;
        # sinon la résolution levait ou passait par une population nulle ou négative (résultat invalide ; profils jamais
        # ouverts en partie réelle, modifiés sur place comme pour NBL-D114). Un monde qui garde assez de robots est inchangé.
        late_robots = Counter()
        for order in orders:
            if order.action is Action.ROBOTS_TO_INDUSTRY:
                late_robots[order.subject] += order.amount
        # NBL-D351 : dans `complet/1`, transformer tous ses robots est permis ; le monde vidé devient neutre.
        # NBL-D443 : il n'y transforme que ceux qui restent, par douzaines, dans l'ordre de saisie.
        short = {ident for ident, amount in late_robots.items()
                 if amount > worlds[ident].population - 1} if not original else frozenset()
        for order in orders:
            if original and order.action is Action.ROBOTS_TO_INDUSTRY and order.subject in robots:
                order = replace(order, amount=min(order.amount, worlds[order.subject].population // 12 * 12))
            if order.action is Action.ROBOTS_TO_INDUSTRY and (
                    order.subject in short or order.subject not in robots or not order.amount):
                # Lot Q, bloc C (Q16, NBL-D236) : aussi un monde qui n'est plus robotisé au poids 6 (humains arrivés
                # vainqueurs de ses robots, ou monde vidé) ; il n'a plus de robots à transformer.
                outcome(order, "robots_insuffisants_au_poids_6")
            elif order.action is Action.ROBOTS_TO_INDUSTRY and worlds[order.subject].owner != order.player:
                # Lot Q (NBL-D221) : le monde a changé de propriétaire au poids 5 (« D x R » d'autrui) mais garde assez
                # de robots. Les robots sont ceux du nouveau propriétaire : la transformation de l'ancien ne
                # s'exécute pas (motif existant `possession_requise`, sans évènement ni industrie).
                outcome(order, "possession_requise")
            elif order.action is Action.ROBOTS_TO_INDUSTRY:
                # Lot R4 (R02 § VI.5.1 p. 32, § VIII.1) : x robots donnent x/12 industries au poids 6.
                world = worlds[order.subject]
                worlds[world.id] = replace(world, population=world.population - order.amount,
                                           industries=world.industries + order.amount // 12)
                outcome(order)
                events.append(Event("6", order.action.value, world.id, order.player, amount=order.amount))
                if not worlds[world.id].population:
                    worlds[world.id] = replace(worlds[world.id], owner=None)
                    robotized = frozenset(robotized) - {world.id}
                    robots = robotized
                    events.append(Event("6", "monde_vide_apres_transformation", world.id, order.player))
        if complete_supported(state.profile):
            _follow_mines(worlds, {ident: w.owner for ident, w in worlds.items()}, ())
        frame("6")
        _apply_industries(orders, worlds, players, construction_workers, outcome, events, conversion=True,
                          owned=complete_supported(state.profile))
        frame("7")

    if logistics_supported(state.profile):
        if merchant_reload_supported(state.profile):
            stocks_before_deliveries = {ident: world.mp for ident, world in worlds.items()}
        _apply_mp_orders(orders, Action.UNLOAD_MP, worlds, fleets, players, outcome, events,
                         partial=complete_supported(state.profile))
        if merchant_trade_supported(state.profile):
            trade_markets = worlds.copy()
        frame("8")

    deconversion_enabled = missionary_deconversion_supported(state.profile)
    if deconversion_enabled:
        # Lot M5 : « Déchargement des PC » puis « Résolution des déchargements de PC »,
        # après les MP du poids 8 et avant les trésors du poids 10 (R02 § VIII.1 p. 46).
        _apply_deconversion(state, orders, worlds, fleets, converts, contested, outcome, events, draw)
        frame("9")

    if treasure_unload_supported(state.profile):
        if unloads:
            placed_pieces = {piece.id: piece for _, piece in unloads}
            treasures = tuple(placed_pieces.get(piece.id, piece) for piece in treasures)
            # Garder sous contrôle les flottes porteuses à l'ouverture,
            # y compris après leur dernier déchargement.
            guarded_treasures += tuple(placed_pieces.values())
            for order, piece in unloads:
                if anchored_treasures:
                    treasure_holders.setdefault((TreasureLocation.WORLD, piece.holder), (worlds[piece.holder].owner,))
                outcome(order)
                events.append(Event("10", "dechargement_tresor", piece.id, order.player, piece.holder))
        frame("10")

    # Poids 11 : les apports de cette phase ne sont jamais une source de retraits.
    if world_transfers_supported(state.profile):
        worlds, fleets = _ordinary_weight_eleven(orders, worlds, fleets, players, outcome, events,
                                                 accept_neutral=complete_supported(state.profile),
                                                 living=(population_cargo, aboard, robot_cargo)
                                                 if complete_supported(state.profile) else None)
    else:
        _legacy_weight_eleven(orders, worlds, fleets, outcome, events,
                              transfer_fleets=transfer_supported(state.profile))
    frame("11")

    if treasure_transfer_supported(state.profile):
        roles = {p.id: p.role for p in players.values()} if complete_supported(state.profile) else None  # NBL-D358
        loads = plan_treasure_loads(treasures, worlds, fleets, orders, roles)
        reserved = ({order.id for order, piece in plan_treasure_loads(treasures, worlds, fleets, orders)
                     if piece is not None} if roles is not None else ())
        loaded_pieces = {piece.id: piece for _, piece in loads if piece is not None}
        if loaded_pieces:
            receivers = {piece.holder for piece in loaded_pieces.values()}
            # Un aller-retour peut laisser une empreinte finale identique.
            if anchored_treasures and any(order.action in MOVEMENTS and order.subject in receivers
                   and not supported_treasure_move(order) for order in orders):
                raise UnsupportedScenario("contenant_de_tresor_non_statique")
            treasures = tuple(loaded_pieces.get(piece.id, piece) for piece in treasures)
            new_supports = tuple(loaded_pieces.values())
            guarded_treasures += new_supports
            if anchored_treasures:
                for key, value in holder_fingerprints(new_supports, worlds, fleets).items():
                    treasure_holders.setdefault(key, value)
        for order, piece in loads:
            if piece is None:
                outcome(order, "transfert_reserve_aux_antiquaires" if order.id in reserved
                        else "tresor_a_charger_indisponible")
            else:
                outcome(order)
                events.append(Event("12", "chargement_tresor", piece.id, order.player, piece.holder))
        frame("12")

    exploration = state.exploration
    meva_points = None
    if explorer_meva_supported(state.profile):
        exploration, meva_points = _weight_twelve_meva(state, orders, positions, worlds, fleets, players,
                                                       outcome, events, draw,
                                                       (population_cargo, aboard, robot_cargo)
                                                       if complete_supported(state.profile) else None)
        frame("12")

    if logistics_supported(state.profile):
        allocate = None
        if mp_contention_supported(state.profile):
            from .score_split import SplitContext, split_points

            def allocate(reason, world, stock, demands):
                return dict(split_points(SplitContext(state.game, state.turn, "13", reason, world),
                                         stock, demands, draw).points)

        def population_allocate(reason, world, stock, demands):
            # Lot C3 (NBL-D122) : prorata aux plus forts restes de NBL-D05, tirage pour un reste à égalité.
            from .score_split import SplitContext, split_points
            return dict(split_points(SplitContext(state.game, state.turn, "13", reason, world),
                                     stock, demands, draw).points)

        _apply_mp_orders(orders, Action.LOAD_MP, worlds, fleets, players, outcome, events,
                         loading_grants=None if mp_loading_grants is None else frozenset(mp_loading_grants), partial=original,
                         allocate=allocate, report_loads=mp_load_report_supported(state.profile),
                         occupied=carried_people() if cargo_enabled else None)
        if complete_supported(state.profile):
            # Lot S1 (NBL-D280) : dans `complet/1`, « Populations (N, C, R) » chacune par sa règle (voir
            # `_load_complete_cargo`), au lieu de la seule règle du Missionnaire.
            _load_complete_cargo(orders, worlds, fleets, players, population_cargo, aboard, robot_cargo, cargo_owners,
                                 converts, contested, robotized, outcome, events,
                                 frozenset(population_grants[0]), population_allocate)
        elif convert_enabled:
            # Lot C5 : « Populations (N, C, R) » après les MP (§ VIII.1 p. 47, NBL-D131, NBL-D132).
            _load_missionary_cargo(orders, worlds, fleets, players, population_cargo, aboard, cargo_owners, converts,
                                   contested, outcome, events)
        elif cargo_enabled:
            # R02 § VIII.1 p. 47 : « Matières premières (MP) », puis « Populations (N, C, R) » (NBL-D109).
            _load_populations(orders, worlds, fleets, players, population_cargo, cargo_owners, robotized,
                              outcome, events, grants=frozenset(population_grants[0]) if rights_enabled else None,
                              allocate=population_allocate if rights_enabled else None,
                              robots=robot_cargo if robot_enabled else None)
            if robot_enabled:
                # Lot R8 : « Populations (N, C, R) », les robots après les non-convertis (NBL-D137).
                _load_robots(orders, worlds, fleets, players, population_cargo, robot_cargo, cargo_owners,
                             robotized, outcome, events)
        frame("13")

    combatants = with_neutral(players) if complete_supported(state.profile) else players  # NBL-D347
    # Au poids 14 les tirs sur protections sont appliqués en premier.
    protection_orders = tuple(o for o in orders if o.action is Action.FIRE_PROTECTIONS)
    fires = None
    if complete_supported(state.profile):
        # NBL-D359, NBL-D360 : tirs des VI et des VP, tirs conditionnels sur un monde.
        fires = plan_fires(orders, worlds, fleets, {ident: tuple(sorted(_faiths_present(ident, converts, contested)))
                                                    for ident in {*converts, *contested}},
                           _allies_by_declarant(alliance_grants))
        protection_orders = fires.protections
        for o, reason in fires.refused:
            outcome(o, reason)
    try:
        protections = plan_protection_shots(protection_orders, worlds, fleets, combatants,
                                            # NBL-D163 : D12 là où le profil refuse la répartition mixte.
                                            mixed=(mixed_protection_fire_supported(state.profile)
                                                   or combat_fallback_supported(state.profile)),
                                            jihads=jihad_targets(ledger),
                                            # NBL-D168 : D11 et D12 là où le profil refuse plusieurs tireurs.
                                            concentrated=combat_fallback_supported(state.profile),
                                            # Lot Q, bloc D (Q23, NBL-D248) : tir sur des protections absentes.
                                            idle=True)
    except ProtectionOutsideSlice as error:
        raise UnsupportedScenario(str(error)) from error
    targeted_worlds = {shot.world for shot in protections if shot.idle is None}
    # NBL-D166 : là où le profil refusait, la traversée lit l'état d'après les tirs sur les protections (§ VIII.1 :
    # dégâts, phase 1 les protections, puis « Résolution des déplacements », embuscades comprises).
    if targeted_worlds and not combat_fallback_supported(state.profile) and any(
        o.action is Action.ROUTE and fleets[o.subject].vc + fleets[o.subject].vt
        and any(step in targeted_worlds for step in o.path[:-1]) for o in orders
    ):
        raise UnsupportedScenario("traversee_monde_vise_hors_tranche")
    # Lot M6 (R02 § VI.4 p. 29, NBL-D59) : vaisseaux détruits par chaque tireur,
    # (joueur, flotte tireuse, joueur visé, flotte ou monde visé, nombre, monde du tir),
    # décomptés aux points. Le monde du tir sert à la corruption de M7 (NBL-D64) : il est
    # porté par chaque destruction, jamais deviné depuis l'identifiant de la cible.
    penalties_enabled = missionary_penalties_supported(state.profile)
    destructions = []
    # Lot S1-b (PC6, PC7, NBL-D282) : dans `complet/1` seulement, toutes les destructions du tour, par auteur, moyen
    # et nature, pour le barème croisé unique (`destruction_scores`) ; `None` ailleurs.
    bareme = [] if complete_supported(state.profile) else None

    def destroyed(author, means, nature, count, victim, site):
        if bareme is not None and count:
            bareme.append(Destruction(author, means, nature, count, victim, site))
    industry_entries = set()  # NBL-D181 : `id` des industries détruites par « F_f * I » d'un Missionnaire.
    # Lot M7 (NBL-D64, NBL-D65) : corruption lue au poids 14, sur les compteurs
    # d'ouverture et les propriétaires de ce moment, que les tirs ne changent pas.
    owners_at_fire = {ident: w.owner for ident, w in worlds.items()}
    worlds_at_fire = dict(worlds)
    captured_before_fire = frozenset(captured)
    records_at_fire = corruption_index(ledger)
    for shot in protections:
        order, world = shot.order, worlds[shot.world]
        if shot.idle is not None:
            outcome(order, shot.idle)  # Q23 (NBL-D248) : sans effet ni évènement ; l'agression demeure.
            continue
        worlds[world.id] = replace(world, vi=world.vi - shot.vi_lost, vp=world.vp - shot.vp_lost)
        outcome(order)
        events.append(Event("14", "tir_protections", order.subject, order.player, world.id))
        destructions.append((order.player, order.subject, world.owner, world.id, shot.vi_lost + shot.vp_lost,
                             world.id))
        destroyed(order.player, "tir_protections", "vaisseaux", shot.vi_lost + shot.vp_lost, world.owner, world.id)
        for kind, amount in (("vi", shot.vi_lost), ("vp", shot.vp_lost)):
            if amount:
                events.append(Event("14", f"perte_{kind}_combat", world.id, world.owner, order.subject, amount))

    # Lot R5 (R02 § VI.5.1, NBL-D85) : attaques de robots, contrôlées sur les flottes du poids 14 avant les
    # tirs ; chacune est une agression contre le propriétaire du monde (§ VII.1.3 p. 39).
    attacks = tuple(o for o in orders if o.action is Action.ROBOT_ATTACK)
    for o in attacks:
        f = fleets[o.subject]
        if o.amount // 2 > f.vc:
            raise InvalidTurn("vc_d_attaque_insuffisants")
        if complete_supported(state.profile):
            continue  # NBL-D350 : la flotte peut porter des MP et se vider.
        if f.cargo_mp:
            raise UnsupportedScenario("attaque_robots_cargaison_hors_tranche")
        if o.amount // 2 == f.vc and not f.vt:
            raise UnsupportedScenario("attaque_robots_flotte_videe_hors_tranche")
    before_attack = {o.subject: fleets[o.subject] for o in attacks}
    attack_aggressions = tuple(Attempt(o.id, o.player, worlds[fleets[o.subject].world].owner, Fire.ROBOTS)
                               for o in attacks if worlds[fleets[o.subject].world].owner not in (None, o.player))

    # Lot R9 (R02 § VII.1.1 p. 36, § VII.1.2 p. 37, § VIII.1 p. 47) : tirs sur les populations et les industries du
    # monde d'orbite, calculés sur l'état qui précède les tirs de flotte, après les tirs sur protections appliqués
    # ci-dessus (NBL-D199, « phase 1 » de § VIII.1 p. 47) ; VP puis populations, VI puis industries (NBL-D146, NBL-D147).
    world_aggressions, world_fire_kills, world_fire_industries = (), Counter(), Counter()
    world_fire_orders = (tuple(o for o in orders if o.action in WORLD_FIRE_ACTIONS) if fires is None
                         else fires.world_fires)
    if world_fire_orders:
        fire_faiths = None
        if world_fire_martyrs_supported(state.profile):
            # Lot « Martyrs » (NBL-D179) : convertis de chaque monde au poids 14, une seule Foi par monde visé.
            fire_faiths = {}
            for o in world_fire_orders:
                ident = fleets[o.subject].world
                present = _faiths_present(ident, converts, contested)
                if o.action is Action.FIRE_POPULATIONS and len(present) > 1:
                    # NBL-D183 : conflit de Foi en attente (émigrations du poids 5) ; partage entre Foi non tranché.
                    raise UnsupportedScenario("martyrs_plusieurs_fois_hors_tranche")
                if o.action is Action.FIRE_POPULATIONS and present:
                    fire_faiths[ident] = next(iter(present.items()))
            planned_fire, skipped_fire = plan_world_fire(
                world_fire_orders, worlds, fleets, combatants, jihads=jihad_targets(ledger),
                converted={ident: held for ident, (_, held) in fire_faiths.items()})
            # Un tir refusé (monde devenu neutre ou à l'auteur) ne lit pas les convertis.
            fire_faiths = {shot.world: fire_faiths[shot.world] for shot in planned_fire
                           if shot.kind == WORLD_FIRE_POPULATIONS and shot.world in fire_faiths}
        else:
            planned_fire, skipped_fire = plan_world_fire(world_fire_orders, worlds, fleets, combatants,
                                                         jihads=jihad_targets(ledger))
        for o, reason in skipped_fire:
            outcome(o, reason)  # NBL-D148 : sans effet, pas une agression.
        emptied_by_fire = emptied_worlds(planned_fire, worlds)
        if fire_faiths is None and converts is not None and any(
                shot.kind == WORLD_FIRE_POPULATIONS and shot.world in converts for shot in planned_fire):
            # NBL-D151 : convertis d'un monde tués par une flotte (martyrs) ; aucun profil de la chaîne n'a de convertis.
            raise UnsupportedScenario("martyrs_tir_populations_hors_tranche")
        by_order = {o.id: o for o in world_fire_orders}
        if fire_faiths is None:
            fire_events = world_fire_events(planned_fire, robotized, emptied_by_fire)
        else:
            fire_events = world_fire_events(planned_fire, robotized, emptied_by_fire, fire_faiths,
                                            jihad_targets(ledger))
        for kind, subject, player, target, amount in fire_events:
            events.append(Event("14", kind, subject, player, target, amount))
            if kind == "martyrs_tir_populations":
                # NBL-D180 : « 2 points par martyr » (R02 § VI.4 p. 29), motif `martyrs` de la Foi.
                martyrs[player] += amount
        for shot in planned_fire:
            populations = shot.kind == WORLD_FIRE_POPULATIONS
            for share in shot.shares:
                o = by_order[share.order.id]
                outcome(o)
                world_aggressions += (Attempt(o.id, o.player, shot.defender, Fire.DIRECT),)
                destroyed(o.player, "tir_monde", "vaisseaux", share.shield_lost, shot.defender, shot.world)
                if populations and shot.world in robotized:
                    # NBL-D441 : un robot détruit par le tir d'une flotte compte comme un vaisseau.
                    destroyed(o.player, "tir_monde", "vaisseaux", share.main_lost, shot.defender, shot.world)
                if not populations or shot.world not in robotized:
                    destroyed(o.player, "tir_monde", "populations" if populations else "industries", share.main_lost,
                              shot.defender, shot.world)
                if share.shield_lost:
                    # NBL-D69 : VP et VI détruits comptent comme vaisseaux (2 points au Robotron, NBL-D150).
                    destructions.append((o.player, o.subject, shot.defender, shot.world, share.shield_lost,
                                         shot.world))
                if fire_faiths is not None and players[o.player].role == "missionnaire":
                    # NBL-D181 : populations (converties ou non) et industries détruites par un Missionnaire, avec
                    # ses vaisseaux détruits : −1 (D59), +2 en Jihad ou sur un monde corrompu par sa cible (D64).
                    # Les industries d'un tiers sur un monde corrompu restent à −1 : le +2 du monde corrompu ne vaut
                    # que pour « vaisseaux et populations » (R02 § VI.4.1).
                    if share.main_lost:
                        entry = (o.player, o.subject, shot.defender, shot.world, share.main_lost, shot.world)
                        destructions.append(entry)
                        if not populations:
                            industry_entries.add(id(entry))
                elif not populations:
                    world_fire_industries[o.player] += share.main_lost
                elif shot.world not in robotized:
                    # NBL-D150 : des robots détruits ne sont pas des populations (§ IV.4 p. 18, NBL-D84).
                    world_fire_kills[o.player] += share.main_lost
            w = worlds[shot.world]
            if populations:
                w = replace(w, vp=w.vp - shot.shield_lost, population=w.population - shot.main_lost)
                if shot.world in emptied_by_fire:
                    # NBL-D149 : « Un monde sans population est toujours neutre » (§ VII.4 p. 44), protections et
                    # industries comprises ; un monde robotisé vidé quitte l'ensemble.
                    w = replace(w, owner=None)
                if fire_faiths is not None and shot.world in fire_faiths:
                    # NBL-D182 : convertis restants ; un monde vidé n'en garde aucun.
                    faith, held = fire_faiths[shot.world]
                    if held - shot.converts_lost:
                        converts[shot.world] = (faith, held - shot.converts_lost)
                    else:
                        converts.pop(shot.world, None)
            else:
                w = replace(w, vi=w.vi - shot.shield_lost, industries=w.industries - shot.main_lost)
            worlds[shot.world] = w
        if emptied_by_fire & set(robotized):
            robotized = frozenset(set(robotized) - emptied_by_fire)
            robots = robotized

    # NBL-D361 : tirs des VP sur la population de leur monde, après ceux des flottes ennemies sur la même population.
    for shot in fires.population_shots if fires is not None else ():
        o, w = shot.order, worlds[shot.order.subject]
        if shot.idle is not None:
            outcome(o, shot.idle)
            continue
        present = _faiths_present(w.id, converts, contested)
        held = sum(present.values())
        exposed = held if shot.converts else 0 if w.id in robotized else w.population - held
        if not exposed or w.owner != o.player:
            outcome(o, "cible_vide")
            continue
        lost = population_shot_loss(shot, exposed, players[o.player])
        emptied = lost == w.population
        worlds[w.id] = replace(w, population=w.population - lost, owner=None if emptied else w.owner)
        if shot.converts:
            # Convertis de plusieurs Foi, avant leur conflit de fin de tour : pertes au prorata (NBL-D334).
            taken = split_faith_loss(lost, present)
            present.subtract(taken)
            _store_faiths(w.id, present, converts, contested)
        else:
            taken = {}
        outcome(o)
        for kind, subject, player, target, amount in population_shot_events(shot, lost, taken, emptied,
                                                                            jihad_targets(ledger)):
            events.append(Event("14", kind, subject, player, target, amount))
            if kind == "martyrs_tir_populations":
                martyrs[player] += amount
        # NBL-D456 (code d'origine) : des convertis tués sont des populations de leur Missionnaire, pas du monde.
        for victim, count in (taken.items() if shot.converts else ((o.player, lost),)):
            destroyed(o.player, "tir_monde", "populations", count, victim, w.id)

    # Les tirs de flotte sont calculés sur les forces originales avant tout mouvement.
    if duel_supported(state.profile):
        selected = tuple(o for o in orders if o.action in COMBAT_ACTIONS)
        movers = {o.subject for o in orders if o.action in MOVEMENTS}
        direct_flees = ({o.subject for o in orders if o.action is Action.MOVE}
                        if flee_supported(state.profile) else set())
        aggressions = tuple(Attempt(s.order.id, s.order.player, s.defender, Fire.DIRECT) for s in protections
                            if s.idle != IDLE_SHOOTER)
        aggressions += attack_aggressions + world_aggressions
        if fires is not None:
            # Agressions initiales seules : un tir conditionnel déclenché n'en est pas une (NBL-D360) ; un largage en
            # est une contre le propriétaire du monde (NBL-D353, FAQ I05 et J02).
            aggressions = fires.aggressions
            selected += fires.fleet_shots
        carriers_before_combat = ({piece.holder: fleets[piece.holder] for piece in treasures or ()
                                   if piece.location is TreasureLocation.FLEET} if treasure_depletion else {})
        if treasure_empty_fleet_capture_supported(state.profile):
            # Les enveloppes déjà vides et porteuses avant les tirs, incluant
            # celles chargées à 12, peuvent aussi être attribuées selon D15.
            for fleet in carriers_before_combat.values():
                key = (TreasureLocation.FLEET, fleet.id)
                if (not (fleet.vc or fleet.vt or fleet.cargo_mp)
                        and treasure_holders.get(key) == (fleet.owner, fleet.world, 0, 0)):
                    attributable_carriers.add(fleet.id)
        before_fire = dict(fleets) if fires is None else {**fleets, **fires.batteries}
        arsenal = dict(before_fire)
        try:
            combat = resolve_combat_shots(selected, arsenal, combatants, movers,
                                         chains=combat_chains_supported(state.profile), direct_flees=direct_flees,
                                         aggressions=aggressions,
                                         concentrated=concentrated_fire_supported(state.profile),
                                         allow_fleet_depletion=fleet_destruction_supported(state.profile),
                                         jihads=jihad_targets(ledger),
                                         # Lot C2 (NBL-D115) : MP et populations dans la défense de la cible.
                                         carried=carried_people(),
                                         # Lot « Alliances » (NBL-D174) : agression contre un allié du tireur.
                                         allies=_allies_by_declarant(alliance_grants),
                                         # Lot P8 (NBL-D163 à NBL-D165) : règles complètes là où le profil refuse.
                                         fallback=combat_fallback_supported(state.profile))
        except CombatOutsideSlice as error:
            raise UnsupportedScenario(str(error)) from error
        fleets.update((ident, arsenal[ident]) for ident in fleets)
        people_lost = dict(combat.population_losses)
        # Lot C5 (NBL-D134) : (non-convertis, convertis) perdus par flotte, au prorata N / C de la cargaison.
        complete = complete_supported(state.profile)
        # Lot S1-c (NBL-D298) : dans `complet/1`, chaque flotte suit un seul partage (`cargo_split`) : N / R si elle
        # porte des robots, N / C sinon. Calculer l'autre partage divisait par zéro pour une flotte qui ne porte que des
        # robots (ou que des convertis) ; ailleurs, inchangé.
        split_lost = {target: _split_cargo_loss(count, population_cargo.get(target, 0), aboard.get(target, 0))
                      for target, count in people_lost.items()
                      if not (complete and robot_cargo.get(target, 0))} if convert_enabled else {}
        # Lot R8 (NBL-D139) : (non-convertis, robots) perdus par flotte, au prorata N / R, même arrondi.
        split_robots = ({target: _split_cargo_loss(count, population_cargo.get(target, 0), robot_cargo.get(target, 0))
                         for target, count in people_lost.items()
                         if not complete or robot_cargo.get(target, 0)} if robot_enabled else {})

        def cargo_split(target):
            # (non-convertis, convertis, robots) perdus par la flotte ; sans convertis ni robots, tout est N.
            lost_people = people_lost.get(target, 0)
            if complete and lost_people and aboard.get(target, 0) and robot_cargo.get(target, 0):
                return split_mixed_loss(lost_people, (population_cargo.get(target, 0), aboard[target],
                                                       robot_cargo[target]))
            if complete and robot_cargo.get(target, 0):
                # Lot S1 (NBL-D280) : une flotte de `complet/1` qui porte des robots (sans convertis) suit R8.
                lost_n, lost_r = split_robots.get(target, (0, 0))
                return lost_n, 0, lost_r
            if convert_enabled:
                return (*split_lost.get(target, (0, 0)), 0)
            if robot_enabled:
                lost_n, lost_r = split_robots.get(target, (0, 0))
                return lost_n, 0, lost_r
            return lost_people, 0, 0
        jihad_aims = jihad_targets(ledger)

        def cargo_casualties(author, unit, target, lost_n, lost_c):
            # Lot C5 (NBL-D134) : populations détruites par un tireur ; un Missionnaire les paie (−1) ou les gagne
            # en Jihad (+2, aussi sur un monde corrompu) comme ses vaisseaux détruits (D59, D64) ; les convertis
            # tués sont des martyrs de la Foi de la flotte, sauf tués par la cible de son Jihad.
            victim = before_fire[target].owner
            if players[author].role == "missionnaire" and lost_n + lost_c:
                destructions.append((author, unit, victim, target, lost_n + lost_c, before_fire[target].world))
            # NBL-D354 (FAQ N02) : dans `complet/1`, aucun martyr à bord d'une flotte.
            if lost_c and victim != author and jihad_aims.get(victim) != author and not complete:
                martyrs[victim] += lost_c
                events.append(Event("14", "martyrs_en_cargaison", target, victim, author, lost_c))
        for shot in combat.shots:
            order, damage = shot.order, shot.damage
            if shot.idle is not None:
                # NBL-D164 : sans effet sur la cible, ni évènement ni perte ; l'agression (`cible_vide`) a joué
                # dans `resolve_combat_shots`, sur les tirs conditionnels.
                outcome(order, shot.idle)
                continue
            if damage is None and not shot.grouped:
                outcome(order, "condition_non_remplie")
                continue
            outcome(order)
            events.append(Event("14", "tir_flotte", order.subject, order.player, order.target))
            if damage is not None:
                destructions.append((order.player, order.subject, before_fire[order.target].owner, order.target,
                                     damage.vc_lost + damage.vt_lost, before_fire[order.target].world))
                destroyed(order.player, "tir", "vaisseaux", damage.vc_lost + damage.vt_lost,
                          before_fire[order.target].owner, before_fire[order.target].world)
                if order.target in carriers_before_combat:
                    accept_treasure_fleet_depletion(
                        carriers_before_combat[order.target], fleets[order.target], damage,
                    )
                lost_people = people_lost.get(order.target, 0)
                lost_n, lost_c, lost_r = cargo_split(order.target)
                for kind, amount in (("vc", damage.vc_lost), ("vt", damage.vt_lost),
                                     ("mp", damage.cargo_lost - lost_people), ("n", lost_n), ("c", lost_c),
                                     ("r", lost_r)):
                    if amount:
                        events.append(Event("14", f"perte_{kind}_combat", order.target, fleets[order.target].owner,
                                            order.subject, amount))
                if lost_n + lost_c:
                    # NBL-D116 : le tireur d'un tir isolé détruit ces populations. Lot R8 (NBL-D139) : les robots
                    # détruits ne sont pas des populations.
                    cargo_kills[order.player] += lost_n + lost_c
                    destroyed(order.player, "cargaison", "populations", lost_n + lost_c,
                              before_fire[order.target].owner, before_fire[order.target].world)
                    events.append(Event("14", "populations_detruites_en_cargaison", order.subject, order.player,
                                        order.target, lost_n + lost_c))
                    if convert_enabled:
                        cargo_casualties(order.player, order.subject, order.target, lost_n, lost_c)
        for group in combat.grouped_losses:
            damage, target = group.damage, group.target
            if target in carriers_before_combat:
                accept_treasure_fleet_depletion(carriers_before_combat[target], fleets[target], damage)
            events.append(Event("14", "tir_concentre", target, fleets[target].owner, amount=group.count))
            if penalties_enabled or robotron_destructions_supported(state.profile):
                # NBL-D60 : part de chaque tireur au prorata de sa puissance exacte (D11).
                # Lot R2 (NBL-D68) : la même part compte pour les points du Robotron ; lot Q (NBL-D220) : dès
                # `robotron-destructions/1`.
                shooters = sorted((s.order for s in combat.shots if s.grouped and s.order.target == target),
                                  key=lambda o: o.subject)
                # Lot M7 : la puissance d'un Missionnaire en Jihad contre la cible compte son +4 (NBL-D63).
                aims = jihad_targets(ledger)
                shares = dict(group.shares) or split_grouped_loss(damage.vc_lost + damage.vt_lost, tuple(
                    (o.subject, attack_power(before_fire[o.subject], players[o.player],
                                             jihad_bonus(aims, o.player, before_fire[target].owner)))
                    for o in shooters))
                destructions.extend((o.player, o.subject, before_fire[target].owner, target, shares[o.subject],
                                     before_fire[target].world) for o in shooters)
                for o in shooters:
                    destroyed(o.player, "tir", "vaisseaux", shares[o.subject], before_fire[target].owner,
                              before_fire[target].world)
            lost_people = people_lost.get(target, 0)
            lost_n, lost_c, lost_r = cargo_split(target)
            for kind, amount in (("vc", damage.vc_lost), ("vt", damage.vt_lost),
                                 ("mp", damage.cargo_lost - lost_people), ("n", lost_n), ("c", lost_c),
                                 ("r", lost_r)):
                if amount:
                    events.append(Event("14", f"perte_{kind}_combat", target, fleets[target].owner, amount=amount))
            if lost_people and convert_enabled:
                # Lot C5 (NBL-D134) : non-convertis et convertis partagés séparément entre les tireurs, au prorata
                # de leur puissance exacte (NBL-D60), pour attribuer chaque martyr.
                shooters = sorted((s.order for s in combat.shots if s.grouped and s.order.target == target),
                                  key=lambda o: o.subject)
                powers = tuple((o.subject, attack_power(before_fire[o.subject], players[o.player],
                                                        jihad_bonus(jihad_aims, o.player, before_fire[target].owner)))
                               for o in shooters)
                shares_n, shares_c = split_grouped_loss(lost_n, powers), split_grouped_loss(lost_c, powers)
                for o in shooters:
                    share = shares_n[o.subject] + shares_c[o.subject]
                    if share:
                        cargo_kills[o.player] += share
                        destroyed(o.player, "cargaison", "populations", share, before_fire[target].owner,
                                  before_fire[target].world)
                        events.append(Event("14", "populations_detruites_en_cargaison", o.subject, o.player,
                                            target, share))
                        cargo_casualties(o.player, o.subject, target, shares_n[o.subject], shares_c[o.subject])
            elif lost_n:
                # NBL-D116 : part de chaque tireur au prorata de sa puissance exacte, comme ses vaisseaux
                # détruits (NBL-D60, NBL-D68). Lot R8 (NBL-D139) : les non-convertis seuls, pas les robots.
                shooters = sorted((s.order for s in combat.shots if s.grouped and s.order.target == target),
                                  key=lambda o: o.subject)
                aims = jihad_targets(ledger)
                shares = split_grouped_loss(lost_n, tuple(
                    (o.subject, attack_power(before_fire[o.subject], players[o.player],
                                             jihad_bonus(aims, o.player, before_fire[target].owner)))
                    for o in shooters))
                for o in shooters:
                    if shares[o.subject]:
                        cargo_kills[o.player] += shares[o.subject]
                        destroyed(o.player, "cargaison", "populations", shares[o.subject],
                                  before_fire[target].owner, before_fire[target].world)
                        events.append(Event("14", "populations_detruites_en_cargaison", o.subject, o.player,
                                            target, shares[o.subject]))
        for target, lost_people in combat.population_losses:
            if convert_enabled and not (complete and robot_cargo.get(target, 0)):
                lost_n, lost_c = split_lost[target]
                population_cargo[target] = population_cargo.get(target, 0) - lost_n
                aboard[target] = aboard.get(target, 0) - lost_c
            elif robot_enabled:
                lost_n, lost_c, lost_r = cargo_split(target)
                population_cargo[target] = population_cargo.get(target, 0) - lost_n
                if lost_c:
                    aboard[target] -= lost_c
                robot_cargo[target] = robot_cargo.get(target, 0) - lost_r
            else:
                population_cargo[target] -= lost_people

    # D14 : tirer sur l'univers complet, avant les gardes d'interaction et de
    # capture. Une sortie hors tranche ne se remplace jamais par une autre.
    passages = {}
    if black_hole_traversal_supported(state.profile):
        ordinary_ids = tuple(sorted(w.id for w in worlds.values() if w.kind == "ordinaire"))
        for o in orders:
            if o.action is not Action.MOVE or worlds[o.target].kind != "trou_noir":
                continue
            f = fleets[o.subject]
            if f.vc + f.vt:
                passages[f.id] = plan_black_hole_passage(
                    state.game, state.turn, f, o.target, ordinary_ids, players[o.player].car, draw,
                    carried_people().get(f.id, 0) if complete_supported(state.profile) else 0)

    def route_steps(order):
        # NBL-D367 : un trajet s'arrête au premier trou noir ; la flotte sort sur un monde au hasard.
        holes = [index for index, step in enumerate(order.path) if worlds[step].kind == "trou_noir"]
        return order.path[:holes[0] + 1] if holes else order.path

    # Les interactions sont examinées avant tout saut, sur le même état.
    ambushes = {}
    if any(o.action is Action.ROUTE for o in orders):
        eligible = tuple((o, route_steps(o) if o.action is Action.ROUTE else
                          (passages[o.subject][0].exit if o.subject in passages else o.target,))
                         for o in orders if o.action in MOVEMENTS and fleets[o.subject].vc + fleets[o.subject].vt)
        # NBL-D463 (code d'origine, remplace NBL-D355) : une flotte offerte n'embusque pas ce tour.
        exclusive = {o.subject for o in orders if CATALOGUE[o.action].exclusive and o.action not in BATTERY_FIRES}
        exclusive.update(f.id for f in fleets.values() if f.owner in truces)
        if fleet_ambush_supported(state.profile):
            try:
                # Lot Q, bloc D (`extended`, NBL-D242 à NBL-D245) : embuscades multiples (Q21), protections (Q22),
                # ordre exclusif (Q20) et `Z m` (Q24) sur un trajet croisé, là où le profil levait.
                sites, squadrons = worlds, fleets
                if fires is not None:
                    # NBL-D436 : les tirs du tour ne retirent leurs vaisseaux qu'aux flottes en mouvement ; ceux qui
                    # embusquent tirent avec tous les vaisseaux qu'ils avaient avant d'être visés.
                    moving = {o.subject for o, _ in eligible}
                    sites = worlds_at_fire
                    squadrons = {ident: f if ident in moving else before_fire[ident] for ident, f in fleets.items()}
                guarded = ambush_worlds(orders, sites, truces, fires.refused if fires is not None else ())
                ambushes = plan_fleet_ambushes(eligible, squadrons, guarded, combatants,
                                              exclusive,
                                              suppressed=suppressed_ambushes,
                                              fallback=combat_fallback_supported(state.profile),
                                              alliances=frozenset(alliance_grants or ()),
                                              crossings=crossed_routes_supported(state.profile), extended=True,
                                              **({"jihads": jihad_targets(ledger), "aboard": {
                                                  ident: tuple(cargo.get(ident, 0) for cargo in
                                                               (population_cargo, aboard, robot_cargo))
                                                  for ident in carried_people()}} if bareme is not None else {}))
            except AmbushOutsideSlice as error:
                raise UnsupportedScenario(str(error)) from error
            if bareme is not None:
                # Lot S1-b (PC4, NBL-D283) : VC et VT détruits par une embuscade, à l'auteure de chaque part (flotte
                # présente sur le monde de l'embuscade, ou protections du monde, Q22), comme un combat.
                for o in orders:
                    for leg in (ambush_legs(ambushes.get(o.subject)) if o.action is Action.ROUTE else ()):
                        for kind, author, amount, site in leg.losses:
                            if kind in ("vc", "vt", "n", "c"):
                                # NBL-D416 : le genre de l'auteure, pas son numéro, dit à qui vont les points.
                                owner = worlds_at_fire[author].owner if site else fleets[author].owner
                                if owner is not None:  # Les embuscades du neutre ne comptent pour personne.
                                    destroyed(owner, *(("embuscade", "vaisseaux") if kind in ("vc", "vt") else
                                                       ("cargaison", "populations")), amount, o.player, leg.world)
        # Lots K et L (NBL-D206, NBL-D208) : l'arrivée ou la traversée d'une flotte d'un autre joueur sur un monde
        # traversé ne fait plus lever (trajets croisés), dans les profils de `crossed_routes_supported`.
        elif not crossed_routes_supported(state.profile):
            if transit_outside_slice(eligible, fleets, worlds):
                raise UnsupportedScenario("interaction_en_trajet_hors_tranche")
        else:
            # Lot Q, bloc D : flottes présentes qui n'embusquent pas (Q25, NBL-D246) ; protections d'un autre joueur
            # qui embusquent (Q22, NBL-D244).
            if transit_outside_slice(eligible, fleets, worlds, crossings=True, exclusive=frozenset(exclusive)):
                raise UnsupportedScenario("interaction_en_trajet_hors_tranche")
            try:
                ambushes = plan_shield_ambushes(eligible, fleets, worlds, players, suppressed=suppressed_ambushes,
                                                fallback=combat_fallback_supported(state.profile),
                                                alliances=frozenset(alliance_grants or ()))
            except AmbushOutsideSlice as error:
                raise UnsupportedScenario(str(error)) from error
            if robotron_destructions_supported(state.profile):
                # R02 § VI.5 p. 31 (« 2 points par vaisseau détruit ») : les VC et VT détruits par les VI et VP d'un
                # Robotron comptent comme ceux de ses tirs (NBL-D67, NBL-D69).
                for o in orders:
                    for leg in (ambushes[o.subject].legs if o.action is Action.ROUTE and o.subject in ambushes
                                else ()):
                        for kind, author, amount, _ in leg.losses:
                            if kind in ("vc", "vt") and players[worlds[author].owner].role == "robotron":
                                destructions.append((worlds[author].owner, author, o.player, o.subject, amount,
                                                     author))

    def enter_black_hole(order, fleet, planned):
        passage, arrived = planned
        accept_treasure_black_hole(order, fleet, arrived, passage)
        fleets[fleet.id] = arrived
        outcomes.append(BlackHoleOutcome(order.id, order.player, "14", True, passage))
        events.append(Event("14", "traversee_trou_noir", fleet.id, order.player, passage.entrance))
        events.append(Event("14", "sortie_trou_noir", fleet.id, order.player, passage.exit))
        people = (_shed_people(arrived, (population_cargo, aboard, robot_cargo),
                               arrived.vc + arrived.vt * players[order.player].car - arrived.cargo_mp)
                  if complete_supported(state.profile) else (0, 0, 0))  # NBL-D367
        for kind, amount in (("vc", passage.vc_lost), ("vt", passage.vt_lost), ("mp", passage.mp_lost),
                             *zip(("n", "c", "r"), people)):
            if amount:
                events.append(Event("14", f"perte_{kind}_trou_noir", fleet.id, order.player, amount=amount))

    # Poids 14 : seul le contenu de la flotte à cette phase rend le saut possible.
    for o in orders:
        if o.action in MOVEMENTS:
            f = fleets[o.subject]
            if not (f.vc + f.vt):
                outcome(o, "flotte_vide")
                continue
            if f.id in passages:
                enter_black_hole(o, f, passages[f.id])
                continue
            ambush = ambushes.get(f.id) if o.action is Action.ROUTE else None
            # NBL-D167 : vidée par l'embuscade, la flotte est immobilisée au monde de l'embuscade (§ VII.1.5 p. 40),
            # comme une fuite interceptée (`flotte_vide`, `flottes-videes/1`) ; ses sauts jusque-là restent publiés.
            stopped = ambush is not None and not (ambush.survivor.vc + ambush.survivor.vt)
            steps = route_steps(o) if o.action is Action.ROUTE else ()
            engulfed = bool(steps) and not stopped and worlds[steps[-1]].kind == "trou_noir"
            if not engulfed:
                outcome(o, "flotte_vide" if stopped else None)
            if o.action is Action.ROUTE:
                arrival = steps[ambush.step] if stopped else steps[-1]
                advance_treasure_orbit(o, f, arrival, ambush=ambush)
                fleets[f.id] = replace(ambush.survivor if ambush else f, world=arrival)
                for leg in ambush_legs(ambush):
                    for kind, _, amount, _ in leg.losses:
                        if kind in ("n", "c", "r"):  # NBL-D356
                            {"n": population_cargo, "c": aboard, "r": robot_cargo}[kind][f.id] -= amount
                # Lot Q, bloc D (NBL-D243) : sauts, embuscades et pertes.
                events.extend(route_trail(f.id, o.player, steps[:-1] if engulfed else steps, ambush, Event))
                if engulfed:
                    survivor = fleets[f.id]
                    enter_black_hole(o, survivor, plan_black_hole_passage(
                        state.game, state.turn, survivor, arrival, ordinary_ids, players[o.player].car, draw,
                        carried_people().get(f.id, 0)))
            else:
                advance_treasure_orbit(o, f, o.target)
                fleets[f.id] = replace(f, world=o.target)
                events.append(Event("14", "deplacement", f.id, o.player, o.target))
    robotron_kills = Counter(emigration_kills)
    if bareme is not None:
        # Lot S1-b (PC6) : dans `complet/1`, le barème croisé unique compte toutes les classes ; les levées « autres
        # classes » qui suivent n'y jouent plus (`_complete_destruction_scores`).
        world_fire_kills, world_fire_industries, landing_kills, cargo_kills = Counter(), Counter(), Counter(), Counter()
    for author, count in sorted(world_fire_kills.items()):
        # Lot R9 (NBL-D150) : populations humaines tuées par un tir sur les populations. Au Robotron, 2 points
        # chacune (§ VI.5 p. 31) ; à l'Empereur et à l'Antiquaire, −1 (§ VI.1 p. 27, § VI.3 p. 28).
        if players[author].role == "robotron":
            robotron_kills[author] += 2 * count
        elif players[author].role in ("empereur", "antiquaire"):
            human_losses[author] -= count
        else:
            # Autres classes, absentes du profil (`classe_hors_tranche`), dont le Missionnaire (NBL-D151).
            raise UnsupportedScenario("populations_tuees_par_tir_hors_tranche")
    for author, count in sorted(world_fire_industries.items()):
        # Lot R9 (NBL-D150) : « 2 points par industrie détruite » au seul Robotron (§ VI.5 p. 31), comme la bombe.
        if players[author].role == "robotron":
            industry_kills[author] += 2 * count
        elif players[author].role not in ("empereur", "antiquaire"):
            raise UnsupportedScenario("industries_detruites_par_tir_hors_tranche")
    for author, count in sorted(landing_kills.items()):
        # Lot R8 (NBL-D142) : populations humaines tuées par des robots déchargés (avec les robots émigrés du même
        # joueur vers ce monde, un seul conflit). Au Robotron, les 2 points de `emigration_kills` (NBL-D84).
        if players[author].role not in ("empereur", "antiquaire", "robotron"):
            # Autres classes, absentes du profil (`classe_hors_tranche`) : comme NBL-D116.
            raise UnsupportedScenario("populations_tuees_par_robots_decharges_hors_tranche")
    for author, points in sorted(emigration_kills.items()):
        # Lot Q (NBL-D219, remplace la part « robots seulement émigrés » de NBL-D94 et NBL-D142) : à l'Empereur et à
        # l'Antiquaire, −1 par population humaine tuée par ses robots au poids 5, émigrés (« E x R ») comme déchargés
        # (« D x R ») : R02 § VI.1 p. 27, § VI.3 p. 28 (« Il perd un point par population (convertie ou non
        # convertie) détruite ») et § VIII.1 p. 46 (les robots déchargés « sont comptés comme des populations
        # émigrées »). `emigration_kills` compte 2 points par population tuée, quel que soit le joueur.
        if points and players[author].role in ("empereur", "antiquaire"):
            human_losses[author] -= points // 2
    for author, count in sorted(cargo_kills.items()):
        # Lot C2 (NBL-D116) : populations transportées détruites par un tir. Au Robotron, 2 points chacune
        # (R02 § VI.5 p. 31) ; à l'Empereur et à l'Antiquaire, −1 (§ VI.1 p. 27, § VI.3 p. 28), même motif
        # « populations_detruites » que les robots (NBL-D84) et la bombe (NBL-D99).
        if players[author].role == "robotron":
            robotron_kills[author] += 2 * count
        elif players[author].role in ("empereur", "antiquaire"):
            human_losses[author] -= count
        elif convert_enabled and players[author].role == "missionnaire":
            # Lot C5 (NBL-D134) : comptées avec ses vaisseaux détruits (D59, D64), dans `destructions`.
            continue
        else:
            # Autres classes (Missionnaire et martyrs, § VI.4) : à trancher avec C5.
            raise UnsupportedScenario("populations_detruites_en_cargaison_hors_tranche")
    if attacks:
        # Lot R5 : « Résolution des conflits issus des attaques de robots », après les déplacements
        # (R02 § VIII.1 p. 47). L'ensemble des mondes robotisés change (NBL-D87).
        # Lot Q, bloc C (Q19, NBL-D239) : sur un monde bombé au même tour, le conflit attend la bombe.
        bombed_now = {fleets[o.subject].world for o in orders if o.action is Action.DROP_BOMB}
        bombed_now &= {fleets[o.subject].world for o in attacks}
        deferred_attacks = dict.fromkeys(bombed_now, None) if bombed_now else None
        trimmed = {"cars": {p.id: p.car for p in players.values()},
                   "living": (population_cargo, aboard, robot_cargo)} if complete_supported(state.profile) else {}
        before_robots = len(events)
        humans_here = {ident: w.population for ident, w in worlds.items() if ident not in robotized}
        robotized, attack_kills = (
            _resolve_robot_attacks(attacks, before_attack, worlds, fleets, robotized, captured, events, outcome,
                                   deferred_attacks, **trimmed) if deferred_attacks
            else _resolve_robot_attacks(attacks, before_attack, worlds, fleets, robotized, captured, events, outcome,
                                        **trimmed))
        robotron_kills.update(attack_kills)
        robots = robotized
        if faith_deaths:
            _apply_faith_deaths(events, before_robots, humans_here, converts, contested, jihad_targets(ledger), martyrs)
    else:
        deferred_attacks = None
    jihad_gains, ordinary_destructions = Counter(), tuple(destructions)
    if jihad_enabled and bareme is None:
        aims = jihad_targets(ledger)

        def corrupted_site(author, site):
            # R02 § VI.4.1 : la cible (flotte ou monde) était sur un monde corrompu par l'ennemi ;
            # `site` est le monde du tir, porté par la destruction (monde visé ou orbite de la flotte).
            return is_corrupted(records_at_fire.get(site), owners_at_fire[site], aims.get(author))

        jihad_gains, ordinary_destructions, holy = jihad_awards(
            destructions, {p.id: p.role for p in players.values()}, aims, corrupted_site, industry_entries)
        for author, unit, _, target, count, _ in holy:
            # Trace interne, non publiée : le motif « destructions_en_jihad » en fait la somme.
            events.append(Event("14", "destruction_en_jihad", unit, author, target, count))
    robotron_gains = Counter()
    if robotron_destructions_supported(state.profile) and bareme is None:
        # Lot R1 (R02 § VI.5 p. 31, NBL-D67) : 2 points par VC ou VT que le Robotron
        # détruit lui-même par un tir isolé, direct ou conditionnel déclenché.
        # Lot R2 : aussi sa part d'une perte commune (NBL-D68) et les VI et VP de ses
        # tirs sur protections (NBL-D69). Lot Q (NBL-D220) : de même dans `robotron-destructions/1`, où ces
        # tirs se résolvent depuis P8 ; avant, seuls les tirs isolés y comptaient.
        for author, unit, _, target, count, _ in destructions:
            if count and players[author].role == "robotron":
                robotron_gains[author] += 2 * count
                # Trace interne, non publiée : le motif du rapport privé en fait la somme.
                events.append(Event("14", "destruction_du_robotron", unit, author, target, count))
    if penalties_enabled and bareme is None:
        for author, unit, _, target, count, _ in ordinary_destructions:
            if count and players[author].role == "missionnaire":
                # Trace interne, non publiée : le motif du rapport privé en fait la somme.
                events.append(Event("14", "destruction_du_missionnaire", unit, author, target, count))
    # Lot S1-b (NBL-D274) : propriétaire de chaque monde au moment du largage, pour la bombe du Missionnaire en Jihad.
    bomb_owners = ({worlds[fleets[o.subject].world].id: worlds[fleets[o.subject].world].owner
                    for o in orders if o.action is Action.DROP_BOMB} if bareme is not None else {})
    if bomb_enabled:
        # Lot R7 (R02 § VII.1.4 p. 39, § VIII.1 p. 47) : largage au poids 14, après les tirs et les déplacements,
        # avec les conflits des attaques de robots ; « Les flottes qui se trouvent sur un monde qui se fait bomber
        # ne prennent pas de dégâts ».
        before_bombs = len(events)
        humans_here = {ident: w.population for ident, w in worlds.items() if ident not in robotized}
        robotized = _resolve_bombs(orders, worlds, fleets, players, robotized, carriers, bombed_worlds, events,
                                   outcome, bombs_dropped, robotron_kills, robotron_gains, industry_kills,
                                   human_losses, **({"virgin": True} if complete_supported(state.profile) else {}))
        robots = robotized
        if faith_deaths:  # NBL-D336, avant les attaques de robots qui attendaient la bombe.
            _apply_faith_deaths(events, before_bombs, humans_here, converts, contested, jihad_targets(ledger), martyrs)
    if deferred_attacks:
        robotized, attack_kills = _resolve_deferred_attacks(deferred_attacks, worlds, robotized, captured, events,
                                                            up=complete_supported(state.profile))
        robotron_kills.update(attack_kills)
        robots = robotized
    if bareme is not None:
        # Lot S1-b (PC6, PC7, NBL-D282) : barème croisé unique ; remplace les comptes par chaîne.
        (robotron_gains, robotron_kills, industry_kills, bombs_dropped, human_losses, jihad_gains,
         complete_penalties) = _complete_destruction_scores(bareme, events, players, jihad_targets(ledger),
                                                            records_at_fire, owners_at_fire, bomb_owners)
        for ident, w in worlds.items():
            if w.owner is not None and not w.population:  # NBL-D447 : vidé par des chargements.
                worlds[ident] = replace(w, owner=None)
                events.append(Event("14", "monde_vide_apres_chargement", ident, w.owner))
                robotized = robots = frozenset(robotized) - {ident}
        _follow_mines(worlds, owners_at_fire, captured - captured_before_fire)  # NBL-D348
    frame("14")
    if bomb_enabled:
        _build_bombs(orders, fleets, players, carriers, events, outcome, complete=complete_supported(state.profile),
                     living=(population_cargo, aboard, robot_cargo))
    thing_points = {}
    if original and treasures:
        treasures, thing_points = _act_thing(state, treasures, worlds, fleets, players, robotized, converts, draw, events,
                                            (population_cargo, aboard, robot_cargo))
    converted_worlds = faith_worlds = frozenset()
    owners_before_capture = {ident: w.owner for ident, w in worlds.items()}
    fleets_before_capture = dict(fleets)
    if conversion_enabled:
        _apply_conversion(state, worlds, fleets, players, converts, events, draw, contested,
                          **({"robotized": robotized, "shields": True}  # NBL-D335, NBL-D355
                             if complete_supported(state.profile) else {}))
        # NBL-D52 : la conversion seule ne doit jamais faire sortir de la tranche.
        # Un monde où des convertis sont présents après la conversion, ou où un
        # conflit de Foi a eu lieu, suit D15 pour ses enveloppes et la
        # neutralisation d'une mine disputée de `neutralisation-mines/1`.
        faith_worlds = frozenset(converts) | {e.subject for e in events if e.kind == "conflit_de_foi"}
        if deconversion_enabled:
            # NBL-D58 : un ordre peut désormais retirer tous les convertis d'un monde ;
            # les règles complètes de D52 valent pour tous les mondes de ce profil, avec
            # les protections du neutre, pour qu'aucun tour, avec ou sans ordre, ne
            # retombe sous les gardes de la base à l'étape de capture.
            faith_worlds = frozenset(worlds)
        # R02 § VI.4.2 et § VII.4 p. 44, NBL-D48 : à l'étape de capture, un monde
        # entièrement converti passe à sa Foi avec ses protections, quelles que
        # soient les flottes en guerre présentes, et ne peut être capturé autrement.
        converted_worlds = frozenset(ident for ident, (_, count) in converts.items()
                                     if count == worlds[ident].population)
        for ident in sorted(converted_worlds):
            w = worlds[ident]
            faith = converts[ident][0]
            if w.owner == faith:
                continue
            changed = replace(w, owner=faith)
            if w.mining_capacity:
                # NBL-D50 : comme la capture ordinaire d'une mine dans `mines-conventions/1`
                # (D09) : compteur du Missionnaire à 1, capacité acquise et stock conservés,
                # ni croissance, ni extraction, ni palier au tour de la prise.
                changed = _start_mine_possession(changed, taken_mine)
            worlds[ident] = changed
            captured.add(ident)
            events.append(Event("capture", "capture_conversion", ident, faith, w.owner))
    if capture_supported(state.profile):
        # Étape automatique après la conversion du poids 15, avant le poids 16.
        captured.update(_apply_capture(
            worlds, fleets, events, capture_mines=capture_mines, possession=taken_mine,
            complete_envelopes=empty_fleet_capture_supported(state.profile),
            neutralize_mines=neutral_mines_supported(state.profile),
            # NBL-D58 : le profil M5 reprend aussi les protections du neutre (`enveloppes-protections-neutres/1`).
            neutral_protected_envelopes=neutral_protected_envelopes_supported(state.profile) or deconversion_enabled,
            armed_neutrals=armed_neutrals_supported(state.profile),
            on_world_capture=accept_treasure_world_capture if treasure_world_capture else None,
            on_empty_fleet_attribution=accept_treasure_envelope_attribution if attributable_carriers else None,
            # NBL-D76 : un monde robotisé n'est pris qu'en détruisant ses robots (§ VII.4 p. 45) ; comme
            # un monde entièrement converti (NBL-D48), il n'est ni pris ni neutralisé, enveloppes selon D15.
            converted_worlds=converted_worlds | robotized, faith_worlds=faith_worlds,
            # NBL-D105 (lot P3) : règles complètes de capture pour un monde que la base refuse.
            fallback=capture_fallback_supported(state.profile),
            # Lot « Alliances » (NBL-D175) : on ne prend pas le monde d'un joueur qu'on a déclaré allié.
            **({} if alliance_grants is None else {"alliances": frozenset(alliance_grants)}),
        ))
    elif construction_supported(state.profile):
        # NBL-D107 (lot P5) : D15 sur un monde protégé, là où la base refusait.
        _neutralize_empty_fleets(worlds, fleets, events, fallback=empty_fleet_fallback_supported(state.profile))
    if converts and not conversion_enabled:
        # R02 § VI.4.2 p. 30 et § VIII.1 p. 47 : à l'étape de capture, un monde
        # entièrement converti passe au Missionnaire de cette Foi, avec ses
        # protections. Il compte comme capturé (pas de croissance, § III.1.5).
        for ident, (faith, count) in sorted(converts.items()):
            w = worlds[ident]
            if count == w.population and w.owner != faith:
                if type(w) is not World:
                    raise UnsupportedScenario("capture_par_conversion_hors_tranche")
                worlds[ident] = replace(w, owner=faith)
                captured.add(ident)
                events.append(Event("capture", "capture_conversion", ident, faith, w.owner))
    if blockades is not None and blockade_retake_supported(blockade_rules):
        # NBL-D50, étendue à tous les profils du blocage par NBL-D55 : la
        # production du tour est engagée ; un monde qui change de
        # propriétaire à l'étape de capture (conversion, capture ordinaire ou
        # neutralisation) reprend son relevé de blocage face au nouveau propriétaire,
        # mine comprise (NBL-D51). Tout monde dont une flotte change à cette étape
        # (enveloppe vide attribuée ou rendue neutre, D15 sur un monde de D48 ou de
        # D52, ou enveloppe sans camp en guerre) est repris aussi : l'orbite relevée
        # change, pas le budget déjà engagé.
        changed = {ident for ident, owner in owners_before_capture.items() if worlds[ident].owner != owner}
        changed |= {f.world for ident, f in fleets.items() if fleets_before_capture.get(ident) != f}
        blockades.retake(worlds, fleets, sorted(changed))
    frame("capture")
    guard_blockade()
    plundered, plunder_points = frozenset(), Counter()
    if world_naming_supported(state.profile):
        _apply_world_names(state.worlds, worlds, batch.orders, events, outcome,
                           **({"mines": True} if complete_supported(state.profile) else {}))  # NBL-D333
        if world_plunder_supported(state.profile):
            plundered, plunder_points = _apply_world_plunder(
                state, worlds, orders, players, events, outcome, effective_pi=frozenset(plunder_grants or ()),
                priority_draw=draw if contested_plunder_supported(state.profile) else None,
                # NBL-D320 : convertis au prorata et robots épargnés, dans `complet/1` seulement.
                **({"converts": converts, "robotized": robotized} if complete_supported(state.profile) else {}),
            )
        frame("16")
    if piracy_supported(state.profile):
        fleets_before_piracy = dict(fleets)
        _apply_piracy(
            worlds, fleets, players, events, lose_excess=cargo_ownership_supported(state.profile),
            **({} if alliance_grants is None else {"alliances": frozenset(alliance_grants)}),  # NBL-D176
            **({"people": carried_people()} if complete_supported(state.profile) else {}),  # NBL-D341
            on_capture=accept_treasure_piracy if treasure_holders and treasure_piracy_supported(state.profile) else None,
        )
        if complete_supported(state.profile):
            hand_over_cargo("piratage")
        if blockades is not None and blockade_retake_supported(blockade_rules):
            # NBL-D55 : comme à l'étape de capture, le piratage automatique change
            # l'orbite (propriétaire et posture des flottes prises), pas le budget
            # déjà engagé. Les mondes de ces flottes reprennent leur relevé pour la
            # seule activité de la mise au point.
            blockades.retake(worlds, fleets, sorted(
                {f.world for ident, f in fleets.items() if fleets_before_piracy.get(ident) != f}))
        frame("piratage")
    gifted_worlds = frozenset()
    if fleet_gift_supported(state.profile):
        from .fleet_gifts import resolve_fleet_gifts_v1, resolve_fleet_gifts_v2

        if world_gift_supported(state.profile):
            from .world_gifts import apply_world_gifts

            gifted_worlds = apply_world_gifts(
                batch, worlds, players, events, outcome,
            )
            if treasure_holders and treasure_world_gift_supported(state.profile):
                # La barrière précédente a vérifié tous les détenteurs. Seuls
                # les dons de monde réussis déplacent maintenant leur repère.
                for world_id in gifted_worlds:
                    key = (TreasureLocation.WORLD, world_id)
                    if key in treasure_holders:
                        treasure_holders[key] = (worlds[world_id].owner,)
        resolve_gifts = resolve_fleet_gifts_v2 if cargo_ownership_supported(state.profile) else resolve_fleet_gifts_v1
        gifts = resolve_gifts(batch, tuple(fleets.values()), tuple(players.values()), batch.name_binding.reports,
                              **({"people": carried_people()} if complete_supported(state.profile) else {}))
        if treasure_holders and treasure_fleet_gift_supported(state.profile):
            after_gifts = {fleet.id: fleet for fleet in gifts.fleets}
            for event in gifts.events:
                if event.phase != "17" or event.kind != "cadeau_flotte":
                    continue
                key = (TreasureLocation.FLEET, event.subject)
                anchor = treasure_holders.get(key)
                if anchor is None:
                    continue
                before, after = fleets[event.subject], after_gifts[event.subject]
                if (anchor != (before.owner, before.world, before.vc, before.vt)
                        or event.player != before.owner or event.target is None
                        or (after.owner, after.world, after.vc, after.vt) != (event.target, *anchor[1:])
                        or after.peaceful is not True):
                    raise UnsupportedScenario("contenant_de_tresor_non_statique")
                # L'orbite et les coques restent ancrées. D19 et la mise en
                # paix du don ne changent pas le support des pièces à bord.
                treasure_holders[key] = (event.target, *anchor[1:])
        fleets.update((f.id, f) for f in gifts.fleets)
        events.extend(gifts.events)
        outcomes.extend(gifts.outcomes)
        if complete_supported(state.profile):
            hand_over_cargo("17")
        frame("17")

    if blockades is not None and blockade_follow_supported(blockade_rules):
        try:
            blockades.check()  # NBL-D103 : relevé de fin de tour, lu par l'activité ci-dessous.
        except BlockadeOutsideSlice as error:
            raise UnsupportedScenario(str(error)) from error
    # R02 III.1.5–6 et VIII.1 : compteurs, croissance, extraction, activité.
    growth_bonus = dict(exploration.growth) if meva_points is not None else {}
    meva_mines = explorer_meva_mines_supported(state.profile)
    if meva_mines:
        opening_advance = {ident: advance for ident, _, advance in state.exploration.mining}
        pending_mines = {ident: (owner, advance) for ident, owner, advance in exploration.mining}
        next_mines = {}
        opening = {w.id: (w.owner, getattr(w, "possession_turns", 0)) for w in state.worlds}
        razed = {e.subject for e in events if e.kind == "monde_bombe"}
    for w in worlds.values():
        mine = None
        meva_advance = None
        if meva_mines and w.id in pending_mines:
            owner, advance = pending_mines[w.id]
            if original:
                if (w.owner is not None and w.owner == opening[w.id][0]
                        and w.id not in captured and w.id not in gifted_worlds):
                    meva_advance = advance
                elif w.id not in razed:  # NBL-D388 : une bombe efface aussi l'avance.
                    # NBL-D390 : le gain du poids 12 est acquis, le compteur repart de 0.
                    capacity, kept = transfer_mine(w.mining_capacity, opening[w.id][1], opening_advance.get(w.id, 0),
                                                   advance)
                    if capacity > w.mining_capacity:
                        events.append(Event("mise_au_point", "augmentation_capacite_miniere", w.id, w.owner,
                                            amount=capacity - w.mining_capacity))
                        w = (replace(w, mining_capacity=capacity) if w.owner is None else
                             retyped_world(w, mining=True, possession_turns=0, mining_capacity=capacity))
                    if w.owner is None and opening[w.id][0] is None:
                        kept = advance  # Toujours neutre : les VC déjà comptés le restent.
                    if kept:
                        next_mines[w.id] = (w.owner, kept)
            # NBL-D42 : une prise ou une neutralisation efface l'avance. D09 fixe
            # déjà le compteur du preneur. Sur une capacité nulle, le compteur disparaît.
            # NBL-D44 : une avance du poids 12 au nom du preneur du tour est conservée.
            elif owner == w.owner:
                meva_advance = advance
        workers = construction_workers[w.id]
        migrants = 0
        population = w.population
        recovery = {}
        if isinstance(w, PlunderedWorld) and w.id not in plundered:
            recovery["plunder_countdown"] = max(0, w.plunder_countdown - 1)
        unproductive_mine = w.id in plundered or getattr(w, "plunder_countdown", 0) > 1
        # NBL-D72 : les robots ne croissent pas (ils se construisent, lot R4).
        # NBL-D385 (`complet/1`) : un monde neutre ne croît pas.
        if ((w.owner is not None or not original) and w.id not in captured and w.id not in plundered
                and population < w.cap and w.id not in robotized):
            bonus = growth_bonus.get(w.id, 0)
            if bonus:
                # R02 § III.1.5 et VI.6.2 : taux de 10 % + 2,5 % par VC, par quarantièmes.
                whole, remainder = divmod(population * (4 + bonus), 40)
                if remainder and population + whole < w.cap:
                    key = (state.game, state.turn, "mise_au_point", "croissance_meva", w.id, 0)
                    whole += draw(key, 40) < remainder
            else:
                whole, remainder = divmod(population, 10)
                if remainder and population + whole < w.cap:
                    key = (state.game, state.turn, "mise_au_point", "croissance", w.id, 0)
                    whole += draw(key, 10) < remainder
            population = min(w.cap, population + whole)
        if converts and w.id in converts:
            faith, count = converts[w.id]
            if count > population:
                raise UnsupportedScenario("convertis_au_dela_de_la_population")
            if count == w.population:
                # R02 § III.1.5 p. 8 : la croissance d'un monde entièrement
                # converti donne des convertis ; ailleurs, des non-convertis.
                converts[w.id] = (faith, population)
        # D09 : à la prise, le compteur vaut déjà 1, sans extraction ni palier.
        # D08 : pour une possession continue, les naissances précèdent l'extraction.
        # D13 (NBL-D89 dans `blocage-industriel/1`, `pilote-ordinaire/3`, … sans D08) : naissances comprises.
        # NBL-D387 (`complet/1`) : l'extraction précède les naissances.
        workforce = population if (mine_conventions or local_mining_workforce) and not original else w.population
        if (isinstance(w, MiningWorld) and not (capture_mines and w.id in captured)
                or meva_advance is not None):
            # Lot R4 (NBL-D79) : les robots construits, comptés comme émigrés, ne travaillent pas ce tour.
            # Avec D13 (NBL-D89 pour les profils Robotron), ils ne comptent ni pour l'extraction ni pour
            # les industries actives ; ailleurs, `built_robots` est vide.
            idle = built_robots[w.id]
            if not local_mining_workforce:
                migrants = expenses[w.id] + sum(incoming.get(w.id, {}).values()) + idle
                idle = 0  # Sans D13, la garde de main-d'œuvre ci-dessous les compte parmi les migrants.
            # D17 : le pillage bloque l'extraction, pas le palier d'ancienneté.
            available = 0 if unproductive_mine else max(0, min(crews[w.id] - workers - idle, workforce) if original
                                                        else workforce - workers - idle)
            if meva_advance is not None:
                # T09z-e : R02 § VI.6.2, NBL-D37 et exemple M_55 de capacité nulle.
                # NBL-D321 (`complet/1`) : un monde pillé garde son avance ; le pillage bloque l'extraction
                # (`unproductive_mine`), pas le compteur ni ses paliers (D17).
                # NBL-D333 (`complet/1`) : de même un monde nommé, qui garde son nom.
                if not complete_supported(state.profile) and type(w) not in (World, MiningWorld) or w.id in gifted_worlds:
                    raise UnsupportedScenario("avance_miniere_meva_hors_tranche")
                if w.id in captured:
                    # NBL-D44 et D09 : compteur 1 + avance, sans extraction au tour de prise.
                    # Les paliers franchis s'appliquent dès ce tour (D37, D43).
                    mine = settle_meva_mine(w.mining_capacity, 0 if w.mining_capacity else None,
                                            0, meva_advance, 0)
                else:
                    mine = settle_meva_mine(w.mining_capacity, getattr(w, "possession_turns", None),
                                            opening_advance.get(w.id, 0), meva_advance, available, immediate=original)
                next_mines[w.id] = (w.owner, mine.advance)
                if mine.possession_turns is None:
                    mine = None  # Capacité toujours nulle : le compteur reste au registre.
                elif not isinstance(w, MiningWorld):
                    # Premier multiple de 7 : la mine s'ouvre, l'avance porte le compteur.
                    # NBL-D321, NBL-D333 : le monde garde son rang, son délai `Pi` et son nom.
                    w = retyped_world(w, mining=True, possession_turns=0)
            else:
                mine = settle_ordinary_mine(w.mining_capacity, w.possession_turns, available,
                                            gifted=w.id in gifted_worlds, extracts=original)
            if mine is not None and mine.capacity > w.mining_capacity:
                events.append(Event("mise_au_point", "augmentation_capacite_miniere", w.id, w.owner,
                                    amount=mine.capacity - w.mining_capacity))
        if population > w.population:
            events.append(Event("mise_au_point", "croissance", w.id, amount=population - w.population))
        if mine is not None:
            mp = w.mp + mine.extracted
            if local_mining_workforce:
                # D13 : le poids 5 a déjà retiré les départs et crédité les arrivées.
                # Les autres tâches et l'extraction laissent la main-d'œuvre active du tour suivant.
                # NBL-D387 (`complet/1`) : toute la population compte, comme sur un monde sans mine.
                active = min(w.industries, mp, population if original
                             else max(0, population - workers - idle - mine.extracted))
                if blockades is not None:
                    # NBL-D51 : une industrie bloquée ne peut pas produire (IV.7) ;
                    # le blocage relevé se retire de l'activité D13, comme ailleurs.
                    active = blockades.restrict(w, active)
            else:
                if min(mine.capacity, max(0, workforce - workers - migrants)) != mine.extracted:
                    raise UnsupportedScenario("emigration_et_mine_hors_tranche")
                if not mine_conventions and min(mine.capacity, max(0, population - workers)) != mine.extracted:
                    raise UnsupportedScenario("croissance_et_main_d_oeuvre_miniere_hors_tranche")
                active = min(w.industries, mp, population)
                if active != min(w.industries, mp, max(0, population - workers - migrants - mine.extracted)):
                    raise UnsupportedScenario("industrie_et_main_d_oeuvre_miniere_hors_tranche")
                if blockades is not None:
                    # NBL-D55 : sans D13, une mine bloquée compte ses industries actives
                    # comme un monde ordinaire, min(industries, population, MP) moins le blocage.
                    active = blockades.restrict(w, active)
            if mine.extracted:
                events.append(Event("mise_au_point", "extraction_mp", w.id, w.owner, amount=mine.extracted))
            worlds[w.id] = replace(w, population=population, active=active, mp=mp,
                                   mining_capacity=mine.capacity, possession_turns=mine.possession_turns,
                                   **recovery)
            continue
        active = blockades.active(w, population) if blockades is not None else min(w.industries, w.mp, population)
        worlds[w.id] = replace(w, population=population, active=active, **recovery)
    frame("mise_au_point")
    if jihad_enabled:
        # R02 § VIII.1 p. 47 : « On augmente les compteurs (possession, corruption de mondes) » (NBL-D65).
        ledger = settle_counters(ledger, worlds.values(), events)
    if meva_mines:
        exploration = replace(exploration, mining=tuple(
            (ident, owner, advance) for ident, (owner, advance) in sorted(next_mines.items())))

    merchant_awards = Counter()
    if trade_markets:
        try:
            opening_owners = {world.id: world.owner for world in state.worlds}
            merchant_awards = trade_points(
                state.game, state.turn, events, opening_owners, trade_markets, phases, players, draw,
                stocks_before_deliveries=stocks_before_deliveries, any_market=complete_supported(state.profile),
                own_reloads=complete_supported(state.profile),
            )
        except TradeOutsideSlice as error:
            raise UnsupportedScenario(str(error)) from error
    merchant_pcs = pc_points(events, players) if complete_supported(state.profile) else Counter()  # NBL-D357
    if treasure_world_capture and treasures and collection_outside_slice(
        treasures, players, worlds, museums_supported=True, families_supported=True,
    ):
        raise UnsupportedScenario("famille_de_tresors_hors_tranche")
    def aboard_of(player, *registers):
        return sum(count for cargo in registers for ident, count in cargo.items() if fleets[ident].owner == player)

    scores = []
    treasure_points = treasure_motives(treasures, players, worlds, fleets) if treasures else {}
    collection_points = {}
    if treasure_collections_supported(state.profile) and treasures:
        collection_points = collection_motives(
            treasures, players, worlds, fleets, final=state.turn == state.final_turn,
            families_supported=treasure_families_supported(state.profile),
        )
    # Lot M7 : la table des cibles du point d'extension de M6 ; les destructions en Jihad,
    # y compris sur un monde corrompu, sont déjà retirées et rapportent 2 points (NBL-D64).
    penalties = (complete_penalties if bareme is not None
                 else destruction_penalties(ordinary_destructions, players, jihad_targets(ledger))
                 if penalties_enabled else Counter())
    for p in players.values():
        owned = [w for w in worlds.values() if w.owner == p.id]
        motives = ()
        if p.role == "empereur":
            motives = (
                # R02 § IV.4 p. 18 : les robots ne comptent pas dans le total des populations (NBL-D74).
                # NBL-D394 (`complet/1`) : celles à bord de ses flottes comptent aussi, converties ou non.
                ("populations", (sum(w.population for w in owned if w.id not in robotized)
                                 + (aboard_of(p.id, population_cargo, aboard) if original else 0)) // 10),
                ("industries", sum(w.industries for w in owned)),
                ("industries_actives", sum(w.active for w in owned)),
                # D17 : après la mise au point, Pi=0 rend à nouveau la capacité
                # effective. Le nombre de MP extraites n'entre pas dans ce score.
                ("capacite_miniere", sum(w.mining_capacity for w in owned
                                         # NBL-D395 (`complet/1`) : une mine pillée compte toujours.
                                         if original or not getattr(w, "plunder_countdown", 0))),
            )
        elif merchant_awards[p.id] or merchant_pcs[p.id]:
            motives = tuple((motive, points) for motive, points in (
                ("livraisons_mp", merchant_awards[p.id]), ("dechargements_pc", merchant_pcs[p.id])) if points)
        elif p.role == "pirate":
            motives = (("flottes_possedees", 5 * sum(f.owner == p.id for f in fleets.values())),)
        elif p.role == "missionnaire":
            # R02 § VI.4 p. 29 et NBL-D45 : mondes possédés après la capture,
            # dans l'état final de la mise au point. Sans convertis dans le
            # profil M1, les motifs de conversion ne s'appliquent pas.
            motives = (("mondes_possedes", 5 * len(owned)),)
            if converts is not None:
                # NBL-D47 : 20 points par monde possédé entièrement converti à sa
                # Foi, et 1 point pour 10 convertis de sa Foi dans toute la
                # galaxie, quel que soit le propriétaire, arrondi au total.
                faithful = {ident: count for ident, (faith, count) in converts.items() if faith == p.id}
                motives += (
                    # NBL-D455 (`complet/1`, code d'origine) : quelle que soit la Foi de ces convertis.
                    ("mondes_convertis", 20 * (
                        sum(0 < w.population == converts.get(w.id, (None, 0))[1] for w in owned) if original
                        else sum(faithful.get(w.id) == w.population for w in owned))),
                    # NBL-D394 (`complet/1`) : ceux à bord de ses flottes comptent aussi.
                    ("convertis", (sum(faithful.values())
                                   + (aboard_of(p.id, aboard) if original else 0)) // 10),
                )
        elif p.role == "robotron" and robotron_destructions_supported(state.profile):
            # Lot R1 (R02 § VI.5 p. 31, NBL-D67) : publié à chaque tour, même à zéro,
            # comme les mondes possédés du Missionnaire (D45). Sans robots dans ce
            # profil, les mondes robotisés ne sont pas publiés.
            motives = (("vaisseaux_detruits", robotron_gains[p.id]),)
            if robots is not None:
                # Lot R3 (R02 § VI.5 p. 31, NBL-D74) : 20 points par monde robotisé qu'il possède
                # après la mise au point, publiés à chaque tour, même à zéro.
                motives += (("mondes_robotises", 20 * sum(w.id in robotized for w in owned)),)
            if robotron_attack_supported(state.profile):
                # Lot R5 (R02 § VI.5 p. 31, NBL-D84) : 2 points par population humaine tuée par ses robots,
                # publiés à chaque tour, même à zéro.
                motives += (("populations_detruites", robotron_kills[p.id]),)
            if bomb_enabled:
                # Lot R7 (R02 § VI.5 p. 31, NBL-D99) : 200 points par bombe larguée, 2 par industrie détruite,
                # publiés à chaque tour, même à zéro.
                motives += (("bombes_larguees", BOMB_POINTS * bombs_dropped[p.id]),
                            ("industries_detruites", industry_kills[p.id]))
        if ((bomb_enabled or convert_enabled or robotron_emigration_supported(state.profile)) and p.role != "robotron"
                and (bombs_dropped[p.id] or human_losses[p.id])):
            # Lot R7 (R02 § VII.1.4 p. 39, NBL-D99) : « tout joueur non robotron utilisant la bombe se verra
            # pénalisé de 100 points » ; publié seulement s'il n'est pas nul, comme NBL-D59. Lot C2 : des
            # populations transportées détruites sans bombe (NBL-D116) ; seul ce lot en ajoute.
            if bombs_dropped[p.id]:
                motives += (("bombes_larguees", BOMB_PENALTY * bombs_dropped[p.id]),)
            if human_losses[p.id]:
                # § VI.1 et § VI.3 : −1 par population humaine détruite par sa bombe (NBL-D99), publié
                # seulement s'il n'est pas nul ; même motif que les populations tuées par le Robotron.
                motives += (("populations_detruites", human_losses[p.id]),)
        if penalties[p.id]:
            # NBL-D59 : publié seulement s'il n'est pas nul, pour qu'un tour sans tir du
            # Missionnaire garde le score de M5.
            motives += (("destructions_en_combat", penalties[p.id]),)
        if jihad_gains[p.id]:
            # NBL-D64 : publié seulement s'il n'est pas nul, comme le motif de D59.
            motives += (("destructions_en_jihad", jihad_gains[p.id]),)
        if martyrs[p.id]:
            # Lot C5 (R02 § VI.4 p. 29, NBL-D134) : « 2 points par martyr », publié seulement s'il n'est pas nul.
            motives += (("martyrs", MARTYR_POINTS * martyrs[p.id]),)
        if plunder_points[p.id]:
            motives += (("pillages", plunder_points[p.id]),)
        motives += treasure_points.get(p.id, ()) + collection_points.get(p.id, ())
        if thing_points.get(p.id):
            motives += (("la_chose", thing_points[p.id]),)
        scores.append(Score(p.id, p.score + sum(points for _, points in motives), motives))
    if conversion_enabled:
        # Invariants de M2 sur l'état final : une Foi par monde, convertis au plus
        # égaux à la population, monde entièrement converti possédé par sa Foi.
        check_converts(tuple(Converts(ident, faith, count) for ident, (faith, count) in sorted(converts.items())),
                       players, worlds, **_converts_exceptions(state.profile, gifted_worlds))
    if complete_supported(state.profile) and converts and robots and set(converts) & set(robots):
        # NBL-D334, NBL-D335 : les robots tuent les convertis avec le reste de la population, et rien ne convertit un
        # monde robotisé. Contrôle défensif : aucun tour ne l'atteint.
        raise InvalidTurn("convertis_sur_monde_robotise")
    result = Resolution(state.game, state.turn, state.revision, state.profile,
                        tuple(players.values()), tuple(phases), tuple(outcomes), tuple(events),
                        tuple(draws), tuple(scores), plunder_grants, mp_loading_grants, treasures,
                        converts=None if converts is None else tuple(
                            Converts(ident, faith, count) for ident, (faith, count) in sorted(converts.items())),
                        jihad=ledger, robots=None if robots is None else tuple(sorted(robots)),
                        bombs=BombLedger(tuple(sorted(carriers)), tuple(sorted(bombed_worlds))) if bomb_enabled
                        else None,
                        population_cargo=tuple(PopulationCargo(ident, count)
                                               for ident, count in sorted(population_cargo.items()) if count)
                        if cargo_enabled else None,
                        population_loading_grants=population_grants[0],
                        population_unloading_grants=population_grants[1],
                        convert_cargo=tuple(ConvertCargo(ident, fleets[ident].owner, count)
                                            for ident, count in sorted(aboard.items()) if count)
                        if convert_enabled else None,
                        robot_cargo=tuple(RobotCargo(ident, count) for ident, count in sorted(robot_cargo.items())
                                          if count) if robot_enabled else None,
                        alliance_grants=alliance_grants)
    surveys = take_surveys(result, tuple(o for o in orders if o.action is Action.SPY), draw)
    if surveys:
        result = replace(result, draws=tuple(draws), surveys=surveys)
    if convert_enabled:
        # Lot C5 : invariants de la cargaison finale (place, Foi du propriétaire), comme à l'ouverture.
        final_fleets, final_players = {f.id: f for f in result.final.fleets}, {p.id: p for p in result.players}
        check_convert_cargo(result.convert_cargo, final_players, final_fleets,
                            check_population_cargo(result.population_cargo, final_players, final_fleets))
    if robot_enabled:
        # Lot R8 : invariants des robots transportés finaux (place commune, propriétaire), comme à l'ouverture.
        final_fleets, final_players = {f.id: f for f in result.final.fleets}, {p.id: p for p in result.players}
        check_robot_cargo(result.robot_cargo, final_players, final_fleets,
                          check_population_cargo(result.population_cargo, final_players, final_fleets),
                          frozenset() if complete_supported(state.profile) else frozenset(result.bombs.fleets))
    if robots is not None:
        # Invariants de R3 sur l'état final : mondes robotisés possédés et peuplés.
        check_robots(result.robots, {w.id: w for w in result.final.worlds}, mines=complete_supported(state.profile))
    if not explorer_discovery_supported(state.profile):
        return result
    # Après la projection des mentions, sur le même résultat que les rapports.
    from ._exploration_turn import settle_explorers
    explorer_motives, ledger = settle_explorers(result, exploration, meva_points)
    scores = tuple(
        replace(score, total=score.total + sum(points for _, points in explorer_motives[score.player]),
                motives=score.motives + explorer_motives[score.player])
        if score.player in explorer_motives else score
        for score in result.scores
    )
    return replace(result, scores=scores, exploration=ledger)
