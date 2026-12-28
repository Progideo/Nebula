"""Saisie sur connaissance publiée et projection individuelle après arbitrage."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field, fields as dataclass_fields, replace
from typing import Optional, Union

from nebula.regles.black_hole_turn import BlackHolePassage
from nebula.regles.capture_turn import posture_conflicts
from nebula.regles.errors import UnsupportedScenario
from nebula.regles.espionage import OwnStatistics, PublishedSurvey, published_survey, statistics
from nebula.regles.fallback import unforeseen_code
from nebula.regles.industry_turn import INDUSTRY_COST_ROLES, industry_cost_range
from nebula.regles.jihad_turn import jihad_conflicts
from nebula.regles.logistics_turn import repeated_logistics
from nebula.regles.order_checks import repeated_population_orders
from nebula.regles.order_shape import (
    declaration_conflicts, exclusive_conflicts, order_shape, plunder_conflicts, treasure_unload_conflicts,
    world_gift_conflicts,
)
from nebula.regles.orders import (
    ALL_RESEARCH_ACTIONS, BATTERY_FIRES, BATTERY_FLEET_FIRES, BUILD_ACTIONS, CARGO_ACTIONS, CATALOGUE,
    COMBAT_ACTIONS, DIRECTIONAL_DECLARATIONS, EMIGRATIONS, FLEET_BUILD_TYPES, INDUSTRY_ACTIONS,
    POPULATION_CARGO_ACTIONS, POPULATION_LOADS, POPULATION_UNLOADS, POSTURES, PROTECTION_FIRES, ROBOT_ACTIONS,
    ROBOT_CARGO_ACTIONS, ROBOT_TRANSFORMS, VESSEL_TRANSFERS, WORLD_BUILD_TYPES, WORLD_FIRE_ACTIONS, WORLD_PROBES,
    Action, Order, Profile, action_supported, profile_supported,
)
from nebula.regles.population import plan_capacity
from nebula.regles.published_names import PublishedNames
from nebula.regles.radar import radar_coordinates
from nebula.regles.report_mentions import FleetTrail, fleet_trails, report_scope
from nebula.regles.research_turn import dep_investment_limit, potential_dep
from nebula.regles.phases.arrivals import emigration_parts
from nebula.regles.result import BlackHoleOutcome, MpLoadOutcome, Resolution
from nebula.regles.route_turn import connected_path
from nebula.regles.state import MiningWorld, NamedWorld, PlunderedWorld
from nebula.regles.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from nebula.regles.treasure_scores import SpecialTreasure, museum_points
from nebula.regles.world_phase import valid_world_name
from .cargo_guard import cargo_loss_diagnostics


@dataclass(frozen=True)
class WorldDetails:
    owner: Optional[str]  # None signifie neutre seulement s'il existe des détails.
    population: int
    cap: int
    industries: int
    mp: int
    mining_capacity: int
    vp: int
    vi: int


@dataclass(frozen=True)
class MiningWorldDetails(WorldDetails):
    possession_turns: int


@dataclass(frozen=True)
class MevaWorldDetails(WorldDetails):
    """Indicateur public E du profil MEVA, publié à tout joueur qui voit le monde.

    R02 § VI.6.2 p. 33 (« visible par tous ») et NBL-D39 : valeur brute
    du compteur après les MEVA et les observations du tour, même au-delà de 8.
    """

    meva_count: int

    def __post_init__(self):
        if type(self.meva_count) is not int or self.meva_count < 0:
            raise ValueError("indicateur_meva_invalide")


@dataclass(frozen=True)
class ActiveMevaMineDetails(MevaWorldDetails):
    """T09z-e et NBL-D13 : industries actives au prochain tour d'une mine.

    Publié seulement au propriétaire observé, comme dans le profil D13, pour
    que l'aperçu connaisse le plafond de production du tour suivant.
    """

    active: int

    def __post_init__(self):
        super().__post_init__()
        if type(self.active) is not int or not 0 <= self.active <= min(self.industries, self.population, self.mp):
            raise ValueError("industrie_active_miniere_invalide")


@dataclass(frozen=True)
class ConvertedWorldDetails(WorldDetails):
    """Convertis présents sur un monde dont la population est publiée.

    R02 § III.1.5 p. 8 : `[P=86(167)/12C:"Miria"]`. Publié à tout joueur qui
    voit déjà la population de ce monde, jamais au-delà (profil M2). La Foi
    est l'identifiant de partie du Missionnaire, comme le propriétaire observé.
    """

    converts: int
    faith: str

    def __post_init__(self):
        _check_published_converts(self)


def _check_published_converts(details):
    if (type(details.converts) is not int or not 0 < details.converts <= details.population
            or type(details.faith) is not str or not details.faith.strip()):
        raise ValueError("convertis_publies_invalides")


@dataclass(frozen=True)
class IndustryWorldDetails(WorldDetails):
    """Classe du joueur seulement, jointe aux détails de son monde courant."""

    own_role: str


@dataclass(frozen=True)
class IndustryMineDetails(MiningWorldDetails):
    own_role: str


@dataclass(frozen=True)
class ConvertedMiningWorldDetails(MiningWorldDetails):
    """Lot M3 : convertis publiés avec la population d'une mine observée."""

    converts: int
    faith: str

    def __post_init__(self):
        _check_published_converts(self)


@dataclass(frozen=True)
class ConvertedIndustryWorldDetails(IndustryWorldDetails):
    """Lot M3 : convertis publiés au propriétaire, avec sa classe."""

    converts: int
    faith: str

    def __post_init__(self):
        _check_published_converts(self)


@dataclass(frozen=True)
class ConvertedIndustryMineDetails(IndustryMineDetails):
    """Lot M3 : convertis publiés au propriétaire d'une mine, avec sa classe."""

    converts: int
    faith: str

    def __post_init__(self):
        _check_published_converts(self)


# Détails qui publient des convertis, et variante convertie de chaque détail de base.
CONVERTED_DETAILS = (ConvertedWorldDetails, ConvertedMiningWorldDetails, ConvertedIndustryWorldDetails,
                     ConvertedIndustryMineDetails)
_CONVERTED_VARIANTS = {
    WorldDetails: ConvertedWorldDetails, MiningWorldDetails: ConvertedMiningWorldDetails,
    IndustryWorldDetails: ConvertedIndustryWorldDetails, IndustryMineDetails: ConvertedIndustryMineDetails,
}


@dataclass(frozen=True)
class ActiveIndustryMineDetails(IndustryMineDetails):
    """Industries actives au prochain tour, seulement pour le propriétaire observé."""

    active: int

    def __post_init__(self):
        if type(self.active) is not int or not 0 <= self.active <= min(self.industries, self.population, self.mp):
            raise ValueError("industrie_active_miniere_invalide")


@dataclass(frozen=True)
class ConvertedActiveIndustryMineDetails(ActiveIndustryMineDetails):
    """Lot M3 : convertis publiés au propriétaire d'une mine, avec l'activité D13."""

    converts: int
    faith: str

    def __post_init__(self):
        super().__post_init__()
        _check_published_converts(self)


CONVERTED_DETAILS += (ConvertedActiveIndustryMineDetails,)
_CONVERTED_VARIANTS[ActiveIndustryMineDetails] = ConvertedActiveIndustryMineDetails


def _check_published_robots(details):
    if type(details.robots) is not int or details.robots != details.population or not details.robots:
        raise ValueError("robots_publies_invalides")


@dataclass(frozen=True)
class RobotWorldDetails(WorldDetails):
    """Lot R3 : monde robotisé dont la population est publiée (R02 § III.1.5 p. 8, `[P=25R(167)]`).

    Robots et humains ne coexistent pas : `robots` égale la population publiée.
    Publié à tout joueur qui voit la population de ce monde, jamais au-delà (NBL-D75).
    """

    robots: int

    def __post_init__(self):
        _check_published_robots(self)


@dataclass(frozen=True)
class RobotMiningWorldDetails(MiningWorldDetails):
    """Lot R3 : mine robotisée observée."""

    robots: int

    def __post_init__(self):
        _check_published_robots(self)


@dataclass(frozen=True)
class RobotIndustryWorldDetails(IndustryWorldDetails):
    """Lot R3 : monde robotisé du joueur, avec sa classe."""

    robots: int

    def __post_init__(self):
        _check_published_robots(self)


@dataclass(frozen=True)
class RobotIndustryMineDetails(IndustryMineDetails):
    """Lot R3 : mine robotisée du joueur, avec sa classe."""

    robots: int

    def __post_init__(self):
        _check_published_robots(self)


@dataclass(frozen=True)
class RobotActiveIndustryMineDetails(ActiveIndustryMineDetails):
    """NBL-D348 (`complet/1`) : mine robotisée du joueur, avec l'activité retenue après l'extraction (NBL-D13)."""

    robots: int

    def __post_init__(self):
        _check_published_robots(self)


# Détails qui publient des robots, et variante robotisée de chaque détail de `robotron-robots/1`.
ROBOT_DETAILS = (RobotWorldDetails, RobotMiningWorldDetails, RobotIndustryWorldDetails, RobotIndustryMineDetails,
                 RobotActiveIndustryMineDetails)
_ROBOT_VARIANTS = {
    WorldDetails: RobotWorldDetails, MiningWorldDetails: RobotMiningWorldDetails,
    IndustryWorldDetails: RobotIndustryWorldDetails, IndustryMineDetails: RobotIndustryMineDetails,
    ActiveIndustryMineDetails: RobotActiveIndustryMineDetails,
}


def converted_details(details, count: int, faith: str):
    """Les mêmes détails publiés, avec `count` convertis à la Foi `faith`."""
    return _CONVERTED_VARIANTS[type(details)](**{f.name: getattr(details, f.name) for f in dataclass_fields(details)},
                                              converts=count, faith=faith)


def robot_details(details):
    """Les mêmes détails publiés, pour un monde dont toute la population est robotisée."""
    return _ROBOT_VARIANTS[type(details)](**{f.name: getattr(details, f.name) for f in dataclass_fields(details)},
                                          robots=details.population)


def lowest_population(details) -> int:
    """Population au plus bas après l'ouverture : tout l'excédent sur le plafond meurt, sauf des robots (NBL-D76)."""
    return details.population if robotized(details) else min(details.population, details.cap)


def robotized(details) -> bool:
    """Lot R3 : les détails publiés montrent un monde robotisé (`P=25R`)."""
    return isinstance(details, ROBOT_DETAILS)


@dataclass(frozen=True)
class WorldIntel:
    id: str
    seen_turn: Optional[int] = None  # None : signalé seulement.
    links: tuple[str, ...] = ()
    coordinates: Optional[tuple[int, int]] = None
    details: Optional[Union[
        WorldDetails, MiningWorldDetails, IndustryWorldDetails, IndustryMineDetails, ActiveIndustryMineDetails,
        MevaWorldDetails, ActiveMevaMineDetails, ConvertedWorldDetails, ConvertedMiningWorldDetails,
        ConvertedIndustryWorldDetails, ConvertedIndustryMineDetails, ConvertedActiveIndustryMineDetails,
        RobotWorldDetails, RobotMiningWorldDetails, RobotIndustryWorldDetails, RobotIndustryMineDetails, RobotActiveIndustryMineDetails,
    ]] = None


@dataclass(frozen=True)
class BombedWorldIntel(WorldIntel):
    """Lot R7 : monde vu au tour et détruit par la bombe « au moins une fois » (R02 notations p. 49, `M#28`).

    Publié à tout joueur qui voit le monde ce tour, comme ses détails (NBL-D100).
    """

    bombed: bool = True

    def __post_init__(self):
        if self.bombed is not True or type(self.seen_turn) is not int or self.details is None:
            raise ValueError("monde_bombe_publie_invalide")


@dataclass(frozen=True)
class BlackHoleIntel(WorldIntel):
    """Identification privée, sans détails ni voisinage. Position si autorisée séparément."""

    kind: str = "trou_noir"

    def __post_init__(self):
        if (self.kind != "trou_noir" or type(self.seen_turn) is not int or self.seen_turn < 0
                or self.links != () or self.details is not None):
            raise ValueError("identification_trou_noir_invalide")
        if self.coordinates is not None and (type(self.coordinates) is not tuple
                                             or len(self.coordinates) != 2
                                             or any(type(n) is not int or n < 0 for n in self.coordinates)):
            raise ValueError("identification_trou_noir_invalide")


@dataclass(frozen=True)
class NamedWorldIntel(WorldIntel):
    """Libellé observé à la même date que les détails, jamais sur un simple signalement."""

    name: str = ""

    def __post_init__(self):
        if (type(self.seen_turn) is not int or self.seen_turn < 0 or self.details is None
                or not valid_world_name(self.name)):
            raise ValueError("nom_de_monde_non_observe")


@dataclass(frozen=True)
class PlunderedWorldIntel(WorldIntel):
    """Décompte Pi du seul tour d'observation, sans identité du pilleur."""

    plunder_count: int = 0
    plunder_countdown: int = 0

    def __post_init__(self):
        if (type(self.seen_turn) is not int or self.seen_turn < 0 or self.details is None
                or type(self.plunder_count) is not int or self.plunder_count < 1
                or type(self.plunder_countdown) is not int or not 0 <= self.plunder_countdown <= 4):
            raise ValueError("pillage_de_monde_non_observe")


@dataclass(frozen=True)
class PlunderedNamedWorldIntel(NamedWorldIntel, PlunderedWorldIntel):
    def __post_init__(self):
        NamedWorldIntel.__post_init__(self)
        PlunderedWorldIntel.__post_init__(self)


@dataclass(frozen=True)
class PlunderedBombedWorldIntel(BombedWorldIntel, PlunderedWorldIntel):
    """NBL-D319 (`complet/1`) : monde bombé puis pillé à nouveau ; la marque `M#` et le décompte `Pi` sont publiés
    ensemble (R02 § VII.1.4 p. 39 : un monde bombé est « vierge de pillage », il peut donc être pillé de nouveau)."""

    def __post_init__(self):
        BombedWorldIntel.__post_init__(self)
        PlunderedWorldIntel.__post_init__(self)


@dataclass(frozen=True)
class OwnFleet:
    id: str
    world: str
    vc: int
    vt: int
    cargo_mp: int


@dataclass(frozen=True)
class OwnPosturedFleet(OwnFleet):
    """Attitude déjà publiée de sa propre flotte dans les profils de capture."""

    peaceful: bool


@dataclass(frozen=True)
class OwnBombFleet(OwnPosturedFleet):
    """Lot R7 : sa propre flotte, qui transporte la bombe (R02 § VII.1.4 p. 39, `F#48`)."""

    bomb: bool = True

    def __post_init__(self):
        if self.bomb is not True:
            raise ValueError("bombe_publiee_invalide")


@dataclass(frozen=True)
class OwnPopulationFleet(OwnPosturedFleet):
    """Lot C1 : sa propre flotte, qui transporte des non-convertis (R02 § V.3 p. 23, `[7N]`, NBL-D112).

    Publiée seulement quand elle en transporte au moins un ; jamais pour une flotte d'autrui (`[?]`, p. 52).
    """

    population: int

    def __post_init__(self):
        if type(self.population) is not int or self.population < 1:
            raise ValueError("cargaison_populations_publiee_invalide")


@dataclass(frozen=True)
class OwnConvertFleet(OwnPosturedFleet):
    """Lot C5 : sa propre flotte, qui transporte des convertis de sa Foi (R02 § V.3 p. 23, `[2,7N,3C]`, NBL-D130).

    `population` : non-convertis à bord, 0 compris ; `converts` : au moins 1. Une flotte sans converti reste
    publiée en `OwnPopulationFleet` ; jamais pour une flotte d'autrui (`[?]`, p. 52, NBL-D112).
    """

    population: int
    converts: int

    def __post_init__(self):
        if (type(self.population) is not int or self.population < 0 or type(self.converts) is not int
                or self.converts < 1):
            raise ValueError("cargaison_convertis_publiee_invalide")


@dataclass(frozen=True)
class OwnRobotFleet(OwnPosturedFleet):
    """Lot R8 : sa propre flotte, qui transporte des robots (R02 § V.3 p. 23, `[2,7N,2R]`, NBL-D136).

    `population` : non-convertis à bord, 0 compris ; `robots` : au moins 1. Une flotte sans robot reste publiée
    en `OwnPopulationFleet` ; jamais pour une flotte d'autrui (`[?]`, p. 52, NBL-D112).
    """

    population: int
    robots: int

    def __post_init__(self):
        if (type(self.population) is not int or self.population < 0 or type(self.robots) is not int
                or self.robots < 1):
            raise ValueError("cargaison_robots_publiee_invalide")


@dataclass(frozen=True)
class OwnMixedFleet(OwnConvertFleet):
    """NBL-D342 (PC13) : sa propre flotte, qui transporte à la fois des convertis de sa Foi et des robots (`[2,7N,3C,2R]`).

    Dans `complet/1` seulement : un Missionnaire qui reçoit une flotte chargée de robots peut y charger ses convertis.
    """

    robots: int

    def __post_init__(self):
        super().__post_init__()
        if type(self.robots) is not int or self.robots < 1:
            raise ValueError("cargaison_robots_publiee_invalide")


@dataclass(frozen=True)
class OwnLoadedBombFleet(OwnPosturedFleet):
    """NBL-D368 (`complet/1`) : sa propre flotte, qui transporte la bombe et des populations ou des robots."""

    population: int
    converts: int
    robots: int
    bomb: bool = True  # Distingue l'enregistrement d'`OwnMixedFleet` : le point de reprise n'écrit pas le type.

    def __post_init__(self):
        held = (self.population, self.converts, self.robots)
        if self.bomb is not True or any(type(count) is not int or count < 0 for count in held) or not any(held):
            raise ValueError("cargaison_populations_publiee_invalide")


def carried_population(fleet) -> int:
    """Lot C1 : non-convertis publiés dans sa propre flotte (0 hors du profil ou sans cargaison)."""
    return fleet.population if isinstance(
        fleet, (OwnPopulationFleet, OwnConvertFleet, OwnRobotFleet, OwnLoadedBombFleet)) else 0


def carried_robots(fleet) -> int:
    """Lot R8 : robots publiés dans sa propre flotte (0 hors du profil ou sans robot)."""
    return fleet.robots if isinstance(fleet, (OwnRobotFleet, OwnMixedFleet, OwnLoadedBombFleet)) else 0


def carried_converts(fleet) -> int:
    """Lot C5 : convertis publiés dans sa propre flotte (0 hors du profil ou sans converti)."""
    return fleet.converts if isinstance(fleet, (OwnConvertFleet, OwnLoadedBombFleet)) else 0


def published_cargo(fleet) -> tuple[int, int, int, int]:
    """(MP, non-convertis, convertis, robots) publiés dans sa propre flotte."""
    return getattr(fleet, "cargo_mp", 0), carried_population(fleet), carried_converts(fleet), carried_robots(fleet)


def carried_people(fleet) -> int:
    """Lots C1, C5 et R8 : cargaison publiée hors MP dans sa propre flotte, non-convertis, convertis et robots.

    Tous occupent la place (« Les MP et les populations ont un encombrement de 1 », § V.3 p. 23).
    """
    return carried_population(fleet) + carried_converts(fleet) + carried_robots(fleet)


@dataclass(frozen=True)
class _KnowledgeData:
    game: str
    player: str
    turn: int
    dep: int
    worlds: tuple[Union[WorldIntel, BlackHoleIntel, NamedWorldIntel, PlunderedWorldIntel, PlunderedNamedWorldIntel,
                        BombedWorldIntel, PlunderedBombedWorldIntel], ...]
    own_fleets: tuple[Union[OwnFleet, OwnPosturedFleet, OwnBombFleet, OwnPopulationFleet, OwnConvertFleet,
                            OwnRobotFleet, OwnMixedFleet, OwnLoadedBombFleet], ...]
    encounters: tuple[str, ...] = ()


@dataclass(frozen=True)
class Knowledge(_KnowledgeData):
    """Connaissance déjà publiée, fournie par l'appelant de confiance."""


def published_links(worlds: tuple[WorldIntel, ...]) -> dict[str, tuple[str, ...]]:
    """Voisins de chaque monde publié. Une liaison lue sur un seul de ses deux mondes vaut dans les deux sens (NBL-D413) :
    un monde signalé, jamais observé, n'en publie aucune lui-même. Un trou noir identifié n'a pas de suite (NBL-D367)."""
    found: dict[str, set[str]] = {w.id: set(w.links) for w in worlds}
    for world in worlds:
        for step in world.links:
            if step in found:
                found[step].add(world.id)
    return {w.id: () if isinstance(w, BlackHoleIntel) else tuple(sorted(found[w.id])) for w in worlds}


@dataclass(frozen=True)
class ProjectedKnowledge(_KnowledgeData):
    """Prochaine vue candidate. Ce type n'est pas accepté à la saisie."""


@dataclass(frozen=True)
class Diagnostic:
    severity: str
    code: str
    orders: tuple[str, ...] = ()


@dataclass(frozen=True)
class Review:
    diagnostics: tuple[Diagnostic, ...]

    @property
    def accepted(self) -> bool:
        return not any(d.severity == "erreur" for d in self.diagnostics)


def _require_published(view):
    if type(view) is not Knowledge:
        raise TypeError("connaissance_publiee_requise")


def _industry_role(details):
    if isinstance(details, (IndustryWorldDetails, IndustryMineDetails)) and details.own_role in INDUSTRY_COST_ROLES:
        return details.own_role
    return None


def merchant_is_published(view: Knowledge) -> bool:
    """La classe est fixe et ne se déduit que des données propres déjà publiées."""
    return {_industry_role(w.details) for w in view.worlds
            if w.details and w.details.owner == view.player} - {None} == {"marchand"}


def validate(
    view: Knowledge, profile: Profile, orders: tuple[Order, ...], *,
    foreign_fleets: tuple[Union["DetailedFleet", "TotalFleet"], ...] = (),
    own_unloadable_treasures: frozenset[str] = frozenset(),
    own_role: Optional[str] = None,
    own_car: Optional[int] = None,
) -> Review:
    """Valide la vue publiée, avec une autorisation propre optionnelle au dépôt.

    `own_role` : classe du joueur lui-même, que le dépôt tient de sa fiche (NBL-D104). Elle fixe
    le coût des industries quand le rapport ne la publie pas (rapport du tour zéro, Pirate).
    `own_car` : CAR de la fiche du joueur, que le dépôt passe aussi (NBL-D157) : elle borne la place
    d'une flotte qui charge des MP. Sans elle (aperçu), seule une flotte sans VT est bornée.
    """
    _require_published(view)
    if not profile_supported(profile):
        return Review((Diagnostic("erreur", "profil_hors_tranche"),))
    if not isinstance(orders, tuple) or any(not order_shape(o) or o.player != view.player for o in orders):
        return Review((Diagnostic("erreur", "ordre_mal_forme_ou_non_autorise"),))
    if len({o.id for o in orders}) != len(orders):
        return Review((Diagnostic("erreur", "identifiant_ordre_duplique"),))

    diagnostics = [Diagnostic("erreur", "ordres_exclusifs", ids) for ids in exclusive_conflicts(orders)]
    eligible_postures = tuple(o for o in orders if o.action in POSTURES and action_supported(profile, o.action))
    diagnostics.extend(Diagnostic("erreur", "postures_incompatibles", ids)
                       for ids in posture_conflicts(eligible_postures, POSTURES))
    diagnostics.extend(Diagnostic("erreur", "pillages_multiples_meme_monde", ids)
                       for ids in plunder_conflicts(orders))
    diagnostics.extend(Diagnostic("erreur", "cadeaux_monde_multiples", ids)
                       for ids in world_gift_conflicts(orders))
    diagnostics.extend(Diagnostic("erreur", "dechargements_tresor_multiples", ids)
                       for ids in treasure_unload_conflicts(orders))
    diagnostics.extend(Diagnostic("erreur", "declarations_de_jihad_multiples", ids)
                       for ids in jihad_conflicts(orders, Action.DECLARE_JIHAD))
    diagnostics.extend(Diagnostic("erreur", "declarations_contradictoires", ids)
                       for ids in declaration_conflicts(tuple(o for o in orders if action_supported(profile, o.action))))
    worlds = {w.id: w for w in view.worlds}
    graph = {}
    if any(o.action is Action.ROUTE for o in orders):
        graph = published_links(view.worlds)
    fleets = {f.id: f for f in view.own_fleets}
    # NBL-D384 (`complet/1`) : on construit aussi sur la flotte d'un autre joueur, ou du neutre, en orbite de son monde.
    buildable = ({f.id: f.world for f in foreign_fleets}) | {
        ident: f.world for ident, f in fleets.items()}
    known_treasure_targets = (set(fleets) | {f.id for f in foreign_fleets})
    expenses, conversions = defaultdict(list), defaultdict(list)
    robot_claims = defaultdict(list)
    robot_arrivals = Counter()  # Lot R6 : robots émigrés par l'auteur vers chaque monde.
    meva_claims = defaultdict(list)
    potential_captures = set()
    logistics = []
    protection_targets = defaultdict(list)
    planned_capacity = Counter()
    population_orders = []  # Lot C1 : « F_f C (x) N » et « F_f D (x) N ».

    def fresh_details(w):
        return w.details if w and w.seen_turn == view.turn else None

    def owned_details(w):
        details = fresh_details(w)
        return details if details and details.owner == view.player else None

    def can_build(order):
        world = worlds.get(order.subject)
        if owned_details(world) is None:
            return False
        if order.action in WORLD_BUILD_TYPES:
            return True
        return buildable.get(order.target) == world.id

    planned_fleet_builds, planned_protection = Counter(), Counter()
    probes = defaultdict(list)
    world_probes = defaultdict(list)

    def can_probe(order):
        fleet = fleets.get(order.subject)
        origin = worlds.get(fleet.world) if fleet else None
        return origin is not None and order.target in origin.links

    def can_probe_from_world(order):
        origin = worlds.get(order.subject)
        return owned_details(origin) is not None and order.target in origin.links and order.target in worlds

    def world_stock(ident, details, ship):
        return getattr(details, ship) + planned_protection[ident, ship] - len(world_probes.get((ident, ship), ()))

    def robot_refusal(order):
        """Lot R4 : motif de refus d'un ordre de robots d'après le rapport publié, ou None."""
        details = owned_details(worlds.get(order.subject))
        if details is None:
            return "robots_monde_non_possede"
        if getattr(details, "own_role", None) != "robotron":
            return "robots_reserves_au_robotron"
        if not robotized(details) and not (order.action is Action.BUILD_ROBOTS):
            return "robots_monde_humain"  # NBL-D77 (§ III.1.5 p. 8) ; NBL-D389 : la construction, dans `complet/1`.
        if order.action in ROBOT_TRANSFORMS and order.amount % ROBOT_TRANSFORMS[order.action][1]:
            return "robots_quantite_non_multiple"  # NBL-D78.
        if order.action is Action.ROBOTS_TO_VC:
            if buildable.get(order.target) != order.subject:
                return "construction_source_ou_flotte_non_autorisee"
        return None

    def robot_emigration_refusal(order):
        """Lot R6 : motif de refus d'une émigration de robots d'après le rapport publié, ou None."""
        source = worlds.get(order.subject)
        details = owned_details(source)
        if (details is None or type(order.target) is not str or order.target not in source.links
                or type(order.amount) is not int or order.amount <= 0):
            return "source_ou_liaison_non_autorisee"
        if not robotized(details):
            return "emigration_robots_monde_humain"  # NBL-D90 : seule une population de robots émigre en robots.
        target = worlds.get(order.target)
        if isinstance(target, BlackHoleIntel):
            return "emigration_trou_noir_hors_tranche"
        arrival = fresh_details(target)
        if arrival is None:
            return "emigration_robots_monde_non_observe_hors_tranche"  # NBL-D93 : issue inconnue.
        if any(e.action in EMIGRATIONS and e.target == order.target for e in orders):
            return "emigration_robots_et_populations_hors_tranche"
        if any(
                (e.action is Action.UNLOAD_POPULATION
                 # NBL-D334 : de même pour les convertis (« D x C », « D x P ») dans `complet/1`.
                 or e.action in (Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS))
                and e.subject in fleets and fleets[e.subject].world == order.target
                for e in orders):
            # Lot C4 (NBL-D128) : des non-convertis déchargés comptent comme des émigrés (§ VIII.1 p. 46).
            return "emigration_robots_et_populations_hors_tranche"
        return None

    for order in orders:
        if (order.action in ROBOT_TRANSFORMS and action_supported(profile, order.action)
                and robot_refusal(order) is None):
            # Lot R4 : les VC, VI et VP transformés au poids 3 sont disponibles aux poids suivants.
            made = order.amount // ROBOT_TRANSFORMS[order.action][1]
            if order.action is Action.ROBOTS_TO_VC:
                planned_fleet_builds[order.target, "vc"] += made
            elif order.action is not Action.ROBOTS_TO_INDUSTRY:
                planned_protection[order.subject, ROBOT_TRANSFORMS[order.action][0]] += made
        if order.action not in BUILD_ACTIONS or not action_supported(profile, order.action) or not can_build(order):
            continue
        if order.action in FLEET_BUILD_TYPES:
            planned_fleet_builds[order.target, FLEET_BUILD_TYPES[order.action]] += order.amount
        else:
            planned_protection[order.subject, WORLD_BUILD_TYPES[order.action]] += order.amount
    ordered = sorted(orders, key=lambda order: order.id)
    available_dep = view.dep
    investments = tuple(o for o in ordered if o.action is Action.RESEARCH_DEP
                        and owned_details(worlds.get(o.subject)) is not None)
    up = sum(o.amount for o in investments)
    roles = ({_industry_role(owned_details(w)) for w in worlds.values()} - {None})
    # La classe propre (NBL-D104) fixe le plafond quand le rapport ne la publie pas.
    role = (next(iter(roles)) if len(roles) == 1 else None) or own_role
    if up > dep_investment_limit(view.dep, role):
        diagnostics.append(Diagnostic("erreur", "up_au_dela_du_plafond", tuple(o.id for o in investments)))
    else:
        earliest = role or "marchand"
        available_dep = potential_dep(view.dep, up, earliest)
    for order in ordered:
        if order.action is Action.PROBE_VC and can_probe(order):
            probes[order.subject].append(order.id)
        elif (order.action in WORLD_PROBES and action_supported(profile, order.action)
              and can_probe_from_world(order)):
            world_probes[order.subject, WORLD_PROBES[order.action]].append(order.id)

    neighbours = {f.id: f.world for f in foreign_fleets if f.owner not in (None, view.player)}
    # NBL-D347 : dans `complet/1`, une flotte neutre est aussi une cible.
    fire_targets = ({f.id: f.world for f in foreign_fleets if f.owner != view.player})
    # NBL-D164 (lot P8) : flottes d'autrui publiées sans vaisseau (enveloppes vides).
    published_empty = {f.id for f in foreign_fleets
                       if not (f.total if isinstance(f, TotalFleet) else f.vc + f.vt)}
    locations = {**neighbours, **{key: fleet.world for key, fleet in fleets.items()}}
    neutral_locations = ({f.id: f.world for f in foreign_fleets if f.owner is None})
    fleet_claims = defaultdict(list)
    world_claims = defaultdict(list)
    known_receipts = Counter()
    known_withdrawals = Counter()
    local_vt = Counter()
    merchant_sources = set()
    invalid_transfers = set()
    neutral_protections = set()
    known_merchant = (merchant_is_published(view)
                                                                 or own_role == "marchand")

    lot_outcomes = {}

    def own_lot_wins(target):
        """La cible peut-elle revenir au donneur par son propre lot d'émigration ?

        Hors lot M4, toute émigration vers un monde neutre ou inconnu suffit (base).
        Lot M4 (NBL-D53, NBL-D54) : les convertis émigrés comptent pour leur Foi.
        Le donneur ne compte la cible comme capture potentielle que si ses propres
        émigrants (non-convertis, plus ses convertis s'il est la Foi du monde de
        départ) l'emportent strictement sur la part de chaque autre Foi de son lot,
        dans tous les cas de surpopulation d'ouverture du monde de départ (jusqu'à
        l'excédent mort, dans l'une ou l'autre catégorie). Égalité ou Foi gagnante :
        pas de capture potentielle. Les émigrants des autres joueurs restent, comme
        dans la base, une condition à vérifier au poids 5.
        """
        if target in lot_outcomes:
            return lot_outcomes[target]
        cases = []
        for subject in sorted({o.subject for o in ordered if o.action in EMIGRATIONS and o.target == target}):
            details = owned_details(worlds.get(subject))
            if details is None:
                continue  # Ordre refusé par ailleurs : il ne part pas.
            claims = [o for o in ordered if o.action in EMIGRATIONS and o.subject == subject]
            converted = details.converts if isinstance(details, CONVERTED_DETAILS) else 0
            faith = details.faith if converted else None
            nonconverted = details.population - converted
            excess = max(0, details.population - details.cap) if converted else 0
            outcomes = []
            for dead_c in range(min(excess, converted) + 1):
                for dead_n in range(min(excess - dead_c, nonconverted) + 1):
                    try:
                        parts = emigration_parts(claims, nonconverted - dead_n, converted - dead_c)
                    except UnsupportedScenario:
                        continue  # Quantités refusées au dépôt par ailleurs.
                    own = sum(parts[o.id][0] for o in claims if o.target == target)
                    conv = sum(parts[o.id][1] for o in claims if o.target == target)
                    outcomes.append((own + conv, 0) if faith == view.player else (own, conv))
            if not outcomes:
                lot_outcomes[target] = False
                return False
            cases.append((faith, outcomes))
        rivals = {faith for faith, _ in cases} - {None, view.player}
        wins = bool(cases) and all(
            sum(min(own - (conv if faith == rival else 0) for own, conv in outcomes)
                for faith, outcomes in cases) > 0
            for rival in rivals | {None})
        lot_outcomes[target] = wins
        return wins

    # Lot C4 (NBL-D126) : un déchargement non nul sur un monde neutre vu au tour, que l'ouverture peut laisser
    # sans population, peut le prendre au poids 5, comme une émigration.
    # NBL-D396 : dans `complet/1`, les convertis déchargés aussi, et sur une mine.
    landings = (Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS)
    for order in orders:
        fleet = fleets.get(order.subject) if order.action in landings else None
        details = fresh_details(worlds.get(fleet.world)) if fleet is not None else None
        if (details is not None and details.owner is None
                and not lowest_population(details) and (order.amount or _unload_pool(order.action, fleet))):
            potential_captures.add(fleet.world)
    # Lire les émigrations connues avant de classer une source de poids 11.
    for order in ordered:
        if order.action not in EMIGRATIONS:
            continue
        origin, target = worlds.get(order.subject), worlds.get(order.target)
        if (owned_details(origin) is not None and order.target in origin.links
                and not isinstance(target, BlackHoleIntel)
                and (target is None or target.seen_turn != view.turn or not target.details
                     or target.details.owner is None)
                and own_lot_wins(order.target)):
            potential_captures.add(order.target)
    for order in ordered:
        rule = VESSEL_TRANSFERS.get(order.action)
        if rule is None:
            continue
        if rule.merchant_only and (not known_merchant or not action_supported(profile, order.action)):  # NBL-D449
            invalid_transfers.add(order.id)
            continue
        if rule.source_world:
            world = worlds.get(order.subject)
            orbit = order.subject if world is not None and not isinstance(world, BlackHoleIntel) and (
                owned_details(world) is not None or order.subject in potential_captures
            ) else None
        else:
            fleet = fleets.get(order.subject)
            orbit = fleet.world if fleet is not None else None
        destination = locations.get(order.target)
        if destination is None:  # NBL-D449
            destination = neutral_locations.get(order.target)
        if (orbit is None or isinstance(worlds.get(orbit), BlackHoleIntel)
                or not rule.destination_world and not rule.same_fleet and (destination != orbit
                    or not rule.source_world and order.target == order.subject)):
            invalid_transfers.add(order.id)
            continue
        if rule.source_world:
            world_claims[order.subject, rule.source_ship].append(order)
        else:
            fleet_claims[order.subject, rule.source_ship].append(order)
            known_withdrawals[order.subject] += order.amount
            if rule.merchant_only:
                merchant_sources.add(order.subject)
        if rule.same_fleet:
            local_vt[order.subject] += order.amount
            known_receipts[order.subject] += order.amount
        elif not rule.destination_world and order.target in fleets:
            known_receipts[order.target] += order.amount

    def own_stock(fleet, ship):
        return (getattr(fleet, ship) + planned_fleet_builds[fleet.id, ship]
                - (len(probes.get(fleet.id, ())) if ship == "vc" else 0))

    def ships_after_construction(fleet):
        return own_stock(fleet, "vc") + own_stock(fleet, "vt")

    def available_ships(fleet):
        return (ships_after_construction(fleet)
                - known_withdrawals[fleet.id] + known_receipts[fleet.id])

    def potential_external_receipt(fleet):
        if fleet.world in neighbours.values():
            return True
        orbit = worlds.get(fleet.world)
        return bool(orbit and orbit.seen_turn == view.turn and orbit.details
                    and orbit.details.owner not in (None, view.player))

    for o in ordered:
        if not action_supported(profile, o.action):
            diagnostics.append(Diagnostic("erreur", "ordre_hors_tranche", (o.id,)))
        elif o.action in DIRECTIONAL_DECLARATIONS:
            continue  # La liaison au nom officiel appartient au dépôt, pas à la carte.
        elif o.action in POSTURES:
            if o.subject not in fleets:
                diagnostics.append(Diagnostic("erreur", "posture_flotte_non_possedee", (o.id,)))
        elif o.action is Action.GIFT_FLEET:
            # NBL-D398 : dans `complet/1`, aussi une flotte vue que l'auteur compte prendre ou pirater ce tour.
            seizable = any(f.id == o.subject for f in foreign_fleets)
            if o.subject not in fleets and not seizable or type(o.target) is not str or not o.target.strip() or o.amount is not None:
                diagnostics.append(Diagnostic("erreur", "ordre_de_cadeau_invalide", (o.id,)))
        elif o.action is Action.LOAD_TREASURE:
            # L'inventaire et la détention au poids 12 ne sont pas des
            # données du brouillon, y compris après une dépose au poids 10.
            if o.target not in known_treasure_targets:
                diagnostics.append(Diagnostic("erreur", "flotte_destinataire_indisponible", (o.id,)))
        elif o.action is Action.UNLOAD_TREASURE:
            if o.subject not in own_unloadable_treasures:
                diagnostics.append(Diagnostic("erreur", "tresor_a_decharger_indisponible", (o.id,)))
        elif o.action is Action.GIFT_WORLD:
            if o.subject not in worlds or isinstance(worlds[o.subject], BlackHoleIntel):
                diagnostics.append(Diagnostic("erreur", "monde_a_offrir_indisponible", (o.id,)))
        elif o.action is Action.DECLARE_JIHAD:
            # NBL-D62 : seul un joueur rencontré peut être visé ; un pseudonyme inconnu, le
            # sien ou un joueur jamais rencontré reçoivent le même refus, sans divulgation.
            if o.target == view.player or o.target not in view.encounters:
                diagnostics.append(Diagnostic("erreur", "cible_de_jihad_non_autorisee", (o.id,)))
        elif o.action is Action.SUPPRESS_AMBUSH:
            # NBL-D437 : dans `complet/1`, « Z m » ne retient que les vaisseaux de l'auteur, sur tout monde qu'il connaît.
            if (o.subject not in worlds):
                diagnostics.append(Diagnostic("erreur", "annulation_embuscade_monde_non_possede", (o.id,)))
        elif o.action is Action.NAME_WORLD:
            site = worlds.get(o.subject)
            details = fresh_details(site)
            if site is None or isinstance(site, BlackHoleIntel):
                diagnostics.append(Diagnostic("erreur", "monde_a_nommer_indisponible", (o.id,)))
        elif o.action is Action.PLUNDER_WORLD:
            site = worlds.get(o.subject)
            if site is None or isinstance(site, BlackHoleIntel):
                diagnostics.append(Diagnostic("erreur", "monde_a_piller_indisponible", (o.id,)))
            elif (isinstance(site, PlunderedWorldIntel) and site.seen_turn == view.turn
                  and site.plunder_countdown > 1):
                diagnostics.append(Diagnostic("erreur", "pillage_monde_en_recuperation", (o.id,)))
        elif o.action is Action.PROBE_VC:
            if not can_probe(o):
                diagnostics.append(Diagnostic("erreur", "sondage_flotte_ou_liaison_non_autorisee", (o.id,)))
        elif o.action in WORLD_PROBES:
            if not can_probe_from_world(o):
                diagnostics.append(Diagnostic("erreur", "sondage_monde_ou_liaison_non_autorise", (o.id,)))
        elif o.action in BUILD_ACTIONS:
            if not can_build(o):
                diagnostics.append(Diagnostic("erreur", "construction_source_ou_flotte_non_autorisee", (o.id,)))
            else:
                expenses[o.subject].append(o)
        elif o.action in ROBOT_ACTIONS:
            reason = robot_refusal(o)
            if reason is not None:
                diagnostics.append(Diagnostic("erreur", reason, (o.id,)))
            else:
                robot_claims[o.subject].append(o)
                if o.action is Action.BUILD_ROBOTS:
                    if not robotized(owned_details(worlds[o.subject])):
                        diagnostics.append(Diagnostic("condition", "robots_attaquent_le_monde", (o.id,)))  # NBL-D389
                    expenses[o.subject].append(o)  # 1 UP par robot, budget commun du poids 3.
        elif o.action in ALL_RESEARCH_ACTIONS:
            if owned_details(worlds.get(o.subject)) is None:
                diagnostics.append(Diagnostic("erreur", "recherche_monde_non_possede", (o.id,)))
            else:
                expenses[o.subject].append(o)
                diagnostics.append(Diagnostic("condition", "credit_de_recherche_non_publie", (o.id,)))
        elif o.action is Action.RAISE_POPULATION_CAP:
            if owned_details(worlds.get(o.subject)) is None:
                diagnostics.append(Diagnostic("erreur", "agrandissement_monde_non_possede", (o.id,)))
            else:
                expenses[o.subject].append(o)
                planned_capacity[o.subject] += o.amount
        elif o.action in INDUSTRY_ACTIONS:
            details = owned_details(worlds.get(o.subject))
            if details is None:
                diagnostics.append(Diagnostic("erreur", "industrie_monde_non_possede", (o.id,)))
            else:
                claims = conversions if o.action is Action.CONVERT_VI_TO_INDUSTRY else expenses
                claims[o.subject].append(o)
                if not (_industry_role(details) or own_role):  # La fiche suffit (NBL-D257).
                    diagnostics.append(Diagnostic("condition", "cout_classe_non_publie", (o.id,)))
        elif o.action is Action.EMIGRATE_ROBOTS:
            # Lot R6 (R02 § IV.2 p. 15, § VII.4 p. 44) : « M_m E x R M_n » (NBL-D90 à NBL-D93). Le monde d'arrivée
            # doit être vu au tour, avec sa population (prudence de NBL-D93).
            reason = robot_emigration_refusal(o)
            if reason is not None:
                diagnostics.append(Diagnostic("erreur", reason, (o.id,)))
            else:
                expenses[o.subject].append(o)  # 1 UP par robot, budget commun du poids 3.
                robot_claims[o.subject].append(o)
                robot_arrivals[o.target] += o.amount
        elif o.action in EMIGRATIONS:
            w = worlds.get(o.subject)
            if (owned_details(w) is None or o.target not in w.links
                    or isinstance(worlds.get(o.target), BlackHoleIntel)):
                diagnostics.append(Diagnostic("erreur", "source_ou_liaison_non_autorisee", (o.id,)))
            else:
                expenses[o.subject].append(o)
                # NBL-D76 : ni « E x N » depuis un monde robotisé (« E x R » attend le lot R6), ni
                # humains vers un monde robotisé (conflit des lots R5 et R6). Aucun ordre de R3 ni de R4
                # ne retire de robots : des robots observés, même lors d'un tour précédent, y sont encore.
                # Lot R5 (NBL-D87) : l'attaque de robots fait varier l'ensemble ; un monde vu robotisé plus tôt
                # a pu se vider, mais le refus reste prudent : l'accepter arrêterait le tour entier dans le cas
                # le plus probable, où le monde est encore robotisé.
                if robotized(owned_details(w)):
                    # Lot R6 (NBL-D90) : les robots émigrent par « E x R » ; « E x N » n'y trouve personne.
                    code = "emigration_non_convertis_monde_robotise"
                    diagnostics.append(Diagnostic("erreur", code, (o.id,)))
                target = worlds.get(o.target)
                if target is not None and robotized(target.details):
                    diagnostics.append(Diagnostic("erreur", "emigration_vers_monde_robotise_hors_tranche",
                                                  (o.id,)))
                target = worlds.get(o.target)
                if ((not target or target.seen_turn != view.turn or not target.details or target.details.owner is None)
                        and own_lot_wins(o.target)):
                    potential_captures.add(o.target)
        elif o.action in VESSEL_TRANSFERS:
            if o.id in invalid_transfers:
                reason = ("protection_de_monde_neutre_hors_tranche" if o.id in neutral_protections
                          else "transformation_vt_non_autorisee" if VESSEL_TRANSFERS[o.action].merchant_only
                          else "transfert_vaisseaux_ou_orbite_non_autorise")
                diagnostics.append(Diagnostic("erreur", reason, (o.id,)))
        elif o.action in POPULATION_CARGO_ACTIONS:
            population_orders.append(o)
        elif o.action in CARGO_ACTIONS:
            logistics.append(o)
        elif o.action is Action.MEVA:
            fleet = fleets.get(o.subject)
            if fleet is None or fleet.world not in worlds or isinstance(worlds[fleet.world], BlackHoleIntel):
                diagnostics.append(Diagnostic("erreur", "meva_flotte_ou_monde_non_autorise", (o.id,)))
            else:
                meva_claims[fleet.id].append(o)
        elif o.action in WORLD_FIRE_ACTIONS:
            # Lot R9 (R02 § VII.1.1 p. 36) : « F_f * P » et « F_f * I » sur le monde d'orbite, vu au tour, d'un autre
            # joueur (NBL-D148) ; mines et tir sur les protections du même monde hors tranche (NBL-D151).
            fleet = fleets.get(o.subject)
            details = fresh_details(worlds.get(fleet.world)) if fleet is not None else None
            if (details is None):  # NBL-D347, NBL-D440
                diagnostics.append(Diagnostic("erreur", "tir_monde_ou_orbite_non_autorise", (o.id,)))
            elif available_ships(fleet) <= 0:
                diagnostics.append(Diagnostic("erreur", "flotte_vide_pour_tir", (o.id,)))
            elif (o.action in (Action.FIRE_POPULATIONS, Action.CONDITIONAL_POPULATIONS)
                  and any(p.action in (Action.EMIGRATE_CONVERTS, Action.EMIGRATE_POPULATIONS)
                          and p.target == fleet.world for p in orders)):
                # Lot « Martyrs » (NBL-D183) : des convertis émigrés vers le monde visé peuvent y rejoindre une autre
                # Foi (conflit en attente au poids 14) ; le partage des pertes entre Foi n'est pas tranché.
                diagnostics.append(Diagnostic("erreur", "tir_populations_et_emigration_convertis_hors_tranche",
                                              (o.id,)))
        elif o.action in BATTERY_FIRES:
            # NBL-D359 : VI ou VP de son monde ; ceux du lot (constructions, transferts) tirent aussi au poids 14.
            details = owned_details(worlds.get(o.subject))
            if details is None:
                diagnostics.append(Diagnostic("erreur", "tir_des_protections_monde_non_possede", (o.id,)))
            elif o.action in BATTERY_FLEET_FIRES:
                if fire_targets.get(o.target) != o.subject:
                    diagnostics.append(Diagnostic("erreur", "tir_flottes_ou_orbite_non_autorise", (o.id,)))
            elif robotized(details):
                diagnostics.append(Diagnostic("erreur", "tir_des_vp_sur_monde_robotise", (o.id,)))
        elif o.action is Action.SUPPRESS_AMBUSHES:
            pass  # NBL-D362 : aucun renseignement requis.
        elif o.action is Action.SPY:
            if owned_details(worlds.get(o.subject)) is None:
                diagnostics.append(Diagnostic("erreur", "espionnage_monde_non_possede", (o.id,)))
            else:
                expenses[o.subject].append(o)
        elif o.action in PROTECTION_FIRES:
            fleet = fleets.get(o.subject)
            details = fresh_details(worlds.get(fleet.world)) if fleet is not None else None
            if (details is None or not (details.vi or details.vp)):
                diagnostics.append(Diagnostic("erreur", "tir_protections_ou_orbite_non_autorise", (o.id,)))
            elif available_ships(fleet) <= 0:
                diagnostics.append(Diagnostic("erreur", "flotte_vide_pour_tir", (o.id,)))
            else:
                protection_targets[fleet.world].append(o.id)
        elif o.action is Action.ROBOT_ATTACK:
            # Lot R5 (R02 § VI.5.1 pp. 31–32) : « F_f T x R » sur le monde d'orbite de la flotte (NBL-D83,
            # NBL-D85). Classe, VC du poids 14 et cargaison : garde du dépôt (NBL-D88, NBL-D103) ; les enveloppes
            # en orbite suivent D15 à la capture depuis NBL-D105.
            fleet = fleets.get(o.subject)
            details = fresh_details(worlds.get(fleet.world)) if fleet is not None else None
            if o.target is not None or type(o.amount) is not int or o.amount <= 0:
                diagnostics.append(Diagnostic("erreur", "attaque_robots_ordre_invalide", (o.id,)))
            elif fleet is None or details is None:
                diagnostics.append(Diagnostic("erreur", "attaque_robots_flotte_ou_orbite_non_autorisee", (o.id,)))
            elif o.amount % 2:
                diagnostics.append(Diagnostic("erreur", "robots_quantite_non_multiple", (o.id,)))
        elif o.action in (Action.DROP_BOMB, Action.BUILD_BOMB):
            # Lot R7 (R02 § VII.1.4 p. 39) : bombe portée par la flotte publiée (`F#`), monde d'orbite vu au tour
            # (NBL-D96, NBL-D97, NBL-D101). VC du poids 15 : garde du dépôt (NBL-D102, NBL-D103) ; les enveloppes
            # du monde vidé suivent D15 à la capture depuis NBL-D105.
            fleet = fleets.get(o.subject)
            details = fresh_details(worlds.get(fleet.world)) if fleet is not None else None
            dropping = {d.subject for d in orders if d.action is Action.DROP_BOMB}
            if type(o) is not Order or o.target is not None or o.amount is not None:
                diagnostics.append(Diagnostic("erreur", "bombe_ordre_invalide", (o.id,)))
            elif fleet is None:
                diagnostics.append(Diagnostic("erreur", "bombe_flotte_invalide", (o.id,)))
            elif o.action is Action.BUILD_BOMB:
                if sum(b.action is Action.BUILD_BOMB and b.subject == o.subject for b in orders) > 1:
                    diagnostics.append(Diagnostic("erreur", "constructions_de_bombe_multiples", (o.id,)))
                elif carries_bomb(fleet) and o.subject not in dropping:
                    diagnostics.append(Diagnostic("erreur", "bombe_deja_transportee", (o.id,)))
            elif not carries_bomb(fleet):
                diagnostics.append(Diagnostic("erreur", "bombe_absente", (o.id,)))
            elif details is None:
                diagnostics.append(Diagnostic("erreur", "bombe_flotte_ou_orbite_non_autorisee", (o.id,)))
        elif o.action in COMBAT_ACTIONS:
            fleet = fleets.get(o.subject)
            if (fleet is None or type(o.target) is not str or o.amount is not None
                    or fire_targets.get(o.target) != fleet.world):
                diagnostics.append(Diagnostic("erreur", "tir_flottes_ou_orbite_non_autorise", (o.id,)))
            elif available_ships(fleet) <= 0:
                diagnostics.append(Diagnostic("erreur", "flotte_vide_pour_tir", (o.id,)))
            elif o.target in published_empty:
                # NBL-D164 : sans vaisseau au poids 14 (aucun apport des poids 3 et 11), le tir est sans effet sur la
                # cible ; direct, il reste une agression qui peut déclencher les tirs conditionnels de son propriétaire.
                diagnostics.append(Diagnostic("condition", "cible_vide_au_rapport", (o.id,)))
        else:
            fleet = fleets.get(o.subject)
            denied = "flotte_ou_liaison_non_autorisee"
            if o.action is Action.ROUTE:
                denied = "trajet_non_autorise"
                allowed = (fleet is not None and len(o.path) <= available_dep
                           and connected_path(fleet.world, o.path, graph))
            else:
                origin = worlds.get(fleet.world) if fleet else None
                allowed = (origin and o.target in origin.links and view.dep >= 1)
            if not allowed:
                diagnostics.append(Diagnostic("erreur", denied, (o.id,)))
                continue
            if o.action is Action.ROUTE and len(o.path) > view.dep:
                diagnostics.append(Diagnostic("condition", "dep_a_verifier_apres_recherche", (o.id,)))
            if available_ships(fleet) <= 0:
                possible_receipt = potential_external_receipt(fleet)
                diagnostics.append(Diagnostic(
                    "condition" if possible_receipt else "erreur",
                    "flotte_non_vide_apres_transferts" if possible_receipt else denied,
                    (o.id,),
                ))

    # Lot G (NBL-D192) : depuis P8 (NBL-D168), la base additionne plusieurs tirs sur les protections d'un même monde ;
    # dans les profils de la garde (invariant NBL-D70 du Robotron et chaîne du Jihad), le dépôt ne les refuse plus.
    # Les autres profils, sans cet invariant, gardent leur refus (aucun lot accepté n'y change).
    # Lot Q, bloc E (Q29, NBL-D254) : la base résout les tirs concentrés sur des protections (D11, D12, NBL-D168)
    # dans tous les profils dotés du tir (`combat_fallback_supported`) ; le refus n'y joue plus.
    concentrated_fire = concentrated_protection_fire_refused()
    diagnostics.extend(Diagnostic("erreur", "tirs_concentres_protections_hors_tranche", tuple(ids))
                       for _, ids in sorted(protection_targets.items()) if len(ids) > 1 and concentrated_fire)
    repeated = repeated_logistics(tuple(logistics))
    diagnostics.extend(Diagnostic("erreur", "ordres_mp_multiples_hors_tranche", group) for group in repeated)
    repeated_ids = {order_id for group in repeated for order_id in group}
    known_unloads = Counter()
    pc_unloads = []
    for o in logistics:
        fleet = fleets.get(o.subject)
        origin = worlds.get(fleet.world) if fleet is not None else None
        if fleet is None or isinstance(origin, BlackHoleIntel):
            diagnostics.append(Diagnostic("erreur", "flotte_logistique_non_autorisee", (o.id,)))
        elif o.action is Action.UNLOAD_PC:
            pc_unloads.append((o, fleet))  # Après les MP du poids 8, lues ci-dessous.
        elif o.action is Action.UNLOAD_MP:
            amount = fleet.cargo_mp if o.amount is None else o.amount
            if amount > fleet.cargo_mp:
                diagnostics.append(Diagnostic("erreur", "cargaison_connue_mp_insuffisante", (o.id,)))
            elif o.id not in repeated_ids:
                known_unloads[fleet.id] = amount
        elif owned_details(origin) is None:
            if fleet.world in potential_captures:
                diagnostics.append(Diagnostic("condition", "possession_a_verifier_au_poids_13", (o.id,)))
            elif (fresh_details(origin) is not None
                  and fresh_details(origin).owner is not None):
                diagnostics.append(Diagnostic("condition", "autorisation_chargement_mp_a_verifier", (o.id,)))
            else:
                diagnostics.append(Diagnostic("erreur", "possession_monde_de_charge_non_etablie", (o.id,)))

    if population_orders or any(carried_people(f) for f in fleets.values()):
        # Lot C1 (NBL-D113) : une flotte chargée à l'ouverture refuse aussi robots et bombe ; lot C2 (NBL-D117) :
        # sondage et cession bornés par la place.
        diagnostics.extend(_population_cargo_diagnostics(view, population_orders, orders, fleets, worlds,
                                                         captures=frozenset(potential_captures),
                                                         own_role=own_role))  # NBL-D348
    for o, fleet in pc_unloads:
        # Lot M5 (NBL-D56) : la résolution lève `cargaison_pc_insuffisante` si x dépasse la
        # cargaison du poids 9. Pire cas connu : sondage du poids 2 (D10, CAR au moins 1),
        # puis MP du poids 8 (toute la cargaison connue sans quantité).
        lowest = fleet.cargo_mp
        if o.amount is not None and o.amount > lowest - known_unloads[fleet.id]:
            diagnostics.append(Diagnostic("erreur", "cargaison_pc_insuffisante", (o.id,)))
        elif o.id not in repeated_ids:
            # Les transferts du poids 11 voient la cargaison après les PC.
            known_unloads[fleet.id] = (fleet.cargo_mp if o.amount is None
                                       else known_unloads[fleet.id] + o.amount)
    for ident, ids in sorted(probes.items()):
        fleet = fleets[ident]
        if len(ids) > fleet.vc:
            diagnostics.append(Diagnostic("erreur", "vc_de_sondage_insuffisants", tuple(ids)))
    for (ident, ship), ids in sorted(world_probes.items()):
        if len(ids) > getattr(owned_details(worlds[ident]), ship):
            diagnostics.append(Diagnostic("erreur", f"{ship}_de_sondage_insuffisants", tuple(ids)))
    for (ident, ship), claims in sorted(fleet_claims.items()):
        fleet = fleets[ident]
        available = own_stock(fleet, ship)
        if sum(o.amount for o in claims) > available:
            diagnostics.append(Diagnostic("erreur", f"{ship}_de_transfert_insuffisants",
                                          tuple(o.id for o in claims)))
    conversion_costs = {}
    for ident, claims in sorted(conversions.items()):
        details = owned_details(worlds[ident])
        low, high = industry_cost_range(_industry_role(details) or own_role,
                                        sum(o.amount for o in claims), conversion=True)
        conversion_costs[ident] = low, high
        available = world_stock(ident, details, "vi")
        if low > available:
            diagnostics.append(Diagnostic("erreur", "vi_de_conversion_insuffisants", tuple(o.id for o in claims)))
    for (ident, ship), claims in sorted(world_claims.items()):
        details = owned_details(worlds.get(ident))
        ids = tuple(o.id for o in claims)
        taken = fresh_details(worlds.get(ident)) if details is None and ident in potential_captures else None
        if taken is not None and taken.owner is None:
            # NBL-D129 : monde neutre vu au tour, que l'auteur peut prendre au poids 5 (émigration ou déchargement).
            # Aucune construction ni aucun apport ne le renforce avant le poids 11 : une somme au-delà du stock
            # publié lève `conflit_de_ressource_transfert` après la prise, ou n'est que refusée sans elle.
            if sum(o.amount for o in claims) > world_stock(ident, taken, ship):
                diagnostics.append(Diagnostic("erreur", f"{ship}_connus_insuffisants", ids))
            else:
                diagnostics.append(Diagnostic("condition", "possession_et_vaisseaux_a_verifier", ids))
        elif details is None:
            diagnostics.append(Diagnostic("condition", "possession_et_vaisseaux_a_verifier", ids))
        else:
            required = sum(o.amount for o in claims)
            available = world_stock(ident, details, ship)
            low, high = conversion_costs.get(ident, (0, 0)) if ship == "vi" else (0, 0)
            if required + low > available:
                diagnostics.append(Diagnostic("erreur", f"{ship}_connus_insuffisants", ids))
            elif required + high > available:
                diagnostics.append(Diagnostic("condition", "vi_a_verifier_apres_conversion", ids))
    for ident, claims in sorted(robot_claims.items()):
        # Lot R4 (NBL-D80) : robots publiés exacts (aucune perte d'ouverture, NBL-D76). Poids 3 puis poids 6,
        # construits arrivés au poids 5 ; le monde garde au moins un robot.
        present = getattr(owned_details(worlds[ident]), "robots", 0)
        early = sum(o.amount for o in claims if o.action in ROBOT_TRANSFORMS
                    and o.action is not Action.ROBOTS_TO_INDUSTRY)
        built = sum(o.amount for o in claims if o.action is Action.BUILD_ROBOTS)
        late = sum(o.amount for o in claims if o.action is Action.ROBOTS_TO_INDUSTRY)
        # Lot R6 (NBL-D91) : robots émigrés au poids 5 depuis ce monde, et reçus de ses autres mondes.
        departed = sum(o.amount for o in claims if o.action is Action.EMIGRATE_ROBOTS)
        gone, arrived = early + departed, robot_arrivals[ident]
        ids = tuple(o.id for o in claims if o.action is not Action.BUILD_ROBOTS)
        if gone > present or late > present - gone + built + arrived:
            diagnostics.append(Diagnostic("erreur", "robots_insuffisants", ids))
        else:
            if late == present - gone + built + arrived:
                diagnostics.append(Diagnostic("condition", "monde_vide_devient_neutre", ids))  # NBL-D351
    for ident, claims in sorted(expenses.items()):
        w = owned_details(worlds[ident])
        industries = sum(o.amount for o in claims if o.action is Action.BUILD_INDUSTRY)
        low, high = industry_cost_range(_industry_role(w) or own_role, industries, conversion=False)
        allocated = sum(o.amount for o in claims if o.action is not Action.BUILD_INDUSTRY)
        available = min(w.industries, w.population, w.mp)
        known_active = isinstance(w, (ActiveIndustryMineDetails, ActiveMevaMineDetails))
        if known_active:
            available = min(available, w.active)
        ids = tuple(o.id for o in claims)
        emigrations = tuple(o.id for o in claims if o.action in EMIGRATIONS)
        departures = sum(o.amount for o in claims if o.action in EMIGRATIONS)
        own_arrivals = sum(o.amount for o in orders if o.action in EMIGRATIONS and o.target == ident)
        # Profils population : la surpopulation peut tuer tout l'excédent avant le poids 5.
        survivors = min(w.population, w.cap)
        # Lot M4 : « E x N » au plus les non-convertis, « E x C » au plus les
        # convertis du monde, dans le pire cas de la surpopulation d'ouverture
        # (chaque excédentaire peut être tiré dans l'une ou l'autre catégorie).
        # « E x P » se répartit sur le reste (NBL-D53) et ne dépasse jamais le
        # budget, lui-même borné par la population au poids 5.
        known_converts = w.converts if isinstance(w, CONVERTED_DETAILS) else 0
        excess = max(0, w.population - w.cap) if known_converts else 0
        explicit_n = sum(o.amount for o in claims if o.action is Action.EMIGRATE)
        explicit_c = sum(o.amount for o in claims if o.action is Action.EMIGRATE_CONVERTS)
        # Seuls les ordres présents sont contrôlés, sur un minimum jamais négatif.
        if explicit_n and explicit_n > max(0, w.population - known_converts - excess):
            diagnostics.append(Diagnostic("erreur", "emigration_non_convertis_insuffisants",
                                          tuple(o.id for o in claims if o.action is Action.EMIGRATE)))
        if explicit_c and explicit_c > max(0, known_converts - excess):
            diagnostics.append(Diagnostic("erreur", "emigration_convertis_insuffisants",
                                          tuple(o.id for o in claims if o.action is Action.EMIGRATE_CONVERTS)))
        if departures and departures >= survivors + own_arrivals:
            diagnostics.append(Diagnostic("condition", "monde_vide_devient_neutre", emigrations))  # NBL-D351
        if allocated + low > available:
            diagnostics.append(Diagnostic("erreur", "budget_connu_insuffisant", ids))
        elif w.mining_capacity and not known_active:
            diagnostics.append(Diagnostic("condition", "activite_miniere_non_publiee", ids))
        elif w.population > w.cap and not robotized(w):
            # Lot R3 : un monde robotisé au-delà de son plafond ne perd rien à l'ouverture (NBL-D76).
            guaranteed = min(w.industries, w.cap, w.mp)
            if guaranteed < available and allocated + high > guaranteed:
                diagnostics.append(Diagnostic("condition", "budget_apres_surpopulation_a_verifier", ids))
    for ident, claims in sorted(meva_claims.items()):
        # Des VC reçus au poids 11 peuvent encore couvrir l'écart : simple avertissement.
        given = sum(o.amount for o in orders if o.action is Action.TRANSFER_VC and o.subject == ident)
        if sum(o.amount for o in claims) > own_stock(fleets[ident], "vc") - given:
            diagnostics.append(Diagnostic("condition", "vc_meva_au_dela_des_vc_connus",
                                          tuple(o.id for o in claims)))
    diagnostics.extend(robot_landing_diagnostics(view, orders, foreign_fleets))
    # Lot P6 : seuls les ordres que rien d'autre ne refuse comptent ; un ordre déjà refusé ne fait pas
    # refuser les autres. Un refus certain de surpopulation remplace la condition sur la place.
    cited = {i for d in diagnostics if d.severity == "erreur" for i in d.orders}
    parity = _author_parity(view, tuple(o for o in orders if o.id not in cited), own_car)
    crowded = {i for d in parity if d.code in CROWDING_CODES for i in d.orders}
    diagnostics = [d for d in diagnostics
                   if d.code != "place_a_verifier_au_poids_5" or not crowded.intersection(d.orders)]
    diagnostics.extend(parity)
    # Ici, et non au dépôt seulement : l'aperçu et le brouillon l'annoncent aussi.
    fleets = {fleet.id: fleet for fleet in view.own_fleets}
    diagnostics.extend(Diagnostic(*found) for found in cargo_loss_diagnostics(fleets, orders, own_car, published_cargo))
    return Review(tuple(diagnostics))


LOAD_QUANTITY_CODE = "quantite_chargement_mp_hors_tranche"
CROWDING_CODES = frozenset(("surpopulation_a_l_arrivee", "surpopulation_et_mine_hors_tranche"))
# Ordres dont chaque unité coûte une UP, donc une MP du monde, avant le poids 13 (industries à part).
MP_SPENDING = (BUILD_ACTIONS | frozenset(ALL_RESEARCH_ACTIONS) | EMIGRATIONS
               | frozenset((Action.RAISE_POPULATION_CAP, Action.BUILD_ROBOTS, Action.EMIGRATE_ROBOTS, Action.SPY)))


def concentrated_protection_fire_refused() -> bool:
    """Lot Q, bloc E (Q29, NBL-D254) : plusieurs tirs du lot sur les protections d'un même monde ne sont refusés que
    là où la base ne les résout pas (sans `combat_fallback_supported`, aucun profil doté du tir aujourd'hui)."""
    return False


def _author_parity(view, orders, own_car) -> list:
    """Lot P6 : refus au dépôt des levées que les seuls ordres de l'auteur rendent certaines.

    Codes de la résolution, repris tels quels. Ce que d'autres joueurs peuvent faire dans la même phase
    (trajets croisés, apports de VC, arrivées d'émigrants) et les mondes non observés au tour restent une
    information cachée : ils ne fondent aucun refus. Ce que le propriétaire d'un monde peut y faire seul
    (départs, plafond, protections) est borné par le rapport, ou supposé absent (pire cas, documenté).
    """
    found = defaultdict(list)
    worlds = {w.id: w for w in view.worlds}
    fleets = {f.id: f for f in view.own_fleets}

    def fresh(ident):
        w = worlds.get(ident)
        return w.details if w is not None and w.seen_turn == view.turn else None

    # Vaisseaux des flottes propres : constructions (poids 3), sondages (poids 2), transferts (poids 11).
    gained, lost, probes = defaultdict(Counter), defaultdict(Counter), Counter()
    for o in orders:
        amount = o.amount if type(o.amount) is int else 0
        if o.action in FLEET_BUILD_TYPES and o.target in fleets:
            gained[o.target][FLEET_BUILD_TYPES[o.action]] += amount
        elif o.action is Action.ROBOTS_TO_VC and o.target in fleets:
            gained[o.target]["vc"] += amount // ROBOT_TRANSFORMS[o.action][1]
        elif o.action is Action.PROBE_VC and o.subject in fleets:
            lost[o.subject]["vc"] += 1
            probes[o.subject] += 1
        elif o.action in VESSEL_TRANSFERS:
            rule = VESSEL_TRANSFERS[o.action]
            if not rule.source_world and o.subject in fleets:
                lost[o.subject][rule.source_ship] += amount
            if rule.same_fleet:
                gained[o.subject][rule.destination_ship] += amount
            elif not rule.destination_world and o.target in fleets:
                gained[o.target][rule.destination_ship] += amount

    # NBL-D156 — Trajets (poids 14) : un monde traversé, observé au tour, protégé et qui n'est pas à l'auteur
    # (VI ou VP publiés) fait lever la résolution, sauf si l'auteur y tire sur les protections ou peut le prendre
    # au poids 5 (monde neutre où il émigre ou décharge). Sans embuscade, toute flotte publiée d'un autre camp
    # sur ce monde la fait lever aussi. Une flotte que le lot peut vider ne traverse rien.
    # Lot Q, bloc E (NBL-D251) : dans les profils des trajets croisés (`crossed_routes_supported`), seule une flotte
    # d'un autre camp publiée avec des vaisseaux, ou que le lot renforce, peut faire l'embuscade que ces profils sans
    # embuscade de flotte n'ont pas (NBL-D246) ; une flotte publiée vide, que le lot ne vise pas, reste vide.

    # NBL-D157 — Chargement de MP (poids 13) : une quantité explicite au-delà de la place libre lève. Place au
    # plus haut d'après le lot : VC et VT après constructions, sondages et transferts (apports propres comptés,
    # apports d'autres joueurs ignorés), CAR de la fiche, cargaison au plus bas (sondage D10, déchargements du
    # poids 8 et populations déchargées). Seul un monde propre que l'ouverture ne peut pas vider charge à coup sûr.
    # Sans partage des chargements, la quantité est aussi bornée par le stock du monde au poids 13 : MP publiées,
    # plus les déchargements propres du poids 8, moins les UP que le lot y dépense (industries au plus bas coût de
    # la classe) ; une flotte d'un autre camp en orbite peut y décharger : pas de borne de stock.
    car = None if any(o.action is Action.RESEARCH_CAR for o in orders) else own_car
    spent, industries, delivered = Counter(), Counter(), Counter()
    for o in orders:
        amount = o.amount if type(o.amount) is int else 0
        if o.action is Action.BUILD_INDUSTRY:
            industries[o.subject] += amount
        elif o.action in MP_SPENDING:
            spent[o.subject] += amount
        elif o.action is Action.UNLOAD_MP and o.subject in fleets:
            delivered[fleets[o.subject].world] += fleets[o.subject].cargo_mp if o.amount is None else amount
    for o in orders:
        if o.action is not Action.LOAD_MP or type(o.amount) is not int or o.subject not in fleets:
            continue
        f = fleets[o.subject]
        origin = fresh(f.world)
        if origin is None or origin.owner != view.player or not lowest_population(origin):
            continue
        vc = f.vc + gained[f.id]["vc"] - lost[f.id]["vc"]
        vt = f.vt + gained[f.id]["vt"] - lost[f.id]["vt"]
        cargo = f.cargo_mp
        if probes[f.id]:
            cargo = min(cargo, max(0, f.vc - probes[f.id]) + f.vt * (car or 1))
        for u in orders:
            if u.subject == f.id and u.action in (Action.UNLOAD_MP, Action.UNLOAD_PC):
                cargo = 0 if u.amount is None else cargo - u.amount
        people = 0 if any(u.subject == f.id and u.action in POPULATION_UNLOADS for u in orders) else carried_people(f)
        if probes[f.id]:  # NBL-D376 : le sondage a pu perdre MP puis populations.
            after = max(0, f.vc - probes[f.id]) + f.vt * (car or 1)
            people = min(people, after)
            cargo = min(cargo, after - people)
        # Sans la CAR (aperçu), la place d'une flotte qui garde des VT n'est pas bornée.
        room = None if vt > 0 and car is None else vc + max(0, vt) * (car or 0) - max(0, cargo) - people
        if room is not None and o.amount > room:
            found[LOAD_QUANTITY_CODE].append(o.id)
    arrivals, departures = defaultdict(list), Counter()
    for o in orders:
        if o.action in EMIGRATIONS and type(o.amount) is int:
            arrivals[o.target].append(o)
            departures[o.subject] += o.amount
    for ident, group in sorted(arrivals.items()):
        details = fresh(ident)
        if details is None or robotized(details):
            continue
        # NBL-D461
        continue
    return [Diagnostic("erreur", code, tuple(sorted(ids))) for code, ids in sorted(found.items())]


# Lot R8 (NBL-D144) : ordres de l'auteur que l'issue d'un « D x R » chez autrui (monde pris, vidé ou gardé par son
# propriétaire) peut faire lever après le poids 5 ; recherche systématique `/tmp/r8dev/famille.py`.
ROBOT_LANDING_REFUSED = PROTECTION_FIRES | {Action.TRANSFER_VC_TO_VP, Action.TRANSFER_VC_TO_VI}
# Ordres de l'auteur sur ce monde dont l'issue (appliqué ou refus motivé) dépend du propriétaire après le poids 5,
# sans levée possible : simple condition.
ROBOT_LANDING_CONDITIONED = frozenset((Action.UNLOAD_MP, Action.LOAD_MP, Action.LOAD_POPULATION,
                                       Action.LOAD_ROBOTS, Action.ROBOT_ATTACK, Action.DROP_BOMB,
                                       # Lot R9 (NBL-D148) : sans effet sur un monde pris ou vidé avant le poids 14.
                                       *WORLD_FIRE_ACTIONS))
ROBOT_LANDING_REFUSAL = "ordre_sur_monde_dispute_par_dechargement_de_robots_hors_tranche"


def robot_disputed_worlds(view, orders, foreign_fleets=None):
    """Lot R8 (NBL-D144) : mondes d'autrui visés par un « D x R » de l'auteur (monde : ids des « D x R »), puis ids
    des ordres refusés et des ordres conditionnés sur ces mondes, depuis une flotte propre en orbite.

    `foreign_fleets` (facultatif, lot Q, NBL-D265) : flottes d'autrui publiées ; sans elles, aucune prise n'est tenue
    pour certaine (`robot_landing_certain`)."""
    fleets = {f.id: f for f in view.own_fleets}
    worlds = {w.id: w for w in view.worlds}
    disputed = {}
    for o in orders:
        fleet = fleets.get(o.subject) if o.action is Action.UNLOAD_ROBOTS else None
        site = worlds.get(fleet.world) if fleet is not None else None
        details = site.details if site is not None and site.seen_turn == view.turn else None
        if details is not None and details.owner not in (None, view.player):
            disputed.setdefault(fleet.world, []).append(o.id)
    taken = robot_landing_certain(view, orders, disputed, foreign_fleets)
    refused, conditioned = [], []
    for o in orders if disputed else ():
        fleet = fleets.get(o.subject)
        if fleet is None or fleet.world not in disputed:
            continue
        if o.action in ROBOT_LANDING_REFUSED and not (o.action in ROBOT_LANDING_SAFE_IF_TAKEN
                                                      and fleet.world in taken):
            refused.append(o.id)
        elif o.action in ROBOT_LANDING_CONDITIONED:
            conditioned.append(o.id)
    return disputed, refused, conditioned


# Lot Q, bloc E (Q28, NBL-D259) : transferts de VC vers les VP ou les VI d'un monde que le « D x R » prend à coup sûr :
# le monde est à l'auteur au poids 11, la résolution ne lève pas. Le tir sur ses protections reste refusé (son propre
# monde : `protections_non_admissibles_au_poids_14`).
ROBOT_LANDING_SAFE_IF_TAKEN = frozenset((Action.TRANSFER_VC_TO_VP, Action.TRANSFER_VC_TO_VI))


def robot_landing_certain(view, orders, disputed, foreign_fleets=None) -> frozenset:
    """Lot Q, bloc E (Q28, NBL-D259) : mondes disputés que les « D x R » du lot prennent à coup sûr au poids 5.

    R02 § VI.5.1 et NBL-D144 : la prise est certaine quand R dépasse la force du propriétaire au poids 5 au plus haut :
    4 R au-delà de la population publiée (monde humain), ou R au-delà des robots publiés plus ceux que le propriétaire
    peut construire au poids 3 sur ce monde, comptés comme émigrés (§ VIII.1 p. 46, NBL-D266 : au plus son budget
    publié, `min(industries, population, MP)`). R au plus bas : robots publiés à bord (quantité explicite bornée par
    eux), flottes sans sondage (troncature D10) ni autre ordre que le « D x R » et les transferts admis ; aucun autre
    ordre du lot ne vise le monde (émigration, déchargement de populations), qui ferait jouer une autre règle au
    poids 5.

    Lot Q (NBL-D265, revue du bloc E) : les ordres cachés des autres joueurs peuvent aussi AJOUTER au poids 5 (lot Q,
    bloc C, NBL-D234 : leurs robots ou populations arrivés rejoignent le conflit). La prise n'est tenue pour certaine
    que si aucune arrivée d'un autre joueur n'est possible d'après le rapport publié : aucune flotte d'un autre joueur
    sur le monde (déchargement de populations ou de robots ; les déplacements sont au poids 14), et chaque voisin
    (émigrations « E x N », « E x C », « E x P », « E x R », toutes entre mondes reliés) vu au tour, neutre ou à
    l'auteur. Sans `foreign_fleets` (flottes d'autrui inconnues), aucune prise n'est certaine : refus de NBL-D144."""
    if not disputed:
        return frozenset()
    fleets = {f.id: f for f in view.own_fleets}
    worlds = {w.id: w for w in view.worlds}
    landed, spoiled = Counter(), set()
    for o in orders:
        fleet = fleets.get(o.subject)
        orbit = fleet.world if fleet is not None else None
        if o.action is Action.UNLOAD_ROBOTS and orbit in disputed:
            carried = carried_robots(fleet)
            amount = carried if o.amount is None else o.amount
            if type(amount) is not int or amount > carried or any(
                    p.subject == fleet.id and p.id != o.id and p.action not in ROBOT_LANDING_SAFE_IF_TAKEN
                    for p in orders):
                spoiled.add(orbit)
            else:
                landed[orbit] += amount
        elif o.target in disputed or o.subject in disputed:
            spoiled.add(o.target if o.target in disputed else o.subject)
        elif orbit in disputed and o.action not in ROBOT_LANDING_SAFE_IF_TAKEN | ROBOT_LANDING_REFUSED:
            spoiled.add(orbit)
    if foreign_fleets is None:
        return frozenset()
    crowded = {f.world for f in foreign_fleets if f.owner not in (None, view.player)}
    taken = set()
    for ident, count in landed.items():
        details = worlds[ident].details
        if ident in spoiled or details is None or ident in crowded:
            continue
        neighbours = set(worlds[ident].links) | {w.id for w in view.worlds if ident in w.links}
        if any(_may_send_arrivals(worlds.get(n), view) for n in neighbours):
            continue
        if robotized(details):
            buildable = min(details.industries, details.population, details.mp)
            if count > details.robots + max(0, buildable):
                taken.add(ident)
        elif 4 * (count - 1) >= details.population + 0:  # `up` : NBL-D397.
            taken.add(ident)
    return frozenset(taken)


def _may_send_arrivals(world, view) -> bool:
    """Lot Q (NBL-D265) : voisin d'où un autre joueur peut émigrer au poids 5 (non vu au tour, ou d'autrui)."""
    details = world.details if world is not None and world.seen_turn == view.turn else None
    return details is None or details.owner not in (None, view.player)


def robot_landing_diagnostics(view, orders, foreign_fleets=None) -> list:
    """Lot R8 (NBL-D144) : un « D x R » chez autrui peut prendre ou vider le monde au poids 5.

    Refus prudent : le monde peut, après le poids 5, être à l'auteur, neutre ou encore au propriétaire ; les ordres
    cachés d'autrui peuvent réduire sa population ou ses robots, mais aussi y ajouter des arrivées (émigrations,
    déchargements, robots construits par le propriétaire : NBL-D234, NBL-D265, NBL-D266).
    Le refus ne distingue pas ces cas : il couvre tout « D x R » chez autrui (sur-prudence relevée en revue, sans
    risque pour NBL-D70 ; un resserrement reste possible). Les ordres du même auteur dont la
    résolution lève selon cette issue sont refusés au dépôt : tir sur les protections (« protections non
    admissibles » sur son monde ou un monde neutre) et transferts de VC vers les VP ou les VI du monde (« protection
    de monde neutre »), depuis une flotte en orbite. Les autres ordres de l'auteur sur ce monde dont l'issue dépend
    du propriétaire (chargements, MP, attaque de robots, bombe) reçoivent une condition ; le « D x R » lui-même
    reçoit `monde_d_autrui_pris_ou_vide_au_poids_5`.
    """
    disputed, refused, conditioned = robot_disputed_worlds(view, orders, foreign_fleets)
    if not disputed:
        return []
    found = [Diagnostic("condition", "monde_d_autrui_pris_ou_vide_au_poids_5", tuple(ids))
             for _, ids in sorted(disputed.items())]
    if refused:
        found.append(Diagnostic("erreur", ROBOT_LANDING_REFUSAL, tuple(sorted(refused))))
    if conditioned:
        found.append(Diagnostic("condition", "possession_apres_dechargement_de_robots_a_verifier",
                                tuple(sorted(conditioned))))
    return found


def _population_cargo_diagnostics(view, cargo_orders, orders, fleets, worlds, *, captures=frozenset(), own_role=None):
    """Lot C1 (NBL-D108 à NBL-D113) : chargement et déchargement de non-convertis, d'après le rapport publié.

    Seuls sa propre flotte et son propre monde ordinaire, vu au tour, sont admis. Les ordres hors tranche
    reprennent les codes de la résolution (`population_cargo_refusals`).

    Lot C3 (`rights`, NBL-D121, NBL-D124) : aussi le monde ordinaire d'un autre joueur, vu au tour ; l'aperçu ne
    lit pas le registre privé des droits (NBL-D123) et pose la condition d'autorisation. Plusieurs flottes d'un
    même joueur chargent sur un même monde (partage, NBL-D122). Un monde neutre reste hors tranche (lot C4).

    Lot C4 (`capture`, NBL-D125 à NBL-D128) : déchargement sur un monde neutre vu au tour, sans population au
    poids 5 au moins dans un cas d'ouverture (population publiée nulle, ou plafond qui peut tout tuer) ; un monde
    neutre que l'ouverture laisse forcément peuplé est refusé (`dechargement_sur_monde_neutre_peuple`).
    Chargement sur un monde neutre que le lot peut prendre au poids 5 (`captures`) : condition de possession.

    Lot C5 (`converts`, NBL-D130 à NBL-D135) : « C x C », « D x C », « C x P » et « D x P » sur son propre monde,
    avec les codes de la résolution : « C x C » réservé au Missionnaire (classe de la fiche, `own_role`), quantités
    déchargées bornées par la cargaison publiée (non-convertis, convertis ou les deux), un seul ordre de
    chargement et un seul de déchargement par flotte (`repeated_population_orders`).
    """
    found = []
    repeated = {i for group in repeated_population_orders(tuple(cargo_orders)) for i in group}
    if repeated:
        found.append(Diagnostic("erreur", "ordres_populations_multiples", tuple(sorted(repeated))))
    for o in cargo_orders:
        fleet = fleets.get(o.subject)
        intel = worlds.get(fleet.world) if fleet is not None else None
        details = intel.details if intel is not None and intel.seen_turn == view.turn else None
        unloading = o.action in POPULATION_UNLOADS
        if fleet is not None and not isinstance(intel, BlackHoleIntel) and o.action in ROBOT_CARGO_ACTIONS:
            # Lot R8 (NBL-D137, NBL-D138, NBL-D140) : robots, ni arrivées humaines ni surpopulation.
            found.extend(_robot_cargo_diagnostics(view, o, fleet, details, orders, fleets))
            continue
        if fleet is None or isinstance(intel, BlackHoleIntel):
            code = "flotte_logistique_non_autorisee"
        else:
            code = _convert_cargo_code(o, fleet, details, own_role, captures=captures)
        if code is not None:
            found.append(Diagnostic("erreur", code, (o.id,)))
            continue
        if details.owner is None:
            # Lot C4 : monde neutre. Le déchargement le prend s'il est encore vide au poids 5 et si l'auteur y
            # amène le plus de populations (émigrations et déchargements d'autrui inconnus, NBL-D126).
            found.append(Diagnostic("condition", "prise_par_dechargement_a_verifier" if unloading
                                    else "prise_avant_chargement_a_verifier", (o.id,)))
        elif details.owner != view.player:
            # Lot C3 (NBL-D123) : le registre des droits est privé ; la résolution donne un refus motivé.
            found.append(Diagnostic("condition", "autorisation_dechargement_populations_a_verifier" if unloading
                                    else "autorisation_chargement_populations_a_verifier", (o.id,)))
        if details.owner is not None and details.cap == 0 and details.population:
            # Plafond nul : l'ouverture peut vider le monde et le rendre neutre ; l'ordre est alors sans effet.
            found.append(Diagnostic("condition", "possession_au_poids_5_a_verifier" if unloading
                                    else "possession_au_poids_13_a_verifier", (o.id,)))
    return found


def _robot_cargo_diagnostics(view, o, fleet, details, orders, fleets) -> list:
    """Lot R8 : refus et conditions de « C x R » et « D x R » d'après le rapport publié (codes de la résolution).

    « C x R » (NBL-D137) : son propre monde robotisé vu au tour, hors mine ; un chargeur déclaré ne charge que des
    non-convertis. « D x R » (NBL-D138, NBL-D140) : robots publiés à bord ; monde d'arrivée vu au tour (issue
    inconnue sinon, comme NBL-D93), hors mine ; monde neutre que l'ouverture laisse peuplé refusé
    (`dechargement_sur_monde_neutre_peuple`) ; humains émigrés ou déchargés par l'auteur vers le même monde
    refusés (`emigration_robots_et_populations_hors_tranche`) ; sur son propre monde humain, l'échange d'un robot
    contre 4 populations ne doit pas pouvoir le vider (population au poids 5 entre le plancher de l'ouverture et la
    population publiée, moins ses émigrations) : sinon `monde_vide_apres_dechargement_de_robots_hors_tranche`.
    """
    def error(code):
        return [Diagnostic("erreur", code, (o.id,))]

    if o.action is Action.LOAD_ROBOTS:
        # NBL-D396 : `complet/1` (`mines`), aussi depuis le monde d'un joueur qui a déclaré l'auteur chargeur.
        foreign = details is not None and details.owner not in (None, view.player)
        if details is None or details.owner != view.player and not foreign:
            return error("possession_au_poids_13_requise")
        if not robotized(details):
            return error("aucun_robot_sur_monde_humain")
        return [Diagnostic("condition", "robots_apres_les_mp_et_les_non_convertis_au_poids_13", (o.id,)),
                Diagnostic("condition", "chargement_peut_vider_le_monde", (o.id,)),
                *([Diagnostic("condition", "autorisation_chargement_populations_a_verifier", (o.id,))]
                  if foreign else [])]
    pool = carried_robots(fleet)
    if not pool:
        return error("aucun_robot_a_decharger")
    if o.amount is not None and o.amount > pool:
        return error("cargaison_robots_insuffisante")
    if details is None:
        return error("dechargement_robots_monde_non_observe_hors_tranche")
    if details.owner is None and lowest_population(details):
        return error("dechargement_sur_monde_neutre_peuple")
    site = fleet.world
    if any(e.action in EMIGRATIONS and e.target == site for e in orders) or any(
            e.action in POPULATION_UNLOADS and e.action is not Action.UNLOAD_ROBOTS
            and e.subject in fleets and fleets[e.subject].world == site for e in orders):
        return error("emigration_robots_et_populations_hors_tranche")
    found = [Diagnostic("condition", "robots_traites_comme_une_attaque", (o.id,))]
    if details.owner is None:
        return found + [Diagnostic("condition", "prise_par_dechargement_a_verifier", (o.id,))]
    if details.owner != view.player:
        return found + [Diagnostic("condition", "autorisation_dechargement_populations_a_verifier", (o.id,))]
    if not robotized(details):
        found.append(Diagnostic("condition", "population_au_poids_5_a_verifier", (o.id,)))
    return found


def _unload_pool(action, fleet) -> int:
    """Populations publiées à bord que l'ordre de déchargement peut prendre (lots C1 et C5)."""
    if action is Action.UNLOAD_CONVERTS:
        return carried_converts(fleet)
    if action is Action.UNLOAD_POPULATIONS:
        return carried_population(fleet) + carried_converts(fleet)
    return carried_population(fleet)


def _convert_cargo_code(o, fleet, details, own_role, *, captures=frozenset()):
    """Lot C5 (NBL-D131, NBL-D135) : refus d'un ordre de populations du profil `missionnaire-cargaison/1`.

    Mêmes codes que la résolution (`_unload_missionary_cargo`, `_load_missionary_cargo`) ou que les lots C1 et
    C2 ; un monde d'autrui ou neutre reste hors tranche, comme au lot C1 (pas de déclaration ni de prise par
    déchargement dans ce profil).

    `complet/1` (NBL-D396) : `rights`, le monde d'un autre joueur, sous condition d'autorisation ; `capture`, le
    déchargement sur un monde neutre sans population, qui le prend ; `captures`, mondes que le lot peut prendre.
    """
    if details is None:
        return "cargaison_populations_monde_d_autrui_hors_tranche"
    if details.owner is None:
        if o.action in POPULATION_LOADS and fleet.world not in captures:
            return "possession_au_poids_13_requise"
        if o.action in POPULATION_UNLOADS and lowest_population(details):
            return "dechargement_sur_monde_neutre_peuple"
    if o.action is Action.LOAD_CONVERTS and own_role is not None and own_role != "missionnaire":
        return "convertis_reserves_au_missionnaire"
    if o.action in POPULATION_UNLOADS:
        pool = _unload_pool(o.action, fleet)
        if not pool:
            return "aucun_converti_a_decharger" if o.action is Action.UNLOAD_CONVERTS else "aucune_population_a_decharger"
        if o.amount is not None and o.amount > pool:
            return ("cargaison_convertis_insuffisante" if o.action is Action.UNLOAD_CONVERTS
                    else "cargaison_populations_insuffisante")
    return None


@dataclass(frozen=True)
class WeightOneExposure:
    """Lot Q, bloc F (Q41) : budget du poids 1 d'un monde propre, au pire, et ordres qu'il pourrait refuser."""

    world: str
    published: int
    lowest: int
    required: int
    orders: tuple[str, ...]


def production_cost(order: Order, details: WorldDetails, own_role: Optional[str] = None) -> Optional[int]:
    """UP demandées par un ordre à son monde, au plus haut coût si la classe est inconnue ; `None` s'il n'en dépense pas."""
    if (order.action in BUILD_ACTIONS or order.action in ALL_RESEARCH_ACTIONS or order.action in EMIGRATIONS
            or order.action in (Action.BUILD_ROBOTS, Action.EMIGRATE_ROBOTS, Action.SPY)):
        return order.amount
    if order.action is Action.RAISE_POPULATION_CAP:
        return plan_capacity(details.cap, order.amount).production_units
    if order.action is Action.BUILD_INDUSTRY:
        return industry_cost_range(_industry_role(details) or own_role, order.amount, conversion=False)[1]
    return None


def published_budget(details: WorldDetails) -> int:
    """UP que le dernier rapport promet à un monde possédé."""
    budget = min(details.industries, details.population, details.mp)
    active = getattr(details, "active", None)
    return budget if active is None else min(budget, active)


def weight_one_exposure(
    view: Knowledge, orders: tuple[Order, ...], *,
    foreign_fleets: tuple[Union["DetailedFleet", "TotalFleet"], ...] = (),
    own_role: Optional[str] = None) -> dict[str, WeightOneExposure]:
    """Lot Q, bloc F (Q41, NBL-D263) : ordres de production qu'un budget du poids 1 réduit pourrait refuser.

    Aperçu seulement, sans effet sur le dépôt ni sur la résolution. Dans les profils de NBL-D160
    (`hidden_budget_supported`), le budget du poids 1 peut tomber sous le budget publié : blocage industriel par les
    flottes d'un autre camp publiées en orbite, supposées toutes en guerre et non alliées (posture et registre cachés,
    VC au plus pour une flotte vue en total), et pertes de la surpopulation d'ouverture, supposées maximales. Les
    dépenses s'exécutent alors par phase, puis dans l'ordre de saisie ; un ordre qui ne tient plus est refusé en entier
    (`budget_du_poids_1_insuffisant`). Le pire cas reprend les coûts du contrôle du lot (`production_claims`), le coût
    le plus haut des industries quand la classe n'est pas publiée, et le rang de chaque ordre dans le brouillon.
    """
    rank = {o.id: index for index, o in enumerate(orders)}
    own = {w.id: w.details for w in view.worlds
           if not isinstance(w, BlackHoleIntel) and w.seen_turn == view.turn and w.details is not None
           and w.details.owner == view.player}
    claims = defaultdict(list)
    for o in orders:
        details = own.get(o.subject)
        if details is None or type(o.amount) is not int or o.amount <= 0:
            continue
        cost = production_cost(o, details, own_role)
        if cost is None:
            continue
        claims[o.subject].append((o, cost))
    found = {}
    for ident, items in sorted(claims.items()):
        details = own[ident]
        published = min(details.industries, details.population, details.mp)
        survivors = lowest_population(details)
        lowest = min(details.industries, survivors, details.mp)
        active = getattr(details, "active", None)
        if details.mining_capacity and active is not None:
            published, lowest = min(published, active), min(lowest, active)
        hostile = sum(f.vc if isinstance(f, DetailedFleet) else f.total for f in foreign_fleets
                      if f.world == ident and f.owner not in (None, view.player))
        defence = 2 * details.vi + details.vp + sum(f.vc for f in view.own_fleets if f.world == ident)
        lowest -= min(lowest, max(0, hostile - defence))
        required = sum(cost for _, cost in items)
        if required <= lowest or required > published:
            continue
        spent, exposed = 0, []
        for o, cost in sorted(items, key=lambda item: (int(CATALOGUE[item[0].action].phase), rank[item[0].id])):
            if spent + cost > lowest:
                exposed.append(o.id)
            else:
                spent += cost
        found[ident] = WeightOneExposure(ident, published, lowest, required, tuple(exposed))
    return found


@dataclass(frozen=True)
class DetailedFleet:
    id: str
    owner: Optional[str]
    world: str
    vc: int
    vt: int


@dataclass(frozen=True)
class TotalFleet:
    id: str
    owner: Optional[str]
    world: str
    total: int


@dataclass(frozen=True)
class BombDetailedFleet(DetailedFleet):
    """Lot R7 : flotte d'un autre joueur, ou neutre, qui transporte la bombe, vue en détail (NBL-D100)."""

    bomb: bool = True

    def __post_init__(self):
        if self.bomb is not True:
            raise ValueError("bombe_publiee_invalide")


@dataclass(frozen=True)
class BombTotalFleet(TotalFleet):
    """Lot R7 : flotte d'un autre joueur, ou neutre, qui transporte la bombe, vue en total (NBL-D100)."""

    bomb: bool = True

    def __post_init__(self):
        if self.bomb is not True:
            raise ValueError("bombe_publiee_invalide")


BOMB_FLEETS = (OwnBombFleet, OwnLoadedBombFleet, BombDetailedFleet, BombTotalFleet)
def carries_bomb(fleet) -> bool:
    """Lot R7 : la flotte publiée transporte la bombe (`F#`)."""
    return isinstance(fleet, BOMB_FLEETS)


@dataclass(frozen=True)
class OwnOutcome:
    id: str
    phase: str
    applied: bool


@dataclass(frozen=True)
class OwnUnforeseenOutcome(OwnOutcome):
    """NBL-D339 : ordre sans effet parce qu'aucune règle codée ne traite son cas. Le code reste à l'arbitre : il
    pourrait révéler au joueur un élément caché."""

    unforeseen: bool = True


@dataclass(frozen=True)
class OwnBlackHoleOutcome(OwnOutcome):
    passage: BlackHolePassage


@dataclass(frozen=True)
class OwnMpLoadOutcome(OwnOutcome):
    amount: int

    def __post_init__(self):
        if (self.phase != "13" or type(self.amount) is not int or self.amount < 0
                or self.applied != bool(self.amount)):
            raise ValueError("chargement_mp_projete_invalide")


@dataclass(frozen=True)
class OwnScore:
    delta: int
    total: int
    motives: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class KnownMilitaryTechnology:
    """Seuls les niveaux autorisés, par pseudonyme de la partie."""

    player: str
    defence: int
    attack: Optional[int] = None

    def __post_init__(self):
        if (type(self.player) is not str or not self.player
                or type(self.defence) is not int or not 1 <= self.defence <= 12
                or self.attack is not None and (type(self.attack) is not int or not 1 <= self.attack <= 12)):
            raise ValueError("renseignement_militaire_invalide")


@dataclass(frozen=True)
class JihadIntel:
    """Lot M7 : Jihad du lecteur et mondes vus ce tour corrompus par sa cible (NBL-D62, NBL-D65)."""

    target: str
    declared: int
    change_from: int
    corrupted: tuple[str, ...] = ()

    def __post_init__(self):
        if (type(self.target) is not str or not self.target.strip()
                or any(type(v) is not int or v < 1 for v in (self.declared, self.change_from))
                or self.change_from <= self.declared or type(self.corrupted) is not tuple
                or any(type(w) is not str for w in self.corrupted)
                or self.corrupted != tuple(sorted(set(self.corrupted)))):
            raise ValueError("jihad_publie_invalide")


@dataclass(frozen=True)
class PlayerReport:
    knowledge: ProjectedKnowledge
    foreign_fleets: tuple[Union[DetailedFleet, TotalFleet, BombDetailedFleet, BombTotalFleet], ...]
    captures: tuple[str, ...]
    orders: tuple[Union[OwnOutcome, OwnBlackHoleOutcome, OwnMpLoadOutcome, OwnUnforeseenOutcome], ...]
    score: OwnScore
    known_names: Optional[PublishedNames] = None
    known_military: tuple[KnownMilitaryTechnology, ...] = ()
    # Lot M7. Python 3.9 n'a pas `kw_only` : ce champ précède ceux de
    # `PlayerTreasureReport`, à passer par mot-clé (NBL-D65).
    jihad: Optional[JihadIntel] = None
    # NBL-D363 à NBL-D365, `complet/1` seulement.
    statistics: Optional[OwnStatistics] = field(default=None, kw_only=True)
    surveys: tuple[PublishedSurvey, ...] = field(default=(), kw_only=True)
    trails: tuple[FleetTrail, ...] = field(default=(), kw_only=True)


@dataclass(frozen=True)
class OwnTreasure:
    """Une pièce et son support publiés uniquement à son détenteur."""

    id: str
    label: str
    location: TreasureLocation
    holder: str
    world: str

    def __post_init__(self):
        if (type(self.location) is not TreasureLocation
                or any(type(value) is not str or not value.strip()
                       for value in (self.id, self.label, self.holder, self.world))
                or self.location is TreasureLocation.WORLD and self.holder != self.world):
            raise ValueError("tresor_publie_invalide")


@dataclass(frozen=True)
class PlayerTreasureReport(PlayerReport):
    own_treasures: tuple[OwnTreasure, ...] = ()
    museum_worlds: tuple[str, ...] = ()

    def __post_init__(self):
        # Aucun profil à trésors n'a de Jihad : un inventaire passé par position
        # dans `jihad` (champ hérité, NBL-D65) est refusé, jamais publié.
        if self.jihad is not None:
            raise ValueError("jihad_publie_hors_profil")


_SPECIAL_LABELS = {
    SpecialTreasure.SMALL_DIAMOND: "Petit diamant",
    SpecialTreasure.LARGE_DIAMOND: "Grand diamant",
    SpecialTreasure.HUGE_DIAMOND: "Très grand diamant",
    SpecialTreasure.GIANT_DIAMOND: "Diamant gigantesque",
    SpecialTreasure.SMALL_EATER: "Petit mangeur de points",
    SpecialTreasure.LARGE_EATER: "Grand mangeur de points",
    SpecialTreasure.HUGE_EATER: "Très grand mangeur de points",
    SpecialTreasure.GIANT_EATER: "Mangeur de points gigantesque",
    SpecialTreasure.TOME: "Tome magique",
    SpecialTreasure.THING: "La Chose",
}
# Le moteur compare des clés de famille. L'accord est une présentation,
# jamais une modification des clés canoniques qui calculent les points.
_FEMININE_NOUNS = frozenset(("arche", "couronne", "croix", "épée", "graine", "machine",
                            "monnaie", "potion", "serpe", "statue", "flûte"))
_FEMININE_ADJECTIVES = {
    "ancien": "ancienne", "brillant": "brillante", "doré": "dorée", "maudit": "maudite",
    "noir": "noire", "perdu": "perdue", "royal": "royale", "sacré": "sacrée",
}


def _treasure_label(piece) -> str:
    if type(piece) is OrdinaryTreasure:
        adjective = (_FEMININE_ADJECTIVES.get(piece.adjective, piece.adjective)
                     if piece.noun in _FEMININE_NOUNS else piece.adjective)
        return f"{piece.noun.capitalize()} {adjective}"
    label = _SPECIAL_LABELS[piece.kind]
    return f"{label} · {piece.id}" if piece.kind is SpecialTreasure.TOME else label


def treasure_piece(own: OwnTreasure):
    """La pièce que le nom publié désigne, ou rien si ce nom n'est pas lisible : l'inverse de `_treasure_label`."""
    kind = next((kind for kind, label in _SPECIAL_LABELS.items()
                 if own.label == (f"{label} · {own.id}" if kind is SpecialTreasure.TOME else label)), None)
    if kind is not None:
        return SpecialTreasurePiece(own.id, own.location, own.holder, kind)
    noun, _, shown = own.label.lower().partition(" ")
    adjective = next((key for key, feminine in _FEMININE_ADJECTIVES.items() if feminine == shown), shown)
    piece = OrdinaryTreasure(own.id, own.location, own.holder, noun, adjective)
    return piece if adjective and _treasure_label(piece) == own.label else None


def project_own_treasures(player, worlds, fleets, treasures):
    """Liste blanche de possession. Ne projette ni observations adverses ni catalogue."""
    by_world = {world.id: world for world in worlds if world.owner == player.id}
    by_fleet = {fleet.id: fleet for fleet in fleets if fleet.owner == player.id}
    own, on_world = [], Counter()
    for piece in treasures:
        if piece.location is TreasureLocation.WORLD:
            if piece.holder not in by_world:
                continue
            world = piece.holder
            on_world[world] += 1
        else:
            carrier = by_fleet.get(piece.holder)
            if carrier is None:
                continue
            world = carrier.world
        own.append(OwnTreasure(piece.id, _treasure_label(piece), piece.location, piece.holder, world))
    museums = (tuple(sorted(w for w, count in on_world.items() if museum_points(count).per_turn))
               if player.role == "antiquaire" else ())
    return tuple(own), museums


def treasure_transfer_limited(role) -> bool:
    """NBL-D358 : dans `complet/1`, seul l'Antiquaire fait passer un trésor d'une de ses flottes à une autre."""
    return role is not None and role != "antiquaire"


def treasure_destinations(view, foreign_fleets, piece, *, limited=False):
    """Destinations de l'écran, calculées exclusivement depuis le rapport.

    `limited` : `treasure_transfer_limited` de l'auteur. La classe des autres joueurs n'est pas publiée : leurs flottes
    restent proposées, et la résolution refuse celles qui ne sont pas à un Antiquaire."""
    orbit = next((world for world in view.worlds if world.id == piece.world), None)
    if orbit is None or isinstance(orbit, BlackHoleIntel):
        return ()
    own_fleets = () if limited and piece.location is TreasureLocation.FLEET else view.own_fleets
    return tuple(fleet for fleet in (*own_fleets, *(f for f in foreign_fleets if f.owner is not None))
                 if fleet.world == piece.world
                 and (piece.location is not TreasureLocation.FLEET or fleet.id != piece.holder))


def treasure_order_available(report, order, *, limited=False) -> bool:
    """Ne déduit jamais la détention lors de la résolution."""
    piece = next((t for t in getattr(report, "own_treasures", ()) if t.id == order.subject), None)
    if piece is None:
        return False
    if order.action is Action.UNLOAD_TREASURE:
        return (piece.location is TreasureLocation.FLEET
                and any(w.id == piece.world and not isinstance(w, BlackHoleIntel)
                        for w in report.knowledge.worlds))
    return (order.action is Action.LOAD_TREASURE
            and any(f.id == order.target for f in treasure_destinations(
                report.knowledge, report.foreign_fleets, piece, limited=limited)))


def identify_explorer_black_holes(intel, worlds, *, role: str, turn: int) -> None:
    """Précise la nature de voisins déjà publiables, sans étendre la vue."""
    if role != "explorateur":
        return
    neighbours = {name for anchor in intel.values()
                  if anchor.seen_turn == turn and anchor.details is not None
                  for name in anchor.links}
    for world in worlds:
        if world.kind != "trou_noir" or world.id not in neighbours:
            continue
        projected = intel.get(world.id)
        if projected is not None and not isinstance(projected, BlackHoleIntel):
            intel[world.id] = BlackHoleIntel(world.id, turn, coordinates=projected.coordinates)


def project_report(result: Resolution, prior: Knowledge, *,
                   prior_names: Optional[PublishedNames] = None) -> PlayerReport:
    """Construit une liste blanche de données. Ne publie ni ne donne un droit."""
    _require_published(prior)
    viewer = next((p for p in result.players if p.id == prior.player), None)
    if (prior.game != result.game or prior.turn != result.turn - 1 or viewer is None):
        raise ValueError("connaissance_non_rattachee_au_joueur_et_au_tour")
    player = viewer.id
    scope = report_scope(result, player)
    mentions, visible = scope.mentions, scope.visible
    own, at_end, empty_landings = scope.own, scope.at_end, scope.empty_landings
    outcomes = scope.outcomes
    # NBL-D39 : seul le compteur E sort du registre privé, jamais la mémoire,
    # les départs, le PE ou la croissance.
    meva_counts = dict(result.exploration.counts)
    # Lot M2 : les convertis suivent la population publiée, monde par monde.
    converts = ({entry.world: entry for entry in result.converts})
    # Lot R3 (NBL-D75) : les robots suivent aussi la population publiée.
    robots = frozenset(result.robots)
    # Lot R7 (NBL-D100) : bombes transportées et mondes bombés, publiés à qui voit la flotte ou le monde.
    bombs = result.bombs
    carriers = frozenset(bombs.fleets) if bombs is not None else frozenset()
    bombed = frozenset(bombs.worlds) if bombs is not None else frozenset()
    intel = {w.id: w for w in prior.worlds}  # souvenirs datés précédemment publiés
    for w in result.final.worlds:
        if w.id not in mentions.described and w.id not in mentions.identified_holes:
            continue
        remembered = intel.get(w.id)
        coordinates = remembered.coordinates if remembered is not None else None
        if w.kind == "trou_noir":
            intel[w.id] = BlackHoleIntel(w.id, result.turn, coordinates=coordinates)
            continue
        details = (w.owner, w.population, w.cap, w.industries, w.mp, w.mining_capacity, w.vp, w.vi)
        industrial = w.owner == player
        if isinstance(w, MiningWorld):
            # NBL-D13 : le propriétaire connaît l'activité retenue (lot M3 compris).
            if industrial:
                observed = ActiveIndustryMineDetails(*details, w.possession_turns, viewer.role, w.active)
            else:
                observed = (IndustryMineDetails(*details, w.possession_turns, viewer.role) if industrial
                            else MiningWorldDetails(*details, w.possession_turns))
        else:
            observed = IndustryWorldDetails(*details, viewer.role) if industrial else WorldDetails(*details)
        if w.kind == "ordinaire" and not (type(observed) not in (WorldDetails, MiningWorldDetails)
                     or w.id in robots or w.id in converts):
            # Ces profils n'ont pas d'industrie détaillée (T09z-d). T09z-e : une mine
            # possédée garde l'indicateur seul, sans compteur de possession ni avance.
            mines = type(observed) is MiningWorldDetails
            if type(observed) is not WorldDetails and not mines or w.id not in meva_counts:
                raise ValueError("indicateur_meva_hors_tranche")
            if mines and w.owner == player and isinstance(w, MiningWorld) and w.active is not None:
                # NBL-D13 : seul le propriétaire connaît l'activité retenue après l'extraction.
                observed = ActiveMevaMineDetails(*details, meva_counts[w.id], w.active)
            else:
                observed = MevaWorldDetails(*details, meva_counts[w.id])
        if w.id in converts:
            # M2 : seuls les détails de base existent. M3 : mondes industriels et mines.
            variant = _CONVERTED_VARIANTS.get(type(observed))
            if variant is None:
                raise ValueError("convertis_publies_hors_tranche")
            observed = variant(**{f.name: getattr(observed, f.name) for f in dataclass_fields(observed)},
                               converts=converts[w.id].count, faith=converts[w.id].faith)
        if w.id in robots:
            variant = _ROBOT_VARIANTS.get(type(observed))
            if variant is None:
                raise ValueError("robots_publies_hors_tranche")
            observed = variant(**{f.name: getattr(observed, f.name) for f in dataclass_fields(observed)},
                               robots=w.population)
        common = w.id, result.turn, tuple(sorted(w.links)), coordinates, observed
        if isinstance(w, PlunderedWorld):
            record = dict(plunder_count=w.plunder_count, plunder_countdown=w.plunder_countdown)
            if w.id in bombed:
                # NBL-D319 : la marque `M#` d'un monde bombé reste publiée quand il est pillé de nouveau ; comme
                # pour tout monde bombé de `complet/1`, le nom est omis (NBL-D278).
                intel[w.id] = PlunderedBombedWorldIntel(*common, **record)
            elif isinstance(w, NamedWorld):
                intel[w.id] = PlunderedNamedWorldIntel(*common, name=w.name, **record)
            else:
                intel[w.id] = PlunderedWorldIntel(*common, **record)
        elif w.id in bombed:
            intel[w.id] = BombedWorldIntel(*common)
        else:
            intel[w.id] = NamedWorldIntel(*common, name=w.name) if isinstance(w, NamedWorld) else WorldIntel(*common)
    # Voisins et sorties privées sans présence éligible restent signalés.
    # Une enveloppe vide n'étend pas l'observation.
    for neighbour in sorted(mentions.signalled):
        intel.setdefault(neighbour, WorldIntel(neighbour))

    identify_explorer_black_holes(intel, result.final.worlds, role=viewer.role, turn=result.turn)
    positions = radar_coordinates(result.final.worlds, visible, player, viewer.rad)
    # En RAD 0 le rapport n'exporte aucune position, même mémorisée.
    # Les niveaux supérieurs conservent les anciennes positions exactes.
    for ident, world in intel.items():
        location = positions.get(ident, world.coordinates) if viewer.rad else None
        if location != world.coordinates:
            intel[ident] = replace(world, coordinates=location)

    foreign = tuple(f for f in result.final.fleets if f.owner != player and f.world in visible)
    foreign_view = tuple(
        (BombDetailedFleet if f.id in carriers else DetailedFleet)(f.id, f.owner, f.world, f.vc, f.vt)
        if viewer.ali >= 1
        else (BombTotalFleet if f.id in carriers else TotalFleet)(f.id, f.owner, f.world, f.vc + f.vt)
        for f in foreign
    )
    # Constat mutuel de fin de tour. Ni une émigration seule ni un voisin signalé
    # ne crée une rencontre. Aucune publication ou permission de messagerie ici.
    # D15 n'utilise pas une enveloppe vide comme présence, de part ou d'autre.
    contact_worlds, excluded_fleets = at_end, empty_landings
    contact_worlds = {f.world for f in own if f.vc or f.vt}
    excluded_fleets = {f.id for f in foreign if not (f.vc or f.vt)}
    witnessed = {
        f.owner for f in foreign if f.owner is not None and f.world in contact_worlds and f.id not in excluded_fleets
    }
    encounters = set(prior.encounters) | witnessed
    known_names = None
    if prior_names is not None:
        # Vérifie le rattachement même lorsque aucun nouveau nom n'est acquis.
        prior_names.permits_reference(None, game=result.game, turn=result.turn, player=player)
    old_names = prior_names.names if prior_names is not None else ()
    known_names = PublishedNames(result.game, result.turn, player, tuple(sorted(set(old_names) | witnessed)))
    known_military = ()
    if viewer.ali >= 2 and known_names is not None:
        known = set(known_names.names)
        known_military = tuple(
            KnownMilitaryTechnology(target.id, target.defence, target.att if viewer.ali >= 3 else None)
            for target in sorted(result.players, key=lambda p: p.id)
            if target.id != player and target.id in known
            and (target.ali < 4 or viewer.ali >= target.ali)
        )
    # Lot C1 (NBL-D112) : le propriétaire voit les non-convertis de ses flottes (`[2,7N]`), lui seul.
    carried = ({e.fleet: e.count for e in result.population_cargo})
    # Lot C5 (NBL-D130) : ses convertis à bord (`[2,7N,3C]`), lui seul.
    aboard = {e.fleet: e.count for e in result.convert_cargo} if result.convert_cargo is not None else {}
    # Lot R8 (NBL-D136) : ses robots à bord (`[2,7N,2R]`), lui seul.
    robots_aboard = {e.fleet: e.count for e in result.robot_cargo} if result.robot_cargo is not None else {}
    own_fleets = tuple(
        OwnLoadedBombFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, f.peaceful, carried.get(f.id, 0),
                           aboard.get(f.id, 0), robots_aboard.get(f.id, 0))
        if f.id in carriers and (f.id in carried or f.id in aboard or f.id in robots_aboard)
        else OwnMixedFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, f.peaceful, carried.get(f.id, 0), aboard[f.id],
                      robots_aboard[f.id])
        if f.id in aboard and f.id in robots_aboard
        else OwnConvertFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, f.peaceful, carried.get(f.id, 0), aboard[f.id])
        if f.id in aboard
        else OwnRobotFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, f.peaceful, carried.get(f.id, 0),
                           robots_aboard[f.id])
        if f.id in robots_aboard
        else OwnPopulationFleet(f.id, f.world, f.vc, f.vt, f.cargo_mp, f.peaceful, carried[f.id]) if f.id in carried
        else (OwnBombFleet if f.id in carriers else OwnPosturedFleet)(
            f.id, f.world, f.vc, f.vt, f.cargo_mp, f.peaceful) for f in own)
    candidate = ProjectedKnowledge(
        prior.game, player, result.turn, viewer.dep, tuple(intel[k] for k in sorted(intel)),
        own_fleets, tuple(sorted(encounters)),
    )
    captures = tuple(dict.fromkeys(e.subject for e in result.events
                                   if e.kind in ("capture_emigration", "capture_ordinaire", "capture_conversion",
                                                 "capture_robots")
                                   and e.subject in visible))
    own_orders = tuple(
        OwnBlackHoleOutcome(o.id, o.phase, o.applied, o.passage) if isinstance(o, BlackHoleOutcome)
        else OwnMpLoadOutcome(o.id, o.phase, o.applied, o.amount) if isinstance(o, MpLoadOutcome)
        else OwnUnforeseenOutcome(o.id, o.phase, o.applied) if unforeseen_code(o)
        else OwnOutcome(o.id, o.phase, o.applied) for o in outcomes
    )
    score = result.score(player)
    fields = (candidate, foreign_view, captures, own_orders,
              OwnScore(score.delta, score.total, score.motives), known_names, known_military)
    extras = {}
    extras = dict(statistics=statistics(result)[player],
                  surveys=tuple(published_survey(s, encounters) for s in result.surveys if s.player == player),
                  trails=fleet_trails(result, player, mentions.described))
    inventory = project_own_treasures(viewer, result.final.worlds, result.final.fleets, result.treasures or ())
    own_treasures, museum_worlds = inventory
    return PlayerTreasureReport(*fields, own_treasures=own_treasures, museum_worlds=museum_worlds, **extras)


def robots_report_matches(view, robots) -> bool:
    """Lot R3 : les détails frais d'un rapport publient exactement les mondes robotisés de l'instantané.

    Garantit la parité entre l'aperçu, la garde du dépôt (NBL-D76) et la résolution.
    """
    expected = frozenset(robots or ())
    return all(robotized(w.details) == (w.id in expected) for w in view.worlds
               if w.seen_turn == view.turn and w.details is not None)


def bombs_report_matches(report, bombs) -> bool:
    """Lot R7 : les flottes propres publiées portent exactement les bombes de l'instantané (NBL-D100).

    Garantit la parité entre l'aperçu, la garde du dépôt (NBL-D102) et la résolution ; les mondes frais
    publiés marqués bombés le sont dans l'instantané.
    """
    carriers = frozenset(bombs.fleets)
    worlds = frozenset(bombs.worlds)
    view = report.knowledge
    return (all(carries_bomb(f) == (f.id in carriers) for f in view.own_fleets)
            and all(carries_bomb(f) == (f.id in carriers) for f in report.foreign_fleets)
            and all(isinstance(w, BombedWorldIntel) == (w.id in worlds) for w in view.worlds
                    if w.seen_turn == view.turn and w.details is not None and not isinstance(w, BlackHoleIntel)))


def convert_cargo_report_matches(view, cargo) -> bool:
    """Lot C5 : les flottes propres publiées portent exactement les convertis de l'instantané (NBL-D130)."""
    expected = {entry.fleet: entry.count for entry in cargo or ()}
    return all(carried_converts(f) == expected.get(f.id, 0) for f in view.own_fleets)


def robot_cargo_report_matches(view, cargo) -> bool:
    """Lot R8 : les flottes propres publiées portent exactement les robots de l'instantané (NBL-D136)."""
    expected = {entry.fleet: entry.count for entry in cargo or ()}
    return all(carried_robots(f) == expected.get(f.id, 0) for f in view.own_fleets)


def population_cargo_report_matches(view, cargo) -> bool:
    """Lot C1 : les flottes propres publiées portent exactement les non-convertis de l'instantané (NBL-D112).

    Garantit la parité entre l'aperçu, la garde du dépôt (NBL-D113) et la résolution.
    """
    expected = {entry.fleet: entry.count for entry in cargo or ()}
    return all(carried_population(f) == expected.get(f.id, 0) for f in view.own_fleets)


def converts_report_matches(view, converts) -> bool:
    """Les détails frais d'un rapport publient exactement les convertis de l'instantané.

    Garantit la parité entre le refus au dépôt (NBL-D46) et la résolution.
    """
    expected = {entry.world: (entry.faith, entry.count) for entry in converts or ()}
    for world in view.worlds:
        details = world.details
        if world.seen_turn != view.turn or details is None:
            continue
        published = ((details.faith, details.converts) if isinstance(details, CONVERTED_DETAILS) else None)
        if published != expected.get(world.id):
            return False
    return True
