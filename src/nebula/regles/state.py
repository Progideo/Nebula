"""L’état réel d’une partie au début d’un tour : joueurs, mondes, flottes et tout ce qu’ils transportent."""

from dataclasses import dataclass, fields
from types import MappingProxyType
from typing import Optional, Union

from .exploration import ExplorationLedger, MevaLedger, MevaMinesLedger
from .jihad_turn import JihadLedger
from .orders import EngineOrder, Profile
from .published_names import NamesFreeze
from .treasure_inventory import EngineTreasure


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
    """Joueur dont les recherches de combat, ATT et DEF, sont connues."""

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
    """Historique du monde, distinct de l'ancienneté d'un propriétaire.

    Tant que `plunder_countdown` dépasse 1, le monde n'extrait rien et ne peut pas être pillé de nouveau.
    """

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
    """Mine possédée qui porte un nom (R02 § III.1.1, NBL-D333)."""


@dataclass(frozen=True)
class PlunderedNamedMiningWorld(MiningWorld, NamedWorld, PlunderedWorld):
    """Monde minier nommé et pillé (NBL-D333)."""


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
    """Le monde dans la classe demandée ; une qualité non précisée est gardée (nom, compteur de possession, historique
    de pillage) (NBL-D333).
    `changes` : valeurs des champs nouveaux ou changés."""
    kinds = tuple(isinstance(world, kind) if asked is None else asked for asked, kind in
                  ((mining, MiningWorld), (named, NamedWorld), (plundered, PlunderedWorld)))
    target = _WORLD_TYPES[kinds]
    data = {field.name: getattr(world, field.name) for field in fields(target) if hasattr(world, field.name)}
    return target(**{**data, **changes})


@dataclass(frozen=True)
class Fleet:
    id: str
    owner: Optional[str]  # None : flotte neutre.
    world: str
    vc: int
    vt: int
    cargo_mp: int
    peaceful: bool = True


@dataclass(frozen=True)
class Converts:
    """Convertis d'une seule Foi sur un monde (R02 § III.1.5 et § VI.4.2).

    `faith` est l'identifiant du Missionnaire ; les autres populations du
    monde sont des non-convertis.
    """

    world: str
    faith: str
    count: int


@dataclass(frozen=True)
class BombLedger:
    """Bombes de la galaxie (R02 § VII.1.4 p. 39 et notations p. 49).

    `fleets` : flottes qui transportent une bombe (`F#102`), une au plus chacune (NBL-D96), quel que soit
    leur propriétaire, neutre compris ; `worlds` : mondes détruits par la bombe « au moins une fois »
    (`M#28`). Triés, sans doublon.
    """

    fleets: tuple[str, ...] = ()
    worlds: tuple[str, ...] = ()


@dataclass(frozen=True)
class PopulationCargo:
    """Non-convertis transportés par une flotte (R02 § V.3 p. 23, `F_98 "Miria" [7N]=6T`).

    `count` : au moins 1 ; une flotte sans population n'a pas d'entrée (NBL-D108).
    """

    fleet: str
    count: int


@dataclass(frozen=True)
class ConvertCargo:
    """Convertis transportés par une flotte (R02 § V.3 p. 23, `F_189 "Miria" [2,7N,3C,2R]`).

    Une seule Foi par flotte, celle de son propriétaire, seul à pouvoir charger ses convertis (NBL-D131) ;
    `count` au moins 1 (NBL-D130).
    """

    fleet: str
    faith: str
    count: int


@dataclass(frozen=True)
class RobotCargo:
    """Robots transportés par une flotte (R02 § V.3 p. 23, `F_189 "Miria" [2,7N,3C,2R]`).

    Les robots appartiennent au propriétaire de la flotte, qui les a chargés sur son propre monde robotisé
    (NBL-D137) ; `count` au moins 1 (NBL-D136).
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
    plunder_grants: tuple[tuple[str, str], ...] = ()
    mp_loading_grants: tuple[tuple[str, str], ...] = ()
    treasures: tuple[EngineTreasure, ...] = ()
    exploration: Optional[Union[MevaMinesLedger, MevaLedger, ExplorationLedger]] = None
    converts: tuple[Converts, ...] = ()  # Triés par monde.
    jihad: Optional[JihadLedger] = None  # Jihad et compteurs de corruption.
    # Mondes robotisés, triés ; leur population est entièrement faite de robots (`P=25R`).
    robots: tuple[str, ...] = ()
    bombs: BombLedger = BombLedger()  # Flottes porteuses et mondes bombés.
    # Populations transportées, triées par flotte (NBL-D108).
    population_cargo: tuple[PopulationCargo, ...] = ()
    # Droits en vigueur (déclarant, bénéficiaire) de « CP : j » et de « DP : j », triés (NBL-D120).
    population_loading_grants: tuple[tuple[str, str], ...] = ()
    population_unloading_grants: tuple[tuple[str, str], ...] = ()
    # Convertis transportés, triés par flotte (NBL-D130).
    convert_cargo: tuple[ConvertCargo, ...] = ()
    # Robots transportés, triés par flotte (NBL-D136).
    robot_cargo: tuple[RobotCargo, ...] = ()
    # Alliances en vigueur (déclarant, allié), triées (NBL-D171).
    alliance_grants: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class FrozenOrders:
    game: str
    turn: int
    revision: str
    orders: tuple[EngineOrder, ...]


@dataclass(frozen=True)
class FrozenOrdersWithNames(FrozenOrders):
    name_binding: NamesFreeze
