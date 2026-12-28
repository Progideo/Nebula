"""Ce qu’un joueur sait des mondes, tel que son rapport le publie."""

from dataclasses import dataclass, fields as dataclass_fields
from typing import Optional, Union

from nebula.regles.world_phase import PLUNDER_RECOVERY, valid_world_name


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
    """Indicateur public E, le nombre de MEVA reçues, publié à tout joueur qui voit le monde.

    R02 § VI.6.2 p. 33 (« visible par tous ») et NBL-D39 : valeur brute
    du compteur après les MEVA et les observations du tour, même au-delà de 8.
    """

    meva_count: int

    def __post_init__(self):
        if type(self.meva_count) is not int or self.meva_count < 0:
            raise ValueError("indicateur_meva_invalide")


@dataclass(frozen=True)
class ActiveMevaMineDetails(MevaWorldDetails):
    """Industries actives au prochain tour d'une mine (NBL-D13).

    Publié seulement au propriétaire observé, pour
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
    voit déjà la population de ce monde, jamais au-delà. La Foi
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
    """Convertis publiés avec la population d'une mine observée."""

    converts: int
    faith: str

    def __post_init__(self):
        _check_published_converts(self)


@dataclass(frozen=True)
class ConvertedIndustryWorldDetails(IndustryWorldDetails):
    """Convertis publiés au propriétaire, avec sa classe."""

    converts: int
    faith: str

    def __post_init__(self):
        _check_published_converts(self)


@dataclass(frozen=True)
class ConvertedIndustryMineDetails(IndustryMineDetails):
    """Convertis publiés au propriétaire d'une mine, avec sa classe."""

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
    """Convertis publiés au propriétaire d'une mine, avec l'activité retenue après l'extraction (NBL-D13)."""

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
    """Monde robotisé dont la population est publiée (R02 § III.1.5 p. 8, `[P=25R(167)]`).

    Robots et humains ne coexistent pas : `robots` égale la population publiée.
    Publié à tout joueur qui voit la population de ce monde, jamais au-delà (NBL-D75).
    """

    robots: int

    def __post_init__(self):
        _check_published_robots(self)


@dataclass(frozen=True)
class RobotMiningWorldDetails(MiningWorldDetails):
    """Mine robotisée observée."""

    robots: int

    def __post_init__(self):
        _check_published_robots(self)


@dataclass(frozen=True)
class RobotIndustryWorldDetails(IndustryWorldDetails):
    """Monde robotisé du joueur, avec sa classe."""

    robots: int

    def __post_init__(self):
        _check_published_robots(self)


@dataclass(frozen=True)
class RobotIndustryMineDetails(IndustryMineDetails):
    """Mine robotisée du joueur, avec sa classe."""

    robots: int

    def __post_init__(self):
        _check_published_robots(self)


@dataclass(frozen=True)
class RobotActiveIndustryMineDetails(ActiveIndustryMineDetails):
    """Mine robotisée du joueur, avec l'activité retenue après l'extraction (NBL-D13, NBL-D348)."""

    robots: int

    def __post_init__(self):
        _check_published_robots(self)


# Détails qui publient des robots, et variante robotisée de chaque détail.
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


def active_industries(world: "WorldIntel") -> Optional[int]:
    """Un rapport d'avant NBL-D508 ne les donne que pour une mine du joueur."""
    return getattr(world.details, "active", None) if world.active is None else world.active


def lowest_population(details) -> int:
    """Population au plus bas après l'ouverture : tout l'excédent sur le plafond meurt, sauf des robots (NBL-D76)."""
    return details.population if robotized(details) else min(details.population, details.cap)


def robotized(details) -> bool:
    """Les détails publiés montrent un monde robotisé (`P=25R`)."""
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
    active: Optional[int] = None  # Industries actives au prochain tour (NBL-D508) ; `None` : non dites.


@dataclass(frozen=True)
class BombedWorldIntel(WorldIntel):
    """Monde vu au tour et détruit par la bombe « au moins une fois » (R02 notations p. 49, `M#28`).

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
                or type(self.plunder_countdown) is not int or not 0 <= self.plunder_countdown <= PLUNDER_RECOVERY):
            raise ValueError("pillage_de_monde_non_observe")


@dataclass(frozen=True)
class PlunderedNamedWorldIntel(NamedWorldIntel, PlunderedWorldIntel):
    def __post_init__(self):
        NamedWorldIntel.__post_init__(self)
        PlunderedWorldIntel.__post_init__(self)


@dataclass(frozen=True)
class PlunderedBombedWorldIntel(BombedWorldIntel, PlunderedWorldIntel):
    """Monde bombé puis pillé à nouveau ; la marque `M#` et le décompte `Pi` sont publiés ensemble (R02 § VII.1.4 p.
    39 : un monde bombé est « vierge de pillage », il peut donc être pillé de nouveau, NBL-D319)."""

    def __post_init__(self):
        BombedWorldIntel.__post_init__(self)
        PlunderedWorldIntel.__post_init__(self)
