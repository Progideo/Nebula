"""Dossier moteur interne, distinct du checkpoint complet et des rapports web."""

from hashlib import sha256
from hmac import compare_digest
import json
from re import fullmatch
from typing import Union

from ._checkpoint import RandomPlan, _decode, _encode_extra, _unique_fields, valid_plan
from .coloniser import FrozenOrders, Order, Resolution, RouteOrder, Snapshot, resolve_turn
from .durable import DurableGame
from .turns import BatchRef, TurnFlowError


FORMAT = "nebula/rejeu-arbitrage/1"


class ReplayError(ValueError):
    pass


def _canonical(value) -> str:
    return json.dumps(value, default=_encode_extra, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _digest(value) -> str:
    return sha256(_canonical(value).encode("ascii")).hexdigest()


def capture_replay(game: DurableGame, number: int) -> str:
    """Prend un tour déjà publié, sans relancer le moteur ni exporter de rapport."""
    app, plans, _ = game._read()
    try:
        turn = app._turn(number)
    except TurnFlowError as error:
        raise ReplayError("tour_non_publie") from error
    published = app._publication._progress(number)[1]
    entry = app._publication._resolved.get(number)
    if not published or entry is None or turn.batch is None or number not in plans:
        raise ReplayError("tour_non_publie")
    body = {
        "format": FORMAT,
        "reference": turn.batch.reference,
        "instantane": entry.initial,
        "ordres_moteur": entry.batch.orders,
        "aleatoire": plans[number],
        "resultat_sha256": _digest(entry.result),
    }
    return _canonical({"dossier": body, "sha256": _digest(body)})


def replay(payload: str) -> Resolution:
    """Valide un export interne v1 et recalcule le résultat sans effet externe."""
    try:
        envelope = json.loads(payload, object_pairs_hook=_unique_fields)
        if type(envelope) is not dict or envelope.keys() != {"dossier", "sha256"}:
            raise ValueError
        body, checksum = envelope["dossier"], envelope["sha256"]
        if (type(body) is not dict or type(checksum) is not str or not checksum.isascii()
                or not compare_digest(_digest(body), checksum)
                or body.keys() != {"format", "reference", "instantane", "ordres_moteur", "aleatoire", "resultat_sha256"}
                or body["format"] != FORMAT):
            raise ValueError
        reference = _decode(BatchRef, body["reference"])
        initial = _decode(Snapshot, body["instantane"])
        orders = _decode(tuple[Union[Order, RouteOrder], ...], body["ordres_moteur"])
        plan = _decode(RandomPlan, body["aleatoire"])
        expect = body["resultat_sha256"]
        if (type(expect) is not str or not fullmatch(r"[0-9a-f]{64}", expect)
                or not fullmatch(r"[0-9a-f]{64}", reference.digest)
                or (reference.game, reference.turn, reference.snapshot_revision) != (
                    initial.game, initial.turn, initial.revision)
                or not valid_plan(plan, reference)):
            raise ValueError
        result = resolve_turn(initial, FrozenOrders(initial.game, initial.turn, initial.revision, orders), plan.draw)
    except (TypeError, ValueError, RecursionError) as error:
        raise ReplayError("dossier_de_rejeu_incoherent") from error
    if not compare_digest(_digest(result), expect):
        raise ReplayError("resultat_de_rejeu_different")
    return result
