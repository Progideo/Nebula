"""Les ordres : actions nommées, catalogue des codes historiques, familles d’actions et variante de règles."""

from dataclasses import dataclass, replace
from enum import Enum
from types import MappingProxyType
from typing import Optional, Union

from .research import Technology
from .vessel_transfers import VesselTransfer


class Action(str, Enum):
    DECLARE_PLUNDERER = "declarer_pilleur"
    REVOKE_PLUNDERER = "retirer_pilleur"
    # R02 § VII.3.1 p. 42, « A:j » et « E:j » ; mêmes valeurs que la primitive `declarations-r02/1` (NBL-D170).
    DECLARE_ALLY = "declarer_allie"
    DECLARE_ENEMY = "declarer_ennemi"
    GRANT_LOAD_MP = "declarer_chargeur_mp"
    REVOKE_LOAD_MP = "retirer_chargeur_mp"
    # R02 § VII.3.3 p. 42, déclarations « CP : j », « NCP : j », « DP : j »,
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
    # R02 § IV.2 p. 15, § VII.4 p. 44 et § VIII.1 p. 46.
    EMIGRATE_ROBOTS = "emigrer_robots"
    UNLOAD_MP = "decharger_mp"
    # R02 § V.3 pp. 23–24 et § VIII.1 pp. 46–47 (poids 5 et 13).
    UNLOAD_POPULATION = "decharger_non_convertis"
    # Convertis et populations au prorata, R02 § V.3 pp. 23–24.
    UNLOAD_CONVERTS = "decharger_convertis"
    UNLOAD_POPULATIONS = "decharger_populations"
    # Robots transportés, R02 § V.3 pp. 23–24 et § VIII.1 pp. 46–47.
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
    # R02 § VII.1.1 p. 36 : « F_f * P » et « F_f * I ».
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
    # R02 § VI.5.1 p. 32 et § VIII.1 pp. 46–47.
    BUILD_ROBOTS = "construire_robots"
    ROBOTS_TO_VC = "transformer_robots_en_vc"
    ROBOTS_TO_VI = "transformer_robots_en_vi"
    ROBOTS_TO_VP = "transformer_robots_en_vp"
    ROBOTS_TO_INDUSTRY = "transformer_robots_en_industries"
    DROP_BOMB = "larguer_bombe"
    # R02 § VII.1.4 p. 39 et § VIII.1 p. 47 (poids 15).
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


CATALOGUE = MappingProxyType({
    Action.DECLARE_PLUNDERER: Rule("1", "PI : j"),
    Action.REVOKE_PLUNDERER: Rule("1", "NPI : j"),
    Action.DECLARE_ALLY: Rule("1", "A : j"),
    Action.DECLARE_ENEMY: Rule("1", "E : j"),
    Action.GRANT_LOAD_MP: Rule("1", "C : j"),
    Action.REVOKE_LOAD_MP: Rule("1", "N : j"),
    Action.GRANT_LOAD_POPULATION: Rule("1", "CP : j"),
    Action.REVOKE_LOAD_POPULATION: Rule("1", "NCP : j"),
    Action.GRANT_UNLOAD_POPULATION: Rule("1", "DP : j"),
    Action.REVOKE_UNLOAD_POPULATION: Rule("1", "NDP : j"),
    Action.SET_PEACE: Rule("1", "F_f P"),
    Action.SET_WAR: Rule("1", "F_f G"),
    Action.SUPPRESS_AMBUSH: Rule("1", "Z m"),
    Action.SUPPRESS_AMBUSHES: Rule("1", "Z"),
    # R02 § VI.4.1 p. 29 et annexe « Liste des ordres ».
    Action.DECLARE_JIHAD: Rule("1", "J:j"),
    Action.PROBE_VC: Rule("2", "F_f S M_m"),
    Action.PROBE_VI: Rule("2", "VI M_m S M_n"),
    Action.PROBE_VP: Rule("2", "VP M_m S M_n"),
    Action.SPY: Rule("3", "M_m C x E y"),
    Action.BUILD_VC: Rule("3", "M_m C x VC F_f"),
    Action.BUILD_VT: Rule("3", "M_m C x VT F_f"),
    Action.BUILD_VI: Rule("3", "M_m C x VI"),
    Action.BUILD_VP: Rule("3", "M_m C x VP"),
    # Construction et transformation de robots au poids 3, industries au poids 6.
    Action.BUILD_ROBOTS: Rule("3", "M_m C x R"),
    Action.ROBOTS_TO_VC: Rule("3", "M_m T x R F_f"),
    Action.ROBOTS_TO_VI: Rule("3", "M_m T x R VI"),
    Action.ROBOTS_TO_VP: Rule("3", "M_m T x R VP"),
    Action.RESEARCH_DEP: Rule("3", "M_m C x DEP"),
    Action.RESEARCH_CAR: Rule("3", "M_m C x CAR"),
    Action.RESEARCH_ATT: Rule("3", "M_m C x ATT"),
    Action.RESEARCH_DEF: Rule("3", "M_m C x DEF"),
    Action.RESEARCH_RAD: Rule("3", "M_m C x RAD"),
    Action.RESEARCH_ALI: Rule("3", "M_m C x ALI"),
    Action.RAISE_POPULATION_CAP: Rule("4", "M_m C x P"),
    Action.BUILD_INDUSTRY: Rule("6", "M_m C x I"),
    Action.CONVERT_VI_TO_INDUSTRY: Rule("7", "VI M_m C x I"),
    Action.ROBOTS_TO_INDUSTRY: Rule("6", "M_m T x R I"),
    Action.EMIGRATE: Rule("5", "M_m E x N M_n"),
    # R02 § IV.2 pp. 14–15.
    Action.EMIGRATE_CONVERTS: Rule("5", "M_m E x C M_n"),
    Action.EMIGRATE_POPULATIONS: Rule("5", "M_m E x P M_n"),
    # Émigration de robots, traitée comme une attaque de robots.
    Action.EMIGRATE_ROBOTS: Rule("5", "M_m E x R M_n"),
    Action.UNLOAD_MP: Rule("8", "F_f D (x) MP"),
    # « Les populations et robots déchargés par les flottes sont comptées comme des populations
    # émigrées » (§ VIII.1 p. 46, poids 5) ; chargement avec les MP au poids 13 (§ VIII.1 p. 47).
    Action.UNLOAD_POPULATION: Rule("5", "F_f D (x) N"),
    # « F_f D (x) C » et « F_f D (x) P », même poids que « D x N » (§ VIII.1 p. 46).
    Action.UNLOAD_CONVERTS: Rule("5", "F_f D (x) C"),
    Action.UNLOAD_POPULATIONS: Rule("5", "F_f D (x) P"),
    # « Les populations et robots déchargés par les flottes sont comptées comme des populations
    # émigrées » (§ VIII.1 p. 46) ; l'émigration de robots est traitée comme une attaque de robots (§ IV.2 p. 15).
    Action.UNLOAD_ROBOTS: Rule("5", "F_f D (x) R"),
    # R02 § V.3 p. 24, § VI.4.3 p. 31, § VIII.1 p. 46.
    Action.UNLOAD_PC: Rule("9", "F_f D (x) PC"),
    Action.UNLOAD_TREASURE: Rule("10", "T_t M"),
    Action.LOAD_TREASURE: Rule("12", "T_t F_f"),
    Action.VP_TO_VI: Rule("11", "M_m T x VP VI"),
    Action.VI_TO_VP: Rule("11", "M_m T x VI VP"),
    Action.TRANSFER_VI_TO_FLEET: Rule("11", "M_m T x VI F_f"),
    Action.TRANSFER_VP_TO_FLEET: Rule("11", "M_m T x VP F_f"),
    Action.TRANSFER_VC_TO_VI: Rule("11", "F_f T x VC VI"),
    Action.TRANSFER_VC_TO_VP: Rule("11", "F_f T x VC VP"),
    Action.TRANSFER_VC: Rule("11", "F_f T x VC F_g"),
    Action.TRANSFER_VT: Rule("11", "F_f T x VT F_g"),
    Action.CONVERT_VC_TO_VT: Rule("11", "F_f T x VC VT"),
    Action.CONVERT_VC_TO_VT_ON_FLEET: Rule("11", "F_f T x VC VT F_g"),
    Action.CONVERT_VI_TO_VT_ON_FLEET: Rule("11", "M_m T x VI VT F_f"),
    Action.CONVERT_VP_TO_VT_ON_FLEET: Rule("11", "M_m T x VP VT F_f"),
    Action.MEVA: Rule("12", "F_f E x VC P|CM"),
    Action.LOAD_MP: Rule("13", "F_f C (x) MP"),
    Action.LOAD_POPULATION: Rule("13", "F_f C (x) N"),
    # « Populations (N, C, R) » au poids 13 (§ VIII.1 p. 47).
    Action.LOAD_CONVERTS: Rule("13", "F_f C (x) C"),
    Action.LOAD_POPULATIONS: Rule("13", "F_f C (x) P"),
    # « Populations (N, C, R) » au poids 13, après les MP puis les non-convertis (§ VIII.1 p. 47).
    Action.LOAD_ROBOTS: Rule("13", "F_f C (x) R"),
    Action.MOVE: Rule("14", "F_f MM n", exclusive=True),
    Action.ROUTE: Rule("14", "F_f MM m n ... o", exclusive=True),
    Action.FIRE: Rule("14", "F_f * F_g", exclusive=True),
    Action.FIRE_PROTECTIONS: Rule("14", "F_f * M", exclusive=True),
    # Tirs sur les populations et les industries du monde d'orbite (§ VII.1.1 p. 36, § VIII.1 p. 47).
    Action.FIRE_POPULATIONS: Rule("14", "F_f * P", exclusive=True),
    Action.FIRE_INDUSTRIES: Rule("14", "F_f * I", exclusive=True),
    Action.CONDITIONAL_FIRE: Rule("14", "F_f ? F_g", exclusive=True),
    # Autres tirs conditionnels des flottes, tirs des VI et des VP d'un monde (NBL-D359 à NBL-D361).
    Action.CONDITIONAL_PROTECTIONS: Rule("14", "F_f ? M", exclusive=True),
    Action.CONDITIONAL_POPULATIONS: Rule("14", "F_f ? P", exclusive=True),
    Action.CONDITIONAL_INDUSTRIES: Rule("14", "F_f ? I", exclusive=True),
    Action.FIRE_VI: Rule("14", "VI M_m * F_f", exclusive=True),
    Action.FIRE_VP: Rule("14", "VP M_m * F_f", exclusive=True),
    Action.CONDITIONAL_VI: Rule("14", "VI M_m ? F_f", exclusive=True),
    Action.CONDITIONAL_VP: Rule("14", "VP M_m ? F_f", exclusive=True),
    Action.FIRE_VP_NONCONVERTS: Rule("14", "VP M_m * N", exclusive=True),
    Action.FIRE_VP_CONVERTS: Rule("14", "VP M_m * C", exclusive=True),
    Action.CONDITIONAL_VP_CONVERTS: Rule("14", "VP M_m ? C", exclusive=True),
    Action.ROBOT_ATTACK: Rule("14", "F_f T x R", exclusive=True),
    Action.DROP_BOMB: Rule("14", "F_f L BOMBE", exclusive=True),
    # « La construction de la bombe n'est pas exclusive » (§ VII.1.4 p. 39), poids 15 (§ VIII.1 p. 47).
    Action.BUILD_BOMB: Rule("15", "F_f C BOMBE"),
    Action.NAME_WORLD: Rule("16", 'M_m = "Nom"'),
    Action.PLUNDER_WORLD: Rule("16", "M_m P"),
    Action.GIFT_FLEET: Rule("17", "F_f C : j", exclusive=True),
    Action.GIFT_WORLD: Rule("17", "M_m C : j"),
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
RESEARCH_ACTIONS = MappingProxyType({Action.RESEARCH_DEP: Technology.DEP, Action.RESEARCH_CAR: Technology.CAR})
COMBAT_RESEARCH_ACTIONS = MappingProxyType({Action.RESEARCH_ATT: Technology.ATT, Action.RESEARCH_DEF: Technology.DEF})
OBSERVATION_RESEARCH_ACTIONS = MappingProxyType({Action.RESEARCH_RAD: Technology.RAD, Action.RESEARCH_ALI: Technology.ALI})
ALL_RESEARCH_ACTIONS = MappingProxyType({**RESEARCH_ACTIONS, **COMBAT_RESEARCH_ACTIONS, **OBSERVATION_RESEARCH_ACTIONS})
INDUSTRY_ACTIONS = frozenset((Action.BUILD_INDUSTRY, Action.CONVERT_VI_TO_INDUSTRY))
POSTURES = MappingProxyType({Action.SET_PEACE: True, Action.SET_WAR: False})
PLUNDER_DECLARATIONS = frozenset((Action.DECLARE_PLUNDERER, Action.REVOKE_PLUNDERER))
MP_LOADING_DECLARATIONS = frozenset((Action.GRANT_LOAD_MP, Action.REVOKE_LOAD_MP))
# Chargeur (« CP : j », « NCP : j ») et déchargeur (« DP : j », « NDP : j ») de populations (NBL-D119).
POPULATION_LOADING_DECLARATIONS = frozenset((Action.GRANT_LOAD_POPULATION, Action.REVOKE_LOAD_POPULATION))
POPULATION_UNLOADING_DECLARATIONS = frozenset((Action.GRANT_UNLOAD_POPULATION, Action.REVOKE_UNLOAD_POPULATION))
POPULATION_DECLARATIONS = POPULATION_LOADING_DECLARATIONS | POPULATION_UNLOADING_DECLARATIONS
# « A : j » et « E : j » (NBL-D170).
ALLIANCE_DECLARATIONS = frozenset((Action.DECLARE_ALLY, Action.DECLARE_ENEMY))
DIRECTIONAL_DECLARATIONS = (PLUNDER_DECLARATIONS | MP_LOADING_DECLARATIONS | POPULATION_DECLARATIONS
                            | ALLIANCE_DECLARATIONS)
# Ordres fermés dans une partie sans diplomatie (NBL-D469) : comme l'original, l'attitude des flottes et l'annulation d'embuscade aussi.
DIPLOMATIC_ACTIONS = (DIRECTIONAL_DECLARATIONS | set(POSTURES)
                      | {Action.GIFT_FLEET, Action.GIFT_WORLD, Action.SUPPRESS_AMBUSH, Action.SUPPRESS_AMBUSHES})
COMBAT_ACTIONS = frozenset((Action.FIRE, Action.CONDITIONAL_FIRE))
# Tirs d'une flotte sur les populations et les industries de son monde d'orbite (NBL-D145).
# « F_f ? P » et « F_f ? I » en font partie ; un tir déclenché devient le tir direct associé (NBL-D360).
WORLD_FIRE_ACTIONS = frozenset((Action.FIRE_POPULATIONS, Action.FIRE_INDUSTRIES, Action.CONDITIONAL_POPULATIONS,
                                Action.CONDITIONAL_INDUSTRIES))
PROTECTION_FIRES = frozenset((Action.FIRE_PROTECTIONS, Action.CONDITIONAL_PROTECTIONS))
CONDITIONAL_WORLD_FIRES = MappingProxyType({
    Action.CONDITIONAL_PROTECTIONS: Action.FIRE_PROTECTIONS,
    Action.CONDITIONAL_POPULATIONS: Action.FIRE_POPULATIONS,
    Action.CONDITIONAL_INDUSTRIES: Action.FIRE_INDUSTRIES,
})
# Tirs des vaisseaux de protection d'un monde (§ VII.1.1 p. 36), sur une flotte ou sur sa population (NBL-D359).
BATTERY_FLEET_FIRES = MappingProxyType({
    Action.FIRE_VI: "vi", Action.FIRE_VP: "vp", Action.CONDITIONAL_VI: "vi", Action.CONDITIONAL_VP: "vp"})
BATTERY_POPULATION_FIRES = frozenset((Action.FIRE_VP_NONCONVERTS, Action.FIRE_VP_CONVERTS,
                                      Action.CONDITIONAL_VP_CONVERTS))
BATTERY_FIRES = frozenset(BATTERY_FLEET_FIRES) | BATTERY_POPULATION_FIRES
SPY_CATEGORIES = tuple(str(number) for number in range(1, 10))  # § IV.4 p. 19.
MP_ACTIONS = frozenset((Action.UNLOAD_MP, Action.LOAD_MP))
# Les PC sont des MP de la cargaison déchargées au poids 9 (R02 § VI.4.3).
CARGO_ACTIONS = MP_ACTIONS | frozenset((Action.UNLOAD_PC,))
# Non-convertis chargés et déchargés par leur propriétaire, sur son propre monde (NBL-D108). NBL-D130 : convertis (« C x
# C », « D x C ») et populations au prorata (« C x P », « D x P »).
CONVERT_CARGO_ACTIONS = frozenset((Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS, Action.UNLOAD_CONVERTS,
                                   Action.UNLOAD_POPULATIONS))
# Robots chargés depuis son monde robotisé (« C x R ») et déchargés (« D x R »), comptés avec les populations : un
# chargement et un déchargement au plus par flotte et par tour, même place, mêmes refus (NBL-D136).
ROBOT_CARGO_ACTIONS = frozenset((Action.LOAD_ROBOTS, Action.UNLOAD_ROBOTS))
POPULATION_CARGO_ACTIONS = (frozenset((Action.LOAD_POPULATION, Action.UNLOAD_POPULATION)) | CONVERT_CARGO_ACTIONS
                            | ROBOT_CARGO_ACTIONS)
POPULATION_LOADS = frozenset((Action.LOAD_POPULATION, Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS,
                              Action.LOAD_ROBOTS))
POPULATION_UNLOADS = frozenset((Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS,
                                Action.UNLOAD_ROBOTS))
MOVEMENTS = frozenset((Action.MOVE, Action.ROUTE))
# R02 § IV.2 : « E x C » et « E x P », à côté de « E x N ».
CONVERT_EMIGRATIONS = frozenset((Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS))
EMIGRATIONS = frozenset((Action.EMIGRATE,)) | CONVERT_EMIGRATIONS
# R02 § VI.5.1 p. 32 : robots transformés en x/2 VC, VI ou VP au poids 3, en x/12 industries au
# poids 6 ; chaque ordre porte le nombre x de robots, multiple du diviseur (NBL-D78).
ROBOT_TRANSFORMS = MappingProxyType({
    Action.ROBOTS_TO_VC: ("vc", 2), Action.ROBOTS_TO_VI: ("vi", 2), Action.ROBOTS_TO_VP: ("vp", 2),
    Action.ROBOTS_TO_INDUSTRY: ("industries", 12),
})
ROBOT_ACTIONS = frozenset(ROBOT_TRANSFORMS) | {Action.BUILD_ROBOTS}
# Ordres d'un monde qui exigent sa possession dès l'ouverture (poids 1 à 6, et tirs de ses protections) (NBL-D369).
OPENING_WORLD_ORDERS = (BUILD_ACTIONS | frozenset(ALL_RESEARCH_ACTIONS) | INDUSTRY_ACTIONS | frozenset(WORLD_PROBES)
                        | EMIGRATIONS | ROBOT_ACTIONS | BATTERY_FIRES
                        | {Action.SUPPRESS_AMBUSH, Action.SPY, Action.RAISE_POPULATION_CAP, Action.EMIGRATE_ROBOTS})


@dataclass(frozen=True)
class Profile:
    rules: str = "classique-2002/1.0"
    slice: str = "complet/1"
    chose: bool = False
    show_foreign_scores: bool = False
    variants: tuple[str, ...] = ()


# Partie standard, les sept classes réunies (NBL-D268).
COMPLETE_PROFILE = Profile(slice="complet/1")
# Mode CRUEL (NBL-D468) : les règles ordinaires, sans les ordres de diplomatie sauf choix contraire.
CRUEL_PROFILE = Profile(slice="cruel/1")
# Écart à l'usage de chaque partie, choisi à sa création (NBL-D510).
WITHOUT_DIPLOMACY, WITH_DIPLOMACY = "sans-diplomatie", "avec-diplomatie"
CRUEL_TURNS = 20  # Durée fixe d’une partie CRUEL (NBL-D468).
# R02 § VI.6.2 : P met en valeur la population, CM la capacité minière.
MEVA_EFFECTS = ("P", "CM")


def profile_supported(profile: Profile) -> bool:
    """Une partie enregistrée avec des règles retirées depuis reste lisible, mais ne se joue plus."""
    allowed = {COMPLETE_PROFILE.slice: WITHOUT_DIPLOMACY, CRUEL_PROFILE.slice: WITH_DIPLOMACY}.get(profile.slice)
    return allowed is not None and profile in (Profile(slice=profile.slice), Profile(slice=profile.slice, variants=(allowed,)))


def game_profile(*, cruel: bool, diplomacy: Optional[bool] = None) -> Profile:
    """`diplomacy` : `None` suit l'usage, avec diplomatie en standard et sans en CRUEL."""
    if cruel:
        return replace(CRUEL_PROFILE, variants=(WITH_DIPLOMACY,)) if diplomacy else CRUEL_PROFILE
    return replace(COMPLETE_PROFILE, variants=(WITHOUT_DIPLOMACY,)) if diplomacy is False else COMPLETE_PROFILE


def is_cruel(profile: Profile) -> bool:
    return profile.slice == CRUEL_PROFILE.slice


def diplomacy_supported(profile: Profile) -> bool:
    """Faux : ni déclarations, ni cadeaux, ni flotte en paix, ni échanges entre joueurs (NBL-D469, NBL-D510)."""
    return WITH_DIPLOMACY in profile.variants if is_cruel(profile) else WITHOUT_DIPLOMACY not in profile.variants


# Motif d'issue d'un ordre de production que le budget du poids 1 ne couvre plus (NBL-D160).
HIDDEN_BUDGET_REFUSAL = "budget_du_poids_1_insuffisant"


def action_supported(profile: Profile, action: Action) -> bool:
    return diplomacy_supported(profile) or action not in DIPLOMATIC_ACTIONS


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
