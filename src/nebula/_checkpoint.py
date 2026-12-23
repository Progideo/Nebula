"""Format JSON fermé du point de reprise SQLite, pas une API joueur."""

from collections import Counter, defaultdict
from dataclasses import dataclass, fields, replace
from datetime import datetime
from functools import lru_cache
import json
from typing import Optional, Union, get_args, get_origin, get_type_hints

from ._black_hole_turn import BlackHolePassage
from .coloniser import (
    Action, BombLedger, complete_supported, ConvertCargo, InvalidTurn, PopulationCargo, RobotCargo, check_convert_cargo, check_robot_cargo, UnsupportedScenario, check_population_cargo, CombatPlayer, CombatResearchPlayer, Converts, Draw, DrawKey, Event, Fleet, MiningWorld, NamedWorld, ObservationResearchPlayer,
    BlackHoleOutcome, FrozenOrdersWithNames, MpLoadOutcome, Order, Outcome,
    PhaseFrame, Player, PlunderedMiningWorld, PlunderedNamedWorld, PlunderedWorld, Profile, NamedMiningWorld,
    PlunderedNamedMiningWorld,
    ResearchPlayer, Resolution, RouteOrder, Score, Snapshot, World, WorldNameOrder,
    MARTYR_POINTS, _split_cargo_loss, ali_intelligence_supported, check_bombs, check_converts, check_robots, robotron_attack_supported, robotron_combat_supported, crossed_routes_supported, fleet_ambush_supported, robot_attack_clash, robotron_bomb_supported, robotron_emigration_supported, explorer_meva_mines_supported, explorer_meva_supported, frozen_names_supported, mp_load_report_supported, order_shape, published_names_supported,
    plan_treasure_loads, treasure_load_conflicts, treasure_transfer_supported,
    treasure_unload_available, treasure_unload_conflicts, treasure_unload_supported, treasure_web_supported,
    valid_mp_loading_grants, valid_plunder_grants, ALLIANCE_DECLARATIONS, alliances_supported, valid_alliance_grants,
    POPULATION_DECLARATIONS, population_capture_supported, population_rights_supported, valid_population_grants,
    POPULATION_LOADS, POPULATION_UNLOADS,
    WORLD_FIRE_ACTIONS, world_fire_martyrs_supported, world_fire_supported,
    CATALOGUE, HIDDEN_BUDGET_REFUSAL, _blockade_rules, blockade_supported, budget_refusals, capture_supported,
    hidden_budget_supported, opening_budgets, production_claims, weight_one_budget,
    COMBAT_ACTIONS, duel_supported,
)
from . import coloniser as _engine
from . import destruction_scores as _bareme
from . import treasure_inventory as _treasures
from ._combat_turn import IDLE_SHOOTER, IDLE_TARGET
from ._blockade_turn import BlockadeWindow
from .industry_blockade import BlockadeOutsideSlice
from ._ambush_turn import AmbushOutsideSlice, plan_fleet_ambushes, plan_shield_ambushes, route_trail
from ._route_turn import transit_outside_slice
from ._jihad_turn import jihad_targets
from ._world_fire_turn import emptied_worlds, plan_world_fire, world_fire_events
from .knowledge import (
    BombDetailedFleet, BombedWorldIntel, BombTotalFleet, OwnBombFleet, OwnConvertFleet, OwnPopulationFleet, OwnRobotFleet,
    DetailedFleet, Knowledge, OwnBlackHoleOutcome, OwnFleet, OwnMpLoadOutcome, OwnOutcome, OwnPosturedFleet, OwnScore,
    TotalFleet,
)
from .knowledge import (
    ActiveIndustryMineDetails, BlackHoleIntel, IndustryMineDetails, IndustryWorldDetails, KnownMilitaryTechnology,
    ActiveMevaMineDetails, ConvertedActiveIndustryMineDetails, ConvertedIndustryMineDetails,
    ConvertedIndustryWorldDetails, ConvertedMiningWorldDetails,
    ConvertedWorldDetails, MevaWorldDetails, MiningWorldDetails, OwnTreasure,
    RobotIndustryMineDetails, RobotIndustryWorldDetails, RobotMiningWorldDetails, RobotWorldDetails,
    treasure_order_available,
    NamedWorldIntel, PlunderedBombedWorldIntel, PlunderedNamedWorldIntel, PlunderedWorldIntel, WorldDetails, WorldIntel,
)
from ._jihad_turn import Jihad, JihadLedger, JihadLedgerError, WorldRecord, check_jihad_ledger
from .knowledge import JihadIntel
from .publication import GamePublication, PublishedReport, PublishedTreasureReport, _ResolvedTurn, treasure_report_matches
from .exploration import ExplorationLedger, ExplorerLedgerEntry, MevaLedger, MevaMinesLedger, StartPotential, check_ledger
from .published_names import NamesFreeze, PublishedNames
from .turns import AcceptedSubmission, Authorization, BatchRef, GameTurns, Mode, Receipt, Role
from .turns import _close, _label, _utc
from .turn_random import SEED_VERSION, joint_seed_value, valid_seed
from .treasure_inventory import (
    OrdinaryTreasure, SpecialTreasurePiece, TreasureLocation, same_treasure_catalogue,
)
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
    OwnFleet, OwnPosturedFleet, DetailedFleet, TotalFleet, OwnOutcome, OwnBlackHoleOutcome, OwnMpLoadOutcome, OwnScore,
    JihadLedger, Jihad, WorldRecord, JihadIntel,
    BombLedger, OwnBombFleet, BombDetailedFleet, BombTotalFleet, BombedWorldIntel,
    PopulationCargo, OwnPopulationFleet, ConvertCargo, OwnConvertFleet, RobotCargo, OwnRobotFleet,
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
        if cls is _Freeze and value.name_binding is None:
            record.pop("name_binding")
        if cls in (Snapshot, Resolution):
            for name in ("plunder_grants", "mp_loading_grants", "treasures", "exploration", "converts", "jihad", "robots",
                         "bombs", "population_cargo", "population_loading_grants",
                         "population_unloading_grants", "convert_cargo", "robot_cargo", "alliance_grants"):
                if record[name] is None:
                    record.pop(name)
        return record
    raise TypeError("type_de_reprise_non_autorise")


@lru_cache(maxsize=None)
def _annotations(cls):
    hints = get_type_hints(cls)
    return {field.name: hints[field.name] for field in fields(cls)}


def _decode(expected, value):
    origin, args = get_origin(expected), get_args(expected)
    if origin is Union:
        for candidate in args:
            try:
                return _decode(candidate, value)
            except ValueError:
                continue
        raise ValueError("union_de_reprise_incorrecte")
    if origin is tuple:
        _require(type(value) is list)
        if len(args) == 2 and args[1] is Ellipsis:
            return tuple(_decode(args[0], item) for item in value)
        _require(len(value) == len(args))
        return tuple(_decode(kind, item) for kind, item in zip(args, value))
    if expected in _ENUMS:
        _require(type(value) is str)
        return expected(value)
    if expected is datetime:
        _require(type(value) is str)
        date = _utc(datetime.fromisoformat(value))
        _require(date.isoformat() == value)
        return date
    if expected in _RECORDS:
        definition = _annotations(expected)
        if expected in (PublishedReport, PublishedTreasureReport) and type(value) is dict:
            for key in ("known_names", "known_military", "jihad"):
                if key not in value:
                    definition = {name: kind for name, kind in definition.items() if name != key}
            _require(value.get("jihad", 0) is not None)
        if expected is _Freeze and type(value) is dict:
            if "name_binding" not in value:
                definition = {name: kind for name, kind in definition.items() if name != "name_binding"}
            else:
                _require(value["name_binding"] is not None)
        if expected in (Snapshot, Resolution) and type(value) is dict:
            for key in ("plunder_grants", "mp_loading_grants", "treasures", "exploration", "converts", "jihad", "robots",
                         "bombs", "population_cargo", "population_loading_grants",
                         "population_unloading_grants", "convert_cargo", "robot_cargo", "alliance_grants"):
                if key not in value:
                    definition = {name: kind for name, kind in definition.items() if name != key}
                else:
                    _require(value[key] is not None)
        _require(type(value) is dict and value.keys() == definition.keys())
        return expected(**{name: _decode(kind, value[name]) for name, kind in definition.items()})
    _require(expected in (str, int, bool, type(None)) and type(value) is expected)
    return value


def _reports_in_order(reports):
    return tuple(reports[player] for player in sorted(reports))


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
    checkpoint = _Checkpoint(tuple(sorted(app._members.items())), app._mode,
                             tuple(sorted(app._administrators)), app._referee,
                             _reports_in_order(initial), tuple(timeline))
    return json.dumps(checkpoint, sort_keys=True, separators=(",", ":"), default=_encode_extra)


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
            _require(not treasure_unload_conflicts(orders) and not treasure_load_conflicts(orders)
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


def _valid_result_treasures(initial, orders, result):
    if not treasure_unload_supported(initial.profile):
        return result.treasures == initial.treasures
    if not same_treasure_catalogue(initial.treasures, result.treasures):
        return False
    expected = {item.id: item for item in initial.treasures}
    orbits = {fleet.id: fleet.world for fleet in initial.fleets}
    actual = {outcome.id: outcome for outcome in result.outcomes}
    moved = set()
    for order in orders:
        if order.action is not Action.UNLOAD_TREASURE:
            continue
        outcome = actual.get(order.id)
        if (outcome is None or not outcome.applied or outcome.reason is not None or outcome.phase != "10"
                or outcome.player != order.player):
            return False
        if order.subject in moved or not treasure_unload_available(initial, order.player, order.subject):
            return False
        item = expected[order.subject]
        expected[order.subject] = replace(item, location=TreasureLocation.WORLD, holder=orbits[item.holder])
        moved.add(order.subject)
    if treasure_transfer_supported(initial.profile) and any(order.action is Action.LOAD_TREASURE for order in orders):
        phase = tuple(frame for frame in result.phases if frame.phase == "11")
        if len(phase) != 1 or len(actual) != len(result.outcomes):
            return False
        worlds = {w.id: w for w in phase[0].worlds}
        fleets = {f.id: f for f in phase[0].fleets}
        if len(worlds) != len(phase[0].worlds) or len(fleets) != len(phase[0].fleets):
            return False
        loads = plan_treasure_loads(tuple(expected.values()), worlds, fleets, orders)
        for order, loaded in loads:
            outcome = actual.get(order.id)
            reason = "tresor_a_charger_indisponible" if loaded is None else None
            if (outcome is None or outcome.phase != "12" or outcome.player != order.player
                    or outcome.applied != (loaded is not None) or outcome.reason != reason):
                return False
            if loaded is not None:
                expected[loaded.id] = loaded
    return result.treasures == tuple(expected.values())


def _valid_cargo_martyrs(result) -> bool:
    """Lot Q, bloc B (Q12, NBL-D232) : martyrs en cargaison bornés par le bas, exacts pour un tir isolé.

    Comme `cargo_casualties` de la résolution (NBL-D134) : les convertis d'une flotte tués par un tireur sont des
    martyrs de sa Foi, sauf si le tireur est le propriétaire de la flotte ou la cible de son Jihad. Pour chaque flotte
    qui perd des convertis (`perte_c_combat`) :
    - la perte d'un tir isolé porte la flotte tireuse ; son auteur est celui de `populations_detruites_en_cargaison`
      de cette flotte sur la cible. Sans perte d'un tir concentré, les martyrs de chaque auteur sont exactement ses
      convertis tués s'il fait des martyrs, aucun sinon ;
    - avec un tir concentré (perte sans flotte tireuse), les martyrs d'un auteur sont au plus sa part publiée
      (`populations_detruites_en_cargaison`), au moins ceux de ses tirs isolés, et leur somme au moins les convertis
      perdus moins les parts des auteurs qui ne font pas de martyrs (borne basse) ; aucun pour ces auteurs.
    """
    aims = jihad_targets(result.jihad) if result.jihad else {}
    owners, lost, isolated, shares, martyrs = {}, Counter(), Counter(), defaultdict(Counter), defaultdict(Counter)
    authors = {}
    for e in result.events:
        if e.phase == "14" and e.kind == "populations_detruites_en_cargaison":
            if type(e.amount) is not int or e.amount < 1:
                return False
            shares[e.target][e.player] += e.amount
            authors.setdefault((e.subject, e.target), set()).add(e.player)
    for e in result.events:
        if e.kind == "perte_c_combat":
            owners[e.subject] = e.player
            lost[e.subject] += e.amount
            if e.target is not None:
                found = authors.get((e.target, e.subject), set())
                if len(found) != 1:
                    return False
                isolated[(e.subject, next(iter(found)))] += e.amount
        elif e.kind == "martyrs_en_cargaison":
            martyrs[e.subject][e.target] += e.amount
    for fleet in set(lost) | set(martyrs):
        victim = owners.get(fleet)
        if victim is None:
            return False

        def martyring(author):
            return author != victim and aims.get(victim) != author
        grouped = lost[fleet] - sum(n for (f, _), n in isolated.items() if f == fleet)
        if grouped < 0:
            return False
        players = set(shares[fleet]) | set(martyrs[fleet]) | {a for (f, a) in isolated if f == fleet}
        for author in players:
            got, alone = martyrs[fleet][author], isolated[(fleet, author)]
            if not martyring(author):
                if got:
                    return False
            elif not grouped and got != alone:
                return False
            elif got < alone or got > shares[fleet][author]:
                return False
        spared = sum(shares[fleet][a] for a in shares[fleet] if not martyring(a))
        if sum(martyrs[fleet].values()) < lost[fleet] - spared:
            return False
    return True


def _replayed_conversion(initial, result, present, slack, rest):
    """Lot Q, bloc B (Q11) : étape « Conversion » rejouée sur les convertis recalculés jusque-là.

    Rend les convertis par monde après l'étape, `None` si elle n'est pas rejouée (profil sans conversion, monde
    incertain), ou `False` si ses évènements publiés diffèrent du rejeu ou si un tirage manque."""
    if not _engine.missionary_conversion_supported(initial.profile) or any(slack.values()):
        return None
    labels = [frame.phase for frame in result.phases]
    if "14" not in labels:
        return False
    frame = result.phases[labels.index("14")]
    draws = {d.key: d for d in result.draws}

    def draw(key, bound):
        found = draws.get(key)
        if found is None or found.bound != bound:
            raise KeyError(key)
        return found.value
    converts, contested = {}, {}
    for ident, by_faith in present.items():
        left = Counter({faith: n for faith, n in by_faith.items() if n})
        if any(n < 0 for n in by_faith.values()):
            return False
        if len(left) > 1:
            contested[ident] = left
        elif left:
            converts[ident] = next(iter(left.items()))
    replay = []
    fleets = {f.id: f for f in frame.fleets}
    if _engine.complete_supported(initial.profile):
        # Lot S1 (NBL-D279) : dans `complet/1`, une bombe construite au poids 15, après le cadre « 14 » et avant la
        # conversion, a déjà pris 25 VC à sa flotte (`_build_bombs`).
        for e in result.events:
            if e.phase == "15" and e.kind == "construction_bombe" and e.subject in fleets:
                fleets[e.subject] = replace(fleets[e.subject], vc=fleets[e.subject].vc - _engine.BOMB_COST_VC)
    try:
        _engine._apply_conversion(initial, {w.id: w for w in frame.worlds}, fleets,
                                  {p.id: p for p in result.players}, converts, replay, draw, contested,
                                  # NBL-D335 : robotisation du poids 15, inchangée jusqu'au résultat.
                                  **({"robotized": frozenset(result.robots or ())}
                                     if _engine.complete_supported(initial.profile) else {}))
    except (KeyError, ValueError, InvalidTurn, UnsupportedScenario):
        return False
    if [e for e in rest if e.phase == "conversion"] != replay:
        return False
    out = defaultdict(Counter)
    for ident, (faith, count) in converts.items():
        out[ident][faith] += count
    return out


def _lost_converts(initial, result, orders, present) -> dict:
    """NBL-D334 (`complet/1`) : convertis partis vers un trou noir, `{monde de départ: (Foi, nombre)}`.

    `emigration_perdue` ne publie pas ses convertis : le partage des départs (`_emigration_splits`, fonction du moteur)
    est refait sur les émigrations appliquées du lot gelé, le cadre qui précède « 5 » et les convertis `present`.
    """
    labels = [frame.phase for frame in result.phases]
    worlds = {w.id: w for w in result.phases[labels.index("5") - 1].worlds}
    applied = {o.id for o in result.outcomes if getattr(o, "applied", False)}
    leaving = tuple(o for o in orders if o.action in _engine.EMIGRATIONS and o.id in applied)
    converts = {ident: next((f, n) for f, n in held.items() if n) for ident, held in present.items() if any(held.values())}
    splits = _engine._emigration_splits(leaving, worlds, converts)
    lost = Counter()
    for o in leaving:
        if worlds[o.target].kind == "trou_noir":
            lost[o.subject] += splits.get(o.id, (o.amount, 0))[1]
    return {ident: (converts[ident][0], n) for ident, n in lost.items() if n}


class _FaithWalk:
    """NBL-D334, NBL-D336 (`complet/1`) : convertis tués par des robots ou des bombes, rejoués pendant le parcours des
    évènements de `_valid_result_converts`.

    La population humaine de chaque monde est lue du cadre qui précède « 5 » ou « 14 », suivie des départs, des
    arrivées et des tirs publiés. À la fin de chaque étape (humains arrivés chez des robots, robots arrivés, attaques de
    robots, bombes), `faith_death_events` du moteur donne les morts et les martyrs attendus, monde par monde : les
    évènements publiés doivent être ceux-là, à leur place. Les convertis de `convertis_avant_tir` doivent être ceux du
    registre à ce moment.
    """
    KINDS = frozenset(f"{name}_{means}" for name in ("convertis_tues_par", "martyrs")
                      for means in _engine._FAITH_KILLS.values())

    def __init__(self, initial, result):
        self.result, self.aims = result, jihad_targets(result.jihad)
        self.labels = [frame.phase for frame in result.phases]
        self.robots = {"5": set(initial.robots or ()), "14": _robotized_before_fourteen(initial, result)}
        self.departures = Counter()
        for e in result.events:
            if e.phase == "5" and e.kind in ("emigration", "emigration_perdue", "emigration_robots"):
                self.departures[e.subject] += e.amount
        self.humans, self.kills, self.owed = {}, defaultdict(list), []
        self.droppers = defaultdict(list)

    def enter(self, phase):
        frame = self.result.phases[self.labels.index(phase) - 1]
        self.humans[phase] = Counter({w.id: w.population - (self.departures[w.id] if phase == "5" else 0)
                                      for w in frame.worlds if w.id not in self.robots[phase]})

    def settle(self, present):
        """Fin d'une étape : morts attendues après les tués relevés depuis la précédente."""
        for ident, found in self.kills.items():
            phase = found[0].phase
            if any(present[ident].values()):
                self.owed += _engine.faith_death_events(found, self.humans[phase][ident], present[ident],
                                                        self.droppers[ident], self.aims)
            self.humans[phase][ident] -= sum(e.amount for e in found)
        self.kills.clear()

    def step(self, e, present) -> bool:
        """Un évènement, avant sa lecture par le parcours ; faux si le journal s'écarte du rejeu."""
        if e.phase in ("5", "14") and e.phase not in self.humans:
            self.settle(present)
            self.enter(e.phase)
        if e.kind in self.KINDS:
            self.settle(present)
            return bool(self.owed) and e == self.owed.pop(0)
        if e.kind in _engine._FAITH_KILLS:
            # Un second groupe de tués sur le même monde est celui de l'étape suivante (humains, puis robots).
            if any(e.subject == k.subject and k.kind != "populations_tuees_par_bombe" for k in self.kills[e.subject]):
                self.settle(present)
            self.kills[e.subject].append(e)
        elif self.owed:
            return False
        elif e.phase not in ("5", "14"):
            self.settle(present)
        if e.kind == "largage_bombe":
            self.settle(present)
            self.droppers[e.target].append((e.subject, e.player))
        elif e.phase == "5" and e.kind in ("emigration", "dechargement_populations", "dechargement_convertis"):
            self.humans["5"][e.target] += e.amount
        elif e.phase == "14" and e.kind == "populations_tuees_par_tir":
            self.humans["14"][e.subject] -= e.amount
        elif e.kind == "convertis_avant_tir":
            return +present[e.subject] == Counter({e.player: e.amount})
        return not self.owed

    def finish(self, present) -> bool:
        self.settle(present)
        return not self.owed


def _valid_result_converts(initial, result, orders=()) -> bool:
    """Lot Q, bloc B (Q11, NBL-D230) : registre final des convertis recalculé depuis l'ouverture et les évènements.

    Les convertis de chaque monde, Foi par Foi, partent de l'instantané et suivent les évènements publiés, dans l'ordre
    de la résolution : surpopulation (`mortalite_convertis`), émigration (`emigration_convertis`, départ et arrivée),
    déchargement et chargement de convertis (`dechargement_convertis`, `chargement_convertis`, de la Foi de l'auteur),
    déconversion, conflit de Foi (`conflit_de_foi` : seuls restent les convertis du vainqueur, au nombre publié ; la
    `conversion` du même monde qui suit y est déjà comptée), conversion (`conversion` : convertis gagnés) et tirs
    sur les populations (`convertis_tues_par_tir`). À la mise au point, un monde entièrement converti avant la
    croissance (convertis égaux à la population du cadre qui précède « mise_au_point ») garde toute sa population
    convertie. Le registre final doit être ce recalcul : une seule Foi par monde, le nombre exact.
    Seule incertitude : une émigration vers un trou noir (`emigration_perdue`) ne publie pas ses convertis ; le monde
    de départ en perd alors au plus le nombre émigré (encadrement, pas de calcul exact).
    L'étape « Conversion » est rejouée (`_replayed_conversion`) quand aucun monde n'est incertain : ses évènements et
    les convertis qui en sortent sont ceux de `_apply_conversion`, la fonction de la résolution, sur les mondes et
    flottes du cadre « 14 » et les tirages publiés (contrôlés ensuite par le plan) ; sinon ses évènements sont lus.
    Lot S2 (NBL-D334, NBL-D336, `complet/1`) : les convertis tués par des robots ou des bombes sont rejoués
    (`_FaithWalk`), et ceux partis vers un trou noir recalculés du lot gelé `orders` (`_lost_converts`) : plus aucun
    monde n'est incertain.
    """
    walk, drained = (_FaithWalk(initial, result), None) if complete_supported(initial.profile) else (None, None)
    present = defaultdict(Counter)
    for c in initial.converts or ():
        present[c.world][c.faith] += c.count
    slack, settled = Counter(), set()
    events = list(result.events)
    split = next((i for i, e in enumerate(events) if e.phase in ("conversion", "capture", "mise_au_point")),
                 len(events))
    replayed = False
    for index, e in enumerate(events):
        if walk is not None and index < split:
            if drained is None and e.phase == "5":
                drained = _lost_converts(initial, result, orders, present)
            if not walk.step(e, present):
                return False
        elif walk is not None and e.kind in walk.KINDS:
            return False
        if index == split and not replayed:
            replayed = True
            if walk is not None and not walk.finish(present):
                return False
            outcome = _replayed_conversion(initial, result, present, slack, events[split:])
            if outcome is False:
                return False
            if outcome is not None:
                present, settled = outcome, {x.subject for x in events if x.phase == "conversion"}
        if replayed and e.phase == "conversion" and e.subject in settled and outcome is not None:
            continue
        amount = e.amount if type(e.amount) is int else None
        kind = e.kind
        if kind in ("mortalite_convertis", "deconversion"):
            present[e.subject][e.player] -= amount or 0
        elif kind == "emigration_convertis":
            present[e.subject][e.player] -= amount or 0
            present[e.target][e.player] += amount or 0
        elif kind == "emigration_perdue" and walk is not None:
            faith, gone = (drained or {}).pop(e.subject, (None, 0))
            if gone:
                present[e.subject][faith] -= gone
        elif kind == "emigration_perdue":
            slack[e.subject] += amount or 0
        elif kind == "dechargement_convertis":
            present[e.target][e.player] += amount or 0
        elif kind == "chargement_convertis":
            present[e.target][e.player] -= amount or 0
        elif kind == "convertis_tues_par_tir":
            present[e.subject][e.target] -= amount or 0
        elif kind == "conflit_de_foi":
            present[e.subject] = Counter({e.player: amount or 0})
            slack[e.subject] = 0
            settled.add(e.subject)
        elif kind == "conversion" and e.phase == "conversion":
            if e.subject not in settled:
                present[e.subject][e.player] += amount or 0
        else:
            continue
        if amount is None or amount < 0:
            return False
    if not replayed:
        if walk is not None and not walk.finish(present):
            return False
        outcome = _replayed_conversion(initial, result, present, slack, [])
        if outcome is False:
            return False
        present = outcome if outcome is not None else present
    labels = [frame.phase for frame in result.phases]
    if "mise_au_point" not in labels[1:]:
        return False
    if complete_supported(initial.profile) and any(e.kind == "pillage_monde" for e in events):
        # NBL-D320 : la perte d'un pillage (poids 16, après la conversion et la capture) se partage au prorata N / C
        # du monde au cadre qui précède « 16 », avec l'arrondi de NBL-D53 (`_split_cargo_loss`) ; rien d'autre ne
        # touche les convertis d'un monde entre la conversion et la mise au point. Monde incertain : les deux bornes
        # suivent le même partage (convertis restants croissants avec les convertis présents).
        if "16" not in labels[1:]:
            return False
        at_16 = {w.id: w.population for w in result.phases[labels.index("16") - 1].worlds}
        for e in events:
            if e.kind != "pillage_monde":
                continue
            population = at_16.get(e.subject)
            if type(e.amount) is not int or e.amount < 0 or population is None:
                return False
            for faith, held in list(present[e.subject].items()):
                if held <= 0:
                    continue
                if held > population and not slack[e.subject]:
                    return False
                high = min(held, population)
                low = max(0, held - slack[e.subject])
                left = high - _split_cargo_loss(e.amount, population - high, high)[1]
                slack[e.subject] = left - (low - _split_cargo_loss(e.amount, population - low, low)[1])
                present[e.subject][faith] = left
    before = {w.id: w.population for w in result.phases[labels.index("mise_au_point") - 1].worlds}
    final_population = {w.id: w.population for w in result.final.worlds}
    final = {c.world: (c.faith, c.count) for c in result.converts}
    for ident in set(present) | set(final):
        faiths = {faith: n for faith, n in present[ident].items() if n}
        if any(n < 0 for n in present[ident].values()) and not slack[ident]:
            return False
        got = final.get(ident)
        if not slack[ident]:
            if len(faiths) > 1:
                return False
            if not faiths:
                if got is not None:
                    return False
                continue
            (faith, count), = faiths.items()
            grown = final_population.get(ident) if count == before.get(ident) else count
            if got != (faith, grown):
                return False
            continue
        # Encadrement : départ vers un trou noir de convertis non publiés.
        if got is None:
            if any(n > slack[ident] for n in faiths.values()):
                return False
            continue
        faith, count = got
        high = faiths.get(faith, 0)
        low = high - slack[ident]
        if not (low <= count <= high or count == final_population.get(ident) and low <= before.get(ident, -1) <= high):
            return False
    return True


def _valid_result_mp_loads(profile, orders, result):
    detailed = tuple(o for o in result.outcomes if isinstance(o, MpLoadOutcome))
    if not mp_load_report_supported(profile):
        return not detailed
    loads = {order.id: order for order in orders if order.action is Action.LOAD_MP}
    if len(loads) != len(detailed) or set(loads) != {o.id for o in detailed}:
        return False
    flows = tuple(e for e in result.events if e.kind == "chargement_mp")
    if not loads:
        return not flows
    frames = tuple(frame for frame in result.phases if frame.phase in ("12", "13"))
    if complete_supported(profile):
        # Lot S1 (NBL-D279) : dans `complet/1`, le poids 12 publie deux étapes (trésors, puis MEVA) ; le chargement
        # part de la dernière.
        frames = frames[-2:]
    if tuple(frame.phase for frame in frames) != ("12", "13"):
        return False
    before, after = ({fleet.id: fleet for fleet in frame.fleets} for frame in frames)
    old_worlds, new_worlds = ({world.id: world for world in frame.worlds} for frame in frames)
    players = {player.id: player for player in result.players}
    permissions = frozenset(result.mp_loading_grants or ())
    transferred = {}
    expected = []
    for outcome in detailed:
        order = loads[outcome.id]
        origin, loaded = before.get(order.subject), after.get(order.subject)
        if (origin is None or loaded is None or outcome.player != order.player
                or origin.owner != order.player
                or loaded != replace(origin, cargo_mp=origin.cargo_mp + outcome.amount)):
            return False
        if outcome.amount:
            world = old_worlds.get(origin.world)
            player = players.get(order.player)
            if (world is None or player is None
                    or (world.owner != player.id and (world.owner, player.id) not in permissions)
                    or outcome.amount > origin.vc + origin.vt * player.car - origin.cargo_mp
                    or (order.amount is not None and outcome.amount > order.amount)):
                return False
            transferred[world.id] = transferred.get(world.id, 0) + outcome.amount
            expected.append(Event("13", "chargement_mp", origin.id, outcome.player, origin.world, outcome.amount))
    if flows != tuple(expected):
        return False
    if any(old_worlds[ident].mp < amount for ident, amount in transferred.items()):
        return False
    if complete_supported(profile):
        # Lot S1 (NBL-D279) : dans `complet/1`, le poids 13 charge aussi des populations, des convertis et des robots,
        # que leurs propres contrôles recalculent ; seule la population des mondes peut alors changer en plus des MP.
        return ({ident: replace(world, population=old_worlds[ident].population) if ident in old_worlds else world
                 for ident, world in new_worlds.items()}
                == {ident: replace(world, mp=world.mp - transferred.get(ident, 0))
                    for ident, world in old_worlds.items()})
    return new_worlds == {ident: replace(world, mp=world.mp - transferred.get(ident, 0))
                          for ident, world in old_worlds.items()}


def _valid_report_mp_loads(report, result, local_ids):
    published = tuple(o for o in report.orders if isinstance(o, OwnMpLoadOutcome))
    expected = tuple(OwnMpLoadOutcome(local_ids.get(o.id, o.id), o.phase, o.applied, o.amount)
                     for o in result.outcomes
                     if isinstance(o, MpLoadOutcome) and o.player == report.knowledge.player)
    return published == expected


_CARGO_EVENT_ORDERS = {
    "dechargement_populations": frozenset((Action.UNLOAD_POPULATION, Action.UNLOAD_POPULATIONS)),
    "dechargement_convertis": frozenset((Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS)),
    "dechargement_robots": frozenset((Action.UNLOAD_ROBOTS,)),
    "chargement_populations": frozenset((Action.LOAD_POPULATION, Action.LOAD_POPULATIONS)),
    "chargement_convertis": frozenset((Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS)),
    "chargement_robots": frozenset((Action.LOAD_ROBOTS,)),
}


def _valid_cargo_events_ordered(initial, orders, result) -> bool:
    """NBL-D187 : chaque chargement ou déchargement publié vient d'un ordre du lot gelé.

    L'évènement (C1, C5, R8) porte la flotte de l'ordre, son auteur, propriétaire de la flotte à l'ouverture, et la
    phase de l'ordre (5 pour un déchargement, 13 pour un chargement) ; il se fait sur le monde d'orbite de la flotte
    (à l'ouverture pour un déchargement, dans le cadre du poids 13 pour un chargement, NBL-D189). Par flotte et par phase, la somme des évènements ne dépasse pas celle des quantités
    demandées quand toutes sont explicites (« D x P » donne deux évènements, N et C, pour un seul ordre).
    """
    fleets = {f.id: f for f in initial.fleets}
    frames = {frame.phase: frame for frame in result.phases}
    at_13 = {f.id: f.world for f in frames["13"].fleets} if "13" in frames else {}
    requested, unbounded, moved = {}, set(), Counter()
    for o in orders:
        if o.action not in POPULATION_LOADS and o.action not in POPULATION_UNLOADS:
            continue
        key = (o.subject, o.player, "5" if o.action in POPULATION_UNLOADS else "13")
        requested.setdefault(key, set()).add(o.action)
        if o.amount is None:
            unbounded.add(key)
        else:
            moved[key + ("demande",)] += o.amount
    for e in result.events:
        actions = _CARGO_EVENT_ORDERS.get(e.kind)
        if actions is None:
            continue
        phase = "5" if e.kind.startswith("de") else "13"
        key = (e.subject, e.player, phase)
        fleet = fleets.get(e.subject)
        if (e.phase != phase or fleet is None or fleet.owner != e.player or not requested.get(key, set()) & actions
                or type(e.amount) is not int or e.amount < 1
                or e.target != (fleet.world if phase == "5" else at_13.get(e.subject))):
            return False
        if initial.robots is not None and e.kind in ("dechargement_populations", "chargement_populations"):
            # NBL-D189 : aucun humain déchargé sur un monde robotisé à l'ouverture (le poids 5 lit l'ouverture),
            # ni chargé sur un monde robotisé à l'ouverture et encore à la fin. Une attaque de robots du poids 14
            # robotise un monde après le chargement : `result.robots` seul refuserait une partie légitime (revue).
            robotised = set(initial.robots) if phase == "5" else set(initial.robots) & set(result.robots)
            if e.target in robotised:
                return False
        moved[key] += e.amount
    return all(key in unbounded or moved[key] <= moved[key + ("demande",)] for key in requested)


_CARGO_LOSSES = frozenset(("perte_n_combat", "perte_c_combat", "perte_r_combat"))


def _valid_cargo_loss_players(initial, result) -> bool:
    """NBL-D188 : une perte de cargaison au combat (N, C ou R) est imputée au propriétaire de la flotte.

    Le moteur l'impute au propriétaire au poids 14 : celui de l'ouverture, ou celui de la fin du tour quand la flotte
    a changé de mains (piratage, cession) ; jamais un tiers. La flotte existe à l'ouverture et la perte est positive.
    Les martyrs en cargaison suivent (même `player` que la perte de convertis, contrôlé à part).
    """
    opening = {f.id: f.owner for f in initial.fleets}
    closing = {f.id: f.owner for f in result.final.fleets}
    for e in result.events:
        if e.kind not in _CARGO_LOSSES:
            continue
        if (e.subject not in opening or e.player is None or type(e.amount) is not int or e.amount < 1
                or e.player not in (opening[e.subject], closing.get(e.subject))):
            return False
    return True


_WORLD_FIGURES = ("owner", "population", "cap", "industries", "mp", "mining_capacity", "vp", "vi")


def _valid_report_figures(report, result) -> bool:
    """NBL-D186 : recoupe les chiffres d'un rapport publié stocké avec le résultat déjà recoupé.

    Le rapport n'est pas reprojeté (la reprise sert les rapports écrits, sans reprojection) : ses flottes propres
    (VC, VT, MP, orbite, populations, convertis, robots à bord), les flottes d'autrui vues (propriétaire, orbite,
    VC et VT ou total) et les détails des mondes vus ce tour (propriétaire, population, capacité, industries, MP,
    VP, VI, convertis et Foi) doivent être ceux du résultat.
    """
    known = report.knowledge
    if (known.game, known.turn) != (result.game, result.turn):
        return False
    player = known.player
    fleets = {f.id: f for f in result.final.fleets}
    cargo = {
        "population": {e.fleet: e.count for e in result.population_cargo or ()},
        "converts": {e.fleet: e.count for e in result.convert_cargo or ()},
        "robots": {e.fleet: e.count for e in result.robot_cargo or ()},
    }
    seen = set()
    for own in known.own_fleets:
        fleet = fleets.get(own.id)
        if fleet is None or fleet.owner != player or own.id in seen:
            return False
        seen.add(own.id)
        if (own.world, own.vc, own.vt, own.cargo_mp) != (fleet.world, fleet.vc, fleet.vt, fleet.cargo_mp):
            return False
        if any(getattr(own, name, 0) != counts.get(own.id, 0) for name, counts in cargo.items()):
            return False
    for seen_fleet in report.foreign_fleets:
        fleet = fleets.get(seen_fleet.id)
        if fleet is None or fleet.owner == player or (seen_fleet.owner, seen_fleet.world) != (fleet.owner, fleet.world):
            return False
        if hasattr(seen_fleet, "vc"):
            if (seen_fleet.vc, seen_fleet.vt) != (fleet.vc, fleet.vt):
                return False
        elif seen_fleet.total != fleet.vc + fleet.vt:
            return False
    worlds = {w.id: w for w in result.final.worlds}
    converts = {e.world: e for e in result.converts or ()}
    for intel in known.worlds:
        details = intel.details
        if intel.seen_turn != result.turn or details is None:
            continue
        world = worlds.get(intel.id)
        if world is None or any(getattr(details, name) != getattr(world, name) for name in _WORLD_FIGURES):
            return False
        entry = converts.get(intel.id)
        if hasattr(details, "converts"):
            if entry is None or (details.converts, details.faith) != (entry.count, entry.faith):
                return False
    return True


def _valid_result_alliances(initial, orders, result):
    """Lot « Alliances » (NBL-D171) : registre « A : j » / « E : j » du résultat, recalculé depuis le lot gelé.

    Chaque ordre d'alliance porte une seule issue, au poids 1 et au nom de son auteur. Le registre du résultat vaut
    celui de l'ouverture après les seuls ordres appliqués (le refus `destinataire_non_autorise` vient de la rubrique
    gelée des noms, à laquelle le recalcul fait confiance, comme NBL-D162 aux cadres stockés). Hors de
    `alliances/1`, les deux registres sont absents et aucun ordre d'alliance n'a d'issue.
    """
    from .declarations import (
        DeclarationAction, DeclarationBatch, DeclarationOrder, DeclarationState, Permission,
        resolve_declarations_among_players,
    )

    declared = {o.id: o for o in orders if o.action in ALLIANCE_DECLARATIONS}
    issued = [o for o in result.outcomes if o.id in declared]
    if not alliances_supported(initial.profile):
        return initial.alliance_grants is None and result.alliance_grants is None and not issued
    players = {p.id for p in result.players}
    if not (valid_alliance_grants(initial.profile, players, initial.alliance_grants)
            and valid_alliance_grants(result.profile, players, result.alliance_grants)):
        return False
    if (sorted(o.id for o in issued) != sorted(declared)
            or any(o.phase != "1" or o.player != declared[o.id].player for o in issued)):
        return False
    applied = tuple(DeclarationOrder(o.id, declared[o.id].player, DeclarationAction(declared[o.id].action.value),
                                     declared[o.id].target) for o in issued if o.applied)
    prior = DeclarationState(initial.game, initial.turn - 1, frozenset(players), frozenset(
        (declarant, ally, Permission.ALLIANCE) for declarant, ally in initial.alliance_grants))
    try:
        state = resolve_declarations_among_players(prior, DeclarationBatch(initial.game, initial.turn, applied)).state
    except (InvalidTurn, ValueError):
        return False
    if tuple(sorted(state.pairs(Permission.ALLIANCE))) != result.alliance_grants:
        return False
    return _valid_allied_captures(result)


def _valid_allied_captures(result) -> bool:
    """Lot Q (NBL-D218) : un monde non protégé dont tous les camps en guerre sont son propriétaire ou des joueurs qui
    l'ont déclaré allié reste à son propriétaire (R02 § VII.4 p. 44, § VII.3.1 p. 42).

    Relu sur le cadre qui précède l'étape de capture : un tel monde garde son propriétaire au cadre « capture » et ne
    porte ni `capture_ordinaire` ni `neutralisation_monde_dispute`. Les autres captures ne sont pas recalculées ici (niveau existant).

    Lot S2 (NBL-D332) : la conversion passe avant la capture. Un monde entièrement converti va à sa Foi quelles que
    soient les flottes en guerre (NBL-D48, R02 § VI.4.2 et § VII.4 p. 44) : ce n'est pas une prise par un allié.
    L'exception se lit du registre final des convertis, recalculé par `_valid_result_converts`.
    """
    labels = [frame.phase for frame in result.phases]
    if "capture" not in labels[1:]:
        return True
    before = result.phases[labels.index("capture") - 1]
    grants = set(result.alliance_grants or ())
    armed = defaultdict(set)
    for f in before.fleets:
        if not f.peaceful and f.vc + f.vt:
            armed[f.world].add(f.owner)
    kept = {w.id for w in before.worlds
            if w.owner is not None and w.population and not (w.vi or w.vp) and armed[w.id] - {w.owner}
            and all(p == w.owner or (p, w.owner) in grants for p in armed[w.id])}
    after = {w.id: w.owner for w in result.phases[labels.index("capture")].worlds}
    owners = {w.id: w.owner for w in before.worlds}
    if complete_supported(result.profile):
        population = {w.id: w.population for w in result.final.worlds}
        passed = {(e.subject, e.player) for e in result.events
                  if e.phase == "capture" and e.kind == "capture_conversion"}
        kept -= {c.world for c in result.converts if c.count == population[c.world]
                 and after.get(c.world) == c.faith and (c.world, c.faith) in passed}
    return not any(after.get(ident) != owners[ident] for ident in kept) and not any(
        e.phase == "capture" and e.kind in ("capture_ordinaire", "neutralisation_monde_dispute") and e.subject in kept
        for e in result.events)


def _valid_result_population_rights(initial, orders, result):
    """Lot C3 (NBL-D120, NBL-D121) : registres « CP : j » et « DP : j » du résultat, et droits exercés.

    Les registres valent ceux de l'ouverture après les déclarations du lot gelé ; chaque chargement du poids 13 et
    chaque déchargement du poids 5 se font sur un monde de l'auteur ou d'un joueur qui l'a déclaré.
    """
    from .declarations import (
        DeclarationAction, DeclarationBatch, DeclarationOrder, DeclarationState, Permission,
        resolve_declarations_among_players,
    )

    names = ("population_loading_grants", "population_unloading_grants")
    if not population_rights_supported(initial.profile):
        return all(getattr(result, name) is None and getattr(initial, name) is None for name in names)
    players = {p.id for p in result.players}
    if not all(valid_population_grants(result.profile, players, getattr(result, name)) for name in names):
        return False
    permissions = (Permission.LOAD_POPULATION, Permission.UNLOAD_POPULATION)
    prior = DeclarationState(initial.game, initial.turn - 1, frozenset(players), frozenset(
        (declarant, recipient, permission) for permission, name in zip(permissions, names)
        for declarant, recipient in getattr(initial, name)))
    declarations = tuple(DeclarationOrder(o.id, o.player, DeclarationAction(o.action.value), o.target)
                         for o in orders if o.action in POPULATION_DECLARATIONS)
    try:
        state = resolve_declarations_among_players(
            prior, DeclarationBatch(initial.game, initial.turn, declarations)).state
    except (InvalidTurn, ValueError):
        return False
    if any(tuple(sorted(state.pairs(permission))) != getattr(result, name)
           for permission, name in zip(permissions, names)):
        return False
    frames = {frame.phase: frame for frame in result.phases}
    # Lot C4 (NBL-D125, NBL-D129) : le droit de déchargement se lit, comme au moteur, sur le monde du poids 5 avant
    # les arrivées, soit la phase qui précède le poids 5 : propriétaire, ou monde neutre sans population (pris).
    labels = [frame.phase for frame in result.phases]
    capture = population_capture_supported(initial.profile)
    for kind, phase, grants in (("dechargement_populations", "5", result.population_unloading_grants),
                                ("chargement_populations", "13", result.population_loading_grants)):
        events = [e for e in result.events if e.kind == kind]
        if not events:
            continue
        if phase not in frames:
            return False
        seen, vacant = frames[phase], set()
        if capture and phase == "5":
            if not labels.index("5"):
                return False
            seen = result.phases[labels.index("5") - 1]
            vacant = {w.id for w in seen.worlds if w.owner is None and not w.population}
        owners = {w.id: w.owner for w in seen.worlds}
        if any(owners.get(e.target) not in (e.player, *(owner for owner, grantee in grants if grantee == e.player))
               and e.target not in vacant for e in events):
            return False
    return True


def _valid_result_robot_cargo(initial, result, orders=None) -> bool:
    """Lot R8 : robots transportés, droits, conflits et points recalculés depuis l'ouverture et les évènements.

    Robots finaux = ouverture − déchargements du poids 5 + chargements du poids 13 − pertes du poids 14 (NBL-D137 à
    NBL-D139), dans la place des flottes finales de leur propriétaire. Chaque perte de cargaison d'une flotte est
    imputée à son propriétaire et se partage au prorata N / R de la cargaison du poids 14 (`_split_cargo_loss`,
    NBL-D139). Droits (NBL-D143, comme `_valid_result_population_rights` pour C3 et C4) : un déchargement se fait
    depuis sa flotte en orbite, sur son monde, celui d'un déclarant « DP » ou un monde neutre vide (lu avant les
    arrivées du poids 5) ; un chargement depuis sa flotte en orbite, sur son propre monde robotisé au poids 13, dont
    la population baisse d'autant et garde un robot. Les populations tuées au poids 5 sont recalculées du conflit
    (`_robot_assault`, R6) : sur un monde humain, min(population après départs, 4 × robots arrivés), aucune sur un
    monde robotisé ; celles du poids 14 sont bornées par les attaques de robots du lot gelé (`orders`, ou à défaut
    les évènements `attaque_robots`). Le motif
    `populations_detruites` est recalculé : 2 points par population humaine tuée (robots émigrés, déchargés ou
    lancés, bombe, cargaison) au Robotron, −1 par population détruite (bombe, cargaison, robots déchargés,
    NBL-D142, ou émigrés, lot Q, NBL-D219) à l'Empereur et à l'Antiquaire ; aucun point pour des robots détruits.
    """
    owners = {f.id: f.owner for f in initial.fleets}
    expected = Counter({e.fleet: e.count for e in initial.robot_cargo})
    at_14_n = Counter({e.fleet: e.count for e in initial.population_cargo or ()})
    at_14_r = Counter(expected)
    lost_n, lost_r = Counter(), Counter()
    roles = {p.id: p.role for p in result.players}
    killed, destroyed = Counter(), Counter()
    for e in result.events:
        if e.kind == "dechargement_robots":
            expected[e.subject] -= e.amount
            at_14_r[e.subject] -= e.amount
        elif e.kind == "chargement_robots":
            expected[e.subject] += e.amount
            at_14_r[e.subject] += e.amount
        elif e.kind == "dechargement_populations":
            at_14_n[e.subject] -= e.amount
        elif e.kind == "chargement_populations":
            at_14_n[e.subject] += e.amount
        elif e.kind in ("perte_n_combat", "perte_r_combat"):
            if type(e.amount) is not int or e.amount < 1 or e.player != owners.get(e.subject):
                return False
            (lost_n if e.kind == "perte_n_combat" else lost_r)[e.subject] += e.amount
        elif e.kind in ("populations_tuees", "populations_tuees_par_bombe"):
            killed[e.player] += e.amount
        elif e.kind in ("populations_detruites_en_cargaison", "populations_tuees_par_tir"):
            # Lot R9 (NBL-D150) : populations humaines tuées par un tir sur les populations, comme la cargaison.
            killed[e.player] += e.amount
            destroyed[e.player] += e.amount
        if e.kind == "populations_tuees_par_bombe":
            destroyed[e.player] += e.amount
    expected.subtract(lost_r)
    if any(n < 0 for n in expected.values()) or any(n < 0 for n in at_14_r.values()):
        return False
    if {e.fleet: e.count for e in result.robot_cargo} != {k: n for k, n in expected.items() if n}:
        return False
    for ident in set(lost_n) | set(lost_r):
        if _split_cargo_loss(lost_n[ident] + lost_r[ident], at_14_n[ident], at_14_r[ident]) != (lost_n[ident],
                                                                                               lost_r[ident]):
            return False
    landed = _valid_robot_rights_and_kills(initial, orders, result)
    if landed is None:
        return False
    if complete_supported(initial.profile):
        # Lot S1-b (NBL-D284) : les points des destructions relèvent du contrôle unique du barème.
        landed = {}
    for player, count in landed.items():
        if roles.get(player) not in ("empereur", "antiquaire", "robotron"):
            return False  # `populations_tuees_par_robots_decharges_hors_tranche` (NBL-D142).
    for e in result.events:
        # Lot Q (NBL-D219) : toutes les populations humaines tuées au poids 5 par les robots de l'Empereur ou de
        # l'Antiquaire, émigrés comme déchargés, coûtent −1 (les déchargées sont bornées ci-dessus, NBL-D143).
        if e.kind == "populations_tuees" and e.phase == "5" and roles.get(e.player) in ("empereur", "antiquaire"):
            destroyed[e.player] += e.amount
    for score in (() if complete_supported(initial.profile) else result.scores):  # S1-b : barème unique.
        published = dict(score.motives).get("populations_detruites")
        if roles.get(score.player) == "robotron":
            if published != 2 * killed[score.player]:
                return False
        elif published != (-destroyed[score.player] if destroyed[score.player] else None):
            return False
    try:
        players, fleets = {p.id: p for p in result.players}, {f.id: f for f in result.final.fleets}
        check_robot_cargo(result.robot_cargo, players, fleets,
                          check_population_cargo(result.population_cargo, players, fleets),
                          frozenset(result.bombs.fleets))
    except (InvalidTurn, UnsupportedScenario):
        return False
    return True


def _valid_robot_rights_and_kills(initial, orders, result):
    """Lot R8 (NBL-D143) : droits de « C x R » et « D x R », et populations tuées par des robots.

    Rend les populations humaines tuées par des robots déchargés, par joueur (conflits des mondes de déchargement,
    NBL-D142), ou `None` si un évènement est incohérent.
    """
    labels = [frame.phase for frame in result.phases]
    events = result.events
    owners = {f.id: f.owner for f in initial.fleets}
    unloads = [e for e in events if e.kind == "dechargement_robots"]
    loads = [e for e in events if e.kind == "chargement_robots"]
    if any(type(e.amount) is not int or e.amount < 1 or e.phase != ("5" if e in unloads else "13")
           or owners.get(e.subject) != e.player for e in unloads + loads):
        return None
    robot_arrivals = [e for e in events if e.kind in ("dechargement_robots", "emigration_robots")]
    kills = [e for e in events if e.kind == "populations_tuees"]
    if (robot_arrivals or any(e.phase == "5" for e in kills)) and "5" not in labels[1:]:
        return None
    before_5 = result.phases[labels.index("5") - 1] if "5" in labels[1:] else None
    worlds_5 = {w.id: w for w in before_5.worlds} if before_5 is not None else {}
    fleets_5 = {f.id: f.world for f in before_5.fleets} if before_5 is not None else {}
    departures = Counter()
    for e in events:
        if e.phase == "5" and e.kind in ("emigration", "emigration_perdue", "emigration_robots"):
            departures[e.subject] += e.amount
    for e in unloads:
        w = worlds_5.get(e.target)
        if w is None or fleets_5.get(e.subject) != e.target:
            return None
        vacant = w.owner is None and not w.population - departures[w.id]
        allowed = w.owner == e.player or (w.owner, e.player) in set(result.population_unloading_grants or ())
        if not (allowed or vacant):
            return None
    # Conflits du poids 5 : robots arrivés (déchargés et émigrés) d'un seul joueur par monde, ou de plusieurs
    # joueurs sur un monde neutre (lot J, NBL-D203 : conflit A4 rejoué par `_valid_robot_emigration_clashes`).
    arriving, forces = Counter(), defaultdict(Counter)
    for e in robot_arrivals:
        arriving[e.target] += e.amount
        forces[e.target][e.player] += e.amount
    senders = {ident: min(by_player) for ident, by_player in forces.items()}
    robotized = set(initial.robots or ())
    landings = {e.target for e in unloads}
    replayed = _valid_robot_emigration_clashes(result, forces, worlds_5, departures, robotized)
    if replayed is None:
        return None
    expected_5, landers = {}, {}
    landed = Counter()
    for kills_here in replayed.values():
        landed.update(kills_here)
    for ident, robots in arriving.items():
        w = worlds_5.get(ident)
        if w is None:
            return None
        if ident in replayed:
            # Lots J et Q (bloc C) : populations tuées validées par le bloc rejoué.
            continue
        landers[ident] = ident in landings
        if ident not in robotized:
            dead = min(max(0, w.population - departures[ident]), 4 * robots)
            if dead:
                expected_5[ident] = (senders[ident], w.owner, dead)
    found_5 = {}
    for e in kills:
        if e.phase != "5" or e.subject in replayed:
            continue
        if e.subject in found_5:
            return None
        found_5[e.subject] = (e.player, e.target, e.amount)
    if found_5 != expected_5:
        return None
    for ident, (player, _, dead) in expected_5.items():
        if landers.get(ident):
            landed[player] += dead
    # Poids 14 : populations tuées par les attaques de robots du lot gelé, bornées par la population du poids 13
    # et par 4 populations par VC lancé.
    if any(e.phase == "14" for e in kills):
        if "14" not in labels[1:]:
            return None
        before_14 = {w.id: w for w in result.phases[labels.index("14") - 1].worlds}
        positions = {f.id: f.world for f in initial.fleets}
        launched = Counter()
        if orders is None:
            for e in events:
                if e.kind == "attaque_robots" and type(e.amount) is int:
                    launched[(e.target, e.player)] += e.amount
        for o in orders or ():
            if o.action is Action.ROBOT_ATTACK and type(o.amount) is int:
                launched[(positions.get(o.subject), o.player)] += o.amount
        seen = set()
        for e in kills:
            if e.phase != "14":
                continue
            w = before_14.get(e.subject)
            if (e.subject in seen or w is None or type(e.amount) is not int or e.amount < 1
                    or e.amount > min(w.population, 4 * launched[(e.subject, e.player)])):
                return None
            seen.add(e.subject)
    if any(e.phase not in ("5", "14") for e in kills):
        return None
    # Chargements du poids 13 : sa flotte en orbite, son monde robotisé, dont la population baisse d'autant.
    if loads:
        if "13" not in labels[1:]:
            return None
        frame_13 = result.phases[labels.index("13")]
        before = {w.id: w for w in result.phases[labels.index("13") - 1].worlds}
        after = {w.id: w for w in frame_13.worlds}
        positions = {f.id: f.world for f in result.phases[labels.index("13") - 1].fleets}
        robotized_13 = (robotized | {e.subject for e in events if e.phase == "5"
                                     and e.kind in ("capture_robots", "robotisation_par_dechargement")}) - {
            e.subject for e in events if e.phase == "5" and e.kind == "monde_vide_apres_dechargement_de_robots"}
        taken = Counter()
        for e in loads:
            w = after.get(e.target)
            if (w is None or positions.get(e.subject) != e.target or w.owner != e.player
                    or e.target not in robotized_13):
                return None
            taken[e.target] += e.amount
        for ident, count in taken.items():
            if ident not in before or after[ident].population != before[ident].population - count \
                    or after[ident].population < 1:
                return None
    return landed


def _built_robots(result) -> Counter:
    """Robots construits au poids 3 (« M_m C x R »), par monde, d'après leurs évènements publiés."""
    built = Counter()
    for e in result.events:
        if e.phase == "3" and e.kind == Action.BUILD_ROBOTS.value and type(e.amount) is int:
            built[e.subject] += e.amount
    return built


def _human_arrivals(result):
    """Populations humaines arrivées au poids 5 (`emigration`, `dechargement_populations`), par monde et par joueur."""
    humans, sender = defaultdict(Counter), None
    faiths = complete_supported(result.profile)
    for e in result.events:
        if e.phase == "5" and e.kind in ("emigration", "dechargement_populations") and type(e.amount) is int:
            humans[e.target][e.player] += e.amount
            sender = e.player
        elif faiths and e.phase == "5" and type(e.amount) is int:
            # NBL-D334 (`complet/1`) : comme la résolution, les convertis arrivés comptent pour leur Foi.
            if e.kind == "emigration_convertis":
                humans[e.target][sender] -= e.amount
                humans[e.target][e.player] += e.amount
            elif e.kind == "dechargement_convertis":
                humans[e.target][e.player] += e.amount
    return {ident: +by_player for ident, by_player in humans.items() if +by_player}


def _valid_robot_emigration_clashes(result, forces, worlds_5, departures, robotized):
    """Lots J et Q (bloc C) : arrivées du poids 5 qui se rencontrent sur un même monde, rejouées.

    `forces` : `{monde: {joueur: robots arrivés}}`. Sont rejoués les mondes où arrivent les robots d'au moins deux
    joueurs (NBL-D203, Q14 / NBL-D234), ceux où arrivent aussi des populations (`emigration`,
    `dechargement_populations` ; NBL-D204, NBL-D234), les mondes robotisés de l'ouverture où arrivent des populations
    (Q16, NBL-D236), et ceux d'un autre propriétaire où un seul joueur décharge des robots (NBL-D266 : les robots
    construits au poids 3 par le propriétaire défendent le monde). Ni convertis arrivés ni joueur qui y envoie à la fois robots et populations (sinon la résolution
    lève). Comme la résolution, depuis le cadre qui précède « 5 » (moins les départs) : les populations arrivent d'abord
    — sur un monde neutre et sans robots, le plus fort émigrant, s'il est seul en tête, le prend (§ IV.2) et la capture
    publiée (`capture_emigration`) doit être celle-là ; sur un monde robotisé, elles affrontent ses robots
    (`_humans_on_robots`, robots construits au poids 3 compris) ; puis `_resolve_robot_emigrations` rejoue les robots
    arrivés. Chacun des deux blocs d'évènements rejoués est contigu dans les évènements publiés ; ensemble, ils sont
    exactement les évènements du poids 5 de ce monde qui suivent les captures (`_AFTER_EMIGRATION_CAPTURES`) ; le
    propriétaire et la population du monde au cadre « 5 » sont ceux du rejeu. Rend `{monde: populations tuées par des
    robots déchargés, par joueur (NBL-D142)}`, ou `None` si un monde est incohérent.
    """
    events = list(result.events)
    humans = _human_arrivals(result)
    convertis = {e.target for e in events if e.phase == "5" and e.kind in ("emigration_convertis",
                                                                           "dechargement_convertis")}
    chosen = {ident for ident, by_player in forces.items() if len(by_player) > 1 or ident in humans}
    chosen |= {ident for ident in humans if ident in robotized}
    landing_worlds = {e.target for e in events if e.phase == "5" and e.kind == "dechargement_robots"}
    # Lot Q (NBL-D266) : robots d'un seul joueur déchargés sur le monde robotisé d'un autre propriétaire, rejoués aussi
    # (robots construits au poids 3 par le propriétaire comptés dans sa force, avant le conflit).
    chosen |= {ident for ident, by_player in forces.items()
               if len(by_player) == 1 and ident in robotized and ident in landing_worlds
               and worlds_5.get(ident) is not None and worlds_5[ident].owner not in by_player}
    if not chosen:
        return {}
    labels = [frame.phase for frame in result.phases]
    if "5" not in labels[1:]:
        return None
    after_5 = {w.id: w for w in result.phases[labels.index("5")].worlds}
    built_all = _built_robots(result)
    overflow = _engine.population_supported(result.profile)
    out = {}
    for ident in sorted(chosen):
        by_player = forces.get(ident, Counter())
        w, now = worlds_5.get(ident), after_5.get(ident)
        arrived = humans.get(ident, Counter())
        if w is None or now is None or not complete_supported(result.profile) and (
                ident in convertis or set(arrived) & set(by_player)):
            return None  # NBL-D334 : dans `complet/1`, les convertis arrivés suivent NBL-D235.
        owned = ident in robotized
        fresh = w.owner is None and not owned
        owner = w.owner
        if arrived and fresh:
            top = max(arrived.values())
            leaders = [p for p, n in arrived.items() if n == top]
            owner = leaders[0] if len(leaders) == 1 else None
        captures = [e for e in events if e.phase == "5" and e.kind == "capture_emigration" and e.subject == ident]
        if captures != ([Event("5", "capture_emigration", ident, owner)] if fresh and owner is not None else []):
            return None
        start = replace(w, owner=owner, population=w.population - departures[ident]
                        + (0 if owned else sum(arrived.values())))
        replay, first, second, kills, landed = {ident: start}, [], [], Counter(), Counter()
        built = Counter({ident: built_all[ident]}) if built_all[ident] else Counter()
        now_robotized = frozenset(robotized)
        try:
            if owned and arrived:
                now_robotized = _engine._humans_on_robots(ident, sum(arrived.values()), replay, now_robotized, first,
                                                          kills, built, overflow)
            if by_player:
                _engine._resolve_robot_emigrations(
                    Counter({ident: sum(by_player.values())}), {ident: min(by_player)}, replay, now_robotized, set(),
                    second, kills, frozenset({ident}) & landing_worlds, landed, {ident: by_player},
                    frozenset({ident}) if arrived else frozenset(), frozenset({ident}) if fresh else frozenset(),
                    built)
        except (InvalidTurn, UnsupportedScenario):
            return None
        if built:
            # Robots construits non repris par le rejeu : ils arrivent après, hors du bloc (`arrivee_robots_construits`).
            return None
        if (replay[ident].owner, replay[ident].population) != (now.owner, now.population):
            return None
        if [e for e in events if e.phase == "5" and e.subject == ident
                and e.kind in _AFTER_EMIGRATION_CAPTURES] != first + second:
            return None  # Lot Q, bloc B (Q9, NBL-D228) : ni évènement retiré, ni doublon hors du bloc.
        for block in (first, second):
            starts = [i for i in range(len(events) - len(block) + 1) if events[i:i + len(block)] == block]
            if block and len(starts) != 1:
                return None
        out[ident] = landed
    return out


# Lot R9 : évènements propres aux tirs sur les populations et les industries d'un monde.
WORLD_FIRE_KINDS = frozenset(("tir_populations", "tir_industries", "populations_tuees_par_tir", "robots_detruits_par_tir",
                              "industries_detruites_par_tir", "monde_vide_apres_tir",
                              # Lot « Martyrs » (NBL-D179, NBL-D180), `missionnaire-tirs/1` seulement.
                              "convertis_avant_tir", "convertis_tues_par_tir", "martyrs_tir_populations"))
# Évènements avant le poids 14 qui peuvent changer les convertis d'un monde (sujet ou cible).
_CONVERT_MOVES = frozenset(("emigration", "emigration_convertis", "emigration_perdue", "capture_emigration",
                            "dechargement_convertis", "dechargement_populations", "chargement_convertis",
                            "chargement_populations", "dechargement_pc", "deconversion", "mortalite_convertis",
                            "mortalite_surpopulation", "convertis_tues_par_robots"))


# Lot Q, bloc B (Q10, NBL-D229) : évènements du poids 5 que la résolution publie après les captures par émigration
# (conflits des robots émigrés ou déchargés, puis robots construits arrivés).
_AFTER_EMIGRATION_CAPTURES = frozenset((
    "renfort_robots", "populations_tuees", "robots_detruits", "capture_robots", "robotisation_par_dechargement",
    "monde_vide_apres_emigration_de_robots", "monde_vide_apres_dechargement_de_robots", "arrivee_robots_construits"))


# Lot Q (NBL-D267) : rang des étapes de la résolution (R02 § VIII.1 pp. 46–47), dans l'ordre où `resolve_turn` les
# joue : initialisation, poids 1 à 15 (bombes construites au poids 15), conversion, capture, nommage et pillage du
# poids 16, piratage, poids 17, mise au point.
_PHASE_RANK = {label: rank for rank, label in enumerate(
    ("initialisation",) + tuple(str(n) for n in range(1, 16))
    + ("conversion", "capture", "16", "piratage", "17", "mise_au_point"))}


def _valid_event_phases_ordered(result) -> bool:
    """Lot Q (NBL-D267) : le journal publié ne recule jamais d'une étape à l'autre.

    La résolution publie ses évènements au fil des étapes (`_PHASE_RANK`) : le rang de la phase de chaque évènement est
    au moins celui du précédent, et toute phase est connue. Un évènement déplacé avant une étape antérieure (capture
    par émigration après un évènement du poids 14 ou de la mise au point, perte d'embuscade après une capture, robots
    du poids 5 après le poids 14…) est refusé. Contrôle global, en plus des contrôles d'ordre à l'intérieur d'une
    étape (`_valid_emigration_captures_ordered`, blocs rejoués)."""
    last = -1
    for e in result.events:
        rank = _PHASE_RANK.get(e.phase)
        if rank is None or rank < last:
            return False
        last = rank
    return True


def _valid_emigration_captures_ordered(result) -> bool:
    """Lot Q, bloc B (Q10, NBL-D229) : place des `capture_emigration` dans la suite des évènements du poids 5.

    Comme la résolution : les captures par émigration sont publiées ensemble, dans l'ordre des mondes, après toutes
    les arrivées (émigrations, déchargements) et avant les conflits des robots arrivés (`_AFTER_EMIGRATION_CAPTURES`),
    qui suivent seuls. Une capture déplacée après le conflit d'un monde rejoué (lot J) est refusée.
    """
    five = [e for e in result.events if e.phase == "5"]
    marks = [i for i, e in enumerate(five) if e.kind == "capture_emigration"]
    if not marks:
        return True
    first, last = marks[0], marks[-1]
    captures = five[first:last + 1]
    subjects = [e.subject for e in captures]
    after = _AFTER_EMIGRATION_CAPTURES | (_FaithWalk.KINDS if complete_supported(result.profile) else frozenset())
    return (all(e.kind == "capture_emigration" for e in captures)
            and all(type(x) is str for x in subjects) and subjects == sorted(set(subjects))
            and not any(e.kind in after for e in five[:first])
            and all(e.kind in after for e in five[last + 1:]))


def _faiths_before_fire(initial, result, before, planned_worlds):
    """Lot « Martyrs » (NBL-D184) : {monde: (Foi, convertis)} au poids 14, lus des évènements `convertis_avant_tir`.

    Chaque entrée est contrôlée : une seule par monde visé par un tir sur les populations, d'une Foi de Missionnaire,
    entre 1 et la population du cadre qui précède le poids 14, et au plus les convertis de l'ouverture plus les arrivées
    du tour (`emigration_convertis`, `dechargement_convertis`) ; un monde qu'aucun évènement d'avant le poids 14 ne
    touche (émigration, cargaison, déconversion, surpopulation) garde exactement les convertis de l'ouverture. Un monde
    visé qui portait des convertis à l'ouverture a son entrée, sauf si les départs tracés (émigration, chargement,
    déconversion, mortalité des convertis) ou une émigration perdue ont pu les épuiser.
    Rend `None` si un contrôle échoue.
    """
    roles = {p.id: p.role for p in result.players}
    population = {w.id: w.population for w in before.worlds}
    faiths = {}
    for e in result.events:
        if e.kind == "convertis_avant_tir":
            if (e.phase != "14" or e.subject in faiths or e.subject not in planned_worlds
                    or roles.get(e.player) != "missionnaire" or type(e.amount) is not int
                    or not 0 < e.amount <= population.get(e.subject, 0)):
                return None
            faiths[e.subject] = (e.player, e.amount)
    touched, arrivals, departures, drained = set(), Counter(), Counter(), set()
    for e in result.events:  # Dans l'ordre de la résolution : tout ce qui précède le poids 14.
        if e.phase == "14":
            break
        if e.kind in _CONVERT_MOVES:
            touched.update((e.subject, e.target))
        if e.kind in ("emigration_convertis", "dechargement_convertis"):
            arrivals[e.target] += e.amount if type(e.amount) is int else 0
        if e.kind == "emigration_convertis":
            departures[e.subject] += e.amount if type(e.amount) is int else 0
        elif e.kind == "chargement_convertis":
            departures[e.target] += e.amount if type(e.amount) is int else 0
        elif e.kind in ("deconversion", "mortalite_convertis", "convertis_tues_par_robots"):
            departures[e.subject] += e.amount if type(e.amount) is int else 0
        elif e.kind == "emigration_perdue":
            drained.add(e.subject)  # Convertis partis vers un trou noir, sans trace de leur nombre.
    opening = {c.world: (c.faith, c.count) for c in initial.converts or ()}
    for ident in planned_worlds:
        if ident not in touched and faiths.get(ident) != opening.get(ident):
            return None
        held = opening.get(ident, (None, 0))[1]
        if ident in faiths and faiths[ident][1] > held + arrivals[ident]:
            return None  # Pas plus de convertis que l'ouverture et les arrivées du tour.
        if ident not in faiths and ident not in drained and held > departures[ident]:
            return None  # Des convertis restent forcément sur le monde : l'entrée est exigée.
    return faiths


def _valid_result_world_fire(initial, orders, result) -> bool:
    """Lot R9 (NBL-D153) : tirs sur les populations et les industries recalculés depuis le lot gelé.

    Le plan (`plan_world_fire`) est refait sur l'état qui précède le poids 14 (flottes en orbite, propriétaire, DEF
    et ATT des fiches du résultat) : chaque ordre appliqué ou refusé avec son motif, chaque perte de VP ou de VI
    imputée au propriétaire du monde, chaque population, robot ou industrie détruit imputé au tireur, et chaque
    monde vidé, sont exactement ceux du plan. Le motif `industries_detruites` du Robotron vaut 2 points par
    industrie détruite par ses tirs et ses bombes (NBL-D99, NBL-D150) ; `populations_detruites` est recalculé
    par `_valid_result_robot_cargo`. Hors du profil, aucun de ces évènements.
    """
    fire = tuple(o for o in orders if o.action in WORLD_FIRE_ACTIONS)
    if not world_fire_supported(initial.profile):
        return not fire and not any(e.kind in WORLD_FIRE_KINDS for e in result.events)
    labels = [frame.phase for frame in result.phases]
    planned = ()
    actual, expected = Counter(), Counter()
    shooters = {o.subject for o in orders if o.action is Action.FIRE_PROTECTIONS}
    protection_losses = Counter()
    for e in result.events:
        if e.phase == "14" and e.kind in ("perte_vp_combat", "perte_vi_combat") and e.target in shooters:
            if type(e.amount) is not int or e.amount < 1:
                return False
            protection_losses[(e.subject, e.kind[6:8])] += e.amount
    if fire:
        if "14" not in labels[1:]:
            return False
        before = result.phases[labels.index("14") - 1]
        worlds, fleets = {w.id: w for w in before.worlds}, {f.id: f for f in before.fleets}
        # Lot H (NBL-D199) : les tirs sur les protections sont appliqués d'abord (« phase 1 ») ; le tir sur un monde
        # dont les protections sont aussi visées se calcule sur les VP et VI restants, lus sur leurs pertes publiées.
        for (ident, kind), amount in protection_losses.items():
            world = worlds.get(ident)
            if world is None or getattr(world, kind) < amount:
                return False
            worlds[ident] = replace(world, **{kind: getattr(world, kind) - amount})
        players = {p.id: p for p in result.players}
        aims = jihad_targets(result.jihad) if result.jihad else {}
        faiths = None
        try:
            if any(fleets[o.subject].owner != o.player for o in fire):
                return False
            if world_fire_martyrs_supported(initial.profile):
                # Lot « Martyrs » (NBL-D184) : convertis au poids 14 contrôlés, puis partage N / C, parts des tireurs
                # et martyrs recalculés par le même plan.
                planned, _ = plan_world_fire(fire, worlds, fleets, players, jihads=aims)
                shooting = {shot.world for shot in planned if shot.kind == "populations"}
                faiths = _faiths_before_fire(initial, result, before, shooting)
                if faiths is None:
                    return False
                planned, skipped = plan_world_fire(fire, worlds, fleets, players, jihads=aims,
                                                   converted={k: held for k, (_, held) in faiths.items()})
                if set(faiths) - {shot.world for shot in planned if shot.kind == "populations"}:
                    return False
            else:
                planned, skipped = plan_world_fire(fire, worlds, fleets, players, jihads=aims)
        except (KeyError, ValueError, IndexError):
            return False
        # Mondes robotisés au poids 14 : ouverture, puis prises et vidages du poids 5 (R6, R8).
        robotized = set(initial.robots or ())
        for e in result.events:
            if e.phase == "5" and e.kind in ("capture_robots", "robotisation_par_dechargement"):
                robotized.add(e.subject)
            elif e.phase == "5" and e.kind in ("monde_vide_apres_dechargement_de_robots",
                                               "monde_vide_apres_emigration_de_robots"):
                robotized.discard(e.subject)
        emptied = emptied_worlds(planned, worlds)
        if faiths is None:
            expected.update(("14", *e) for e in world_fire_events(planned, robotized, emptied))
        else:
            expected.update(("14", *e) for e in world_fire_events(planned, robotized, emptied, faiths, aims))
            # Lot S1-b (NBL-D284) : dans `complet/1`, les points relèvent du contrôle unique du barème.
            if not complete_supported(initial.profile) and not _valid_missionary_world_fire(
                    planned, players, aims, result, frozenset(fleets)):
                return False
        applied = {s.order.id for shot in planned for s in shot.shares}
        reasons = dict((o.id, reason) for o, reason in skipped)
        outcomes = {o.id: o for o in result.outcomes}
        for o in fire:
            out = outcomes.get(o.id)
            if out is None or out.applied != (o.id in applied) or (not out.applied and out.reason != reasons.get(o.id)):
                return False
    targeted = {shot.world for shot in planned}
    for e in result.events:
        if e.kind in WORLD_FIRE_KINDS or (e.kind in ("perte_vp_combat", "perte_vi_combat") and e.subject in targeted
                                          and e.target not in shooters):
            actual[(e.phase, e.kind, e.subject, e.player, e.target, e.amount)] += 1
    if actual != expected:
        return False
    roles = {p.id: p.role for p in result.players}
    industries = Counter()
    for e in result.events:
        if e.kind in ("industries_detruites_par_tir", "industries_detruites_par_bombe"):
            industries[e.player] += e.amount
    for score in (() if complete_supported(initial.profile) else result.scores):  # S1-b : barème unique.
        if roles.get(score.player) == "robotron":
            if dict(score.motives).get("industries_detruites") != 2 * industries[score.player]:
                return False
        elif "industries_detruites" in dict(score.motives):
            return False
    return True


def _valid_missionary_world_fire(planned, players, aims, result, fleet_ids=frozenset()) -> bool:
    """Lot « Martyrs » (NBL-D181) : points des tireurs recalculés depuis le plan.

    Empereur et Antiquaire : `populations_detruites` vaut −1 par population tuée par ses tirs sur les populations et
    détruite en cargaison (NBL-D116), seules sources de la chaîne. Missionnaire : chaque destruction de populations ou
    d'industries de sa cible de Jihad a sa trace `destruction_en_jihad`, et `destructions_en_jihad` vaut 2 points par
    destruction tracée (NBL-D64) ; les industries d'un tiers, même sur un monde corrompu par la cible (R02 § VI.4.1 :
    « vaisseaux et populations » seulement), n'ont pas de trace et comptent dans la borne basse de
    `destructions_en_combat` ; sans Jihad, celle-ci couvre ses destructions de VP, de VI, de populations et
    d'industries par ces tirs (D59 ; ses vaisseaux détruits au combat s'y ajoutent).
    """
    roles = {p.id: p.role for p in result.players}
    destroyed, holy, traced = Counter(), Counter(), Counter()
    for e in result.events:
        if e.kind in ("populations_tuees_par_tir", "populations_detruites_en_cargaison"):
            destroyed[e.player] += e.amount
        elif e.kind == "destruction_en_jihad":
            holy[e.player] += e.amount
            traced[(e.subject, e.player, e.target, e.amount)] += 1
    needed, ordinary, forbidden, possible = Counter(), Counter(), Counter(), Counter()
    for shot in planned:
        for share in shot.shares:
            o = share.order
            if roles.get(o.player) != "missionnaire":
                continue
            aim = aims.get(o.player)
            if aim is None:
                # Sans Jihad, toute destruction coûte un point (D59) : borne basse de `destructions_en_combat`.
                ordinary[o.player] += share.shield_lost + share.main_lost
                continue
            key = (o.subject, o.player, shot.world, share.main_lost)
            if share.main_lost and aim == shot.defender:
                needed[key] += 1
                possible[key] += 1
            elif share.main_lost and shot.kind != "populations":
                # Industries d'un tiers, même sur un monde corrompu par la cible : −1 (R02 § VI.4.1, D59).
                forbidden[key] += 1
                ordinary[o.player] += share.main_lost
            elif share.main_lost:
                possible[key] += 1  # Populations d'un tiers : +2 si le monde est corrompu par la cible.
            if share.shield_lost:
                possible[(o.subject, o.player, shot.world, share.shield_lost)] += 1  # VP, VI : vaisseaux.
    if needed - traced:
        return False
    for key in forbidden:
        # Une trace de plus que les destructions du plan qui peuvent la porter est une industrie d'un tiers comptée
        # +2 ; une flotte qui porte l'identifiant du monde peut aussi la porter (tir de flotte au poids 14).
        if key[2] not in fleet_ids and traced[key] > possible[key]:
            return False
    for score in result.scores:
        motives = dict(score.motives)
        if roles.get(score.player) in ("empereur", "antiquaire"):
            if motives.get("populations_detruites") != (-destroyed[score.player] if destroyed[score.player] else None):
                return False
        elif roles.get(score.player) == "missionnaire":
            if motives.get("destructions_en_jihad", 0) != 2 * holy[score.player]:
                return False
            if -motives.get("destructions_en_combat", 0) < ordinary[score.player]:
                return False
    return True


def _valid_complete_destructions(initial, orders, result) -> bool:
    """Lot S1-b (PC6, PC7, NBL-D284) : contrôle unique des destructions et de leurs points dans `complet/1`.

    Remplace, dans `complet/1` seulement, les recalculs partiels des motifs (`_valid_result_world_fire`,
    `_valid_missionary_world_fire`, `_valid_result_robot_cargo`, `_valid_destroyed_populations`), écrits chacun pour
    les sources de sa chaîne. Les traces internes du barème (`bareme:<moyen>:<nature>[:jihad]`) sont recoupées, moyen
    par moyen, avec les évènements publiés : tirs sur les protections (pertes de VI et VP imputées à la flotte
    tireuse), tirs sur un monde (pertes de VP et VI, populations et industries détruites), robots
    (`populations_tuees` des poids 5 et 14), bombes (populations, industries, protections), cargaisons
    (`populations_detruites_en_cargaison`), embuscades (pertes de VC et VT par auteure) et tirs de flotte (pertes de
    VC et VT : exactes pour un tir isolé, total par victime et par monde pour un tir concentré, chaque part portée par
    un tireur de cette victime) ; auteurs et victimes sont les propriétaires de l'état qui précède le poids 14. La
    décision de Jihad de chaque trace est recalculée (cible du Jihad, monde corrompu sur les compteurs d'ouverture,
    NBL-D64, NBL-D181), puis tous les motifs du barème (`destruction_scores.MOTIVES`) sont recalculés depuis les
    traces et comparés aux motifs publiés de chaque joueur.
    """
    if not complete_supported(initial.profile):
        # Revue de S1 (m1, NBL-D312) : contrôle non gardé par le profil, à dessein. Le moteur n'écrit ces traces que
        # dans `_complete_destruction_scores` (`complet/1`) : aucun profil existant n'en produit, et une reprise
        # réelle n'est jamais refusée ici ; seule une trace injectée l'est.
        return not any(isinstance(e.kind, str) and e.kind.startswith(_bareme.TRACE + ":") for e in result.events)
    roles = {p.id: p.role for p in result.players}
    traces = []
    try:
        for e in result.events:
            found = _bareme.parse_trace(e.kind)
            if found is None:
                continue
            means, nature, holy = found
            if e.phase != "14" or e.player not in roles or (e.target is not None and e.target not in roles):
                return False
            traces.append(_bareme.Destruction(e.player, means, nature, e.amount, e.target, e.subject, holy))
    except ValueError:
        return False
    labels = [frame.phase for frame in result.phases]
    if "14" in labels[1:]:
        before = result.phases[labels.index("14") - 1]
        fleets, worlds = {f.id: f for f in before.fleets}, {w.id: w for w in before.worlds}
    elif traces:
        return False
    else:
        fleets, worlds = {}, {}
    actions = {}
    for o in orders:
        if o.action is Action.FIRE_PROTECTIONS or o.action in WORLD_FIRE_ACTIONS:
            actions[o.subject] = "tir_protections" if o.action is Action.FIRE_PROTECTIONS else "tir_monde"
    expected, isolated, grouped = Counter(), Counter(), Counter()
    step = None
    try:
        for e in result.events:
            if e.phase in ("5", "14") and e.kind in _engine.EVENT_DESTRUCTIONS and e.amount and e.player is not None:
                means, nature = _engine.EVENT_DESTRUCTIONS[e.kind]
                expected[(means, nature, e.player, e.target, e.subject)] += e.amount
            if e.phase != "14":
                continue
            if e.kind in ("populations_tuees_par_tir", "industries_detruites_par_tir"):
                nature = "populations" if e.kind == "populations_tuees_par_tir" else "industries"
                expected[("tir_monde", nature, e.player, e.target, e.subject)] += e.amount
            elif e.kind in ("perte_vi_combat", "perte_vp_combat") and e.target in actions:
                expected[(actions[e.target], "vaisseaux", fleets[e.target].owner, e.player, e.subject)] += e.amount
            elif e.kind == "populations_detruites_en_cargaison":
                victim = fleets[e.target]
                expected[("cargaison", "populations", e.player, victim.owner, victim.world)] += e.amount
            elif e.kind == "embuscade":
                step = e.target
            elif e.kind in ("perte_vc_embuscade", "perte_vt_embuscade"):
                shooter = fleets.get(e.target)
                owner = (shooter.owner if shooter is not None and shooter.world == step
                         else worlds[e.target].owner)
                expected[("embuscade", "vaisseaux", owner, e.player, step)] += e.amount
            elif e.kind in ("perte_vc_combat", "perte_vt_combat"):
                site = fleets[e.subject].world
                if e.target is None:
                    grouped[(e.player, site)] += e.amount
                else:
                    isolated[(fleets[e.target].owner, e.player, site)] += e.amount
    except (KeyError, TypeError):
        return False
    actual, fired = Counter(), Counter()
    for t in traces:
        if t.means == "tir":
            fired[(t.author, t.victim, t.site)] += t.count
        else:
            actual[(t.means, t.nature, t.author, t.victim, t.site)] += t.count
    if actual != +expected or any(t.means == "tir" and t.nature != "vaisseaux" for t in traces):
        return False
    # Seconde revue de S1 (NBL-D315) : une destruction par les robots ou par la bombe porte une trace par évènement
    # publié (`complete_destructions`) : mêmes traces, une à une, et non leur seule somme par auteur.
    single = Counter((means, nature, e.player, e.target, e.subject, e.amount)
                     for e in result.events
                     if e.phase in ("5", "14") and e.kind in _engine.EVENT_DESTRUCTIONS and e.amount
                     and e.player is not None
                     for means, nature in (_engine.EVENT_DESTRUCTIONS[e.kind],))
    if single != Counter((t.means, t.nature, t.author, t.victim, t.site, t.count) for t in traces
                         if t.means in ("robots", "bombe")):
        return False
    rest = Counter(fired)
    rest.subtract(isolated)
    if any(n < 0 for n in rest.values()):
        return False
    shots = {(e.player, fleets[e.target].owner, fleets[e.target].world) for e in result.events
             if e.phase == "14" and e.kind == "tir_flotte" and e.target in fleets}
    share = Counter()
    for (author, victim, site), n in rest.items():
        if n:
            if (author, victim, site) not in shots:
                return False
            share[(victim, site)] += n
    if share != +grouped:
        return False
    aims = jihad_targets(result.jihad)
    corrupted = _engine.destruction_site_corrupted(_engine.corruption_index(initial.jihad),
                                                   {ident: w.owner for ident, w in worlds.items()})
    if any(t.holy != _bareme.holy_destruction(t, roles[t.author], aims, corrupted) for t in traces):
        return False
    owners = {e.subject: e.target for e in result.events if e.kind == "monde_bombe"}
    drops = [_bareme.Drop(e.player, e.target, owners.get(e.target)) for e in result.events
             if e.kind == "largage_bombe"]
    if any(d.author not in roles for d in drops):
        return False
    motives = _bareme.destruction_motives(traces, drops, roles, aims)
    for score in result.scores:
        published = {name: points for name, points in score.motives if name in _bareme.MOTIVES}
        if published != motives.get(score.player):
            return False
    return True


# Lot S1-c (bloc 8, NBL-D297) : changements de propriétaire d'une flotte publiés par un évènement.
_FLEET_OWNER_EVENTS = frozenset(("piratage_flotte", "cadeau_flotte", "capture_flotte_vide", "neutralisation_flotte_vide"))


def _valid_complete_registers(initial, orders, result) -> bool:
    """Lot S1-c (bloc 8, NBL-D297) : registres réunis de `complet/1`, recoupés entre eux et avec l'état final.

    Les contrefaçons croisées du générateur (`partie_complete_mesure.py --contrefacons`) passaient sur trois familles
    que chaque chaîne laissait à une autre : propriétaire final d'une flotte, motifs lus sur l'état final, registre de
    l'Explorateur. Dans `complet/1` seulement :

    - une flotte de l'ouverture qui change de propriétaire le fait par un évènement publié (piratage, cadeau, capture
      ou neutralisation d'une flotte vide) vers ce propriétaire (ou le neutre) ;
    - les motifs que la mise au point lit sur l'état final sont recalculés : Empereur (populations sans les robots,
      industries, industries actives, capacité minière hors pillage), Pirate (flottes possédées), Missionnaire (mondes
      possédés, mondes entièrement convertis, convertis), Robotron (mondes robotisés) ;
    - registre de l'Explorateur : compteurs E (ouverture, plus chaque mise en valeur du poids 12, puis les
      observations de la mise au point, recalculées par `settle_explorers` sur l'état final), croissance (ouverture plus
      les VC de MEVA P, lus sur le plafond du cadre du poids 12 : +5 par VC), mémoire des Explorateurs, potentiels
      d'exploration et leurs motifs ; avance minière (`_valid_meva_mining`).
    """
    if not complete_supported(initial.profile):
        return True
    final = result.final
    opening = {f.id: f.owner for f in initial.fleets}
    explained = defaultdict(set)
    for e in result.events:
        if e.kind in _FLEET_OWNER_EVENTS:
            explained[e.subject].add(None if e.kind == "neutralisation_flotte_vide" else
                                     e.target if e.kind == "cadeau_flotte" else e.player)
    for f in final.fleets:
        if f.id in opening and f.owner != opening[f.id] and f.owner not in explained[f.id]:
            return False
    roles = {p.id: p.role for p in result.players}
    robots = set(result.robots or ())
    faithful = defaultdict(dict)
    for c in result.converts or ():
        faithful[c.faith][c.world] = c.count
    for score in result.scores:
        motives = dict(score.motives)
        owned = [w for w in final.worlds if w.owner == score.player]
        role = roles.get(score.player)
        expected = {}
        if role == "empereur":
            expected = {"populations": sum(w.population for w in owned if w.id not in robots) // 10,
                        "industries": sum(w.industries for w in owned),
                        "industries_actives": sum(w.active for w in owned),
                        "capacite_miniere": sum(w.mining_capacity for w in owned
                                                if not getattr(w, "plunder_countdown", 0))}
        elif role == "pirate":
            expected = {"flottes_possedees": 5 * sum(f.owner == score.player for f in final.fleets)}
        elif role == "missionnaire":
            mine = faithful[score.player]
            expected = {"mondes_possedes": 5 * len(owned),
                        "mondes_convertis": 20 * sum(mine.get(w.id) == w.population for w in owned),
                        "convertis": sum(mine.values()) // 10}
        elif role == "robotron":
            expected = {"mondes_robotises": 20 * sum(w.id in robots for w in owned)}
        # Lot S1-d (NBL-D304) : ces motifs sont publiés à chaque tour, même à zéro ; un motif retiré est refusé.
        if any(motives.get(name) != value for name, value in expected.items()):
            return False
        if score.total != next(p.score for p in initial.players if p.id == score.player) + score.delta:
            return False
    if not _valid_complete_final_scores(initial, result):
        return False
    if result.jihad is not None and initial.jihad is not None:
        # Lot S1-d (NBL-D304) : compteurs de possession et premiers propriétaires du registre du Jihad (NBL-D65),
        # refaits par la mise au point sur le registre d'ouverture, l'état final et les captures publiées.
        from ._jihad_turn import settle_counters
        if settle_counters(JihadLedger(result.jihad.jihads, initial.jihad.worlds), final.worlds,
                           result.events).worlds != result.jihad.worlds:
            return False
    ledger, before = result.exploration, initial.exploration
    if ledger is None or before is None:
        return True
    from ._exploration_turn import settle_explorers
    labels = [frame.phase for frame in result.phases]
    caps_after = caps_before = {}
    if "12" in labels:
        last = len(labels) - 1 - labels[::-1].index("12")
        caps_after = {w.id: w.cap for w in result.phases[last].worlds}
        caps_before = {w.id: w.cap for w in result.phases[last - 1].worlds}
    counts, growth = Counter(dict(before.counts)), Counter(dict(getattr(before, "growth", ())))
    for e in result.events:
        if e.kind == "mise_en_valeur":
            counts[e.subject] += e.amount
            raised = caps_after.get(e.subject, 0) - caps_before.get(e.subject, 0)
            if raised % 5 or not 0 <= raised // 5 <= e.amount:
                return False
            growth[e.subject] += raised // 5
    if hasattr(ledger, "growth") and dict(ledger.growth) != {k: v for k, v in growth.items() if v}:
        return False
    if hasattr(ledger, "mining") and not _valid_meva_mining(initial, result, caps_before, caps_after, labels):
        return False
    meva = {s.player: dict(s.motives).get("mises_en_valeur", 0) for s in result.scores}
    if hasattr(ledger, "growth"):
        # Lot S1-d (NBL-D304) : points des mises en valeur (R02 § VI.6 p. 33 : 20 par MEVA appliquée), repartagés
        # entre les sacrifices publiés de chaque monde avec les tirages du résultat.
        expected_meva = _meva_points(result)
        if expected_meva is None or any(meva[entry.player] != expected_meva[entry.player]
                                        for entry in before.explorers if entry.player in meva):
            return False
    bare = replace(result, scores=tuple(replace(s, motives=tuple(m for m in s.motives if m[0] not in (
        "localisations", "observations", "potentiel_exploration", "mises_en_valeur"))) for s in result.scores))
    try:
        motives, expected = settle_explorers(bare, replace(ledger, explorers=before.explorers,
                                                           counts=tuple(sorted((k, v) for k, v in counts.items())),
                                                           starts=before.starts),
                                             meva if hasattr(ledger, "growth") else None)
    except (ValueError, KeyError, TypeError):
        return False
    if (expected.counts, expected.explorers, expected.starts) != (ledger.counts, ledger.explorers, ledger.starts):
        return False
    for score in result.scores:
        if score.player in motives:
            published = tuple(m for m in score.motives if m[0] in (
                "localisations", "observations", "potentiel_exploration", "mises_en_valeur"))
            if published != motives[score.player]:
                return False
    return True


def _meva_points(result):
    """Lot S1-d (NBL-D304) : points des MEVA par joueur, comme `meva.settle_meva` (20 points par VC appliqué, partagés
    au prorata des VC sacrifiés, D35), depuis les évènements `sacrifice_meva` et `mise_en_valeur` du poids 12 et les
    tirages du résultat. `None` si un tirage manque."""
    from .score_split import SplitContext, split_points
    drawn = {d.key: d for d in result.draws}

    def draw(key, bound):
        d = drawn.get(key)
        if d is None or d.bound != bound:
            raise LookupError(key)
        return d.value

    given, applied = defaultdict(Counter), {}
    for e in result.events:
        if e.phase == "12" and e.kind == "sacrifice_meva":
            given[e.target][e.player] += e.amount
        elif e.kind == "mise_en_valeur":
            applied[e.subject] = e.amount
    points = Counter()
    try:
        for world in sorted(given):
            points.update(dict(split_points(SplitContext(result.game, result.turn, "12", "points-meva", world),
                                            20 * applied.get(world, 0), given[world], draw).points))
    except (ValueError, LookupError, TypeError):
        return None
    return points


# Lot S1-d (NBL-D304) : vocabulaire fermé des motifs de score de `complet/1`.
_TREASURE_MOTIVES = ("tresors_ordinaires", "tresors_speciaux", "tresors_musees", "tresors_familles",
                     "bonus_final_musees", "bonus_final_familles", "bonus_final_tomes", "bonus_final_collections")
_COMPLETE_MOTIVES = frozenset((
    "populations", "industries", "industries_actives", "capacite_miniere", "livraisons_mp", "flottes_possedees",
    "mondes_possedes", "mondes_convertis", "convertis", "mondes_robotises", "martyrs", "pillages",
    "localisations", "observations", "potentiel_exploration", "mises_en_valeur",
) + _bareme.MOTIVES + _TREASURE_MOTIVES)
_ROLE_MOTIVES = {
    "populations": "empereur", "industries": "empereur", "industries_actives": "empereur",
    "capacite_miniere": "empereur", "livraisons_mp": "marchand", "flottes_possedees": "pirate",
    "mondes_possedes": "missionnaire", "mondes_convertis": "missionnaire", "convertis": "missionnaire",
    "martyrs": "missionnaire", "mondes_robotises": "robotron", "localisations": "explorateur",
    "observations": "explorateur", "potentiel_exploration": "explorateur", "mises_en_valeur": "explorateur",
}


def _valid_complete_final_scores(initial, result) -> bool:
    """Lot S1-d (PC9, NBL-D302 à NBL-D304) : scores de `complet/1`, tour terminal compris.

    Le classement final n'est pas conservé : `GamePublication.own_archive` le déduit des totaux du dernier tour
    publié. Il suffit donc que chaque total soit le score d'ouverture plus les motifs (contrôlé par l'appelant) et que
    chaque motif soit recalculé ou borné :

    - vocabulaire fermé, un motif au plus par nom, chaque motif de classe réservé à sa classe (R02 § VI.1 à VI.7 ;
      `pillages` vaut pour toutes : −40 au pilleur qui n'est pas Pirate) ;
    - points des trésors, des musées et des familles recalculés sur l'inventaire et l'état final ; bonus finaux
      (musées, familles, tomes, collections : R02 § III.6 p. 13, § VI.3 pp. 28–29) recalculés au dernier tour et
      refusés à tout autre tour. Aucune autre classe n'a de bonus final : tout autre nom est hors du vocabulaire.
    """
    final = result.final
    players = {p.id: p for p in result.players}
    worlds, fleets = {w.id: w for w in final.worlds}, {f.id: f for f in final.fleets}
    treasures = result.treasures or ()
    try:
        ordinary = _treasures.treasure_motives(treasures, players, worlds, fleets) if treasures else {}
        collections = _treasures.collection_motives(
            treasures, players, worlds, fleets, final=initial.turn == initial.final_turn,
            families_supported=_engine.treasure_families_supported(initial.profile)) if treasures else {}
    except (ValueError, KeyError, TypeError):
        return False
    for score in result.scores:
        names = [name for name, _ in score.motives]
        if len(set(names)) != len(names) or not set(names) <= _COMPLETE_MOTIVES:
            return False
        player = players.get(score.player)
        if player is None or any(_ROLE_MOTIVES.get(name, player.role) != player.role for name in names):
            return False
        if any(type(points) is not int for _, points in score.motives):
            return False
        published = tuple(m for m in score.motives if m[0] in _TREASURE_MOTIVES)
        if published != ordinary.get(score.player, ()) + collections.get(score.player, ()):
            return False
    return True



def _valid_complete_bombs(initial, orders, result, before, after) -> bool:
    """Revue de S1 (B2 e, f, h ; NBL-D310) : largages et mondes bombés de `complet/1`, recalculés.

    `before`, `after` : cadres qui encadrent le poids 14. Les `largage_bombe` sont exactement les `DROP_BOMB` du lot
    gelé (tous appliqués, NBL-D97), au nom de leur auteur, sur le monde d'orbite de la flotte au cadre « 14 ». Chaque
    monde bombé porte un seul `monde_bombe` : au nom du premier largueur du lot (de la première flotte si plusieurs
    joueurs, NBL-D239), avec pour cible le propriétaire du monde au moment du largage et pour montant sa population
    d'alors. Le monde du largage est celui du cadre qui précède « 14 », après les tirs du même poids (populations ou
    robots tués, industries détruites, VP et VI perdus, monde vidé donc neutre) : aucune autre règle ne touche un
    monde bombé avant sa bombe (les attaques de robots y attendent la bombe, NBL-D239). Les totaux détruits par
    nature (humains ou robots, industries, protections, MP) sont ceux de ce monde.
    """
    worlds = {w.id: w for w in before.worlds}
    positions = {f.id: f.world for f in after.fleets}
    drops = [o for o in orders if o.action is Action.DROP_BOMB]
    published = [e for e in result.events if e.kind == "largage_bombe"]
    if len({o.subject for o in drops}) != len(drops) or sorted(
            ("14", o.subject, o.player, positions.get(o.subject)) for o in drops) != sorted(
            (e.phase, e.subject, e.player, e.target) for e in published):
        return False  # Comparés en multi-ensemble : l'ordre des largages est celui du moteur, pas celui du lot gelé.
    droppers = defaultdict(list)
    for o in drops:
        droppers[positions[o.subject]].append((o.subject, o.player))
    hits = [e for e in result.events if e.kind == "monde_bombe"]
    if sorted(e.subject for e in hits) != sorted(droppers) or any(e.phase != "14" for e in hits):
        return False
    robotized = _robotized_before_fourteen(initial, result)
    kinds = dict(_BOMB_PARTS)
    bombed = {w.id: w for w in after.worlds}
    for hit in hits:
        w = worlds.get(hit.subject)
        if w is None:
            return False
        if isinstance(bombed.get(hit.subject), PlunderedWorld):
            # NBL-D319 : un monde bombé est « vierge de pillage » (R02 § VII.1.4 p. 39). Ce contrôle ne voit que le
            # cadre « 14 » ; les cadres suivants, cadre final compris, sont tenus par `_complete_anchor_fault`
            # (NBL-D324).
            return False
        population, industries, ships, owner = w.population, w.industries, w.vi + w.vp, w.owner
        robots = hit.subject in robotized
        totals = Counter()
        for e in result.events:
            if e is hit:
                break
            if e.phase != "14" or e.subject != hit.subject or (e.amount is not None and type(e.amount) is not int):
                continue
            if e.kind in ("populations_tuees_par_tir", "robots_detruits_par_tir"):
                population -= e.amount
            elif e.kind == "industries_detruites_par_tir":
                industries -= e.amount
            elif e.kind in ("perte_vi_combat", "perte_vp_combat"):
                ships -= e.amount
            elif e.kind == "monde_vide_apres_tir":
                owner, robots = None, False
        for e in result.events:
            if e.phase == "14" and e.subject == hit.subject and e.kind in kinds:
                if type(e.amount) is not int or e.amount < 1:
                    return False
                totals[kinds[e.kind]] += e.amount
        present = droppers[hit.subject]
        first = min(present)[1] if len({p for _, p in present}) > 1 else present[0][1]
        if (hit.player, hit.target, hit.amount) != (first, owner, population):
            return False
        if dict(totals) != {name: n for name, n in (
                ("robots" if robots else "humans", population), ("industries", industries), ("ships", ships),
                ("mp", w.mp)) if n}:
            return False
    return True


def _valid_complete_fleet_fire(initial, orders, result, before, after):
    """Revue de S1 (B2 g, h ; NBL-D311) : tirs de flotte de `complet/1`, recalculés pour les tirs publiés.

    Les tirs partis sont lus des `tir_flotte` publiés (le déclenchement des tirs conditionnels n'est pas refait,
    NBL-D226), chacun rattaché à un ordre de tir du lot gelé. Pour chaque cible, la perte est recalculée comme
    `resolve_combat_shots` : forces des flottes du cadre qui précède « 14 », fiches du résultat, +4 du Jihad
    (NBL-D63), cargaison de la cible (MP du cadre, populations du registre final plus ses pertes de combat), fuite de
    la cible qui se déplace (NBL-D165) ; tir isolé (`resolve_exchange`) ou concentré (`resolve_concentrated`, D11).
    Sont exactement ceux du calcul : VC et VT perdus, MP et populations perdues (NBL-D115), `tir_concentre`, et, pour
    une cible qui ne se déplace pas, ses VC et VT au cadre « 14 ». Rend les destructions attendues par
    (auteur, victime, monde) : perte d'un tir isolé à son tireur, parts d'un tir concentré au prorata des puissances
    exactes (`split_grouped_loss`, NBL-D60, NBL-D68), et les populations transportées détruites par tireur
    (NBL-D116, NBL-D134) ; `None` si un évènement publié s'écarte du calcul.
    """
    from ._combat_turn import _force, attack_power, jihad_bonus, split_grouped_loss
    from .duel import resolve_concentrated, resolve_exchange
    fleets = {f.id: f for f in before.fleets}
    final = {f.id: f for f in after.fleets}
    players = {p.id: p for p in result.players}
    aims = jihad_targets(result.jihad)
    fire = {(o.subject, o.target): o for o in orders if o.action in COMBAT_ACTIONS}
    events = [e for e in result.events if e.phase == "14"]
    incoming = defaultdict(list)
    for e in events:
        if e.kind == "tir_flotte":
            order = fire.get((e.subject, e.target))
            if order is None or order.player != e.player or e.subject in incoming[e.target]:
                return None
            incoming[e.target].append(e.subject)
    carried = Counter()
    for register in (result.population_cargo, result.convert_cargo, result.robot_cargo):
        for entry in register or ():
            carried[entry.fleet] += entry.count
    lost = defaultdict(Counter)
    grouped_events = Counter()
    for e in events:
        if e.kind in ("perte_vc_combat", "perte_vt_combat", "perte_mp_combat", "perte_n_combat", "perte_c_combat",
                      "perte_r_combat"):
            if type(e.amount) is not int or e.amount < 1:
                return None
            lost[e.subject][e.kind[6:-7]] += e.amount
            if e.kind in _CARGO_LOSSES:
                carried[e.subject] += e.amount
        elif e.kind == "tir_concentre":
            grouped_events[(e.subject, e.amount)] += 1
    if set(lost) - set(incoming):
        return None
    movers = {o.subject for o in orders if o.action in _engine.MOVEMENTS}
    static = movers | {o.subject for o in orders if o.action is Action.ROBOT_ATTACK}
    tir, cargo, grouped = Counter(), Counter(), Counter()
    try:
        for target, firing in sorted(incoming.items()):
            second = fleets[target]
            firing = sorted(firing)
            people = carried[target]
            force = _force(second, players[second.owner], carried=people)
            if len(firing) > 1:
                survivor, damage = resolve_concentrated(tuple(
                    _force(fleets[i], players[fleets[i].owner], jihad_bonus(aims, fleets[i].owner, second.owner))
                    for i in firing), force, fleeing=target in movers)
                grouped[(target, len(firing))] += 1
            else:
                first = fleets[firing[0]]
                shot = resolve_exchange(_force(first, players[first.owner],
                                               jihad_bonus(aims, first.owner, second.owner)),
                                        force, a_fires=True, b_fires=False, b_flees=target in movers)
                survivor, damage = shot.b, shot.at_b
            gone = people - min(people, survivor.cargo)
            found = lost[target]
            if ((found["vc"], found["vt"], found["mp"], found["n"] + found["c"] + found["r"])
                    != (damage.vc_lost, damage.vt_lost, damage.cargo_lost - gone, gone)):
                return None
            if target not in static:
                now = final.get(target)
                if now is None or (now.vc, now.vt) != (survivor.vc, survivor.vt):
                    return None
            powers = tuple((i, attack_power(fleets[i], players[fleets[i].owner],
                                            jihad_bonus(aims, fleets[i].owner, second.owner))) for i in firing)
            ships = damage.vc_lost + damage.vt_lost
            if len(firing) > 1:
                shares = split_grouped_loss(ships, powers)
                killed_n = split_grouped_loss(found["n"], powers)
                killed_c = split_grouped_loss(found["c"], powers)
            else:
                shares, killed_n, killed_c = {firing[0]: ships}, {firing[0]: found["n"]}, {firing[0]: found["c"]}
            for ident in firing:
                author = fleets[ident].owner
                if fire[(ident, target)].player != author:
                    return None
                if shares[ident]:
                    tir[(author, second.owner, second.world)] += shares[ident]
                if killed_n[ident] + killed_c[ident]:
                    cargo[(ident, author, target, killed_n[ident] + killed_c[ident])] += 1
    except (KeyError, ValueError, TypeError, AttributeError):
        return None
    if grouped != grouped_events:
        return None
    published = Counter((e.subject, e.player, e.target, e.amount) for e in events
                        if e.kind == "populations_detruites_en_cargaison")
    if published != cargo:
        return None
    return tir


def _valid_complete_final_frame(initial, orders, result) -> bool:
    """Revue de S1 (B2 i ; NBL-D312) : population et industries finales de `complet/1`, bornées par la mise au point.

    - La mise au point ne change que la population (croissance), les industries actives, les MP et la mine : chaque
      monde garde, du cadre précédent au cadre final, son propriétaire, ses industries, son plafond, ses VI et ses VP.
    - La population finale est celle du cadre précédent plus la croissance publiée (`croissance`). Une croissance est
      recalculée comme la résolution (R02 § III.1.5 : 10 %, ou 10 % + 2,5 % par VC de MEVA P au registre, arrondi tiré
      au sort, plafond) avec le tirage du résultat ; elle est nulle sur un monde robotisé, pillé ce tour ou à son
      plafond. Si le tirage de croissance du monde figure au résultat, la croissance vaut exactement ce calcul.
    - Seconde revue de S1 (B-3, NBL-D316) : un monde n'est « touché » que par un ordre du lot gelé dont l'effet peut
      changer sa population ou ses industries (`_complete_touched_worlds`). Un monde dont aucun ordre ne peut changer
      la population garde, jusqu'à la mise au point, sa population d'ouverture moins la mortalité de surpopulation
      publiée. Dans tous les cadres, les industries d'un monde valent au plus celles de l'ouverture plus les
      industries que les ordres du lot gelé y construisent, et au moins celles de l'ouverture si aucun tir sur les
      industries ni aucune bombe ne part de son orbite.
    - Troisième revue de S1 (M2, NBL-D327) : le pillage ne « touche » plus un monde. Un monde dont le seul ordre qui
      change la population est un pillage garde sa population d'ouverture (moins la mortalité publiée) jusqu'au cadre
      « capture », puis cette population moins la perte rejouée du pillage du cadre « 16 » à la mise au point.

    Limite (NBL-D226, NBL-D327) : une croissance retirée sans tirage (monde donné pour capturé) reste lue des cadres.
    Sur un monde touché par un autre ordre (robots construits ou transformés, émigration, déchargement ou chargement
    de populations, tir sur les populations, attaque de robots, bombe), la population de tous les cadres qui
    précèdent la mise au point reste lue du résultat : l'effet d'une émigration ou d'un déchargement y est
    falsifiable. Dans les bornes ci-dessus, les industries d'un monde le restent aussi : une industrie construite par
    le lot peut être retirée, une industrie refusée au budget ajoutée.
    """
    if len(result.phases) < 2 or result.phases[-1].phase != "mise_au_point":
        return False
    last = {w.id: w for w in result.phases[-1].worlds}
    previous = {w.id: w for w in result.phases[-2].worlds}
    if set(last) != set(previous):
        return False
    grown = Counter()
    for e in result.events:
        if e.kind == "croissance":
            if e.phase != "mise_au_point" or type(e.amount) is not int or e.amount < 1 or e.subject not in last:
                return False
            grown[e.subject] += e.amount
    drawn = {d.key: d for d in result.draws}
    bonus = dict(getattr(result.exploration, "growth", ()) or ())
    robots = set(result.robots or ())
    plundered = {e.subject for e in result.events if e.kind == "pillage_monde"}
    for ident, w in last.items():
        old = previous[ident]
        if (w.owner, w.industries, w.cap, w.vi, w.vp) != (old.owner, old.industries, old.cap, old.vi, old.vp):
            return False
        if w.population - old.population != grown[ident]:
            return False
        extra = bonus.get(ident, 0)
        if extra:
            (whole, rest), label, bound = divmod(old.population * (4 + extra), 40), "croissance_meva", 40
        else:
            (whole, rest), label, bound = divmod(old.population, 10), "croissance", 10
        draw = drawn.get((result.game, result.turn, "mise_au_point", label, ident, 0))
        if draw is not None and (draw.bound != bound or not rest or old.population + whole >= old.cap):
            return False
        if grown[ident] or draw is not None:
            if ident in robots or ident in plundered or old.population >= old.cap:
                return False
            if rest and old.population + whole < old.cap:
                if draw is None:
                    return False
                whole += draw.value < rest
            if grown[ident] != min(old.cap, old.population + whole) - old.population:
                return False
    peopled, built, razed = _complete_touched_worlds(initial, orders, result)
    died, looted = Counter(), Counter()
    for e in result.events:
        if e.kind == "mortalite_surpopulation" and type(e.amount) is int:
            died[e.subject] += e.amount
        elif e.kind == "pillage_monde" and type(e.amount) is int:
            looted[e.subject] += e.amount  # Perte rejouée par `_valid_complete_cargo_flows` (NBL-D315).
    opening = {w.id: w for w in initial.worlds}
    labels = [frame.phase for frame in result.phases]
    sixteen = labels.index("16") if "16" in labels else len(labels)
    for index, frame in enumerate(result.phases):
        for w in frame.worlds:
            start = opening.get(w.id)
            if start is None:
                return False
            if w.industries > start.industries + built[w.id]:
                return False
            if w.industries < start.industries and w.id not in razed:
                return False
            if (index < len(result.phases) - 1 and w.id not in peopled
                    and w.population != start.population - died[w.id] - (looted[w.id] if index >= sixteen else 0)):
                return False
    return True


# Seconde revue de S1 (B-3, NBL-D316) : ordres qui changent la population d'un monde avant la mise au point, par effet.
# Monde sujet : robots construits (arrivés au poids 5) ou transformés. Monde sujet et monde cible : émigrations. Monde
# d'orbite de la flotte sujette : déchargements du poids 5, chargements du poids 13, tir sur les populations, attaque
# de robots et bombe du poids 14. Le pillage n'en est plus (NBL-D327) : sa perte, rejouée, est retirée à partir du
# cadre « 16 » (`_valid_complete_final_frame`).
_PEOPLE_WORLD_ORDERS = _engine.ROBOT_ACTIONS
_PEOPLE_MOVE_ORDERS = _engine.EMIGRATIONS | frozenset((Action.EMIGRATE_ROBOTS,))
_PEOPLE_ORBIT_ORDERS = (_engine.POPULATION_UNLOADS | _engine.POPULATION_LOADS
                        | frozenset((Action.FIRE_POPULATIONS, Action.ROBOT_ATTACK, Action.DROP_BOMB)))
# Ordres qui détruisent des industries sur le monde d'orbite de la flotte sujette (poids 14).
_INDUSTRY_RAZING_ORDERS = frozenset((Action.FIRE_INDUSTRIES, Action.DROP_BOMB))


def _complete_touched_worlds(initial, orders, result):
    """Seconde revue de S1 (B-3, NBL-D316) : mondes dont un ordre du lot gelé peut changer la population ou les
    industries, dressés par l'effet de chaque action dans la résolution (`coloniser.resolve_turn`).

    Rend (mondes dont la population peut changer avant la mise au point, industries qu'un monde peut gagner au plus,
    mondes dont des industries peuvent être détruites). Aucune autre action ne change la population ni les industries
    d'un monde : ni posture, ni nom, ni déclaration, ni Jihad, ni sondage, ni recherche, ni construction de
    vaisseaux, ni plafond, ni transfert de vaisseaux ou de protections, ni MP, PC ou trésor, ni déplacement (capture,
    conversion et blocage changent le propriétaire, les convertis ou l'activité, pas la population ni les industries),
    ni tir sur une flotte ou sur des protections, ni cadeau, ni mise en valeur (plafond et avance minière ; la
    croissance attend la mise au point). Le monde d'orbite d'une flotte est celui de l'ouverture et de tout cadre du
    résultat (un déplacement ou une sortie de trou noir du poids 14).
    """
    orbits = defaultdict(set)
    for f in initial.fleets:
        orbits[f.id].add(f.world)
    for frame in result.phases:
        for f in frame.fleets:
            orbits[f.id].add(f.world)
    peopled, razed, built = set(), set(), Counter()
    for o in orders:
        amount = o.amount if type(o.amount) is int and o.amount > 0 else 0
        if o.action in _PEOPLE_WORLD_ORDERS:
            peopled.add(o.subject)
        elif o.action in _PEOPLE_MOVE_ORDERS:
            peopled.update((o.subject, o.target))
        elif o.action in _PEOPLE_ORBIT_ORDERS:
            peopled |= orbits.get(o.subject, set())
        if o.action in _engine.INDUSTRY_ACTIONS:
            built[o.subject] += amount
        elif o.action is Action.ROBOTS_TO_INDUSTRY:
            built[o.subject] += amount // _engine.ROBOT_TRANSFORMS[o.action][1]
        elif o.action in _INDUSTRY_RAZING_ORDERS:
            razed |= orbits.get(o.subject, set())
    return peopled, built, razed


# Troisième revue de S1 (NBL-D324 à NBL-D326) : cadres de `complet/1`, dans l'ordre de `coloniser.resolve_turn`. Chaque
# cadre dépend du seul profil : la suite est la même à tous les tours.
_COMPLETE_FRAMES = ("initialisation", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "12", "13", "14",
                    "capture", "16", "piratage", "17", "mise_au_point")
# Cadres où le stock de MP d'un monde baisse d'un montant lu du résultat : constructions et recherches (« 3 »),
# plafond (« 4 »), émigrations (« 5 »), industries (« 6 »).
_MP_SPENDING_FRAMES = frozenset(("3", "4", "5", "6"))
# Évènements qui portent une quantité de MP, et leur cadre.
_MP_EVENT_FRAMES = {"chargement_mp": "13", "perte_mp_sondage": "2", "dechargement_pc": "9",
                    "extraction_mp": "mise_au_point"}


def _plunder_history(world):
    """Historique de pillage d'un monde : (rang, délai `Pi`), ou `None` pour un monde jamais pillé ou bombé depuis."""
    return (world.plunder_count, world.plunder_countdown) if isinstance(world, PlunderedWorld) else None


def _complete_anchor_fault(initial, orders, result, players):
    """Troisième revue de S1 (NBL-D324 à NBL-D326) : historique de pillage, stock de MP des mondes et cargaison de MP
    des flottes de `complet/1`, ancrés à l'instantané et suivis de cadre en cadre. Rend `None`, ou le nom du contrôle
    qui échoue (pour les mesures ; la reprise ne publie pas ce nom).

    Chaque règle vient de la lecture de `coloniser.resolve_turn` et a été mesurée sur des résolutions réelles avant
    d'être posée (§ 5.8.12) : aucune autre étape ne change ces grandeurs.

    - Cadres : la suite des cadres est `_COMPLETE_FRAMES` ; chaque cadre porte les mondes et les flottes de
      l'instantané, une fois chacun.
    - Historique de pillage (B1, M1 ; NBL-D324, NBL-D325). Aucune règle ne le change entre l'ouverture et le pillage,
      sauf la bombe ; les changements de type (mine ouverte, prise ou neutralisée, nom) le gardent. Dans tout cadre,
      l'historique d'un monde est donc celui de l'instantané ; il est absent à partir du cadre « 14 » si le monde
      porte un `monde_bombe` ; à partir du cadre « 16 », un monde qui porte un `pillage_monde` a le rang suivant
      (1 sans historique) et le délai 4 ; au cadre final, le délai de tout autre monde pillé baisse de 1 (plancher 0).
      Un historique ne s'invente pas, ne s'efface pas hors de la bombe, et un monde bombé n'en garde aucun, cadre
      final compris.
    - Stock de MP d'un monde (M3 ; NBL-D326). Il est celui de l'instantané au cadre « initialisation ». Il ne monte
      qu'au cadre « 8 » (livraisons, rejouées par `_valid_complete_cargo_flows`) et au cadre final, de la somme des
      `extraction_mp` du monde (une mine, au plus sa capacité finale, rien sur un monde pillé au tour ou dont le
      délai `Pi` dépassait 1). Il baisse au cadre « 13 » de la somme des `chargement_mp` pris sur lui, tombe à zéro
      au cadre « 14 » sur un monde bombé et n'y change pas ailleurs, peut baisser aux cadres « 3 » à « 6 », et ne
      change dans aucun autre cadre.
    - Cargaison de MP d'une flotte (M3 ; NBL-D326). Elle est celle de l'instantané au cadre « initialisation ». Elle ne
      monte qu'au cadre « 13 », de la somme des `chargement_mp` de la flotte, dont rien d'autre ne change alors, même
      sans ordre de chargement. Elle baisse au cadre « 2 » de son `perte_mp_sondage`, au cadre « 8 » de ses
      livraisons, au cadre « 9 » de ses `dechargement_pc`, au cadre « piratage » et au cadre « 17 » de l'excédent sur
      la capacité de son nouveau propriétaire (`ownership_cargo_overflow`, D19), si elle est piratée ou donnée ;
      elle peut baisser au cadre « 14 » ; elle ne change dans aucun autre cadre. La mise au point ne change aucune
      flotte : la cargaison finale est celle du cadre « 17 ».

    Reste lu du résultat (NBL-D328) : le montant des baisses de stock des cadres « 3 » à « 6 » ; la baisse de
    cargaison du cadre « 14 » (combat, embuscade, trou noir) ; les `perte_mp_sondage`, `dechargement_pc` et
    `extraction_mp` eux-mêmes, auxquels les cadres sont seulement liés.
    """
    if tuple(frame.phase for frame in result.phases) != _COMPLETE_FRAMES:
        return "cadres"
    events = result.events
    amounts = {kind: (Counter(), Counter()) for kind in _MP_EVENT_FRAMES}
    for e in events:
        if e.kind in _MP_EVENT_FRAMES:
            if e.phase != _MP_EVENT_FRAMES[e.kind] or type(e.amount) is not int or e.amount < 1:
                return "evenement_de_mp"
            amounts[e.kind][0][e.subject] += e.amount
            amounts[e.kind][1][e.target] += e.amount
    loaded, taken = amounts["chargement_mp"]
    probed, deconverted, extracted = (amounts[kind][0] for kind in ("perte_mp_sondage", "dechargement_pc",
                                                                    "extraction_mp"))
    bombed = {e.subject for e in events if e.kind == "monde_bombe"}
    plundered = {e.subject for e in events if e.kind == "pillage_monde"}
    recipients = {"piratage": defaultdict(list), "17": defaultdict(list)}
    for e in events:
        if e.kind == "piratage_flotte" and e.phase == "piratage":
            recipients["piratage"][e.subject].append(e.player)
        elif e.kind == "cadeau_flotte" and e.phase == "17":
            recipients["17"][e.subject].append(e.target)
    old_worlds = {w.id: w for w in initial.worlds}
    old_fleets = {f.id: f for f in initial.fleets}
    opening = {ident: _plunder_history(w) for ident, w in old_worlds.items()}
    fourteen, sixteen, last = (_COMPLETE_FRAMES.index("14"), _COMPLETE_FRAMES.index("16"), len(_COMPLETE_FRAMES) - 1)
    for index, frame in enumerate(result.phases):
        label = frame.phase
        worlds = {w.id: w for w in frame.worlds}
        fleets = {f.id: f for f in frame.fleets}
        if (len(worlds) != len(frame.worlds) or len(fleets) != len(frame.fleets)
                or set(worlds) != set(old_worlds) or set(fleets) != set(old_fleets)):
            return "mondes_ou_flottes_du_cadre"
        for ident, w in worlds.items():
            history = opening[ident]
            if ident in bombed and index >= fourteen:
                history = None
            if ident in plundered and index >= sixteen:
                history = ((history[0] if history else 0) + 1, 4)
            elif index == last and history is not None:
                history = (history[0], max(0, history[1] - 1))
            if _plunder_history(w) != history:
                return "historique_de_pillage"
            old = old_worlds[ident]
            delta = w.mp - old.mp
            if label == "13":
                held = delta == -taken[ident]
            elif label == "14":
                held = w.mp == 0 if ident in bombed else not delta
            elif label == "mise_au_point":
                held = delta == extracted[ident] and (not delta or (
                    isinstance(w, MiningWorld) and delta <= w.mining_capacity and ident not in plundered
                    and getattr(old, "plunder_countdown", 0) <= 1))
            elif label == "8":
                held = delta >= 0
            elif label in _MP_SPENDING_FRAMES:
                held = delta <= 0
            else:
                held = not delta
            if not held:
                return "stock_de_mp"
        for ident, f in fleets.items():
            old = old_fleets[ident]
            cargo = old.cargo_mp
            if label == "13":
                held = f == replace(old, cargo_mp=cargo + loaded[ident])
            elif label == "2":
                held = f.cargo_mp == cargo - probed[ident]
            elif label == "9":
                held = f.cargo_mp == cargo - deconverted[ident]
            elif label in ("8", "14"):
                held = f.cargo_mp <= cargo
            elif label in recipients:
                for owner in recipients[label].get(ident, ()):
                    cargo = min(cargo, old.vc + old.vt * players[owner].car)
                held = f.cargo_mp == cargo
            elif label == "mise_au_point":
                held = f == old
            else:
                held = f.cargo_mp == cargo
            if not held:
                return "cargaison_de_mp"
        old_worlds, old_fleets = worlds, fleets
    return None


def _valid_complete_names(initial, orders, result) -> bool:
    """NBL-D333 : nom et classe de chaque monde de `complet/1`, dans tous les cadres.

    Le nom d'un monde est celui de l'instantané jusqu'au cadre qui précède « 16 » ; `_apply_world_names` (fonction du
    moteur) est rejouée sur ce cadre avec les « M_m = nom » du lot gelé, dans l'ordre du dépôt : issues, évènements et
    noms des cadres « 16 » et suivants sont ceux du rejeu. Aucune autre étape ne change un nom : pillage, prise,
    neutralisation, bombe et ouverture d'une mine le gardent. La classe d'un monde suit son état : mine possédée
    (propriétaire et capacité), nom, historique de pillage ; un nom ne se perd donc pas par un changement de classe.
    """
    index = [frame.phase for frame in result.phases].index("16")
    names = {w.id: getattr(w, "name", None) for w in initial.worlds}
    outcomes, events = {}, []

    def outcome(order, reason=None):
        outcomes[order.id] = (order.player, "16", reason is None, reason)

    replayed = {w.id: w for w in result.phases[index - 1].worlds}
    _engine._apply_world_names(initial.worlds, replayed, orders, events, outcome, mines=True)
    if (events != [e for e in result.events if e.kind == "nommage_monde"]
            or outcomes != {o.id: (o.player, o.phase, o.applied, o.reason) for o in result.outcomes
                            if o.id in {x.id for x in orders if x.action is Action.NAME_WORLD}}):
        return False
    after = {ident: getattr(w, "name", None) for ident, w in replayed.items()}
    for n, frame in enumerate(result.phases):
        held = after if n >= index else names
        for w in frame.worlds:
            if getattr(w, "name", None) != held[w.id] or type(w) is not _engine._WORLD_TYPES[
                    w.owner is not None and w.mining_capacity > 0, held[w.id] is not None,
                    isinstance(w, PlunderedWorld)]:
                return False
    return True


def _valid_complete_capacity(initial, result) -> bool:
    """NBL-D337 : capacité minière de chaque monde de `complet/1`, dans tous les cadres.

    Aucune étape ne la change avant la mise au point : ni prise, ni pillage, ni bombe (R02 § VII.1.4 p. 39 ne la cite pas).
    Au cadre final, elle gagne la seule `augmentation_capacite_miniere` publiée du monde, au nom de son propriétaire.
    """
    capacity = {w.id: w.mining_capacity for w in initial.worlds}
    owners = {w.id: w.owner for w in result.final.worlds}
    gains = {}
    for e in result.events:
        if e.kind == "augmentation_capacite_miniere":
            if (e.phase != "mise_au_point" or e.subject in gains or type(e.amount) is not int or e.amount < 1
                    or e.player is None or owners.get(e.subject) != e.player):
                return False
            gains[e.subject] = e.amount
    last = len(result.phases) - 1
    return all(w.mining_capacity == capacity[w.id] + (gains.get(w.id, 0) if n == last else 0)
               for n, frame in enumerate(result.phases) for w in frame.worlds)


def _valid_complete_cargo_flows(initial, orders, result, labels, players) -> bool:
    """Seconde revue de S1 (B-2, NBL-D315) : déchargements et chargements de MP et pillages de `complet/1`, rejoués.

    - Déchargements (poids 8) : `plan_mp` est rejoué sur le cadre qui précède « 8 » avec les « D x MP » du lot gelé.
      Chaque `dechargement_mp` est exactement un ordre appliqué (flotte, joueur, monde d'orbite, quantité : toute la
      cargaison de MP du cadre, ou la quantité de l'ordre) et chaque ordre appliqué a son évènement ; l'issue de
      chaque ordre est celle du plan ; du cadre précédent au cadre « 8 », seules changent la cargaison de MP des
      flottes qui déchargent (baisse de la quantité) et le stock des mondes livrés (hausse du total).
    - Chargements (poids 13) : `plan_mp` est rejoué sur le dernier cadre « 12 » (fiches, droits de chargement et
      tirages du résultat ; place prise par les populations transportées : cargaisons de l'ouverture moins les
      déchargements du poids 5) ; la quantité et le motif de chaque issue `MpLoadOutcome` sont ceux du plan
      (`_valid_result_mp_loads` en déduit déjà les évènements et les cadres).
    - Pillages (poids 16) : `_apply_world_plunder` est rejoué sur le cadre qui précède « 16 » (propriétaires de
      l'ouverture, droits de pillage et tirage de priorité du résultat) ; issues, `pillage_monde` et pertes sont
      ceux du rejeu. Le rejeu part d'un cadre du résultat : il ne vaut que ce que vaut ce cadre. Son historique de
      pillage (rang et délai `Pi`, dont dépendent le refus « en récupération » et les points) est ancré à
      l'instantané par `_complete_anchor_fault` (NBL-D325) ; son propriétaire et, sur un monde touché par un autre
      ordre, sa population restent lus du résultat (NBL-D226, NBL-D328).

    Les chargements ne sont rejoués que si le lot gelé en porte ; sans ordre de chargement, le passage du cadre
    « 12 » au cadre « 13 » est tenu par `_complete_anchor_fault` (NBL-D326).
    """
    events = result.events
    drawn = {d.key: d for d in result.draws}
    orders = tuple(sorted(orders, key=lambda o: o.id))  # Ordre du moteur (`_ordered_batch`).

    def draw(key, bound):
        d = drawn.get(key)
        if d is None or d.bound != bound:
            raise LookupError(key)
        return d.value

    outcomes = defaultdict(list)
    for o in result.outcomes:
        outcomes[o.id].append(o)

    def settled(order, refusal):
        found = outcomes.get(order.id, ())
        return (len(found) == 1 and found[0].player == order.player and found[0].applied == (refusal is None)
                and found[0].reason == refusal)

    unloads = tuple(o for o in orders if o.action is Action.UNLOAD_MP)
    delivered = [e for e in events if e.kind == "dechargement_mp"]
    if "8" not in labels[1:]:
        if unloads or delivered:
            return False
    else:
        index = labels.index("8")
        worlds = {w.id: w for w in result.phases[index - 1].worlds}
        fleets = {f.id: f for f in result.phases[index - 1].fleets}
        expected, left, stocked = Counter(), Counter(), Counter()
        for entry in _engine.plan_mp(unloads, worlds, fleets, players, loading=False):
            if not settled(entry.order, entry.refusal):
                return False
            if entry.refusal is None:
                expected[("8", entry.order.subject, entry.order.player, entry.world, entry.amount)] += 1
                left[entry.order.subject] += entry.amount
                stocked[entry.world] += entry.amount
        if Counter((e.phase, e.subject, e.player, e.target, e.amount) for e in delivered) != expected:
            return False
        if {f.id: f for f in result.phases[index].fleets} != {
                ident: replace(f, cargo_mp=f.cargo_mp - left[ident]) if left[ident] else f
                for ident, f in fleets.items()}:
            return False
        if {w.id: w for w in result.phases[index].worlds} != {
                ident: replace(w, mp=w.mp + stocked[ident]) if stocked[ident] else w
                for ident, w in worlds.items()}:
            return False
    loads = tuple(o for o in orders if o.action is Action.LOAD_MP)
    if loads:
        if "13" not in labels[1:]:
            return False
        index = labels.index("13")
        worlds = {w.id: w for w in result.phases[index - 1].worlds}
        fleets = {f.id: f for f in result.phases[index - 1].fleets}
        occupied = Counter()
        for register in (initial.population_cargo, initial.convert_cargo, initial.robot_cargo):
            for entry in register or ():
                occupied[entry.fleet] += entry.count
        for e in events:
            if e.phase == "5" and e.kind in ("dechargement_populations", "dechargement_convertis",
                                             "dechargement_robots"):
                occupied[e.subject] -= e.amount
        allocate = None
        if _engine.mp_contention_supported(initial.profile):
            from .score_split import SplitContext, split_points

            def allocate(reason, world, stock, demands):
                return dict(split_points(SplitContext(result.game, result.turn, "13", reason, world),
                                         stock, demands, draw).points)

        grants = None if result.mp_loading_grants is None else frozenset(result.mp_loading_grants)
        detailed = {o.id: o for o in result.outcomes if isinstance(o, MpLoadOutcome)}
        for entry in _engine.plan_mp(loads, worlds, fleets, players, loading=True, loading_grants=grants,
                                     allocate=allocate, occupied=occupied):
            found = detailed.get(entry.order.id)
            if found is None or found.amount != entry.amount or found.reason != entry.refusal:
                return False
    plunders = tuple(o for o in orders if o.action is Action.PLUNDER_WORLD)
    if plunders:
        if "16" not in labels[1:]:
            return False
        index = labels.index("16")
        worlds = {w.id: w for w in result.phases[index - 1].worlds}
        replayed, refusals = [], {}
        _engine._apply_world_plunder(
            initial, worlds, orders, players, replayed, lambda order, reason=None: refusals.update({order.id: reason}),
            effective_pi=frozenset(result.plunder_grants or ()),
            priority_draw=draw if _engine.contested_plunder_supported(initial.profile) else None,
            # NBL-D320 : robots épargnés ; les mondes robotisés du poids 16 sont ceux du registre final (aucune
            # règle ne robotise ni ne libère un monde après le poids 14). Les convertis suivent le total perdu
            # (`_valid_result_converts`).
            robotized=frozenset(result.robots or ()))
        if any(o.id not in refusals or not settled(o, refusals[o.id]) for o in plunders):
            return False
        if Counter((e.phase, e.subject, e.player, e.amount) for e in events if e.kind == "pillage_monde") != Counter(
                (e.phase, e.subject, e.player, e.amount) for e in replayed):
            return False
    return True


def _valid_complete_replays(initial, orders, result) -> bool:
    """Revue de S1 (B2, NBL-D309 à NBL-D312) : rejeux et recalculs propres à `complet/1`, là où les contrôles du lot
    S1 lisaient un évènement ou un motif sans le recouper.

    - Jihad (d) : le registre des Jihad est celui de l'ouverture après les « J:j » du lot gelé, tous appliqués
      (`_jihad_turn.declare`, NBL-D62) ; la cible d'un Jihad ne se lit plus du résultat.
    - Piratage (a) : `plan_piracy` est rejoué sur le cadre qui précède « piratage » (fiches et alliances du résultat,
      NBL-D176) ; les `piratage_flotte` et le propriétaire de chaque flotte au cadre « piratage » sont ceux du plan.
    - Pillages (b) : les `pillage_monde` sont les ordres de pillage appliqués du lot gelé ; la perte est le tiers de la
      population du cadre précédent (D16), nulle sur un monde robotisé (NBL-D320) ; le rang du pillage du monde avance
      d'un, et le motif `pillages` vaut le
      barème du Pirate à ce rang ou −40 pour une autre classe (R02 § VI.2), publié seulement s'il n'est pas nul.
    - Livraisons de MP (c) : `trade_points` est rejoué sur les évènements, les cadres et les tirages du résultat ; le
      motif `livraisons_mp` du Marchand vaut ce calcul, publié seulement s'il n'est pas nul.
    - Bombes (e, f) : `_valid_complete_bombs`. Tirs de flotte (g, h) : `_valid_complete_fleet_fire`, dont les parts
      remplacent la borne par victime de `_valid_complete_destructions`. État final (i) :
      `_valid_complete_final_frame`.
    """
    if not complete_supported(initial.profile):
        return True
    labels = [frame.phase for frame in result.phases]
    players = {p.id: p for p in result.players}
    roles = {p.id: p.role for p in result.players}
    events = result.events
    try:
        if result.jihad is not None and initial.jihad is not None:
            from ._jihad_turn import declare
            ledger = initial.jihad
            for o in orders:
                if o.action is Action.DECLARE_JIHAD:
                    ledger = declare(ledger, o.player, o.target, initial.turn)
            if ledger.jihads != result.jihad.jihads:
                return False
        piracies = [(e.phase, e.subject, e.player, e.target) for e in events if e.kind == "piratage_flotte"]
        if "piratage" in labels[1:]:
            index = labels.index("piratage")
            fleets = {f.id: f for f in result.phases[index - 1].fleets}
            captures = _engine.plan_piracy({w.id: w for w in result.phases[index - 1].worlds}, fleets, players,
                                           alliances=frozenset(result.alliance_grants or ()))
            if piracies != [("piratage", ident, pirate, fleets[ident].owner) for ident, pirate in captures]:
                return False
            taken = dict(captures)
            if any(f.id not in fleets or f.owner != taken.get(f.id, fleets[f.id].owner)
                   for f in result.phases[index].fleets):
                return False
        elif piracies:
            return False
        plunders = [e for e in events if e.kind == "pillage_monde"]
        points = Counter()
        if plunders:
            if "16" not in labels[1:] or any(e.phase != "16" for e in plunders):
                return False
            index = labels.index("16")
            old = {w.id: w for w in result.phases[index - 1].worlds}
            new = {w.id: w for w in result.phases[index].worlds}
            applied = {o.id for o in result.outcomes if getattr(o, "applied", False)}
            if sorted((e.subject, e.player) for e in plunders) != sorted(
                    (o.subject, o.player) for o in orders if o.action is Action.PLUNDER_WORLD and o.id in applied):
                return False
            if len({e.subject for e in plunders}) != len(plunders):
                return False
            spared = frozenset(result.robots or ())  # NBL-D320 : un monde robotisé est pillé sans perte.
            for e in plunders:
                rank = getattr(new[e.subject], "plunder_count", 0)
                if (rank != getattr(old[e.subject], "plunder_count", 0) + 1
                        or e.amount != (0 if e.subject in spared
                                        else _engine.ordinary_plunder_loss(old[e.subject].population))
                        or new[e.subject].population != old[e.subject].population - e.amount):
                    return False
                points[e.player] += _engine.pirate_plunder_points(rank) if roles[e.player] == "pirate" else -40
        for score in result.scores:
            motives = dict(score.motives)
            if motives.get("pillages", 0) != points[score.player] or ("pillages" in motives) != bool(
                    points[score.player]):
                return False
        if _complete_anchor_fault(initial, orders, result, players) is not None:
            return False
        if not _valid_complete_names(initial, orders, result):  # NBL-D333
            return False
        if not _valid_complete_capacity(initial, result):  # NBL-D337
            return False
        if not _valid_complete_cargo_flows(initial, orders, result, labels, players):
            return False
        awards = Counter()
        if "8" in labels[1:] and _engine.merchant_trade_supported(initial.profile):
            index = labels.index("8")
            drawn = {d.key: d for d in result.draws}

            def draw(key, bound):
                d = drawn.get(key)
                if d is None or d.bound != bound:
                    raise LookupError(key)
                return d.value

            awards = _engine.trade_points(
                result.game, result.turn, events, {w.id: w.owner for w in initial.worlds},
                {w.id: w for w in result.phases[index].worlds}, result.phases, players, draw,
                stocks_before_deliveries=({w.id: w.mp for w in result.phases[index - 1].worlds}
                                          if _engine.merchant_reload_supported(initial.profile) else None))
        for score in result.scores:
            motives = dict(score.motives)
            if motives.get("livraisons_mp", 0) != awards[score.player] or ("livraisons_mp" in motives) != bool(
                    awards[score.player]):
                return False
        if "14" in labels[1:]:
            before, after = result.phases[labels.index("14") - 1], result.phases[labels.index("14")]
            if not _valid_complete_bombs(initial, orders, result, before, after):
                return False
            fired = _valid_complete_fleet_fire(initial, orders, result, before, after)
            if fired is None:
                return False
            traced = Counter()
            for e in events:
                found = _bareme.parse_trace(e.kind)
                if found is not None and found[0] == "tir":
                    traced[(e.player, e.target, e.subject)] += e.amount
            if traced != fired:
                return False
        elif any(e.kind in ("largage_bombe", "monde_bombe", "tir_flotte") for e in events):
            return False
    except (KeyError, ValueError, LookupError, TypeError, AttributeError, IndexError):
        return False
    return _valid_complete_final_frame(initial, orders, result)


_CAPTURE_EVENTS = frozenset(("capture_ordinaire", "capture_emigration", "capture_conversion", "capture_robots"))


def _valid_meva_mining(initial, result, caps_before, caps_after, labels) -> bool:
    """Lot S1-c (bloc 8, NBL-D297) : avance minière des MEVA CM (R02 § VI.6.2, NBL-D37, D41, D42, D44), recalculée.

    Au poids 12, chaque VC CM d'une mise en valeur (montant de `mise_en_valeur` moins les VC P, lus sur le plafond)
    avance de 3 le compteur du propriétaire du monde à ce poids (rien sur un monde neutre, NBL-D41) ; l'avance d'un
    autre propriétaire repart de 0 (NBL-D44). À la mise au point, l'entrée disparaît si le monde a changé de
    propriétaire (NBL-D42) ; sinon `settle_meva_mine` donne la nouvelle avance : inchangée sur une capacité positive, plus
    un tour sur une capacité nulle déjà avancée à l'ouverture (exemple M_55), sauf au tour d'une prise (D09).
    """
    opening = {ident: (owner, advance) for ident, owner, advance in initial.exploration.mining}
    pending = dict(opening)
    at_twelve = {}
    if "12" in labels:
        last = len(labels) - 1 - labels[::-1].index("12")
        at_twelve = {w.id: w.owner for w in result.phases[last].worlds}
    for e in result.events:
        if e.kind != "mise_en_valeur":
            continue
        mining = e.amount - (caps_after.get(e.subject, 0) - caps_before.get(e.subject, 0)) // 5
        owner = at_twelve.get(e.subject)
        if not mining or owner is None:
            continue
        previous, advance = pending.get(e.subject, (owner, 0))
        pending[e.subject] = (owner, (advance if previous == owner else 0) + 3 * mining)
    settle = result.phases[labels.index("mise_au_point") - 1].worlds
    capacity = {w.id: w.mining_capacity for w in settle}
    starts = {w.id: w.owner for w in initial.worlds}
    final = {w.id: w.owner for w in result.final.worlds}
    captured = {e.subject for e in result.events if e.kind in _CAPTURE_EVENTS}
    expected = {}
    for ident, (owner, advance) in pending.items():
        if final.get(ident) != owner:
            continue
        taken = ident in captured or starts.get(ident) != owner
        before = 0 if taken else opening.get(ident, (owner, 0))[1]
        expected[ident] = (owner, advance if capacity.get(ident) else advance + (1 if before else 0))
    return {ident: (owner, advance) for ident, owner, advance in result.exploration.mining} == expected


def _valid_result_budget(initial, orders, result) -> bool:
    """Lot P7 (NBL-D162) : ordres refusés faute de budget au poids 1, recalculés depuis le lot gelé.

    Le budget de chaque monde est refait sur l'état du poids 1 du résultat (cadre « 1 », sinon « initialisation »,
    sinon l'instantané) : relevé du blocage (`BlockadeWindow`) dans les profils qui le portent, sinon
    `min(industries, population, MP)`, limité par l'activité D13 ; le budget d'ouverture est refait sur l'instantané.
    `budget_refusals` rend alors exactement les ordres dont l'issue porte `HIDDEN_BUDGET_REFUSAL` (non appliquée,
    une seule issue par ordre, phase et joueur de l'ordre), et aucun autre ; un lot qui lèverait n'a pas de résultat.
    Hors de la règle (`hidden_budget_supported`), aucune issue ne porte ce motif.
    """
    marked = [o for o in result.outcomes if getattr(o, "reason", None) == HIDDEN_BUDGET_REFUSAL]
    if not hidden_budget_supported(initial.profile):
        return not marked
    labels = [frame.phase for frame in result.phases]
    frame = next((result.phases[labels.index(label)] for label in ("1", "initialisation") if label in labels), None)
    worlds = {w.id: w for w in (frame.worlds if frame is not None else initial.worlds)}
    fleets = {f.id: f for f in (frame.fleets if frame is not None else initial.fleets)}
    players = {p.id: p for p in result.players}
    positions = {o.id: rank for rank, o in enumerate(orders)}
    try:
        claims = production_claims(orders, worlds, players)
        blocked = {}
        if capture_supported(initial.profile) and blockade_supported(_blockade_rules(initial.profile)):
            # Lot « Alliances » (NBL-D172) : relevé du poids 1 avec le registre d'après les déclarations.
            blocked = BlockadeWindow(worlds, fleets, alliances=frozenset(result.alliance_grants or ())).budgets
        budgets = {ident: weight_one_budget(initial.profile, worlds[ident], blocked.get(ident)) for ident in claims}
        planned = budget_refusals(claims, budgets, opening_budgets(initial), positions)
    except (KeyError, ValueError, BlockadeOutsideSlice):  # `InvalidTurn` est une `ValueError`.
        return False
    by_order = Counter(o.id for o in result.outcomes)
    owners = {o.id: o for o in orders}
    return (set(planned) == {o.id for o in marked}
            and all(not o.applied and by_order[o.id] == 1 and o.player == owners[o.id].player
                    and o.phase == CATALOGUE[owners[o.id].action].phase for o in marked))


def _valid_result_combat_fallback(initial, orders, result) -> bool:
    """Lot P8 (NBL-D164, NBL-D167) : motifs nouveaux du poids 14, recalculés depuis le lot gelé et les cadres.

    - Tir sans effet : sur les flottes de la phase qui précède le cadre « 14 » (état d'avant les tirs), chaque ordre de
      tir dont la flotte tireuse n'a aucun vaisseau porte `IDLE_SHOOTER`, sinon chaque ordre dont la cible n'en a aucun
      porte `IDLE_TARGET` ; exactement ceux-là, non appliqués, une seule issue par ordre, phase et joueur de l'ordre.
      Aucun ne publie de tir (`tir_flotte`) ni de perte de son fait ; une cible vide ne subit aucune perte de combat
      (`perte_*_combat`, `tir_concentre`) et reste vide au cadre « 14 ».
    - Trajet arrêté par une embuscade : la liste est déduite des évènements, non des motifs. Un trajet est arrêté quand
      sa flotte subit une `embuscade` et que les vaisseaux du cadre d'avant « 14 », moins ses pertes de combat
      (`perte_vc_combat`, `perte_vt_combat`) et d'embuscade (`perte_vc_embuscade`, `perte_vt_embuscade`), tombent à
      zéro. Chacun porte une seule issue, non appliquée, `flotte_vide` ; aucun saut n'est publié après l'embuscade, et
      la flotte finit, au cadre « 14 », vide sur le monde de l'embuscade.

    Hors de la règle (`combat_fallback_supported`), aucune issue de tir ne porte ces motifs et aucun trajet n'est
    arrêté par une embuscade.
    """
    fire = {o.id: o for o in orders if o.action in COMBAT_ACTIONS}
    marked = [o for o in result.outcomes
              if o.id in fire and getattr(o, "reason", None) in (IDLE_SHOOTER, IDLE_TARGET)]
    routes = {o.subject: o for o in orders if o.action is Action.ROUTE}
    combat = [e for e in result.events if e.phase == "14"]
    ambushed = {e.subject: e.target for e in combat if e.kind == "embuscade"}
    labels = [frame.phase for frame in result.phases]
    framed = "14" in labels and labels.index("14") > 0
    before = {f.id: f for f in result.phases[labels.index("14") - 1].fleets} if framed else {}
    after = {f.id: f for f in result.phases[labels.index("14")].fleets} if framed else {}
    lost = Counter()
    for e in combat:
        if e.kind in ("perte_vc_combat", "perte_vt_combat", "perte_vc_embuscade", "perte_vt_embuscade"):
            if type(e.amount) is not int or e.amount <= 0:
                return False
            lost[e.subject] += e.amount
    stopped = {}
    for ident, world in ambushed.items():
        fleet = before.get(ident)
        if ident not in routes or (fleet is None and framed):
            return False
        if fleet is not None:
            left = fleet.vc + fleet.vt - lost[ident]
            if left < 0:
                return False
            if not left:
                stopped[ident] = world
    if not (duel_supported(initial.profile) and _engine.combat_fallback_supported(initial.profile)) or not framed:
        return not marked and not stopped
    expected = {}
    for o in fire.values():
        shooter, target = before.get(o.subject), before.get(o.target)
        if shooter is None or target is None:
            return False
        if not (shooter.vc + shooter.vt):
            expected[o.id] = IDLE_SHOOTER
        elif not (target.vc + target.vt):
            expected[o.id] = IDLE_TARGET
    by_order = Counter(o.id for o in result.outcomes)
    outcomes = {o.id: o for o in result.outcomes}
    for ident, world in stopped.items():
        order, fleet = routes[ident], after.get(ident)
        outcome = outcomes.get(order.id)
        if (outcome is None or outcome.applied or getattr(outcome, "reason", None) != IDLE_SHOOTER
                or by_order[order.id] != 1 or fleet is None or fleet.vc + fleet.vt or fleet.world != world):
            return False
        trail = [e for e in combat if e.subject == ident and e.kind in ("saut_trajet", "embuscade")]
        if trail[-1].kind != "embuscade" or trail[-2:-1] != [replace(trail[-1], kind="saut_trajet")]:
            return False
    for o in marked:
        order = fire[o.id]
        if any(e.kind == "tir_flotte" and e.subject == order.subject and e.target == order.target
               or e.kind.startswith("perte_") and e.subject == order.target and e.target == order.subject
               for e in combat):
            return False
        if expected.get(o.id) == IDLE_TARGET:
            victim = after.get(order.target)
            if (victim is None or victim.vc + victim.vt
                    or any(e.subject == order.target and (e.kind.startswith("perte_") and e.kind.endswith("_combat")
                                                          or e.kind == "tir_concentre")
                           for e in combat)):
                return False
    return ({o.id: o.reason for o in marked} == expected
            and all(not o.applied and by_order[o.id] == 1 and o.player == fire[o.id].player
                    and o.phase == CATALOGUE[fire[o.id].action].phase for o in marked))


def _valid_crossed_routes(initial, orders, result) -> bool:
    """Lots K et L (NBL-D206, NBL-D207, NBL-D208, NBL-D209) : trajets croisés, recalculés depuis le lot gelé et les
    cadres.

    Dans les profils de `crossed_routes_supported`, un trajet (`ROUTE`) dont un monde traversé est visé par le
    mouvement d'un autre joueur (arrivée d'un `MOVE`, monde d'un `ROUTE`, sortie publiée d'un trou noir) levait avant
    K et L ; dans les profils à embuscade (L), aussi celui d'où part une flotte d'un autre camp. Pour chaque tel trajet
    et chacun de ces mouvements :
    - aucun monde traversé par le trajet n'a, au cadre qui précède « 14 », de flotte d'un autre joueur (le tour
      aurait levé) ; dans les profils à embuscade, aucune flotte d'un autre camp qui reste, non vidée par les tirs, ni
      annulation d'embuscade (`Z m`) sur ces mondes ;
    - vaisseaux du cadre qui précède « 14 » moins les pertes de combat (`perte_vc_combat`, `perte_vt_combat`) :
      à zéro, une seule issue non appliquée `flotte_vide`, aucun saut ni déplacement publié, la flotte reste où elle
      était ; sinon une seule issue appliquée sans motif, les sauts publiés (`saut_trajet`) sont exactement les
      mondes du trajet dans l'ordre (un seul `deplacement` vers la cible pour un `MOVE`), sans embuscade ni perte
      d'embuscade, et la flotte est, au cadre « 14 », sur le dernier monde ;
    - lot L (NBL-D209) : chaque perte de combat de ces flottes est publiée avec un tir (`tir_flotte`) dont l'auteur
      avait, au lot gelé, un ordre de tir sur elle, et aucun ordre de mouvement.
    Lot O (NBL-D214) : un mouvement croisant (trajet) pris en embuscade est contrôlé sur son propre trajet comme le
    trajet croisé de NBL-D213 ; tout autre mouvement croisant pris en embuscade est refusé. Lot Q, bloc D (NBL-D249) :
    les flottes restées sur les mondes traversés, les `Z m` et les embuscades (auteures, montants, trajectoire) du
    trajet croisé et de ses mouvements croisants ne sont plus contrôlés ici mais par `_valid_result_routes`, qui rejoue
    la fonction de la résolution ; sans embuscade de flotte, seule une flotte d'un autre joueur restée en guerre, non
    vidée, sans mouvement ni ordre exclusif fait refuser ici (Q25, NBL-D246).
    Dans les profils à embuscade, un trajet vidé par une embuscade avant le monde croisé n'est pas concerné (la base
    l'immobilisait sans examiner la suite, NBL-D167). Les mouvements par un trou noir ne sont pas recalculés ici
    (tirage contrôlé par le plan). Ailleurs, rien n'est contrôlé ici.
    """
    if not crossed_routes_supported(initial.profile):
        return True
    labels = [frame.phase for frame in result.phases]
    if "14" not in labels or labels.index("14") == 0:
        return True
    ambush = fleet_ambush_supported(initial.profile)
    before = {f.id: f for f in result.phases[labels.index("14") - 1].fleets}
    after = {f.id: f for f in result.phases[labels.index("14")].fleets}
    kinds = {w.id: w.kind for w in initial.worlds}
    combat = [e for e in result.events if e.phase == "14"]
    exits = {e.subject: e.target for e in combat if e.kind == "sortie_trou_noir"}
    moves = [o for o in orders if o.action in (Action.MOVE, Action.ROUTE)]
    movers = {o.subject for o in moves}

    def reached(o):
        if o.action is Action.ROUTE:
            return tuple(o.path) if isinstance(o.path, tuple) else ()
        if kinds.get(o.target) == "trou_noir":
            return (exits[o.subject],) if o.subject in exits else ()
        return (o.target,)

    lost = Counter()
    for e in combat:
        if e.kind in ("perte_vc_combat", "perte_vt_combat"):
            if type(e.amount) is not int or e.amount <= 0:
                return False
            lost[e.subject] += e.amount

    def left(subject):
        fleet = before.get(subject)
        return 0 if fleet is None else fleet.vc + fleet.vt - lost[subject]

    ambushed, ambush_lost = defaultdict(list), Counter()
    for e in combat:
        if e.kind == "embuscade":
            ambushed[e.subject].append(e.target)
        elif e.kind in ("perte_vc_embuscade", "perte_vt_embuscade") and type(e.amount) is int:
            ambush_lost[e.subject] += e.amount

    checked = {}
    # Une flotte dont un ordre exclusif est resté au lot ne fait pas d'embuscade (§ VII.1.5 p. 40). Comme le moteur,
    # seul un refus du poids 1 (`HIDDEN_BUDGET_REFUSAL`, recalculé par `_valid_result_budget`) retire l'ordre du lot ;
    # toute autre issue, appliquée ou non (par exemple `condition_non_remplie`), prouve qu'il y est resté (NBL-D212).
    withdrawn = {o.id for o in result.outcomes if getattr(o, "reason", None) == HIDDEN_BUDGET_REFUSAL}
    committed = {o.subject for o in orders if CATALOGUE[o.action].exclusive and o.id not in withdrawn}

    for route in (o for o in moves if o.action is Action.ROUTE and isinstance(o.path, tuple)):
        crossing = route.path[:-1]
        if ambush and route.subject in ambushed and left(route.subject) <= ambush_lost[route.subject]:
            # NBL-D167 : vidée par l'embuscade, la flotte était immobilisée et la base n'examinait pas la suite.
            stop = ambushed[route.subject][-1]
            crossing = crossing[:crossing.index(stop) + 1] if stop in crossing else crossing
        crossing = set(crossing)
        others = [o for o in moves if o.player != route.player and crossing & set(reached(o))
                  and (not ambush or left(o.subject) > 0)]
        if ambush:
            others += [o for o in moves if o.player != route.player and o.subject in before
                       and before[o.subject].world in crossing and left(o.subject) > 0 and o not in others]
        if not others:
            continue
        # Lot Q, bloc D : les flottes restées sur les mondes traversés, les annulations `Z m`, les protections et les
        # embuscades (auteures, montants, trajectoire) du trajet croisé et des mouvements qui le croisent sont
        # recalculés par `_valid_result_routes`, qui rejoue la fonction de la résolution (`plan_fleet_ambushes`, ou
        # `transit_outside_slice` et `plan_shield_ambushes`) ; NBL-D211 à NBL-D214 y sont compris. Sans embuscade
        # de flotte, une flotte d'un autre joueur restée en guerre, non vidée, sans ordre exclusif, aurait levé
        # (NBL-D207 ; lot Q, Q25, NBL-D246 : en paix, partie, vidée ou avec un ordre exclusif, elle n'interagit pas).
        if not ambush and left(route.subject) > 0 and any(
                f.world in crossing and f.owner != route.player and left(f.id) > 0 and not f.peaceful
                and f.id not in movers and f.id not in committed for f in before.values()):
            return False
        checked[route.id] = route
        for o in others:
            if not (o.action is Action.MOVE and kinds.get(o.target) == "trou_noir"):
                checked[o.id] = o
    if not checked:
        return True
    by_order = Counter(o.id for o in result.outcomes)
    outcomes = {o.id: o for o in result.outcomes}
    shots = defaultdict(list)
    for e in combat:
        if e.kind == "tir_flotte":
            shots[e.target].append(e.subject)
    for o in checked.values():
        fleet, landed, outcome = before.get(o.subject), after.get(o.subject), outcomes.get(o.id)
        if fleet is None or landed is None or outcome is None or by_order[o.id] != 1 or outcome.player != o.player:
            return False
        # NBL-D209 : l'auteur de chaque tir sur une flotte en trajet avait un ordre de tir sur elle, aucun mouvement.
        if lost[o.subject] and not shots[o.subject]:
            return False
        for author in shots[o.subject]:
            if author in movers or not any(a.subject == author and a.action in COMBAT_ACTIONS
                                           and a.target == o.subject for a in orders):
                return False
        remaining = left(o.subject)
        if o.subject in ambushed:
            # Lot Q, bloc D : trajet pris en embuscade, trajectoire exacte contrôlée par `_valid_result_routes`.
            if o.action is not Action.ROUTE or not isinstance(o.path, tuple) or remaining <= 0:
                return False
            continue
        trail = [e for e in combat if e.subject == o.subject
                 and e.kind in ("saut_trajet", "deplacement", "embuscade", "perte_vc_embuscade",
                                "perte_vt_embuscade", "perte_mp_embuscade")]
        if remaining < 0:
            return False
        if not remaining:
            if outcome.applied or getattr(outcome, "reason", None) != "flotte_vide" or trail \
                    or landed.world != fleet.world:
                return False
            continue
        expected = ([Event("14", "saut_trajet", o.subject, o.player, step) for step in o.path]
                    if o.action is Action.ROUTE else [Event("14", "deplacement", o.subject, o.player, o.target)])
        if (not outcome.applied or getattr(outcome, "reason", None) is not None or trail != expected
                or landed.world != expected[-1].target):
            return False
    return True


# Lot Q, bloc B (NBL-D225, NBL-D226) : évènements d'embuscade, tous recalculés par `_valid_result_routes`.
_AMBUSH_KINDS = frozenset(("embuscade", "perte_vc_embuscade", "perte_vt_embuscade", "perte_mp_embuscade"))


def _applied_ids(result):
    return {o.id for o in result.outcomes if getattr(o, "applied", False)}


def _protections_before_fourteen(initial, orders, result, idents):
    """Lot Q, bloc B (Q13, NBL-D231) : VI et VP des mondes `idents` au cadre qui précède « 14 », recalculés depuis
    l'instantané et le lot gelé, sans lire les cadres.

    Seuls ces ordres changent les protections d'un monde avant le poids 14 : sondage d'un VI ou d'un VP (poids 2,
    −1), construction (poids 3, + x), robots transformés en VI ou VP (poids 3, + x/2), VI transformés en industries
    (poids 7, − coût de la classe), transferts du poids 11 entre le monde et une flotte ou entre VI et VP (lus sur les
    évènements publiés, chacun rattaché à un ordre appliqué du lot gelé, même sujet, joueur et montant). Rend
    `{monde: (VI, VP)}`, ou `None` si un transfert publié ne se rattache à aucun ordre.
    """
    from ._industry_turn import industry_cost
    opening = {w.id: w for w in initial.worlds}
    roles = {p.id: p.role for p in result.players}
    applied = _applied_ids(result)
    delta = defaultdict(Counter)
    for o in orders:
        if o.id not in applied or o.subject not in idents:
            continue
        if o.action in _engine.WORLD_PROBES:
            delta[o.subject][_engine.WORLD_PROBES[o.action]] -= 1
        elif o.action in _engine.WORLD_BUILD_TYPES and type(o.amount) is int:
            delta[o.subject][_engine.WORLD_BUILD_TYPES[o.action]] += o.amount
        elif o.action in (Action.ROBOTS_TO_VI, Action.ROBOTS_TO_VP) and type(o.amount) is int:
            field, divisor = _engine.ROBOT_TRANSFORMS[o.action]
            delta[o.subject][field] += o.amount // divisor
        elif o.action is Action.CONVERT_VI_TO_INDUSTRY and type(o.amount) is int:
            delta[o.subject]["vi"] -= industry_cost(roles.get(o.player), o.amount, conversion=True)
    rules = {}
    for action, rule in _engine.VESSEL_TRANSFERS.items():
        if rule.source_world or rule.destination_world:
            rules.setdefault(rule.event, []).append((action, rule))
    transfers = Counter((o.action, o.subject, o.player, o.amount) for o in orders if o.id in applied)
    for e in result.events:
        if e.phase != "11" or e.kind not in rules:
            continue
        match = [(a, r) for a, r in rules[e.kind] if transfers[(a, e.subject, e.player, e.amount)] > 0]
        if not match or type(e.amount) is not int:
            return None
        action, rule = match[0]
        transfers[(action, e.subject, e.player, e.amount)] -= 1
        if rule.source_world and e.subject in idents:
            delta[e.subject][rule.source_ship] -= e.amount
        destination = e.subject if rule.source_world else e.target
        if rule.destination_world and destination in idents:
            delta[destination][rule.destination_ship] += e.amount
    out = {}
    for ident in idents:
        world = opening.get(ident)
        if world is None:
            return None
        out[ident] = (world.vi + delta[ident]["vi"], world.vp + delta[ident]["vp"])
    return out


def _valid_result_routes(initial, orders, result) -> bool:
    """Lot Q, bloc B (Q7, Q8, Q13 ; NBL-D225, NBL-D226, NBL-D231) : traversées et embuscades du poids 14 recalculées.

    Comme la résolution, sur l'état d'après les tirs du poids 14 : flottes du cadre qui précède « 14 » moins leurs
    pertes de combat publiées (`perte_{vc,vt,mp}_combat`), mondes du même cadre moins les VI et VP perdus au poids 14
    (`perte_vi_combat`, `perte_vp_combat`) et rendus neutres par un tir qui les vide (`monde_vide_apres_tir`). Les VI et
    VP de chaque monde traversé au cadre qui précède « 14 » doivent être ceux que l'instantané et le lot gelé donnent
    (`_protections_before_fourteen`, Q13). Puis :
    - profils à embuscade (`fleet_ambush_supported`) : `plan_fleet_ambushes`, la fonction de la résolution, ne lève pas
      et rend les embuscades ; chaque trajet d'une flotte non vide publie exactement ses sauts, son `embuscade` et ses
      pertes (VC, VT, MP non nuls, d'auteur l'embusqueuse), son issue (appliquée, ou `flotte_vide` si l'embuscade la
      vide, NBL-D167) et finit, au cadre « 14 », sur le monde et avec les vaisseaux du plan ; aucun autre évènement
      d'embuscade (Q7 : embuscade retirée ou ajoutée ; Q8 : montants) ;
    - autres profils : `transit_outside_slice` ne lève pas (protections ou flottes d'autrui sur un monde traversé), et
      aucun évènement d'embuscade ; dans ceux de `crossed_routes_supported` (lot Q, bloc D), avec les flottes à ordre
      exclusif resté au lot (Q25, NBL-D246), puis `plan_shield_ambushes` rend les embuscades des VI et VP (Q22,
      NBL-D244), contrôlées comme ci-dessus.
    Lot Q, bloc D : `plan_fleet_ambushes` reçoit `extended` (Q20, Q21, Q22, Q24 ; NBL-D242 à NBL-D245), et la
    trajectoire attendue vient de `route_trail`, partagé avec la résolution (plusieurs embuscades, plusieurs auteures,
    parts de NBL-D60). Une flotte armée d'un monde traversé, au cadre qui précède « 14 », vient de l'instantané ou d'un
    ordre du lot gelé qui la nomme (NBL-D249).
    Un trajet d'une flotte vidée par les tirs ne publie aucun saut, issue `flotte_vide`.
    """
    published = Counter(e for e in result.events if e.kind in _AMBUSH_KINDS)
    withdrawn = {o.id for o in result.outcomes if getattr(o, "reason", None) == HIDDEN_BUDGET_REFUSAL}
    live = tuple(sorted((o for o in orders if o.id not in withdrawn), key=lambda o: o.id))
    if not any(o.action is Action.ROUTE for o in live):
        return not published
    labels = [frame.phase for frame in result.phases]
    if "14" not in labels or labels.index("14") == 0:
        return not published
    profile = initial.profile
    before = result.phases[labels.index("14") - 1]
    combat = [e for e in result.events if e.phase == "14"]
    fleets = {f.id: f for f in before.fleets}
    worlds = {w.id: w for w in before.worlds}
    for e in combat:
        if e.kind in ("perte_vc_combat", "perte_vt_combat", "perte_mp_combat", "perte_vi_combat", "perte_vp_combat"):
            field = {"vc": "vc", "vt": "vt", "mp": "cargo_mp", "vi": "vi", "vp": "vp"}[e.kind[6:8]]
            table = worlds if field in ("vi", "vp") else fleets
            if type(e.amount) is not int or e.amount < 1 or e.subject not in table:
                return False
            table[e.subject] = replace(table[e.subject], **{field: getattr(table[e.subject], field) - e.amount})
            if getattr(table[e.subject], field) < 0:
                return False
        elif e.kind == "monde_vide_apres_tir" and e.subject in worlds:
            worlds[e.subject] = replace(worlds[e.subject], owner=None)
    kinds = {w.id: w.kind for w in initial.worlds}
    exits = {e.subject: e.target for e in combat if e.kind == "sortie_trou_noir"}
    eligible = []
    for o in live:
        if o.action not in _engine.MOVEMENTS:
            continue
        fleet = fleets.get(o.subject)
        if fleet is None or (o.action is Action.ROUTE and not isinstance(o.path, tuple)):
            return False
        if not (fleet.vc + fleet.vt):
            continue
        if o.action is Action.ROUTE:
            eligible.append((o, o.path))
        elif kinds.get(o.target) == "trou_noir":
            eligible.append((o, (exits.get(o.subject, o.target),)))
        else:
            eligible.append((o, (o.target,)))
    traversed = {step for o, path in eligible for step in path[:-1]}
    # Lot Q, bloc D (NBL-D243) : une flotte armée sur un monde traversé peut désormais être une des auteures d'une
    # embuscade concertée, ou une flotte tolérée (Q20, Q25) ; elle doit venir de l'instantané ou d'un ordre du lot
    # gelé qui la nomme (construction, transfert), non des seuls cadres.
    known = {f.id for f in initial.fleets} | {o.subject for o in orders} | {o.target for o in orders}
    if any(f.world in traversed and f.vc + f.vt and f.id not in known for f in fleets.values()):
        return False
    expected_shields = _protections_before_fourteen(initial, live, result, traversed)
    framed = {w.id: (w.vi, w.vp) for w in before.worlds}
    if expected_shields is None or any(framed.get(ident) != shields for ident, shields in expected_shields.items()):
        return False
    players = {p.id: p for p in result.players}
    crossings = crossed_routes_supported(profile)
    exclusive = {o.subject for o in live if CATALOGUE[o.action].exclusive}
    suppressed = ({o.subject: o.player for o in live if o.action is Action.SUPPRESS_AMBUSH}
                  if capture_supported(profile) else {})
    try:
        if fleet_ambush_supported(profile):
            # Lot Q, bloc D (NBL-D242 à NBL-D245) : la même fonction que la résolution, mêmes règles (`extended`).
            planned = plan_fleet_ambushes(
                tuple(eligible), fleets, worlds, players, exclusive,
                suppressed=suppressed, fallback=_engine.combat_fallback_supported(profile),
                alliances=frozenset(result.alliance_grants or ()), crossings=crossings, extended=True)
        elif not crossings:
            if transit_outside_slice(tuple(eligible), fleets, worlds):
                return False
            planned = {}
        else:
            # Lot Q, bloc D : flottes présentes sans embuscade (Q25, NBL-D246), protections qui embusquent (Q22,
            # NBL-D244), comme la résolution.
            if transit_outside_slice(tuple(eligible), fleets, worlds, crossings=True, exclusive=frozenset(exclusive)):
                return False
            planned = plan_shield_ambushes(tuple(eligible), fleets, worlds, players, suppressed=suppressed,
                                           fallback=_engine.combat_fallback_supported(profile),
                                           alliances=frozenset(result.alliance_grants or ()))
    except (AmbushOutsideSlice, KeyError, ValueError):
        return False
    outcomes = defaultdict(list)
    for out in result.outcomes:
        outcomes[out.id].append(out)
    after = {f.id: f for f in result.phases[labels.index("14")].fleets}
    covered = Counter()
    for o in live:
        if o.action is not Action.ROUTE:
            continue
        fleet = fleets[o.subject]
        trail = [e for e in combat if e.subject == o.subject and (e.kind == "saut_trajet" or e.kind in _AMBUSH_KINDS)]
        issued = outcomes.get(o.id, [])
        if not (fleet.vc + fleet.vt):
            if trail or len(issued) != 1 or issued[0].applied or getattr(issued[0], "reason", None) != "flotte_vide":
                return False
            continue
        ambush = planned.get(o.subject)
        stopped = ambush is not None and not (ambush.survivor.vc + ambush.survivor.vt)
        expected = route_trail(o.subject, o.player, o.path, ambush, Event)
        if trail != expected or len(issued) != 1 or type(issued[0]) is not Outcome:
            return False
        if (issued[0].applied, issued[0].reason) != (not stopped, "flotte_vide" if stopped else None):
            return False
        landed, survivor = after.get(o.subject), ambush.survivor if ambush is not None else fleet
        if landed is None or landed.world != (o.path[ambush.step] if stopped else o.path[-1]) or (
                landed.vc, landed.vt, landed.cargo_mp) != (survivor.vc, survivor.vt, survivor.cargo_mp):
            return False
        covered.update(e for e in expected if e.kind in _AMBUSH_KINDS)
    return covered == published


def _valid_protection_fire_idle(initial, orders, result) -> bool:
    """Lot Q, bloc D (Q23, NBL-D248) : tir sur des protections absentes, sans effet (`cible_vide`).

    Pour chaque ordre `FIRE_PROTECTIONS` resté au lot : le monde visé est celui de la flotte au cadre qui précède
    « 14 » (et, si la flotte figure à l'instantané, celui de l'instantané : aucun mouvement avant le poids 14). Ses VI
    et VP à ce cadre doivent être ceux que donnent l'instantané et le lot gelé (`_protections_before_fourteen`, Q13).
    L'issue `cible_vide` (non appliquée, une seule, joueur et poids de l'ordre, sans `tir_protections` ni perte
    `perte_vi_combat` / `perte_vp_combat` de ce tireur) est exigée si et seulement si ces VI et VP sont nuls ; une
    flotte tireuse vide relève toujours de `tir_protections_flotte_vide_hors_tranche` (la résolution lève).
    """
    fire = [o for o in orders if o.action is Action.FIRE_PROTECTIONS]
    idle = {o.id for o in result.outcomes if getattr(o, "reason", None) == IDLE_TARGET}
    if not fire:
        return True
    labels = [frame.phase for frame in result.phases]
    fire_ids = {o.id for o in fire}
    if "14" not in labels or labels.index("14") == 0:
        return not (idle & fire_ids)
    before = result.phases[labels.index("14") - 1]
    fleets = {f.id: f for f in before.fleets}
    opening = {f.id: f.world for f in initial.fleets}
    framed = {w.id: (w.vi, w.vp) for w in before.worlds}
    withdrawn = {o.id for o in result.outcomes if getattr(o, "reason", None) == HIDDEN_BUDGET_REFUSAL}
    live = tuple(o for o in orders if o.id not in withdrawn)
    by_order = Counter(o.id for o in result.outcomes)
    outcomes = {o.id: o for o in result.outcomes}
    sites = {}
    for o in fire:
        if o.id in withdrawn:
            if o.id in idle:
                return False
            continue
        fleet = fleets.get(o.subject)
        if fleet is None or opening.get(o.subject, fleet.world) != fleet.world:
            return False
        sites[o.id] = fleet.world
    expected = _protections_before_fourteen(initial, live, result, set(sites.values()))
    if expected is None:
        return False
    for o in fire:
        if o.id not in sites:
            continue
        shields = expected.get(sites[o.id])
        if shields is None or framed.get(sites[o.id]) != shields:
            return False
        empty = not sum(shields)
        if empty != (o.id in idle):
            return False
        if empty:
            outcome = outcomes[o.id]
            if (by_order[o.id] != 1 or outcome.applied or outcome.player != o.player
                    or outcome.phase != CATALOGUE[o.action].phase
                    or any(e.phase == "14" and (e.kind == "tir_protections" and e.subject == o.subject
                                                or e.kind in ("perte_vi_combat", "perte_vp_combat")
                                                and e.target == o.subject) for e in result.events)):
                return False
    return True


def _valid_result_robot_attacks(initial, orders, result) -> bool:
    """Lot H (NBL-D198, NBL-D200) : issue de chaque attaque de robots, recalculée depuis le lot gelé et les cadres.

    Là où l'attaque de robots est admise (`robotron_attack_supported`), pour chaque ordre `ROBOT_ATTACK` : les VC
    et VT de la flotte au cadre qui précède « 14 » (état d'avant les tirs), moins ses pertes du poids 14
    (`perte_vc_combat`, `perte_vt_combat`, et d'embuscade s'il y en a), donnent les robots lancés comme
    `_resolve_robot_attacks` : 2 × max(0, x // 2 − VC perdus).
    - Aucun robot et flotte vidée : une seule issue, non appliquée, motif `flotte_vide`, au poids et au joueur de
      l'ordre, et aucun évènement `attaque_robots` de la flotte.
    - Aucun robot et flotte non vide (lot Q, NBL-D222) : une seule issue, non appliquée, motif
      `vc_d_attaque_insuffisants`, et aucun évènement `attaque_robots` de la flotte.
    - Sinon : une seule issue appliquée, sans motif, et un seul évènement `attaque_robots` de la flotte, au joueur de
      l'ordre, du montant recalculé (au moins 2).
    Hors de la règle, aucune attaque n'est contrôlée ici.
    """
    attacks = [o for o in orders if o.action is Action.ROBOT_ATTACK]
    if not attacks or not robotron_attack_supported(initial.profile):
        return True
    labels = [frame.phase for frame in result.phases]
    if "14" not in labels or labels.index("14") == 0:
        return False
    before = {f.id: f for f in result.phases[labels.index("14") - 1].fleets}
    lost_vc, lost_vt = Counter(), Counter()
    for e in result.events:
        if e.phase != "14":
            continue
        if e.kind in ("perte_vc_combat", "perte_vc_embuscade"):
            lost_vc[e.subject] += e.amount if type(e.amount) is int else 0
        elif e.kind in ("perte_vt_combat", "perte_vt_embuscade"):
            lost_vt[e.subject] += e.amount if type(e.amount) is int else 0
    by_order = Counter(o.id for o in result.outcomes)
    outcomes = {o.id: o for o in result.outcomes}
    after = {f.id: f for f in result.phases[labels.index("14")].fleets}
    forces = defaultdict(Counter)
    for order in attacks:
        fleet, outcome = before.get(order.subject), outcomes.get(order.id)
        if fleet is None or outcome is None or by_order[order.id] != 1:
            return False
        if (type(outcome) is not Outcome or outcome.player != order.player
                or outcome.phase != CATALOGUE[order.action].phase):
            return False
        robots = 2 * max(0, order.amount // 2 - lost_vc[order.subject])
        left = fleet.vc + fleet.vt - lost_vc[order.subject] - lost_vt[order.subject]
        launched = [e for e in result.events if e.kind == "attaque_robots" and e.subject == order.subject]
        # Revue du lot H : `flotte_vide` si et seulement si la flotte est vide au cadre « 14 ». Lot Q, bloc C (Q18,
        # NBL-D238) : sauf si elle a lancé des robots (VC tous transformés, VT perdus sous le feu) : appliquée, vide.
        emptied = order.subject not in after or not (after[order.subject].vc + after[order.subject].vt)
        if (outcome.reason == "flotte_vide") != (emptied and not robots):
            return False
        if robots and emptied and left != robots // 2:
            return False  # Q18 : la flotte n'est vide que si ses vaisseaux restants sont les VC transformés.
        if not robots and not left:
            if outcome.applied or outcome.reason != "flotte_vide" or launched:
                return False
        elif not robots:
            # Lot Q (NBL-D222) : VC à transformer tous détruits, flotte non vide.
            if outcome.applied or outcome.reason != "vc_d_attaque_insuffisants" or launched:
                return False
        elif (not outcome.applied or outcome.reason is not None or len(launched) != 1
              or launched[0] != Event("14", "attaque_robots", order.subject, order.player, fleet.world, robots)):
            return False
        else:
            forces[fleet.world][order.player] += robots
    return _valid_concurrent_robot_attacks(initial, result, labels, forces)


def _valid_result_robot_transforms(orders, result, initial=None) -> bool:
    """Lot Q (NBL-D221) : issue des « M_m T x R I » résolus au poids 6, recalculée depuis le cadre « 5 ».

    Comme `coloniser.resolve` : si la somme des transformations d'un monde atteint sa population au cadre « 5 »,
    chacune est non appliquée, `robots_insuffisants_au_poids_6` (NBL-D154) ; sinon, sur un monde qui n'appartient plus
    à l'auteur de l'ordre, non appliquée, `possession_requise` ; sinon appliquée, sans motif. Chaque issue appliquée a
    son évènement du poids 6 (monde, auteur, montant), et aucune autre n'en a. Une issue d'un autre poids (refus
    antérieur) n'est pas contrôlée ici.
    """
    transforms = [o for o in orders if o.action is Action.ROBOTS_TO_INDUSTRY]
    if not transforms:
        return True
    labels = [frame.phase for frame in result.phases]
    by_id = defaultdict(list)
    for o in result.outcomes:
        by_id[o.id].append(o)
    settled = [o for o in transforms if any(getattr(x, "phase", None) == "6" for x in by_id[o.id])]
    if not settled:
        return not any(e.phase == "6" and e.kind == Action.ROBOTS_TO_INDUSTRY.value for e in result.events)
    if "5" not in labels:
        return False
    worlds = {w.id: w for w in result.phases[labels.index("5")].worlds}
    asked = Counter()
    for o in settled:
        asked[o.subject] += o.amount if type(o.amount) is int else 0
    expected = Counter()
    # Lot Q, bloc C (Q16, NBL-D236) : un monde qui n'est plus robotisé au poids 6 n'a plus de robots à transformer.
    robotized_6 = _robotized_before_fourteen(initial, result) if initial is not None and initial.robots is not None else None
    for o in settled:
        world = worlds.get(o.subject)
        if world is None or len(by_id[o.id]) != 1:
            return False
        issued = by_id[o.id][0]
        if type(issued) is not Outcome or issued.player != o.player:
            return False
        if asked[o.subject] >= world.population or robotized_6 is not None and o.subject not in robotized_6:
            reason = "robots_insuffisants_au_poids_6"
        elif world.owner != o.player:
            reason = "possession_requise"
        else:
            reason = None
        if issued.applied != (reason is None) or issued.reason != reason:
            return False
        if reason is None:
            expected[(o.subject, o.player, o.amount)] += 1
    published = Counter((e.subject, e.player, e.amount) for e in result.events
                        if e.phase == "6" and e.kind == Action.ROBOTS_TO_INDUSTRY.value)
    return published == expected


def _valid_concurrent_robot_attacks(initial, result, labels, forces) -> bool:
    """Lot I (NBL-D201, revue) : conflit A4 des attaques de robots de plusieurs joueurs sur un même monde, recalculé.

    Pour chaque monde où au moins deux joueurs lancent des robots (montants déjà recalculés), et au moins un robot :
    - le conflit n'est admis que si `robot_clash_disturbed` est faux sur les évènements publiés avant le premier
      `attaque_robots` du poids 14 (sinon la résolution lève `attaques_robots_concurrentes_hors_tranche`) ; les robots
      du monde sont alors ceux de l'ouverture (`Snapshot.robots`) et du cadre qui précède « 14 » ;
    - `_concurrent_robot_attacks` est rejoué sur ce monde : ses évènements (`robots_detruits` du conflit, puis
      `capture_robots`, `monde_vide_apres_attaque` ou l'assaut des survivants contre les populations) forment, dans
      l'ordre, un seul bloc contigu d'évènements publiés ; propriétaire et population du monde au cadre « 14 » et son
      appartenance à `robots` du résultat sont ceux du rejeu.
    Lot J (NBL-D205, lacune relevée par la revue du lot I) : l'attaque d'un seul joueur est rejouée de même
    (`_robot_assault`) sur un monde que `robot_clash_disturbed` ne déclare pas touché : mêmes contrôles (bloc contigu,
    propriétaire et population au cadre « 14 », appartenance à `robots`). Sur un monde touché avant l'attaque
    (robots changés aux poids précédents, tir sur ses populations), où la robotisation au moment de l'attaque n'est pas
    lue de l'instantané, l'attaque seule reste contrôlée par R5 et R8 seulement.
    Lot Q, bloc B (Q9, NBL-D228) : sur un monde touché avant l'attaque, l'attaque seule est rejouée sur l'état du
    moment (`_world_at_attack` : cadre qui précède « 14 », moins les populations ou robots tués par les tirs du poids
    14, neutre si un tir le vide ; robotisation de l'ouverture, des prises et vidages du poids 5 et des tirs) ; et, pour
    tout monde rejoué, les évènements du conflit publiés au poids 14 sur ce monde (`_ATTACK_REPLAY_KINDS`) sont
    exactement le bloc rejoué : un doublon, même juste avant le bloc, est refusé.
    Lot Q, bloc C (Q17, NBL-D237) : la condition `robot_clash_disturbed` ne joue plus ; tout conflit (seul ou
    concurrent) est rejoué sur `_world_at_attack`, y compris un monde privé de ses robots par des humains au poids 5
    (Q16) ou bombé au même tour (Q19, NBL-D239 : le bloc du conflit suit alors les évènements de la bombe).
    """
    contested = {ident: f for ident, f in forces.items() if sum(f.values())}
    if not contested:
        return True
    before = {w.id: w for w in result.phases[labels.index("14") - 1].worlds}
    after = {w.id: w for w in result.phases[labels.index("14")].worlds}
    final = set(result.robots or ())
    events = list(result.events)
    for ident, players in sorted(contested.items()):
        world, now = before.get(ident), after.get(ident)
        if world is None or now is None:
            return False
        block = []
        # Lot Q, bloc B (Q9) puis bloc C (Q17, NBL-D237) : tout conflit, seul ou concurrent, est rejoué sur l'état du
        # monde au moment du conflit (robots changés aux poids précédents, tirs sur ses populations, bombe du même tour).
        world, robotized = _world_at_attack(initial, result, world)
        replay = {ident: world}
        _engine._robot_attack_conflict(ident, Counter(players), replay, robotized, set(), block, Counter())
        if (replay[ident].owner, replay[ident].population) != (now.owner, now.population):
            return False
        if (ident in robotized) != (ident in final):
            return False
        if [e for e in events if e.phase == "14" and e.subject == ident and e.kind in _ATTACK_REPLAY_KINDS] != block:
            return False  # Lot Q, bloc B (Q9) : ni évènement retiré, ni doublon hors du bloc.
        if not block:
            continue
        starts = [i for i in range(len(events) - len(block) + 1) if events[i:i + len(block)] == block]
        if len(starts) != 1:
            return False
        bombs = [i for i, e in enumerate(events) if e.phase == "14" and e.subject == ident
                 and e.kind in _BOMB_KINDS]
        if bombs and starts[0] < bombs[-1]:
            return False  # Lot Q, bloc C (Q19, NBL-D239) : la bombe d'abord, le conflit des robots ensuite.
    return True


# Lot Q, bloc C (Q19, NBL-D239) : évènements d'une bombe sur le monde rasé.
_BOMB_KINDS = frozenset(("monde_bombe", "populations_tuees_par_bombe", "robots_detruits_par_bombe",
                         "industries_detruites_par_bombe", "protections_detruites_par_bombe", "mp_detruites_par_bombe"))
# Lot Q, bloc B (Q9, NBL-D228) : évènements que publie le conflit d'une attaque de robots sur le monde visé.
_ATTACK_REPLAY_KINDS = frozenset(("renfort_robots", "robots_detruits", "populations_tuees", "capture_robots",
                                  "monde_vide_apres_attaque"))


def _derobotized_at_five(initial, result) -> set:
    """Lot Q, bloc C (Q16, NBL-D236) : mondes robotisés de l'ouverture que les humains arrivés au poids 5 privent de tous
    leurs robots (`_humans_on_robots` rejoué depuis le cadre qui précède « 5 », moins les départs, avec les robots
    construits au poids 3). Le rejeu complet est contrôlé par `_valid_robot_emigration_clashes`."""
    opening = set(initial.robots or ())
    targets = sorted(i for i in _human_arrivals(result) if i in opening)
    labels = [frame.phase for frame in result.phases]
    if not targets or "5" not in labels[1:]:
        return set()
    worlds_5 = {w.id: w for w in result.phases[labels.index("5") - 1].worlds}
    humans, built = _human_arrivals(result), _built_robots(result)
    departures = Counter()
    for e in result.events:
        if e.phase == "5" and e.kind in ("emigration", "emigration_perdue", "emigration_robots") and type(e.amount) is int:
            departures[e.subject] += e.amount
    gone = set()
    for ident in targets:
        w = worlds_5.get(ident)
        if w is None:
            continue
        replay = {ident: replace(w, population=w.population - departures[ident])}
        try:
            left = _engine._humans_on_robots(ident, sum(humans[ident].values()), replay, frozenset({ident}), [],
                                             Counter(), Counter({ident: built[ident]}),
                                             _engine.population_supported(result.profile))
        except (InvalidTurn, UnsupportedScenario):
            continue
        if ident not in left:
            gone.add(ident)
    return gone


def _robotized_before_fourteen(initial, result):
    """Mondes robotisés à l'ouverture du poids 14 : ouverture, puis prises et vidages du poids 5 (R6, R8, J).

    Lot Q, bloc C (Q16, NBL-D236) : moins les mondes que les humains arrivés privent de leurs robots, avant les robots
    arrivés au même poids (`_derobotized_at_five`)."""
    robotized = set(initial.robots or ()) - _derobotized_at_five(initial, result)
    for e in result.events:
        if e.phase == "5" and e.kind in ("capture_robots", "robotisation_par_dechargement"):
            robotized.add(e.subject)
        elif e.phase == "5" and e.kind in ("monde_vide_apres_dechargement_de_robots",
                                           "monde_vide_apres_emigration_de_robots"):
            robotized.discard(e.subject)
    return robotized


def _world_at_attack(initial, result, world):
    """Lot Q, bloc B (Q9) : monde visé au moment des conflits des attaques de robots, et mondes robotisés alors.

    Cadre qui précède « 14 », moins les populations ou robots tués par les tirs du poids 14 sur ce monde
    (`populations_tuees_par_tir`, `robots_detruits_par_tir`), neutre et hors des robotisés si un tir le vide
    (`monde_vide_apres_tir`, NBL-D149). Les déplacements ne changent pas les mondes.

    Lot Q, bloc C (Q19, NBL-D239) : un monde bombé au même tour (`monde_bombe`) est rasé avant le conflit : neutre,
    sans population, robots, industries, protections ni MP, plafond nul, hors des robotisés."""
    robotized = _robotized_before_fourteen(initial, result)
    for e in result.events:
        if e.phase != "14" or e.subject != world.id:
            continue
        if e.kind in ("populations_tuees_par_tir", "robots_detruits_par_tir") and type(e.amount) is int:
            world = replace(world, population=world.population - e.amount)
        elif e.kind == "monde_vide_apres_tir":
            world = replace(world, owner=None)
            robotized.discard(world.id)
        elif e.kind == "monde_bombe":
            world = replace(world, owner=None, population=0, cap=0, industries=0, vi=0, vp=0, mp=0)
            robotized.discard(world.id)
    return world, robotized


_BOMB_PARTS = (("populations_tuees_par_bombe", "humans"), ("robots_detruits_par_bombe", "robots"),
               ("industries_detruites_par_bombe", "industries"), ("protections_detruites_par_bombe", "ships"),
               ("mp_detruites_par_bombe", "mp"))


def _valid_result_bombs(initial, orders, result) -> bool:
    """Lot Q, bloc C (Q19, NBL-D239) : monde bombé par les bombes de plusieurs joueurs au même tour.

    Pour chaque monde d'orbite de bombes larguées (`DROP_BOMB` du lot gelé, flottes de l'ouverture) par au moins deux
    joueurs : un seul `monde_bombe`, dont le montant est la population du monde au moment de la bombe (cadre qui
    précède « 14 », moins les populations ou robots tués par les tirs du poids 14) ; humains ou robots selon que le
    monde est alors robotisé ; les destructions de chaque nature, comptées une fois, se partagent exactement comme
    `bomb_shares` (parts égales par flotte, restes dans l'ordre des flottes, puis par joueur, un groupe d'évènements par
    joueur dans l'ordre de sa première flotte). Ailleurs, rien de nouveau n'est contrôlé ici. Limite : les totaux
    d'industries, de protections et de MP détruites sont lus des évènements (combat non recalculé, NBL-D226).
    """
    if not robotron_bomb_supported(initial.profile):
        return True
    positions = {f.id: f.world for f in initial.fleets}
    droppers = defaultdict(list)
    for o in orders:
        if o.action is Action.DROP_BOMB and o.subject in positions:
            droppers[positions[o.subject]].append((o.subject, o.player))
    shared = {ident: d for ident, d in droppers.items() if len({p for _, p in d}) > 1}
    if not shared:
        return True
    labels = [frame.phase for frame in result.phases]
    if "14" not in labels[1:]:
        return False
    before = {w.id: w for w in result.phases[labels.index("14") - 1].worlds}
    robotized = _robotized_before_fourteen(initial, result)
    events = list(result.events)
    kinds = dict(_BOMB_PARTS)
    for ident, d in sorted(shared.items()):
        w = before.get(ident)
        if w is None:
            return False
        population = w.population
        for e in events:
            if e.phase == "14" and e.subject == ident and e.kind in ("populations_tuees_par_tir",
                                                                      "robots_detruits_par_tir"):
                population -= e.amount if type(e.amount) is int else 0
            elif e.phase == "14" and e.subject == ident and e.kind == "monde_vide_apres_tir":
                robotized.discard(ident)
        hits = [e for e in events if e.phase == "14" and e.kind == "monde_bombe" and e.subject == ident]
        if len(hits) != 1 or hits[0].amount != population or hits[0].player != min(d)[1]:
            return False
        published = [e for e in events if e.phase == "14" and e.subject == ident and e.kind in kinds]
        totals = dict.fromkeys(kinds.values(), 0)
        for e in published:
            if type(e.amount) is not int or e.amount < 1:
                return False
            totals[kinds[e.kind]] += e.amount
        owned = ident in robotized
        if (totals["robots"], totals["humans"]) != ((population, 0) if owned else (0, population)):
            return False
        expected = [Event("14", kind, ident, player, hits[0].target, part[name])
                    for player, _, part in _engine.bomb_shares(d, totals)
                    for kind, name in _BOMB_PARTS if part[name]]
        if published != expected:
            return False
    return True


def _valid_destroyed_populations(initial, orders, result) -> bool:
    """Lot Q, bloc B (Q9, NBL-D227) : motif `populations_detruites` recalculé hors cargaison de robots.

    Profils de l'attaque de robots sans registre `robot_cargo` (`robotron-attaque/1`, `robotron-emigration/1`,
    `robotron-bombe/1`, `cargaison-populations/1` à `/3`) ; le registre `robot_cargo` le recalcule déjà
    (`_valid_result_robot_cargo`). Comme la résolution : au Robotron, publié à chaque tour, 2 points par population
    humaine tuée par ses robots (poids 5 et 14), sa bombe, ses tirs sur la cargaison ou sur un monde ; à l'Empereur et à
    l'Antiquaire, −1 par population détruite par sa bombe, ses tirs, ou ses robots du poids 5 (NBL-D219), publié
    seulement s'il n'est pas nul ; à aucun autre joueur. Les populations tuées du poids 5 sont recalculées par
    `_valid_robot_rights_and_kills` dans les profils de l'émigration de robots ; celles du poids 14, par le rejeu de
    l'attaque (`_valid_concurrent_robot_attacks`).
    """
    if (not robotron_attack_supported(initial.profile) or result.robot_cargo is not None
            or complete_supported(initial.profile)):  # S1-b (NBL-D284) : barème unique dans `complet/1`.
        return True
    if robotron_emigration_supported(initial.profile) and _valid_robot_rights_and_kills(initial, orders, result) is None:
        return False
    roles = {p.id: p.role for p in result.players}
    killed, destroyed = Counter(), Counter()
    for e in result.events:
        if e.kind in ("populations_tuees", "populations_tuees_par_bombe", "populations_detruites_en_cargaison",
                      "populations_tuees_par_tir"):
            if type(e.amount) is not int or e.amount < 1:
                return False
            killed[e.player] += e.amount
            if e.kind != "populations_tuees" or e.phase == "5":
                destroyed[e.player] += e.amount
    for score in result.scores:
        published = dict(score.motives).get("populations_detruites")
        if roles.get(score.player) == "robotron":
            if published != 2 * killed[score.player]:
                return False
        elif roles.get(score.player) in ("empereur", "antiquaire"):
            if published != (-destroyed[score.player] if destroyed[score.player] else None):
                return False
        elif published is not None:
            return False
    return True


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
             and tuple(sorted(player.id for player in result.players)) == app._players
             and valid_plunder_grants(result.profile, app._players, result.plunder_grants)
             and valid_mp_loading_grants(result.profile, app._players, result.mp_loading_grants)
             and _valid_result_mp_loads(initial.profile, batch.engine_batch.orders, result)
             and _valid_result_treasures(initial, batch.engine_batch.orders, result))
    _require((result.exploration is None) == (initial.exploration is None))
    _require((result.converts is None) == (initial.converts is None))
    if result.converts is not None:
        try:
            check_converts(result.converts, {p.id: p for p in result.players},
                           {w.id: w for w in result.final.worlds}, **_engine._plunder_exception(result.profile))
        except ValueError as exc:
            raise ValueError("point_de_reprise_incoherent") from exc
        if complete_supported(result.profile):
            # NBL-D320 : seul un monde pillé à ce tour peut finir entièrement converti sans appartenir à sa Foi
            # (R02 § VI.2.1 p. 27).
            finals = {w.id: w for w in result.final.worlds}
            pillaged = {e.subject for e in result.events if e.kind == "pillage_monde" and e.phase == "16"}
            _require(all(c.world in pillaged for c in result.converts
                         if c.count == finals[c.world].population and finals[c.world].owner != c.faith))
        try:
            _require(_valid_result_converts(initial, result, batch.engine_batch.orders))
        except (KeyError, IndexError, TypeError, AttributeError, ArithmeticError) as exc:
            raise ValueError("point_de_reprise_incoherent") from exc  # Journal que le parcours ne peut pas suivre.
    _require((result.robots is None) == (initial.robots is None))
    if result.robots is not None:
        # Lot R3 : aucun ordre du profil ne crée ni ne retire de robots. Lot R5 (NBL-D87) : seuls les mondes
        # d'orbite des attaques de robots du lot gelé peuvent entrer dans l'ensemble ou en sortir.
        attacked = settled = set()
        if robotron_attack_supported(initial.profile):
            positions = {f.id: f.world for f in initial.fleets}
            attacked = {positions.get(o.subject) for o in batch.engine_batch.orders if o.action is Action.ROBOT_ATTACK}
        if robotron_emigration_supported(initial.profile):
            # Lot R6 (NBL-D92) : un monde neutre peut aussi entrer dans l'ensemble par une émigration de robots,
            # jamais en sortir (le monde de départ n'est jamais vidé, NBL-D91).
            settled = {o.target for o in batch.engine_batch.orders if o.action is Action.EMIGRATE_ROBOTS}
        if initial.robot_cargo is not None:
            # Lot R8 (NBL-D138) : un monde d'orbite d'un déchargement de robots entre dans l'ensemble (renfort,
            # prise, robotisation) ou en sort (duel à égalité contre les robots d'autrui), comme une attaque.
            positions = {f.id: f.world for f in initial.fleets}
            attacked = set(attacked) | {positions.get(o.subject) for o in batch.engine_batch.orders
                                        if o.action is Action.UNLOAD_ROBOTS}
        bombed = set()
        if robotron_bomb_supported(initial.profile):
            # Lot R7 (NBL-D98) : un monde bombé perd tous ses robots et sort de l'ensemble.
            positions = {f.id: f.world for f in initial.fleets}
            bombed = {positions.get(o.subject) for o in batch.engine_batch.orders if o.action is Action.DROP_BOMB}
        _require(set(result.robots) - set(initial.robots) <= attacked | settled)
        fired = set()
        if world_fire_supported(initial.profile):
            # Lot R9 (NBL-D149) : un monde robotisé dont un tir sur les populations détruit tous les robots sort de
            # l'ensemble.
            positions = {f.id: f.world for f in initial.fleets}
            fired = {positions.get(o.subject) for o in batch.engine_batch.orders
                     if o.action is Action.FIRE_POPULATIONS}
        landed = set()
        if robotron_emigration_supported(initial.profile):
            # Lot Q, bloc C (Q14, Q16 : NBL-D234, NBL-D236) : un monde robotisé peut aussi sortir de l'ensemble au
            # poids 5, privé de ses robots par des humains arrivés, ou vidé par le conflit des robots arrivés.
            landed = set(settled) | {o.target for o in batch.engine_batch.orders if o.action in _engine.EMIGRATIONS}
        _require(set(initial.robots) - set(result.robots) <= attacked | bombed | fired | landed)
        if robotron_emigration_supported(initial.profile):
            # Lot Q, bloc C (Q14, Q16) : un monde dont le poids 5 change la robotisation (prise, vidage, humains
            # vainqueurs de ses robots) la garde jusqu'au résultat s'il n'est ni attaqué, ni bombé, ni visé par un tir
            # sur ses populations au poids 14.
            positions = {f.id: f.world for f in initial.fleets}
            later = {positions.get(o.subject) for o in batch.engine_batch.orders
                     if o.action in (Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.FIRE_POPULATIONS)}
            at_five = _robotized_before_fourteen(initial, result)
            for ident in (at_five ^ set(initial.robots)) - later:
                _require((ident in at_five) == (ident in set(result.robots)))
        try:
            check_robots(result.robots, {w.id: w for w in result.final.worlds})
        except ValueError as exc:
            raise ValueError("point_de_reprise_incoherent") from exc
    _require((result.bombs is None) == (initial.bombs is None))
    if result.bombs is not None:
        # Lot R7 (NBL-D96 à NBL-D98) : seules les flottes qui larguent perdent leur bombe, seules celles dont la
        # construction est appliquée en gagnent une, et seuls leurs mondes d'orbite s'ajoutent aux mondes bombés.
        orders = batch.engine_batch.orders
        positions = {f.id: f.world for f in initial.fleets}
        dropped = {o.subject for o in orders if o.action is Action.DROP_BOMB}
        applied = {o.id for o in result.outcomes if getattr(o, "applied", False)}
        built = {o.subject for o in orders if o.action is Action.BUILD_BOMB and o.id in applied}
        _require(set(result.bombs.fleets) == (set(initial.bombs.fleets) - dropped) | built)
        _require(set(result.bombs.worlds) == set(initial.bombs.worlds) | {positions.get(i) for i in dropped})
        try:
            check_bombs(result.bombs, {w.id: w for w in result.final.worlds},
                        {f.id: f for f in result.final.fleets})
        except ValueError as exc:
            raise ValueError("point_de_reprise_incoherent") from exc
    _require((result.population_cargo is None) == (initial.population_cargo is None))
    if result.population_cargo is not None:
        # Lot C1 : la cargaison finale est celle de l'ouverture, moins les déchargements du poids 5, plus les
        # chargements du poids 13 (NBL-D109, NBL-D110), moins les pertes du combat du poids 14 (lot C2,
        # NBL-D115), et tient dans les flottes finales de leur propriétaire.
        expected = Counter({e.fleet: e.count for e in initial.population_cargo})
        for e in result.events:
            if e.kind in ("dechargement_populations", "perte_n_combat"):
                expected[e.subject] -= e.amount
            elif e.kind == "chargement_populations":
                expected[e.subject] += e.amount
        _require({e.fleet: e.count for e in result.population_cargo} == {k: n for k, n in expected.items() if n})
        # Lot C2 : chaque perte de non-convertis d'une flotte est imputée à ses tireurs (NBL-D116). Lot C5 : les
        # convertis perdus aussi (NBL-D134).
        lost, killed = Counter(), Counter()
        for e in result.events:
            if e.kind in ("perte_n_combat", "perte_c_combat"):
                lost[e.subject] += e.amount
            elif e.kind == "populations_detruites_en_cargaison":
                killed[e.target] += e.amount
        _require(lost == killed)
        try:
            population = check_population_cargo(result.population_cargo, {p.id: p for p in result.players},
                                                {f.id: f for f in result.final.fleets},
                                                frozenset(result.bombs.fleets) if result.bombs is not None
                                                else frozenset())
            if result.convert_cargo is not None:
                check_convert_cargo(result.convert_cargo, {p.id: p for p in result.players},
                                    {f.id: f for f in result.final.fleets}, population)
        except (InvalidTurn, UnsupportedScenario) as exc:
            raise ValueError("point_de_reprise_incoherent") from exc
    _require((result.convert_cargo is None) == (initial.convert_cargo is None))
    if result.convert_cargo is not None:
        # Lot C5 : convertis finaux = ouverture − déchargements du poids 5 + chargements du poids 13 − pertes du
        # combat du poids 14 (NBL-D131, NBL-D134), de la Foi du propriétaire.
        expected = Counter({e.fleet: e.count for e in initial.convert_cargo})
        for e in result.events:
            if e.kind in ("dechargement_convertis", "perte_c_combat"):
                expected[e.subject] -= e.amount
            elif e.kind == "chargement_convertis":
                expected[e.subject] += e.amount
        _require({e.fleet: e.count for e in result.convert_cargo} == {k: n for k, n in expected.items() if n})
        # Lot C5 (NBL-D134) : la perte de chaque flotte se partage au prorata N / C de sa cargaison à l'ouverture
        # du poids 14 ; ses martyrs, de la Foi de la flotte, sont au plus ses convertis perdus et font le motif
        # `martyrs` (2 points par martyr, publié seulement s'il n'est pas nul).
        at_14_n = Counter({e.fleet: e.count for e in initial.population_cargo or ()})
        at_14_c = Counter({e.fleet: e.count for e in initial.convert_cargo})
        lost_n, lost_c, martyred, faithful = Counter(), Counter(), Counter(), Counter()
        losers = {}
        for e in result.events:
            if e.kind == "dechargement_populations":
                at_14_n[e.subject] -= e.amount
            elif e.kind == "chargement_populations":
                at_14_n[e.subject] += e.amount
            elif e.kind == "dechargement_convertis":
                at_14_c[e.subject] -= e.amount
            elif e.kind == "chargement_convertis":
                at_14_c[e.subject] += e.amount
            elif e.kind == "perte_n_combat":
                lost_n[e.subject] += e.amount
            elif e.kind == "perte_c_combat":
                lost_c[e.subject] += e.amount
                losers[e.subject] = e.player
            elif e.kind == "martyrs_en_cargaison":
                martyred[e.subject] += e.amount
                faithful[e.player] += e.amount
                _require(type(e.amount) is int and e.amount > 0 and losers.get(e.subject) == e.player)
            elif e.kind in ("martyrs_tir_populations", "martyrs_robots", "martyrs_bombe"):
                # Lot « Martyrs » (NBL-D180) : recalculés par `_valid_result_world_fire` ; même motif. NBL-D334,
                # NBL-D336 : martyrs des robots et des bombes, recalculés par `_valid_result_converts`.
                faithful[e.player] += e.amount
        for ident in set(lost_n) | set(lost_c):
            _require(_split_cargo_loss(lost_n[ident] + lost_c[ident], at_14_n[ident], at_14_c[ident])
                     == (lost_n[ident], lost_c[ident]))
        _require(all(martyred[ident] <= lost_c[ident] for ident in martyred))
        _require(_valid_cargo_martyrs(result))
        for score in result.scores:
            _require(dict(score.motives).get("martyrs", 0) == MARTYR_POINTS * faithful[score.player])
    _require((result.robot_cargo is None) == (initial.robot_cargo is None))
    if result.robot_cargo is not None:
        _require(_valid_result_robot_cargo(initial, result, batch.engine_batch.orders))
    _require(_valid_cargo_events_ordered(initial, batch.engine_batch.orders, result))
    _require(_valid_cargo_loss_players(initial, result))
    _require(_valid_result_population_rights(initial, batch.engine_batch.orders, result))
    _require(_valid_result_alliances(initial, batch.engine_batch.orders, result))
    _require(_valid_result_world_fire(initial, batch.engine_batch.orders, result))
    _require(_valid_result_budget(initial, batch.engine_batch.orders, result))
    _require(_valid_result_combat_fallback(initial, batch.engine_batch.orders, result))
    _require(_valid_result_robot_attacks(initial, batch.engine_batch.orders, result))
    _require(_valid_result_robot_transforms(batch.engine_batch.orders, result, initial))
    _require(_valid_crossed_routes(initial, batch.engine_batch.orders, result))
    _require(_valid_result_routes(initial, batch.engine_batch.orders, result))
    _require(_valid_protection_fire_idle(initial, batch.engine_batch.orders, result))
    _require(_valid_destroyed_populations(initial, batch.engine_batch.orders, result))
    _require(_valid_complete_destructions(initial, batch.engine_batch.orders, result))
    _require(_valid_result_bombs(initial, batch.engine_batch.orders, result))
    _require(_valid_complete_registers(initial, batch.engine_batch.orders, result))
    _require(_valid_complete_replays(initial, batch.engine_batch.orders, result))
    _require(_valid_emigration_captures_ordered(result))
    _require(_valid_event_phases_ordered(result))
    _require((result.jihad is None) == (initial.jihad is None))
    if result.jihad is not None:
        try:
            check_jihad_ledger(result.jihad, {p.id: p.role for p in result.players},
                               {w.id: w for w in result.final.worlds}, last_turn=result.turn)
        except JihadLedgerError as exc:
            raise ValueError("point_de_reprise_incoherent") from exc
    if result.exploration is not None:
        try:
            check_ledger(result.exploration,
                         explorers={p.id for p in result.players if p.role == "explorateur"},
                         ordinary_worlds={w.id for w in result.final.worlds if w.kind == "ordinaire"},
                         players=app._players, worlds={w.id for w in result.final.worlds},
                         meva=explorer_meva_supported(initial.profile),
                         mines=explorer_meva_mines_supported(initial.profile),
                         owners={w.id: w.owner for w in result.final.worlds})
        except ValueError as exc:
            raise ValueError("point_de_reprise_incoherent") from exc
        # Les départs et leurs titulaires sont figés depuis la création.
        _require(tuple((s.world, s.initial_owner) for s in result.exploration.starts)
                 == tuple((s.world, s.initial_owner) for s in initial.exploration.starts))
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
        local_ids = dict(batch.local_order_ids)
        _require(all(_valid_report_mp_loads(report, result, local_ids) for report in record.reports))
        if treasure_web_supported(initial.profile):
            _require(all(treasure_report_matches(published._published[number][p.id], p, result.final.worlds,
                                                 result.final.fleets, result.treasures) for p in result.players))
        # NBL-D186 : les chiffres propres publiés (flottes, mondes vus ce tour) sont recoupés avec le résultat.
        _require(all(_valid_report_figures(published._published[number][p.id], result) for p in result.players))
        app._publication._published[number] = published._published[number]


def restore(payload: str, clock) -> tuple[GameTurns, dict[int, RandomPlan]]:
    state = _decode(_Checkpoint, json.loads(payload, object_pairs_hook=_unique_fields))
    members = dict(state.members)
    _require(len(members) == len(state.members))
    app = GameTurns(members, state.initial_reports, clock=clock, mode=state.mode,
                    administrators=state.administrators, referee=state.referee)
    plans: dict[int, RandomPlan] = {}
    for turn in state.turns:
        _restore_turn(app, plans, turn)
    return app, plans
