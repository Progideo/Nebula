"""Ce qu’un joueur sait des flottes : tout des siennes, les vaisseaux des autres."""

from dataclasses import dataclass
from typing import Optional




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
