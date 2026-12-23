"""Tour de `complet/1` qui se termine même sur un cas non prévu (NBL-D339).

Le moteur (`coloniser.resolve_turn`) lève encore sur une combinaison qu'aucune règle codée ne traite, sans résultat
partiel. Ici, l'ordre qui bloque est retiré, publié « sans effet » avec le motif `cas_non_prevu:<code>`, et le tour est
refait sans lui. Le choix est déterministe : mêmes entrées et mêmes tirages, même résultat, donc le rejeu reste exact.
"""

from dataclasses import replace
from hashlib import sha256

from .coloniser import (
    CATALOGUE, DrawSource, FrozenOrders, InvalidTurn, Outcome, Resolution, Snapshot, UnsupportedScenario,
    _check_snapshot, complete_supported, resolve_turn as _engine_turn,
)

UNFORESEEN = "cas_non_prevu"


def unforeseen_code(outcome) -> str:
    """Code de la levée qui a rendu cet ordre sans effet, ou une chaîne vide."""
    prefix, _, code = (outcome.reason or "").partition(":")
    return code if prefix == UNFORESEEN else ""


def _attempt(state, batch, source, orders):
    """(résultat, levée). Un tirage manquant ou hors borne n'est pas un cas de jeu : il remonte tel quel."""
    try:
        result = _engine_turn(state, replace(batch, orders=tuple(orders)), source)
        if state.turn != state.final_turn:
            from .publication import following_snapshot
            _check_snapshot(following_snapshot(state, result, state.revision))  # Le tour suivant doit s'ouvrir.
        return result, None
    except (InvalidTurn, UnsupportedScenario) as error:
        if str(error).startswith("tirage_"):
            raise
        return None, error


def _smallest_blocking(orders, blocks):
    """Sous-lot de `orders` qui bloque encore et dont aucun ordre ne peut être retiré (`ddmin`)."""
    parts = 2
    while len(orders) > 1:
        size = max(1, len(orders) // parts)
        for start in range(0, len(orders), size):
            rest = orders[:start] + orders[start + size:]
            if rest and blocks(rest):
                orders, parts = rest, max(2, parts - 1)
                break
        else:
            if size == 1:
                break
            parts = min(len(orders), parts * 2)
    return orders


def resolve_turn(state: Snapshot, batch: FrozenOrders, source: DrawSource) -> Resolution:
    """`coloniser.resolve_turn`, sauf dans `complet/1` où un ordre non prévu est sans effet au lieu de bloquer le tour.

    Lève encore si le tour ne se résout pas même sans aucun ordre, ou si un tirage manque.
    """
    if not complete_supported(state.profile):
        return _engine_turn(state, batch, source)
    result, error = _attempt(state, batch, source, batch.orders)
    if error is None:
        return result
    if _attempt(state, batch, source, ())[1] is not None:
        raise error

    def last_first(order):
        # L'ordre le plus tardif d'abord : ceux des poids précédents ont déjà agi normalement. À poids égal, le hasard
        # figé de l'empreinte ne favorise aucun joueur.
        mark = sha256(f"{state.game}\0{state.turn}\0{order.id}".encode()).hexdigest()
        return -int(CATALOGUE[order.action].phase), mark

    def attempt(some):
        # Le moteur reçoit toujours les ordres dans leur rang d'origine, quel que soit celui des essais.
        kept = {o.id for o in some}
        return _attempt(state, batch, source, tuple(o for o in batch.orders if o.id in kept))

    orders, idle = sorted(batch.orders, key=last_first), []
    while error is not None:
        for order in orders:
            rest = [o for o in orders if o is not order]
            result, remaining = attempt(rest)
            if remaining is None:
                break
        else:
            # Aucun ordre ne débloque seul : plusieurs causes. En retirer une, avec son propre code, puis recommencer.
            group = _smallest_blocking(orders, lambda some: attempt(some)[1] is not None)
            order, error = group[0], attempt(group)[1]
            rest = [o for o in orders if o is not order]
            result, remaining = attempt(rest)
        code = str(error).partition(":")[0]
        idle.append(Outcome(order.id, order.player, CATALOGUE[order.action].phase, False, f"{UNFORESEEN}:{code}"))
        orders, error = rest, remaining
    return replace(result, outcomes=result.outcomes + tuple(idle))


def replay_without(state: Snapshot, batch: FrozenOrders, source: DrawSource, idle: tuple[Outcome, ...]) -> Resolution:
    """Refait le tour sans les ordres déjà publiés comme non prévus, `idle`, puis rend leur résultat stocké.

    Un plan injecté (`DrawPlan`) qui ne contient que les tirages du résultat final ne permet pas de refaire les essais du repli : ceux-ci
    demandent les tirages des ordres retirés. Le résultat des autres ordres se vérifie quand même entièrement.
    """
    removed = {outcome.id for outcome in idle}
    result = _engine_turn(state, replace(batch, orders=tuple(o for o in batch.orders if o.id not in removed)), source)
    return replace(result, outcomes=result.outcomes + idle)
