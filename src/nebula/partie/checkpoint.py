"""Le point de reprise d’une partie : la sauvegarder en texte, puis la relire en vérifiant tout."""

from collections import OrderedDict
from dataclasses import replace
from hashlib import sha256
import json
from threading import Lock
import zlib

from nebula.regles.order_shape import order_shape, treasure_unload_conflicts
from nebula.regles.orders import Action
from nebula.regles.state import FrozenOrdersWithNames
from .checkpoint_format import Checkpoint, Freeze, TurnState, dumps, _reading, read_value, require, unique_fields
from .draw_plans import DRAW_VERSION, RandomPlan, valid_plan
from .known_treasures import treasure_order_available
from .publication import _ResolvedTurn, GamePublication, PublishedTreasureReport
from .turn_closing import close_batch
from .turn_records import is_label
from .turns import GameTurns


VERSION = 1


def _reports_in_order(reports):
    return tuple(reports[player] for player in sorted(reports))


_TURNS = ',"turns":['  # Les clés sont triées : les tours ferment le point de reprise.
_KNOWN_GAMES = 4  # Parties gardées en lecture partielle : une grande partie avancée pèse plus de cent mégaoctets.
# Ce qui a été lu ou écrit en dernier : texte avant les tours, propre à chaque partie → rang du tour → (taille et
# empreinte du texte exact, texte compressé, valeur immuable).
_known_games: "OrderedDict[str, dict[int, tuple[tuple[int, bytes], bytes, TurnState]]]" = OrderedDict()
_known_lock = Lock()


def _packed(text: str) -> bytes:
    """Le texte d'un tour se compresse environ quinze fois : gardé tel quel, il pesait plus que la partie (NBL-D432)."""
    return zlib.compress(text.encode("utf-8", "surrogatepass"), 1)


def _mark(text: str) -> tuple[int, bytes]:
    """Reconnaît un texte sans le garder ni le décompresser (NBL-D433)."""
    return len(text), sha256(text.encode("utf-8", "surrogatepass")).digest()


def _unpacked(packed: bytes) -> str:
    return zlib.decompress(packed).decode("utf-8", "surrogatepass")


def _known_turns(game: str) -> dict[int, tuple[tuple[int, bytes], bytes, TurnState]]:
    with _known_lock:
        turns = _known_games.setdefault(game, {})
        _known_games.move_to_end(game)
        while len(_known_games) > _KNOWN_GAMES:
            _known_games.popitem(last=False)
        return turns


def _same_turn(one: TurnState, other: TurnState) -> bool:
    """Mêmes objets immuables, pas seulement égaux : le texte déjà connu est alors exactement celui à écrire."""
    dates = ("deadline", "cutoff_observed_at", "freeze")
    return (all(getattr(one, name) is getattr(other, name) for name in ("initial", "authorization", "plan", "result"))
            and all(getattr(one, name) == getattr(other, name) for name in dates)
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
        freeze = None if batch is None else Freeze(batch.reference, batch.onr, batch.closed_at, binding)
        result = publication._resolved[number].result if number in publication._resolved else None
        submissions = tuple(turn.submissions[key] for key in sorted(turn.submissions))
        timeline.append(TurnState(
            turn.initial, turn.deadline, turn.cutoff_observed_at, submissions, freeze,
            turn.authorization, plans.get(number), result,
            _reports_in_order(publication._published.get(number, {})),
        ))
    shell = dumps(Checkpoint(tuple(sorted(app._members.items())), app._mode,
                              tuple(sorted(app._administrators)), app._referee, _reports_in_order(initial), ()))
    texts, kept = [shell[:-2]], _known_turns(shell[:-2])
    for rank, turn in enumerate(timeline):
        _, packed, known = kept.get(rank, (None, b"", None))
        if rank:
            texts.append(",")
        texts.append(_unpacked(packed) if known is not None and _same_turn(turn, known) else dumps(turn))
    texts.append("]}")
    return "".join(texts)  # Une seule copie.


def _restore_submissions(app, turn, record):
    number = turn.initial.turn
    for entry in record.submissions:
        receipt = entry.receipt
        require(entry.player in app._players and entry.player not in turn.submissions)
        require(receipt.turn == number and receipt.revision >= 1
                and receipt.registered_at < turn.deadline and receipt.order_count == len(entry.orders))
        require(all(order.player == entry.player and order_shape(order) for order in entry.orders)
                and len({order.id for order in entry.orders}) == len(entry.orders))
        orders = tuple(o for o in entry.orders if o.action in (Action.LOAD_TREASURE, Action.UNLOAD_TREASURE))
        report = app._publication._published[number - 1][entry.player]
        require(not treasure_unload_conflicts(orders)  # NBL-D482.
                and all(treasure_order_available(report, order) for order in orders))
        turn.submissions[entry.player] = entry


def _restore_turn(app, plans, record):
    initial, cutoff = record.initial, record.cutoff_observed_at
    number = initial.turn
    require(number not in app._turns)
    app.open(initial, record.deadline)
    turn = app._turns[number]
    require(cutoff is None or cutoff >= record.deadline)
    turn.cutoff_observed_at = cutoff
    _restore_submissions(app, turn, record)

    freeze, grant, plan, result = record.freeze, record.authorization, record.plan, record.result
    if freeze is None:
        require(grant is None and plan is None and result is None and not record.reports)
        return
    require(cutoff is not None and freeze.closed_at >= cutoff)
    source = app._publication._previous_names_at(initial)
    batch = close_batch(turn, app._players, app._mode, freeze.closed_at, source)
    binding = batch.engine_batch.name_binding if isinstance(batch.engine_batch, FrozenOrdersWithNames) else None
    require(freeze.name_binding == binding)
    require((batch.reference, batch.onr) == (freeze.reference, freeze.onr))
    turn.batch = batch
    if grant is not None:
        require(grant.reference == batch.reference and grant.role is batch.required_role
                and is_label(grant.actor) and is_label(grant.reason) and app._may_authorize(grant.actor, grant.role))
        turn.authorization = grant
    if plan is not None:
        require(valid_plan(plan, batch.reference))
        plans[number] = plan
    if result is None:
        require(not record.reports)
        return
    require(plan is not None and (batch.required_role is None or grant is not None))
    require((result.game, result.turn, result.revision, result.profile) ==
            (initial.game, number, initial.revision, initial.profile)
            and tuple(sorted(player.id for player in result.players)) == app._players)
    # L'empreinte du fichier (`durable._digest`) atteste le contenu (NBL-D340). La reprise ne recalcule aucune règle du
    # jeu ; la vérification par rejeu (NBL-D329) refait la partie à la demande.
    require(len({draw.key for draw in result.draws}) == len(result.draws))
    for draw in result.draws:
        require(draw.version == DRAW_VERSION)
        try:
            value = plan.draw(draw.key, draw.bound)
        except (KeyError, ValueError) as exc:
            raise ValueError("point_de_reprise_incoherent") from exc
        require(value == draw.value)
    app._publication._resolved[number] = _ResolvedTurn(
        initial, batch.engine_batch, result, batch.local_order_ids,
    )
    if record.reports:
        require(all(type(r) is PublishedTreasureReport and r.known_names is not None for r in record.reports))
        published = GamePublication(app._members, record.reports)
        require(published._game == initial.game and number in published._published)
        app._publication._published[number] = published._published[number]


_JSON = json.JSONDecoder(object_pairs_hook=unique_fields)


def _read_checkpoint(payload: str) -> Checkpoint:
    """Relit le point de reprise, sauf les tours dont le texte n'a pas changé d'un caractère (NBL-D403).

    Un tour joué ne change plus, or chaque dépôt et chaque étape relisent toute la partie. La comparaison porte sur le
    texte entier : la moindre différence fait relire le tour, avec tous ses contrôles.
    """
    border = payload.find(_TURNS)  # Sans copier la suite, presque tout le texte.
    if border < 0 or payload.startswith("]}", border + len(_TURNS)) and len(payload) == border + len(_TURNS) + 2:
        return read_value(Checkpoint, _JSON.decode(payload))
    head = payload[:border]
    shell = read_value(Checkpoint, _JSON.decode(head + _TURNS + "]}"))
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
                turn = read_value(TurnState, value)
            finally:
                _reading.values = None
            text = payload[position:end]
            kept[rank] = _mark(text), _packed(text), turn
        turns.append(turn)
        if payload.startswith("]}", end) and end + 2 == len(payload):
            break
        require(payload.startswith(",", end))
        position = end + 1
    for rank in [rank for rank in tuple(kept) if rank >= len(turns)]:
        kept.pop(rank, None)
    return replace(shell, turns=tuple(turns))


def restore(payload: str, clock) -> tuple[GameTurns, dict[int, RandomPlan]]:
    state = _read_checkpoint(payload)
    members = dict(state.members)
    require(len(members) == len(state.members))
    app = GameTurns(members, state.initial_reports, clock=clock, mode=state.mode,
                    administrators=state.administrators, referee=state.referee)
    plans: dict[int, RandomPlan] = {}
    for turn in state.turns:
        _restore_turn(app, plans, turn)
    return app, plans
