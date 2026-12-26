"""Format JSON fermé du point de reprise SQLite, pas une API joueur."""

from collections import OrderedDict
from dataclasses import dataclass, fields, replace
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
import json
from threading import Lock, local
from typing import Optional, Union, get_args, get_origin, get_type_hints
import zlib

from ._black_hole_turn import BlackHolePassage
from .coloniser import (
    Action, BombLedger, ConvertCargo, PopulationCargo, RobotCargo, CombatPlayer, CombatResearchPlayer, Converts,
    Draw, DrawKey, Event, Fleet, MiningWorld, NamedWorld, ObservationResearchPlayer, BlackHoleOutcome,
    FrozenOrdersWithNames, MpLoadOutcome, Order, Outcome, PhaseFrame, Player, PlunderedMiningWorld,
    PlunderedNamedWorld, PlunderedWorld, Profile, NamedMiningWorld, PlunderedNamedMiningWorld, ResearchPlayer,
    Resolution, RouteOrder, Score, Snapshot, World, WorldNameOrder, ali_intelligence_supported,
    complete_supported, frozen_names_supported, order_shape, published_names_supported, treasure_load_conflicts,
    treasure_transfer_supported, treasure_unload_available, treasure_unload_conflicts, treasure_unload_supported,
    treasure_web_supported,
)
from .espionage import OwnStatistics, PublishedSurvey, Survey, SurveyEntry
from .report_mentions import FleetTrail
from .knowledge import (
    BombDetailedFleet, BombedWorldIntel, BombTotalFleet, OwnBombFleet, OwnConvertFleet, OwnMixedFleet, OwnPopulationFleet,
    OwnLoadedBombFleet, OwnRobotFleet,
    DetailedFleet, Knowledge, OwnBlackHoleOutcome, OwnFleet, OwnMpLoadOutcome, OwnOutcome, OwnPosturedFleet, OwnScore,
    OwnUnforeseenOutcome, TotalFleet,
)
from .knowledge import (
    ActiveIndustryMineDetails, BlackHoleIntel, IndustryMineDetails, IndustryWorldDetails, KnownMilitaryTechnology,
    ActiveMevaMineDetails, ConvertedActiveIndustryMineDetails, ConvertedIndustryMineDetails,
    ConvertedIndustryWorldDetails, ConvertedMiningWorldDetails,
    ConvertedWorldDetails, MevaWorldDetails, MiningWorldDetails, OwnTreasure,
    RobotIndustryMineDetails, RobotActiveIndustryMineDetails, RobotIndustryWorldDetails, RobotMiningWorldDetails, RobotWorldDetails,
    treasure_order_available,
    NamedWorldIntel, PlunderedBombedWorldIntel, PlunderedNamedWorldIntel, PlunderedWorldIntel, WorldDetails, WorldIntel,
)
from ._jihad_turn import Jihad, JihadLedger, WorldRecord
from .knowledge import JihadIntel
from .publication import GamePublication, PublishedReport, PublishedTreasureReport, _ResolvedTurn
from .exploration import ExplorationLedger, ExplorerLedgerEntry, MevaLedger, MevaMinesLedger, StartPotential
from .published_names import NamesFreeze, PublishedNames
from .turns import AcceptedSubmission, Authorization, BatchRef, GameTurns, Mode, Receipt, Role
from .turns import _close, _label, _utc
from .turn_random import SEED_VERSION, joint_seed_value, valid_seed
from .treasure_inventory import OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation
from .treasure_scores import SpecialTreasure


VERSION = 1
DRAW_VERSION = "tirage-injecte/1"


@dataclass(frozen=True)
class PlannedDraw:
    key: DrawKey
    bound: int
    value: int


@dataclass(frozen=True)
class DrawPlan:
    reference: BatchRef
    version: str
    entries: tuple[PlannedDraw, ...]

    def draw(self, key: DrawKey, bound: int) -> int:
        for entry in self.entries:
            if entry.key == key:
                if entry.bound != bound:
                    raise ValueError("borne_de_tirage_incompatible")
                return entry.value
        raise KeyError(key)


@dataclass(frozen=True)
class SeedPlan:
    reference: BatchRef
    version: str
    seed: str

    def draw(self, key: DrawKey, bound: int) -> int:
        if not _valid_key(key, self.reference):
            raise KeyError(key)
        return joint_seed_value(self.seed, self.reference.digest, key, bound)


RandomPlan = Union[DrawPlan, SeedPlan]


@dataclass(frozen=True)
class _Freeze:
    reference: BatchRef
    onr: tuple[str, ...]
    closed_at: datetime
    name_binding: Optional[NamesFreeze] = None


@dataclass(frozen=True)
class _TurnState:
    initial: Snapshot
    deadline: datetime
    cutoff_observed_at: Optional[datetime]
    submissions: tuple[AcceptedSubmission, ...]
    freeze: Optional[_Freeze]
    authorization: Optional[Authorization]
    plan: Optional[RandomPlan]
    result: Optional[Resolution]
    reports: tuple[Union[PublishedReport, PublishedTreasureReport], ...]


@dataclass(frozen=True)
class _Checkpoint:
    members: tuple[tuple[str, str], ...]
    mode: Mode
    administrators: tuple[str, ...]
    referee: Optional[str]
    initial_reports: tuple[Union[PublishedReport, PublishedTreasureReport], ...]
    turns: tuple[_TurnState, ...]


# Aucun nom de module/classe ne vient des données. Les annotations de ce
# sous-ensemble fermé (pas celles du fichier) définissent les types JSON.
_RECORDS = frozenset((
    _Checkpoint, _TurnState, _Freeze, Snapshot, Profile, Player, CombatPlayer, ResearchPlayer, CombatResearchPlayer,
    ObservationResearchPlayer, World, MiningWorld, NamedWorld, PlunderedWorld, PlunderedMiningWorld, PlunderedNamedWorld, Fleet,
    NamedMiningWorld, PlunderedNamedMiningWorld,
    AcceptedSubmission, Receipt, BatchRef, Authorization, Order, RouteOrder, WorldNameOrder, DrawPlan, PlannedDraw, SeedPlan,
    Resolution, PhaseFrame, Outcome, BlackHoleOutcome, BlackHolePassage, MpLoadOutcome, Event, Draw, Score,
    PublishedReport, PublishedTreasureReport, OwnTreasure,
    PublishedNames, NamesFreeze, KnownMilitaryTechnology, OrdinaryTreasure, SpecialTreasurePiece,
    Knowledge, ExplorationLedger, MevaLedger, MevaMinesLedger, ExplorerLedgerEntry, StartPotential,
    WorldIntel, BlackHoleIntel, NamedWorldIntel, PlunderedWorldIntel, PlunderedNamedWorldIntel,
    PlunderedBombedWorldIntel,
    WorldDetails, MiningWorldDetails, IndustryWorldDetails, MevaWorldDetails,
    IndustryMineDetails, ActiveIndustryMineDetails, ActiveMevaMineDetails, ConvertedWorldDetails, Converts,
    ConvertedMiningWorldDetails, ConvertedIndustryWorldDetails, ConvertedIndustryMineDetails, ConvertedActiveIndustryMineDetails,
    RobotWorldDetails, RobotMiningWorldDetails, RobotIndustryWorldDetails, RobotIndustryMineDetails,
    RobotActiveIndustryMineDetails,
    OwnFleet, OwnPosturedFleet, DetailedFleet, TotalFleet, OwnOutcome, OwnBlackHoleOutcome, OwnMpLoadOutcome, OwnUnforeseenOutcome, OwnScore,
    JihadLedger, Jihad, WorldRecord, JihadIntel,
    BombLedger, OwnBombFleet, BombDetailedFleet, BombTotalFleet, BombedWorldIntel,
    PopulationCargo, OwnPopulationFleet, ConvertCargo, OwnConvertFleet, RobotCargo, OwnRobotFleet,
    OwnMixedFleet, OwnLoadedBombFleet,
    OwnStatistics, Survey, SurveyEntry, PublishedSurvey, FleetTrail,
))
_ENUMS = frozenset((Action, Mode, Role, TreasureLocation, SpecialTreasure))


def _require(condition):
    if not condition:
        raise ValueError("point_de_reprise_incoherent")


def _unique_fields(pairs):
    pairs = list(pairs)
    obj = dict(pairs)
    _require(len(obj) == len(pairs))
    return obj


def _encode_extra(value):
    cls = type(value)
    if cls is datetime:
        return _utc(value).isoformat()
    if cls in _RECORDS:
        record = {attr.name: getattr(value, attr.name) for attr in fields(cls)}
        if cls in (PublishedReport, PublishedTreasureReport):
            if value.known_names is None:
                record.pop("known_names")
            if not value.known_military:
                record.pop("known_military")
            if value.jihad is None:
                record.pop("jihad")  # Lot M7 : empreinte inchangée sans Jihad publié.
            for name in ("statistics", "surveys", "trails"):
                if not record[name]:
                    record.pop(name)
        if cls is _Freeze and value.name_binding is None:
            record.pop("name_binding")
        if cls is BlackHolePassage and not value.people_lost:
            record.pop("people_lost")
        if cls is Resolution and not value.surveys:
            record.pop("surveys")
        if cls in (Snapshot, Resolution):
            for name in _LEDGERS:
                if record[name] is None:
                    record.pop(name)
        return record
    raise TypeError("type_de_reprise_non_autorise")


@lru_cache(maxsize=None)
def _annotations(cls):
    hints = get_type_hints(cls)
    return {field.name: hints[field.name] for field in fields(cls)}


# Rubriques qu'un ancien fichier ou un autre profil peut omettre : (omissibles, interdites à `null` si présentes).
_LEDGERS = frozenset(("plunder_grants", "mp_loading_grants", "treasures", "exploration", "converts", "jihad", "robots",
                      "bombs", "population_cargo", "population_loading_grants", "population_unloading_grants",
                      "convert_cargo", "robot_cargo", "alliance_grants"))
_REPORT_EXTRAS = (frozenset(("known_names", "known_military", "jihad", "statistics", "surveys", "trails")),
                  frozenset(("jihad", "statistics")))
_OMISSIBLE = {BlackHolePassage: (frozenset(("people_lost",)), frozenset()), PublishedReport: _REPORT_EXTRAS, PublishedTreasureReport: _REPORT_EXTRAS,
              _Freeze: (frozenset(("name_binding",)),) * 2, Snapshot: (_LEDGERS,) * 2, Resolution: (_LEDGERS | {"surveys"}, _LEDGERS)}


_reading = local()  # `values` : les valeurs du tour en cours de lecture, propres au fil d'exécution.


def _shared(key, build):
    """NBL-D432 : une seule valeur en mémoire pour toutes ses copies exactes dans un même tour.

    Un tour garde une vingtaine d'étapes du même univers, presque pareilles. `key` désigne les parties par identité, jamais par
    égalité (`True == 1`) : toute partie est elle-même rangée ici ou permanente, donc une identité ne resservira pas.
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
        _require(type(value) is dict)
        keys = value.keys()
        if keys != names:
            _require(keys <= names and names - keys <= omissible)
        for name in never_null:
            _require(value.get(name, 0) is not None)
        parts = {name: kinds[name](value[name]) for name in names if name in keys}
        return _shared((cls, tuple(parts) if len(parts) != len(names) else None, *map(id, parts.values())), lambda: cls(**parts))

    return decode


def _date(value):
    _require(type(value) is str)
    date = _utc(datetime.fromisoformat(value))
    _require(date.isoformat() == value)
    return _shared((datetime, value), lambda: date)


def _json_type(expected):
    """Seul type JSON que `expected` admet, pour écarter vite les mauvais candidats d'une union ; `None` si plusieurs."""
    if get_origin(expected) is tuple:
        return list
    if expected in _RECORDS:
        return dict
    if expected is datetime or expected in _ENUMS:
        return str
    return expected if expected in (str, int, bool, type(None)) else None


@lru_cache(maxsize=None)
def _decoder(expected):
    """Fonction de lecture d'une annotation, préparée une fois : un point de reprise contient des millions de valeurs."""
    origin, args = get_origin(expected), get_args(expected)
    if origin is Union:
        candidates = tuple((_json_type(kind), _decoder(kind)) for kind in args)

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
    if origin is tuple and len(args) == 2 and args[1] is Ellipsis:
        item = _decoder(args[0])

        def decode(value):
            _require(type(value) is list)
            return _shared_tuple([item(entry) for entry in value])
        return decode
    if origin is tuple:
        items = tuple(_decoder(kind) for kind in args)

        def decode(value):
            _require(type(value) is list and len(value) == len(items))
            return _shared_tuple([read(entry) for read, entry in zip(items, value)])
        return decode
    if expected in _RECORDS:
        return _record_decoder(expected)
    if expected is datetime:
        return _date
    if expected in _ENUMS:
        def decode(value):
            _require(type(value) is str)
            return expected(value)
        return decode
    known = expected in (str, int, bool, type(None))
    if expected in (str, int):
        def decode(value):
            _require(type(value) is expected)
            return _shared((expected, value), lambda: value)
        return decode

    def decode(value):
        _require(known and type(value) is expected)
        return value
    return decode


def _decode(expected, value):
    return _decoder(expected)(value)


def _reports_in_order(reports):
    return tuple(reports[player] for player in sorted(reports))


_TURNS = ',"turns":['  # Les clés sont triées : les tours ferment le point de reprise.
_KNOWN_GAMES = 4  # Parties gardées en lecture partielle : une grande partie avancée pèse plus de cent mégaoctets.
# Texte avant les tours, propre à chaque partie → rang → (taille et empreinte du texte exact, texte compressé, valeur immuable) lus en dernier.
_known_games: "OrderedDict[str, dict[int, tuple[tuple[int, bytes], bytes, _TurnState]]]" = OrderedDict()
_known_lock = Lock()


def _packed(text: str) -> bytes:
    """Le texte d'un tour se compresse environ quinze fois : gardé tel quel, il pesait plus que la partie (NBL-D432)."""
    return zlib.compress(text.encode("utf-8", "surrogatepass"), 1)


def _mark(text: str) -> tuple[int, bytes]:
    """Reconnaît un texte sans le garder ni le décompresser (NBL-D433)."""
    return len(text), sha256(text.encode("utf-8", "surrogatepass")).digest()


def _unpacked(packed: bytes) -> str:
    return zlib.decompress(packed).decode("utf-8", "surrogatepass")


def _known_turns(game: str) -> dict[int, tuple[tuple[int, bytes], bytes, _TurnState]]:
    with _known_lock:
        turns = _known_games.setdefault(game, {})
        _known_games.move_to_end(game)
        while len(_known_games) > _KNOWN_GAMES:
            _known_games.popitem(last=False)
        return turns


def _dumps(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=_encode_extra)


def _same_turn(one: _TurnState, other: _TurnState) -> bool:
    """Mêmes objets immuables, pas seulement égaux : le texte déjà connu est alors exactement celui à écrire."""
    return (all(getattr(one, name) is getattr(other, name) for name in ("initial", "authorization", "plan", "result"))
            and (one.deadline, one.cutoff_observed_at, one.freeze) == (other.deadline, other.cutoff_observed_at, other.freeze)
            and all(len(mine) == len(known) and all(a is b for a, b in zip(mine, known))
                    for mine, known in ((one.submissions, other.submissions), (one.reports, other.reports))))


def capture(app: GameTurns, plans: dict[int, RandomPlan]) -> str:
    publication = app._publication
    initial = next(iter(publication._published.values()))
    timeline = []
    for number, turn in sorted(app._turns.items()):
        batch = turn.batch
        binding = (batch.engine_batch.name_binding
                   if batch is not None and isinstance(batch.engine_batch, FrozenOrdersWithNames) else None)
        freeze = None if batch is None else _Freeze(batch.reference, batch.onr, batch.closed_at, binding)
        result = publication._resolved[number].result if number in publication._resolved else None
        submissions = tuple(turn.submissions[key] for key in sorted(turn.submissions))
        timeline.append(_TurnState(
            turn.initial, turn.deadline, turn.cutoff_observed_at, submissions, freeze,
            turn.authorization, plans.get(number), result,
            _reports_in_order(publication._published.get(number, {})),
        ))
    shell = _dumps(_Checkpoint(tuple(sorted(app._members.items())), app._mode,
                               tuple(sorted(app._administrators)), app._referee, _reports_in_order(initial), ()))
    texts, kept = [shell[:-2]], _known_turns(shell[:-2])
    for rank, turn in enumerate(timeline):
        _, packed, known = kept.get(rank, (None, b"", None))
        if rank:
            texts.append(",")
        texts.append(_unpacked(packed) if known is not None and _same_turn(turn, known) else _dumps(turn))
    texts.append("]}")
    return "".join(texts)  # Une seule copie.


def _valid_key(key, reference: BatchRef) -> bool:
    return (type(key) is tuple and len(key) == 6
            and key[:2] == (reference.game, reference.turn)
            and _label(key[0]) and type(key[1]) is int
            and all(_label(part) for part in key[2:5])
            and type(key[5]) is int and key[5] >= 0)


def valid_plan(plan: RandomPlan, reference: BatchRef) -> bool:
    if type(plan) is SeedPlan:
        return plan.reference == reference and plan.version == SEED_VERSION and valid_seed(plan.seed)
    if plan.reference != reference or plan.version != DRAW_VERSION:
        return False
    keys = set()
    for entry in plan.entries:
        key = entry.key
        if not (_valid_key(key, reference)
                and type(entry.bound) is int and type(entry.value) is int
                and 0 <= entry.value < entry.bound and key not in keys):
            return False
        keys.add(key)
    return plan.entries == tuple(sorted(plan.entries, key=lambda entry: entry.key))


def _restore_submissions(app, turn, record):
    number = turn.initial.turn
    for entry in record.submissions:
        receipt = entry.receipt
        _require(entry.player in app._players and entry.player not in turn.submissions)
        _require(receipt.turn == number and receipt.revision >= 1
                 and receipt.registered_at < turn.deadline and receipt.order_count == len(entry.orders))
        _require(all(order.player == entry.player and order_shape(order) for order in entry.orders)
                 and len({order.id for order in entry.orders}) == len(entry.orders))
        if treasure_web_supported(turn.initial.profile):
            orders = tuple(o for o in entry.orders if o.action in (Action.LOAD_TREASURE, Action.UNLOAD_TREASURE))
            report = app._publication._published[number - 1][entry.player]
            _require(not treasure_unload_conflicts(orders)
                     and (complete_supported(turn.initial.profile) or not treasure_load_conflicts(orders))  # NBL-D482.
                     and all(treasure_order_available(report, order) for order in orders))
        elif treasure_unload_supported(turn.initial.profile):
            _require(not treasure_unload_conflicts(entry.orders)
                     and all(treasure_unload_available(turn.initial, entry.player, order.subject)
                             for order in entry.orders if order.action is Action.UNLOAD_TREASURE))
        if treasure_transfer_supported(turn.initial.profile) and not treasure_web_supported(turn.initial.profile):
            _require(not treasure_load_conflicts(entry.orders))
            loads = tuple(order for order in entry.orders if order.action is Action.LOAD_TREASURE)
            if loads:
                report = app._publication._published.get(number - 1, {}).get(entry.player)
                _require(report is not None)
                destinations = {f.id for f in (*report.knowledge.own_fleets, *report.foreign_fleets)}
                _require(all(order.target in destinations for order in loads))
        turn.submissions[entry.player] = entry


def _restore_turn(app, plans, record):
    initial, cutoff = record.initial, record.cutoff_observed_at
    number = initial.turn
    _require(number not in app._turns)
    app.open(initial, record.deadline)
    turn = app._turns[number]
    _require(cutoff is None or cutoff >= record.deadline)
    turn.cutoff_observed_at = cutoff
    _restore_submissions(app, turn, record)

    freeze, grant, plan, result = record.freeze, record.authorization, record.plan, record.result
    if freeze is None:
        _require(grant is None and plan is None and result is None and not record.reports)
        return
    _require(cutoff is not None and freeze.closed_at >= cutoff)
    source = app._publication._previous_names_at(initial) if frozen_names_supported(initial.profile) else None
    batch = _close(turn, app._players, app._mode, freeze.closed_at, prior_names=source)
    binding = batch.engine_batch.name_binding if isinstance(batch.engine_batch, FrozenOrdersWithNames) else None
    _require(freeze.name_binding == binding)
    _require((batch.reference, batch.onr) == (freeze.reference, freeze.onr))
    turn.batch = batch
    if grant is not None:
        _require(grant.reference == batch.reference and grant.role is batch.required_role
                 and _label(grant.actor) and _label(grant.reason) and app._may_authorize(grant.actor, grant.role))
        turn.authorization = grant
    if plan is not None:
        _require(valid_plan(plan, batch.reference))
        plans[number] = plan
    if result is None:
        _require(not record.reports)
        return
    _require(plan is not None and (batch.required_role is None or grant is not None))
    _require((result.game, result.turn, result.revision, result.profile) ==
             (initial.game, number, initial.revision, initial.profile)
             and tuple(sorted(player.id for player in result.players)) == app._players)
    # NBL-D340 : l'empreinte du fichier (`durable._digest`) atteste le contenu. La reprise ne recalcule aucune règle du
    # jeu ; la vérification par rejeu (NBL-D329) refait la partie à la demande.
    _require(len({draw.key for draw in result.draws}) == len(result.draws))
    for draw in result.draws:
        _require(draw.version == DRAW_VERSION)
        try:
            value = plan.draw(draw.key, draw.bound)
        except (KeyError, ValueError) as exc:
            raise ValueError("point_de_reprise_incoherent") from exc
        _require(value == draw.value)
    app._publication._resolved[number] = _ResolvedTurn(
        initial, batch.engine_batch, result, batch.local_order_ids,
    )
    if record.reports:
        _require(all((r.known_names is not None) == published_names_supported(initial.profile)
                     for r in record.reports))
        _require(ali_intelligence_supported(initial.profile) or not any(r.known_military for r in record.reports))
        _require(all((type(r) is PublishedTreasureReport) == treasure_web_supported(initial.profile)
                     for r in record.reports))
        published = GamePublication(app._members, record.reports)
        _require(published._game == initial.game and number in published._published)
        app._publication._published[number] = published._published[number]


_JSON = json.JSONDecoder(object_pairs_hook=_unique_fields)


def _read_checkpoint(payload: str) -> _Checkpoint:
    """NBL-D403 : relit le point de reprise en gardant la lecture des tours dont le texte n'a pas changé d'un caractère.

    Un tour joué ne change plus, or chaque dépôt et chaque étape relisent toute la partie. La comparaison porte sur le texte
    entier : la moindre différence fait relire le tour, avec tous ses contrôles.
    """
    border = payload.find(_TURNS)  # Sans copier la suite, presque tout le texte.
    if border < 0 or payload.startswith("]}", border + len(_TURNS)) and len(payload) == border + len(_TURNS) + 2:
        return _decode(_Checkpoint, _JSON.decode(payload))
    head = payload[:border]
    shell = _decode(_Checkpoint, _JSON.decode(head + _TURNS + "]}"))
    kept = _known_turns(head + _TURNS)
    turns, position = [], len(head) + len(_TURNS)
    while True:
        rank = len(turns)
        mark, _, turn = kept.get(rank, ((0, b""), b"", None))
        end = position + mark[0]
        if not (mark[0] and payload.startswith((",", "]"), end) and _mark(payload[position:end]) == mark):
            value, end = _JSON.raw_decode(payload, position)
            _reading.values = {}
            try:
                turn = _decode(_TurnState, value)
            finally:
                _reading.values = None
            text = payload[position:end]
            kept[rank] = _mark(text), _packed(text), turn
        turns.append(turn)
        if payload.startswith("]}", end) and end + 2 == len(payload):
            break
        _require(payload.startswith(",", end))
        position = end + 1
    for rank in [rank for rank in tuple(kept) if rank >= len(turns)]:
        kept.pop(rank, None)
    return replace(shell, turns=tuple(turns))


def restore(payload: str, clock) -> tuple[GameTurns, dict[int, RandomPlan]]:
    state = _read_checkpoint(payload)
    members = dict(state.members)
    _require(len(members) == len(state.members))
    app = GameTurns(members, state.initial_reports, clock=clock, mode=state.mode,
                    administrators=state.administrators, referee=state.referee)
    plans: dict[int, RandomPlan] = {}
    for turn in state.turns:
        _restore_turn(app, plans, turn)
    return app, plans
