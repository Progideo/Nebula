"""Simulation du tour suivant et des populations, sur les seules connaissances d'un joueur (NBL-D425).

L'instantané de la partie n'entre jamais ici. Un univers supposé est rebâti avec le dernier rapport publié, la fiche du joueur et
ses notes, puis le moteur de la partie y joue les ordres du brouillon. Deux joueurs aux mêmes connaissances ont donc la même
simulation, quoi que cache l'univers réel. Les tirages au sort viennent d'une graine fixe, sans rapport avec celle de la partie.
"""

from dataclasses import dataclass, replace
from hashlib import sha256
from types import SimpleNamespace
from typing import Mapping, Optional

from nebula.regles.combat_turn import valid_combat_levels
from nebula.regles.exploration import ExplorerLedgerEntry, MevaMinesLedger
from nebula.regles.fallback import resolve_turn
from nebula.regles.jihad_turn import JihadLedger, WorldRecord, seed_jihad_ledger
from nebula.regles.orders import CRUEL_TURNS, Action, is_cruel
from nebula.regles.published_names import NamesFreeze, PublishedNames
from nebula.regles.result import following_snapshot
from nebula.regles.state import (
    BombLedger, ConvertCargo, Converts, Fleet, FrozenOrdersWithNames, ObservationResearchPlayer, Player,
    PopulationCargo, RobotCargo, Snapshot, World, retyped_world,
)
from nebula.regles.thing_turn import DRAW
from nebula.regles.treasure_inventory import TreasureLocation
from nebula.regles.turn_random import joint_seed_value
from .annexes import PlayerNote
from .knowledge import published_links
from .known_fleets import carried_converts, carried_population, carried_robots, carries_bomb
from .known_treasures import treasure_piece
from .known_worlds import (
    BlackHoleIntel, BombedWorldIntel, NamedWorldIntel, PlunderedWorldIntel, active_industries, robotized,
)
from .order_families import TREASURE_ORDERS
from .own_fiche import OwnFiche
from .projection import project_report
from .publication import PublishedReport
from .turn_account import TurnAccount, turn_account

HORIZON = 6  # Tours projetés pour les populations, celui des ordres compris.
_FAR = 1000  # Le dernier tour est secret, sauf en CRUEL : la simulation fait comme s'il était loin.
_SEED = sha256(b"nebula/simulation/1").hexdigest()


class ForecastUnavailable(ValueError):
    """Le moteur ne sait pas jouer ce tour supposé."""


@dataclass(frozen=True)
class WorldTrack:
    """Un monde du joueur, tour après tour : (population, plafond, convertis), ou rien quand il n'est plus à lui."""

    world: str
    steps: tuple[Optional[tuple[int, int, int]], ...]


@dataclass(frozen=True)
class Forecast:
    report: PublishedReport
    account: TurnAccount
    populations: tuple[WorldTrack, ...]  # La première étape est l'état publié d'aujourd'hui.
    skipped: tuple  # Ordres du brouillon que la simulation ne joue pas.
    unseen: frozenset[str]  # Mondes jamais observés, supposés vides et neutres.
    dated: Mapping[str, int]  # Mondes dont le dernier état connu date d'un tour passé.


def _people(report: PublishedReport, fiche: OwnFiche) -> set[str]:
    view = report.knowledge
    details = [w.details for w in view.worlds if w.details is not None]
    names = {d.owner for d in details} | {getattr(d, "faith", None) for d in details}
    names |= {f.owner for f in report.foreign_fleets} | {t.owner for t in report.trails} | {t.player for t in report.known_military}
    names |= {*view.encounters, *(report.known_names.names if report.known_names is not None else ())}
    names |= {*fiche.plunder, *fiche.mp_loading, *fiche.population_loading, *fiche.population_unloading, *fiche.alliances}
    if fiche.jihad is not None:
        names.add(fiche.jihad.target)
    return names - {None, view.player}


def _opponent(name: str, report: PublishedReport, me: Player, note: PlayerNote, faiths) -> Player:
    """Un autre joueur : ses niveaux publiés, sinon ceux des notes, sinon les miens."""
    known = next((t for t in report.known_military if t.player == name), None)
    role = "missionnaire" if name in faiths else note.role or "empereur"
    player = ObservationResearchPlayer(
        name, role, ali=0, rad=0, dep=3, car=1, att=(known and known.attack) or note.attack or me.att,
        defence=(known and known.defence) or note.defence or me.defence)
    while not valid_combat_levels(player):  # Une classe supposée plafonne plus bas que le niveau supposé.
        best = max(player.att, player.defence)
        player = replace(player, att=min(player.att, max(1, best - 1)), defence=min(player.defence, max(1, best - 1)))
    return player


def _links(view) -> dict[str, tuple[str, ...]]:
    """Liaisons connues, dans les deux sens, trous noirs compris."""
    found = {ident: set(near) for ident, near in published_links(view.worlds).items()}
    for ident in tuple(found):
        for near in found[ident]:
            found[near].add(ident)
    return {ident: tuple(sorted(near)) for ident, near in found.items() if near}


def _world(intel, links, rank: int) -> World:
    place = (rank, 0)  # Le calcul ne lit pas la place ; la vraie n'est pas toujours publiée.
    details = intel.details
    if isinstance(intel, BlackHoleIntel):
        return World(intel.id, links, place, None, 0, 0, 0, 0, 0, 0, kind="trou_noir")
    if details is None:
        return World(intel.id, links, place, None, 0, 0, 0, 0, 0, 0)
    owner = details.owner if details.population else None
    world = World(intel.id, links, place, owner, details.population, details.cap, details.industries, details.mp,
                  details.mining_capacity, details.vp, details.vi, active_industries(intel))
    changes = {}
    if owner is not None and details.mining_capacity:
        changes.update(mining=True, possession_turns=getattr(details, "possession_turns", 0))
    if isinstance(intel, NamedWorldIntel):
        changes.update(named=True, name=intel.name)
    if isinstance(intel, PlunderedWorldIntel):
        changes.update(plundered=True, plunder_count=intel.plunder_count, plunder_countdown=intel.plunder_countdown)
    return retyped_world(world, **changes) if changes else world


def suppose(report: PublishedReport, profile, fiche: OwnFiche, notes: Mapping[str, PlayerNote], extra=()) -> Snapshot:
    """L'univers tel que ce joueur peut le supposer. `extra` : joueurs que ses ordres nomment."""
    view, me = report.knowledge, fiche.player
    links = _links(view)
    kept = [w for w in sorted(view.worlds, key=lambda w: w.id) if w.id in links]
    worlds = tuple(_world(w, links[w.id], rank) for rank, w in enumerate(kept))
    details = {w.id: w.details for w in kept if w.details is not None}
    state = {w.id: w for w in worlds}
    converts = []
    for ident, seen in sorted(details.items()):
        count, owner = getattr(seen, "converts", 0), state[ident].owner
        if count and count == seen.population and owner is None:
            count -= 1  # Un monde neutre entièrement converti n'attend que sa capture : le moteur ne l'ouvre pas ainsi.
        if count:
            converts.append(Converts(ident, seen.faith, count))
    faiths = {entry.faith for entry in converts} | {getattr(d, "faith", None) for d in details.values()}
    names = _people(report, fiche) | {name for name in extra if name != me.id}
    players = (me, *(_opponent(name, report, me, notes.get(name, PlayerNote()), faiths) for name in sorted(names)))
    friendly = {name for name in names if notes.get(name, PlayerNote()).trust in ("allie", "fiable")} | set(fiche.alliances)
    fleets = [Fleet(f.id, me.id, f.world, f.vc, f.vt, f.cargo_mp, getattr(f, "peaceful", True)) for f in view.own_fleets]
    fleets += [Fleet(f.id, f.owner, f.world, getattr(f, "vc", getattr(f, "total", 0)), getattr(f, "vt", 0), 0, f.owner in friendly)
               for f in report.foreign_fleets]
    ordinary = [w for w in worlds if w.kind == "ordinaire"]
    observed = frozenset(details)
    memory = fiche.memory
    explorers = []
    for player in sorted(players, key=lambda p: p.id):
        if player.role == "explorateur":
            entry = memory if player is me and memory is not None else ExplorerLedgerEntry(player.id, (), ())
            explorers.append(replace(entry, localized=tuple(w for w in entry.localized if w in state),
                                     observed=tuple(w for w in entry.observed if w in observed)))
    pairs = lambda others: tuple(sorted((me.id, other) for other in others))
    cargo = lambda kind, held: tuple(kind(f.id, held(f)) for f in sorted(view.own_fleets, key=lambda f: f.id) if held(f))
    # Mes trésors seulement : le rapport ne dit rien de ceux des autres, ni de ceux d'un monde neutre.
    holders = {w.id for w in worlds} | {f.id for f in view.own_fleets}
    treasures = tuple(piece for piece in map(treasure_piece, getattr(report, "own_treasures", ()))
                      if piece is not None and piece.holder in holders)
    return Snapshot(
        view.game, view.turn + 1, "simulation", profile, view.turn + _FAR if not is_cruel(profile) else CRUEL_TURNS, players, worlds, tuple(sorted(fleets, key=lambda f: f.id)),
        plunder_grants=pairs(fiche.plunder), mp_loading_grants=pairs(fiche.mp_loading), treasures=treasures,
        exploration=MevaMinesLedger(tuple(explorers), tuple(
            (w.id, getattr(details.get(w.id), "meva_count", int(any(w.id in e.observed for e in explorers))))
            for w in sorted(ordinary, key=lambda w: w.id)), ()),
        converts=tuple(converts),
        jihad=_supposed_jihad(report, fiche, worlds),
        robots=tuple(sorted(i for i, d in details.items() if robotized(d) and state[i].owner is not None)),
        bombs=BombLedger(tuple(sorted(f.id for f in (*view.own_fleets, *report.foreign_fleets) if carries_bomb(f))),
                         tuple(w.id for w in kept if isinstance(w, BombedWorldIntel))),
        population_cargo=cargo(PopulationCargo, carried_population),
        population_loading_grants=pairs(fiche.population_loading), population_unloading_grants=pairs(fiche.population_unloading),
        convert_cargo=tuple(ConvertCargo(f.id, me.id, carried_converts(f)) for f in sorted(view.own_fleets, key=lambda f: f.id)
                            if carried_converts(f)),
        robot_cargo=cargo(RobotCargo, carried_robots),
        # Les protections d'un monde ne se mettent pas en paix : seule l'alliance de leur propriétaire les retient.
        alliance_grants=tuple(sorted({*pairs(fiche.alliances), *((friend, me.id) for friend in friendly)})))


def _supposed_jihad(report: PublishedReport, fiche: OwnFiche, worlds) -> JihadLedger:
    """Le Jihad du joueur ; un monde que son rapport dit corrompu a eu la cible pour premier propriétaire (NBL-D65)."""
    ledger = seed_jihad_ledger(worlds)
    if fiche.jihad is None:
        return ledger
    records = {record.world: record for record in ledger.worlds}
    if report.jihad is not None:
        records |= {w.id: WorldRecord(w.id, report.jihad.target) for w in worlds if w.id in report.jihad.corrupted}
    return JihadLedger((fiche.jihad,), tuple(records[ident] for ident in sorted(records)))


def _doubtful_transfer(order, state: Snapshot, notes: Mapping[str, PlayerNote], orders) -> bool:
    """Un ordre de trésor dont l'issue dépend de ce que le joueur ne sait pas : la classe du receveur, ou une pièce illisible."""
    if order.action not in TREASURE_ORDERS:
        return False
    piece = next((piece for piece in state.treasures if piece.id == order.subject), None)
    if piece is None:
        return True
    unloaded = any(o.action is Action.UNLOAD_TREASURE and o.subject == piece.id for o in orders)
    role = next(p.role for p in state.players if p.id == order.player)
    if role == "antiquaire" and (piece.location is TreasureLocation.WORLD or not unloaded):
        return False  # Un Antiquaire donne à qui il veut (NBL-D450).
    if is_cruel(state.profile):
        return False  # Partie CRUEL : tous sont Empereurs, l'issue est certaine.
    receiver = next((f.owner for f in state.fleets if f.id == order.target), None)
    supposed = next((p.role for p in state.players if p.id == receiver), None)
    return receiver not in (None, order.player) and supposed == "empereur" and notes.get(receiver, PlayerNote()).role != "empereur"


def _play(state: Snapshot, orders, names: Mapping[str, tuple[str, ...]]):
    players = tuple(p.id for p in state.players)
    rubrics = tuple(PublishedNames(state.game, state.turn - 1, player, names.get(player, ())) for player in players)
    binding = NamesFreeze.bind("0" * 64, rubrics, players, game=state.game, turn=state.turn)
    return resolve_turn(state, FrozenOrdersWithNames(state.game, state.turn, state.revision, orders, binding),
                        lambda key, bound: 0 if key[3] == DRAW else joint_seed_value(_SEED, _SEED, key, bound))  # La Chose ne se prévoit pas.


def forecast(report: PublishedReport, profile, fiche: OwnFiche, orders, notes: Mapping[str, PlayerNote], *,
             blocked: frozenset[str] = frozenset(), horizon: int = HORIZON) -> Forecast:
    """Joue le tour suivant avec `orders`, puis laisse vivre les mondes jusqu'à `horizon` tours, sans autre ordre.

    `blocked` : identifiants des ordres que le dépôt refuserait. Personne d'autre ne donne d'ordre.
    """
    view, me = report.knowledge, fiche.player
    prefix = f"{len(me.id)}:{me.id}"
    known = report.known_names.names if report.known_names is not None else ()
    try:
        state = suppose(report, profile, fiche, notes, known)
        allowed = tuple(o for o in orders if o.id not in blocked)
        played = tuple(o for o in allowed if not _doubtful_transfer(o, state, notes, allowed))
        result = _play(state, tuple(replace(o, id=prefix + o.id) for o in played), {me.id: tuple(sorted(known))})
        projected = PublishedReport._from_candidate(project_report(result, view, prior_names=report.known_names))
        account = turn_account(result, me.id, SimpleNamespace(orders=played, receipt=None))
        steps = [_owned(state.worlds, state.converts, me.id), _owned(result.final.worlds, result.converts, me.id)]
        for _ in range(horizon - 1):
            state = following_snapshot(state, result, state.revision)
            result = _play(state, (), {})
            steps.append(_owned(result.final.worlds, result.converts, me.id))
    except (ValueError, KeyError) as error:  # Levée du moteur sur une situation supposée qu'il ne traite pas.
        raise ForecastUnavailable("tour_suppose_impossible") from error
    held = sorted({ident for step in steps for ident in step})
    return Forecast(
        projected, account, tuple(WorldTrack(ident, tuple(step.get(ident) for step in steps)) for ident in held),
        tuple(o for o in orders if o not in played),
        frozenset(w.id for w in view.worlds if w.details is None and not isinstance(w, BlackHoleIntel)),
        {w.id: w.seen_turn for w in view.worlds if w.details is not None and w.seen_turn != view.turn})


def _owned(worlds, converts, player: str) -> dict[str, tuple[int, int, int]]:
    faithful = {entry.world: entry.count for entry in converts or ()}
    return {w.id: (w.population, w.cap, faithful.get(w.id, 0)) for w in worlds if w.owner == player}
