"""Clôture d’un tour : les ordres reçus deviennent un lot scellé par une empreinte."""

from collections import OrderedDict
from dataclasses import asdict, replace
from datetime import datetime
from hashlib import sha256
import json
from threading import Lock
from typing import Optional

from nebula.regles.orders import EngineOrder, RouteOrder, WorldNameOrder
from nebula.regles.published_names import NamesFreeze, PublishedNames
from nebula.regles.state import FrozenOrdersWithNames, Snapshot
from .turn_records import BatchRef, ClosedBatch, Mode, OpenTurn, Role


_KEPT_DIGESTS = 256
# Identité d'un instantané → (lui-même, gardé pour que son identité ne resserve pas ; son empreinte commencée).
_snapshot_digests: "OrderedDict[int, tuple[Snapshot, object]]" = OrderedDict()
_snapshot_lock = Lock()


def _snapshot_digest(initial: Snapshot):
    """Début de l'empreinte d'un lot : `["nebula/lot-gele/1",<instantané>,`.

    Relire une partie refait l'empreinte de tous ses tours. Un instantané ne change jamais : le début n'est calculé
    qu'une fois (NBL-D433).
    """
    with _snapshot_lock:
        known = _snapshot_digests.get(id(initial))
        if known is not None:
            _snapshot_digests.move_to_end(id(initial))
            return known[1]
    begun = sha256(b'["nebula/lot-gele/1",')
    begun.update(json.dumps(asdict(initial), sort_keys=True, separators=(",", ":")).encode("ascii"))
    begun.update(b",")
    with _snapshot_lock:
        _snapshot_digests[id(initial)] = initial, begun
        while len(_snapshot_digests) > _KEPT_DIGESTS:
            _snapshot_digests.popitem(last=False)
    return begun


def close_batch(turn: OpenTurn, players: tuple[str, ...], mode: Mode, now: datetime,
                prior_names: tuple[PublishedNames, ...]) -> ClosedBatch:
    """Le lot du tour, dans l'ordre des joueurs. `prior_names` : les noms que chacun connaissait à l'ouverture."""
    silent = tuple(player for player in players if player not in turn.submissions)
    accepted = tuple(turn.submissions[player] for player in players if player in turn.submissions)
    initial = turn.initial
    context = (initial.game, initial.turn, initial.revision)
    signed = [(s.player, s.receipt.revision, s.receipt.registered_at.isoformat(), [_signed(o) for o in s.orders])
              for s in accepted]
    rest = json.dumps((turn.deadline.isoformat(), mode.value, signed, silent), sort_keys=True, separators=(",", ":"))
    digest = _snapshot_digest(initial).copy()
    digest.update(rest[1:].encode("ascii"))
    binding = NamesFreeze.bind(digest.hexdigest(), prior_names, players, game=initial.game, turn=initial.turn)
    orders = [(unique_id(order), order) for submission in accepted for order in submission.orders]
    engine_batch = FrozenOrdersWithNames(*context, tuple(replace(o, id=ident) for ident, o in orders), binding)
    return ClosedBatch(BatchRef(*context, binding.lot_digest()), accepted, silent, _approver(mode, silent), engine_batch,
                       tuple((ident, order.id) for ident, order in orders), now)


def unique_id(order: EngineOrder) -> str:
    """Un joueur numérote ses ordres comme il veut. La longueur du nom, en tête, empêche deux joueurs de se confondre."""
    return f"{len(order.player)}:{order.player}{order.id}"


def _signed(order: EngineOrder) -> tuple:
    """Ce que l'empreinte retient d'un ordre."""
    fields = (order.id, order.action.value, order.subject, order.target, order.amount)
    if isinstance(order, RouteOrder):
        return (*fields, order.path)
    return (*fields, order.name) if isinstance(order, WorldNameOrder) else fields


def _approver(mode: Mode, silent: tuple[str, ...]) -> Optional[Role]:
    """Qui doit autoriser la résolution ; `None` si personne. `silent` : les joueurs qui n'ont rien envoyé."""
    if mode is Mode.REFEREED:
        return Role.REFEREE
    return Role.ADMINISTRATOR if mode is Mode.AUTOMATED_ONR and silent else None
