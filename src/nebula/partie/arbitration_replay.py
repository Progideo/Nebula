"""Dossier moteur interne, distinct du checkpoint complet et des rapports web."""

from hashlib import sha256
from hmac import compare_digest
import json
from re import fullmatch

from nebula.regles.fallback import resolve_turn
from nebula.regles.orders import EngineOrder
from nebula.regles.published_names import NamesFreeze
from nebula.regles.result import Resolution
from nebula.regles.state import FrozenOrders, FrozenOrdersWithNames, Snapshot
from .checkpoint_format import encode_record, read_value, unique_fields
from .draw_plans import RandomPlan, valid_plan
from .durable import DurableGame
from .turn_records import BatchRef, TurnFlowError


FORMAT = "nebula/rejeu-arbitrage/1"
NAMES_FORMAT = "nebula/rejeu-arbitrage/2"


class ReplayError(ValueError):
    pass


def _canonical(value) -> str:
    return json.dumps(value, default=encode_record, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _digest(value) -> str:
    return sha256(_canonical(value).encode("ascii")).hexdigest()


def capture_replay(game: DurableGame, number: int) -> str:
    """Prend un tour déjà publié, sans relancer le moteur ni exporter de rapport."""
    app, plans, _ = game._state()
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
    if isinstance(entry.batch, FrozenOrdersWithNames):
        body["format"] = NAMES_FORMAT
        body["liaison_noms"] = entry.batch.name_binding
    return _canonical({"dossier": body, "sha256": _digest(body)})


def replay(payload: str) -> Resolution:
    """Valide un export interne et recalcule le résultat sans effet externe.

    Limite (NBL-D339) : un tour de `complet/1` qui a un cas non prévu ne se rejoue ici qu'avec une graine. Le dossier ne
    garde que l'empreinte du résultat ; un plan injecté n'a pas les tirages des essais du repli, et le rejeu le refuse.
    La vérification par rejeu (NBL-D329) contrôle ce tour, car elle lit le résultat enregistré.
    """
    try:
        envelope = json.loads(payload, object_pairs_hook=unique_fields)
        if type(envelope) is not dict or envelope.keys() != {"dossier", "sha256"}:
            raise ValueError
        body, checksum = envelope["dossier"], envelope["sha256"]
        if (type(body) is not dict or type(checksum) is not str or not checksum.isascii()
                or not compare_digest(_digest(body), checksum)):
            raise ValueError
        manifest_fields = {"format", "reference", "instantane", "ordres_moteur", "aleatoire", "resultat_sha256"}
        version = body.get("format")
        names_attached = version == NAMES_FORMAT
        if names_attached:
            manifest_fields.add("liaison_noms")
        if version not in (FORMAT, NAMES_FORMAT) or body.keys() != manifest_fields:
            raise ValueError
        reference = read_value(BatchRef, body["reference"])
        initial = read_value(Snapshot, body["instantane"])
        orders = read_value(tuple[EngineOrder, ...], body["ordres_moteur"])
        plan = read_value(RandomPlan, body["aleatoire"])
        expect = body["resultat_sha256"]
        if (type(expect) is not str or not fullmatch(r"[0-9a-f]{64}", expect)
                or not fullmatch(r"[0-9a-f]{64}", reference.digest)
                or (reference.game, reference.turn, reference.snapshot_revision) != (
                    initial.game, initial.turn, initial.revision)
                or not valid_plan(plan, reference)
                or names_attached != True):
            raise ValueError
        context = initial.game, initial.turn, initial.revision, orders
        if names_attached:
            binding = read_value(NamesFreeze, body["liaison_noms"])
            if not compare_digest(reference.digest, binding.lot_digest()):
                raise ValueError
            batch = FrozenOrdersWithNames(*context, binding)
        else:
            batch = FrozenOrders(*context)
        result = resolve_turn(initial, batch, plan.draw)
    except (TypeError, ValueError, RecursionError) as error:
        raise ReplayError("dossier_de_rejeu_incoherent") from error
    if not compare_digest(_digest(result), expect):
        raise ReplayError("resultat_de_rejeu_different")
    return result
