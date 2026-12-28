"""Le rapport d’un joueur à la fin d’un tour : ses données propres, et ce qu’il a le droit de savoir des autres."""

from dataclasses import dataclass, field
from typing import Optional, Union

from nebula.regles.black_hole_turn import BlackHolePassage
from nebula.regles.espionage import OwnStatistics, PublishedSurvey
from nebula.regles.published_names import PublishedNames
from nebula.regles.report_mentions import FleetTrail
from nebula.regles.treasure_inventory import TreasureLocation
from .knowledge import ProjectedKnowledge
from .known_fleets import BombDetailedFleet, BombTotalFleet, DetailedFleet, TotalFleet


@dataclass(frozen=True)
class OwnOutcome:
    id: str
    phase: str
    applied: bool


@dataclass(frozen=True)
class OwnUnforeseenOutcome(OwnOutcome):
    """Ordre sans effet parce qu'aucune règle codée ne traite son cas (NBL-D339). Le code reste à l'arbitre : il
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
    """Jihad du lecteur et mondes vus ce tour corrompus par sa cible (NBL-D62, NBL-D65)."""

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
    # Prévu pour le seul Missionnaire en Jihad (NBL-D65), mais `projection.project_report` ne le remplit pas
    # encore. Il précède les champs de `PlayerTreasureReport` : le passer par mot-clé.
    jihad: Optional[JihadIntel] = None
    # Statistiques du joueur, relevés de ses espions et traces des flottes observées (NBL-D363 à NBL-D365).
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
        # Un inventaire passé par position tomberait dans le champ hérité `jihad` : il est refusé, jamais publié.
        if self.jihad is not None:
            raise ValueError("jihad_publie_hors_profil")
