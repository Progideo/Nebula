"""Le résultat d’un tour : état après chaque phase, sort de chaque ordre, événements, tirages et points."""

from dataclasses import dataclass, replace
from typing import Callable, Optional, Union

from .black_hole_turn import BlackHolePassage
from .espionage import Survey
from .exploration import ExplorationLedger, MevaLedger, MevaMinesLedger
from .jihad_turn import JihadLedger
from .orders import Profile
from .state import (
    BombLedger, CombatPlayer, CombatResearchPlayer, ConvertCargo, Converts, EngineWorld, Fleet,
    ObservationResearchPlayer, Player, PopulationCargo, ResearchPlayer, RobotCargo, Snapshot,
)
from .treasure_inventory import EngineTreasure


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


def following_snapshot(initial: Snapshot, result: Resolution, revision: str) -> Snapshot:
    """Instantané du tour suivant : l'état final du résultat officiel et ses scores, sans aucun calcul du moteur."""
    points = {score.player: score.total for score in result.scores}
    players = tuple(replace(p, score=points[p.id]) for p in result.players)
    return replace(initial, turn=initial.turn + 1, revision=revision, players=players,
                   worlds=result.final.worlds, fleets=result.final.fleets, plunder_grants=result.plunder_grants,
                   mp_loading_grants=result.mp_loading_grants, treasures=result.treasures,
                   exploration=result.exploration, converts=result.converts, jihad=result.jihad,
                   robots=result.robots, bombs=result.bombs, population_cargo=result.population_cargo,
                   population_loading_grants=result.population_loading_grants,
                   population_unloading_grants=result.population_unloading_grants,
                   convert_cargo=result.convert_cargo, robot_cargo=result.robot_cargo,
                   alliance_grants=result.alliance_grants)
