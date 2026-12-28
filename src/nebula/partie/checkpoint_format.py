"""Lecture et écriture JSON des valeurs d’une partie sauvegardée. Les types admis forment une liste fermée."""

from dataclasses import dataclass, fields
from datetime import datetime
from functools import lru_cache
import json
from threading import local
from typing import Optional, Union, get_args, get_origin, get_type_hints

from nebula.regles.black_hole_turn import BlackHolePassage
from nebula.regles.espionage import OwnStatistics, PublishedSurvey, Survey, SurveyEntry
from nebula.regles.exploration import (
    ExplorationLedger, ExplorerLedgerEntry, MevaLedger, MevaMinesLedger, StartPotential,
)
from nebula.regles.jihad_turn import Jihad, JihadLedger, WorldRecord
from nebula.regles.orders import Action, Order, Profile, RouteOrder, WorldNameOrder
from nebula.regles.published_names import NamesFreeze, PublishedNames
from nebula.regles.report_mentions import FleetTrail
from nebula.regles.result import BlackHoleOutcome, Draw, Event, MpLoadOutcome, Outcome, PhaseFrame, Resolution, Score
from nebula.regles.state import (
    BombLedger, CombatPlayer, CombatResearchPlayer, ConvertCargo, Converts, Fleet, MiningWorld, NamedMiningWorld,
    NamedWorld, ObservationResearchPlayer, Player, PlunderedMiningWorld, PlunderedNamedMiningWorld,
    PlunderedNamedWorld, PlunderedWorld, PopulationCargo, ResearchPlayer, RobotCargo, Snapshot, World,
)
from nebula.regles.treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from nebula.regles.treasure_scores import SpecialTreasure
from .draw_plans import DrawPlan, PlannedDraw, RandomPlan, SeedPlan
from .knowledge import Knowledge
from .known_fleets import (
    BombDetailedFleet, BombTotalFleet, DetailedFleet, OwnBombFleet, OwnConvertFleet, OwnFleet, OwnLoadedBombFleet,
    OwnMixedFleet, OwnPopulationFleet, OwnPosturedFleet, OwnRobotFleet, TotalFleet,
)
from .known_worlds import (
    ActiveIndustryMineDetails, ActiveMevaMineDetails, BlackHoleIntel, BombedWorldIntel,
    ConvertedActiveIndustryMineDetails, ConvertedIndustryMineDetails, ConvertedIndustryWorldDetails,
    ConvertedMiningWorldDetails, ConvertedWorldDetails, IndustryMineDetails, IndustryWorldDetails, MevaWorldDetails,
    MiningWorldDetails, NamedWorldIntel, PlunderedBombedWorldIntel, PlunderedNamedWorldIntel, PlunderedWorldIntel,
    RobotActiveIndustryMineDetails, RobotIndustryMineDetails, RobotIndustryWorldDetails, RobotMiningWorldDetails,
    RobotWorldDetails, WorldDetails, WorldIntel,
)
from .player_report import (
    JihadIntel, KnownMilitaryTechnology, OwnBlackHoleOutcome, OwnMpLoadOutcome, OwnOutcome, OwnScore, OwnTreasure,
    OwnUnforeseenOutcome,
)
from .publication import PublishedReport, PublishedTreasureReport
from .turn_records import AcceptedSubmission, Authorization, BatchRef, Mode, Receipt, Role, utc


@dataclass(frozen=True)
class Freeze:
    reference: BatchRef
    onr: tuple[str, ...]
    closed_at: datetime
    name_binding: Optional[NamesFreeze] = None


@dataclass(frozen=True)
class TurnState:
    initial: Snapshot
    deadline: datetime
    cutoff_observed_at: Optional[datetime]
    submissions: tuple[AcceptedSubmission, ...]
    freeze: Optional[Freeze]
    authorization: Optional[Authorization]
    plan: Optional[RandomPlan]
    result: Optional[Resolution]
    reports: tuple[Union[PublishedReport, PublishedTreasureReport], ...]


@dataclass(frozen=True)
class Checkpoint:
    members: tuple[tuple[str, str], ...]
    mode: Mode
    administrators: tuple[str, ...]
    referee: Optional[str]
    initial_reports: tuple[Union[PublishedReport, PublishedTreasureReport], ...]
    turns: tuple[TurnState, ...]


# Aucun nom de module/classe ne vient des données. Les annotations de ce
# sous-ensemble fermé (pas celles du fichier) définissent les types JSON.
_RECORDS = frozenset((
    Checkpoint, TurnState, Freeze, Snapshot, Profile, Player, CombatPlayer, ResearchPlayer, CombatResearchPlayer,
    ObservationResearchPlayer, World, MiningWorld, NamedWorld, PlunderedWorld, PlunderedMiningWorld,
    PlunderedNamedWorld, Fleet, NamedMiningWorld, PlunderedNamedMiningWorld, AcceptedSubmission, Receipt, BatchRef,
    Authorization, Order, RouteOrder, WorldNameOrder, DrawPlan, PlannedDraw, SeedPlan, Resolution, PhaseFrame,
    Outcome, BlackHoleOutcome, BlackHolePassage, MpLoadOutcome, Event, Draw, Score, PublishedReport,
    PublishedTreasureReport, OwnTreasure, PublishedNames, NamesFreeze, KnownMilitaryTechnology, OrdinaryTreasure,
    SpecialTreasurePiece, Knowledge, ExplorationLedger, MevaLedger, MevaMinesLedger, ExplorerLedgerEntry,
    StartPotential, WorldIntel, BlackHoleIntel, NamedWorldIntel, PlunderedWorldIntel, PlunderedNamedWorldIntel,
    PlunderedBombedWorldIntel, WorldDetails, MiningWorldDetails, IndustryWorldDetails, MevaWorldDetails,
    IndustryMineDetails, ActiveIndustryMineDetails, ActiveMevaMineDetails, ConvertedWorldDetails, Converts,
    ConvertedMiningWorldDetails, ConvertedIndustryWorldDetails, ConvertedIndustryMineDetails,
    ConvertedActiveIndustryMineDetails, RobotWorldDetails, RobotMiningWorldDetails, RobotIndustryWorldDetails,
    RobotIndustryMineDetails, RobotActiveIndustryMineDetails, OwnFleet, OwnPosturedFleet, DetailedFleet, TotalFleet,
    OwnOutcome, OwnBlackHoleOutcome, OwnMpLoadOutcome, OwnUnforeseenOutcome, OwnScore, JihadLedger, Jihad,
    WorldRecord, JihadIntel, BombLedger, OwnBombFleet, BombDetailedFleet, BombTotalFleet, BombedWorldIntel,
    PopulationCargo, OwnPopulationFleet, ConvertCargo, OwnConvertFleet, RobotCargo, OwnRobotFleet, OwnMixedFleet,
    OwnLoadedBombFleet, OwnStatistics, Survey, SurveyEntry, PublishedSurvey, FleetTrail,
))
_ENUMS = frozenset((Action, Mode, Role, TreasureLocation, SpecialTreasure))


def require(condition):
    if not condition:
        raise ValueError("point_de_reprise_incoherent")


def unique_fields(pairs):
    pairs = list(pairs)
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def encode_record(value):
    cls = type(value)
    if cls is datetime:
        return utc(value).isoformat()
    if cls not in _RECORDS:
        raise TypeError("type_de_reprise_non_autorise")
    none, empty = _LEFT_OUT.get(cls, ((), ()))
    record = {attr.name: getattr(value, attr.name) for attr in fields(cls)}
    for name in [name for name in none if record[name] is None] + [name for name in empty if not record[name]]:
        del record[name]
    return record


@lru_cache(maxsize=None)
def _annotations(cls):
    hints = get_type_hints(cls)
    return {field.name: hints[field.name] for field in fields(cls)}


_LEDGERS = frozenset(("plunder_grants", "mp_loading_grants", "treasures", "exploration", "converts", "jihad", "robots",
                      "bombs", "population_cargo", "population_loading_grants", "population_unloading_grants",
                      "convert_cargo", "robot_cargo", "alliance_grants"))
_INTELS = (WorldIntel, BlackHoleIntel, NamedWorldIntel, PlunderedWorldIntel, PlunderedNamedWorldIntel, BombedWorldIntel,
           PlunderedBombedWorldIntel)
# Ce qui ne s'écrit pas, pour ne pas changer l'empreinte des parties d'avant ces rubriques : (si `None`, si vide).
_REPORT_LEFT_OUT = ("known_names", "jihad"), ("known_military", "statistics", "surveys", "trails")
_LEFT_OUT = {
    PublishedReport: _REPORT_LEFT_OUT, PublishedTreasureReport: _REPORT_LEFT_OUT,
    Freeze: (("name_binding",), ()), BlackHolePassage: ((), ("people_lost",)),
    Snapshot: (_LEDGERS, ()), Resolution: (_LEDGERS, ("surveys",)),
    **{intel: (("active",), ()) for intel in _INTELS},
}
# Ce qu'un fichier peut donc omettre à la lecture : (rubriques omissibles, rubriques jamais `null` si elles sont là).
_REPORT_EXTRAS = (frozenset(name for names in _REPORT_LEFT_OUT for name in names), frozenset(("jihad", "statistics")))
_OMISSIBLE = {
    PublishedReport: _REPORT_EXTRAS, PublishedTreasureReport: _REPORT_EXTRAS,
    Freeze: (frozenset(("name_binding",)),) * 2, BlackHolePassage: (frozenset(("people_lost",)), frozenset()),
    Snapshot: (_LEDGERS, _LEDGERS), Resolution: (_LEDGERS | {"surveys"}, _LEDGERS),
    **{intel: (frozenset(("active",)),) * 2 for intel in _INTELS},
}

_reading = local()  # `values` : les valeurs du tour en cours de lecture, propres au fil d'exécution.


def _shared(key, build):
    """Une seule valeur en mémoire pour toutes ses copies exactes dans un même tour (NBL-D432).

    Un tour garde une vingtaine d'étapes du même univers, presque pareilles. `key` désigne les parties par identité,
    jamais par égalité (`True == 1`) : toute partie est elle-même rangée ici ou permanente, donc une identité ne
    resservira pas.
    """
    known = getattr(_reading, "values", None)
    if known is None:
        return build()
    found = known.get(key)
    if found is None:
        found = known[key] = build()
    return found


def _shared_tuple(parts):
    return _shared((tuple, *map(id, parts)), lambda: tuple(parts))


def _record_decoder(cls):
    kinds = {name: _decoder(kind) for name, kind in _annotations(cls).items()}
    names, (omissible, never_null) = kinds.keys(), _OMISSIBLE.get(cls, (frozenset(), frozenset()))

    def decode(value):
        require(type(value) is dict)
        keys = value.keys()
        if keys != names:
            require(keys <= names and names - keys <= omissible)
        for name in never_null:
            require(value.get(name, 0) is not None)
        parts = {name: kinds[name](value[name]) for name in names if name in keys}
        present = None if len(parts) == len(names) else tuple(parts)
        return _shared((cls, present, *map(id, parts.values())), lambda: cls(**parts))

    return decode


def _date(value):
    require(type(value) is str)
    date = utc(datetime.fromisoformat(value))
    require(date.isoformat() == value)
    return _shared((datetime, value), lambda: date)


def _json_type(expected):
    """Seul type JSON que `expected` admet, `None` si plusieurs : écarte vite les mauvais candidats d'une union."""
    if get_origin(expected) is tuple:
        return list
    if expected in _RECORDS:
        return dict
    if expected is datetime or expected in _ENUMS:
        return str
    return expected if expected in (str, int, bool, type(None)) else None


@lru_cache(maxsize=None)
def _decoder(expected):
    """La fonction qui lit une annotation, préparée une fois : un point de reprise contient des millions de valeurs."""
    origin = get_origin(expected)
    if origin is Union:
        return _union_decoder(get_args(expected))
    if origin is tuple:
        return _tuple_decoder(get_args(expected))
    if expected in _RECORDS:
        return _record_decoder(expected)
    return _date if expected is datetime else _plain_decoder(expected)


def _union_decoder(kinds):
    candidates = tuple((_json_type(kind), _decoder(kind)) for kind in kinds)

    def decode(value):
        found = type(value)
        for kind, read in candidates:
            if kind is None or kind is found:
                try:
                    return read(value)
                except ValueError:
                    continue
        raise ValueError("union_de_reprise_incorrecte")

    return decode


def _tuple_decoder(kinds):
    if kinds[1:] == (Ellipsis,):
        item = _decoder(kinds[0])

        def decode_all(value):
            require(type(value) is list)
            return _shared_tuple([item(entry) for entry in value])

        return decode_all
    items = tuple(_decoder(kind) for kind in kinds)

    def decode_each(value):
        require(type(value) is list and len(value) == len(items))
        return _shared_tuple([read(entry) for read, entry in zip(items, value)])

    return decode_each


def _plain_decoder(expected):
    def decode_enum(value):
        require(type(value) is str)
        return expected(value)

    def decode_shared(value):
        require(type(value) is expected)
        return _shared((expected, value), lambda: value)

    def decode_constant(value):  # Vrai, faux ou rien. Tout autre type est refusé.
        require(expected in (bool, type(None)) and type(value) is expected)
        return value

    if expected in _ENUMS:
        return decode_enum
    return decode_shared if expected in (str, int) else decode_constant


def read_value(expected, value):
    return _decoder(expected)(value)


def dumps(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=encode_record)
