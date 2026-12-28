"""Les places tenues par un joueur virtuel : leurs ordres sont envoyés dès l’ouverture du tour."""

import logging

from nebula.partie.durable import DurableGame
from nebula.partie.turns import GameTurns
from .player import virtual_orders

VIRTUAL = "absent-"  # Début du compte d'une place sans joueur. Aucun vrai compte ne commence ainsi.
_LOG = logging.getLogger("nebula")


def is_virtual(account: str) -> bool:
    return account.startswith(VIRTUAL)


def play_virtual_seats(game: DurableGame) -> int:
    """Envoie les ordres de chaque place virtuelle qui n'en a pas encore envoyé pour le tour ouvert. Rend leur nombre.

    Une panne n'arrête ni la partie, ni les autres places : la place en cause est reprise au passage suivant.
    """
    try:
        app = game._state()[0]
        if app.open_deadline() is None or not _waiting(app):
            return 0
        return game._apply(lambda app, _plans: sum(_play(app, account) for account in _waiting(app)))
    except Exception:  # Les courriels du tour partent après cet appel : ils n'attendent pas une IA.
        _LOG.exception("les places virtuelles ne donnent pas d'ordre")
        return 0


def _waiting(app: GameTurns) -> list[str]:
    turn = max(app._turns)
    return [account for account in sorted(app._members) if is_virtual(account) and app.receipt(account, turn) is None]


def _play(app: GameTurns, account: str) -> bool:
    turn = max(app._turns)
    try:
        orders = virtual_orders(app.report(account, turn - 1), app._profile(account), app.own_fiche(account))
        return deposit(app, account, turn, orders)
    except Exception:
        _LOG.exception("tour %s : la place virtuelle %s ne donne pas d'ordre", turn, account)
        return False


def deposit(app: GameTurns, account: str, turn: int, orders) -> bool:
    """Envoie ce lot. Les ordres que le contrôle refuse sont retirés, jusqu'à ce que le reste soit reçu."""
    while orders:
        answer = app.submit(account, turn, orders)
        if answer.receipt is not None:
            return True
        refused = {ident for d in answer.review.diagnostics if d.severity == "erreur" for ident in d.orders}
        kept = tuple(order for order in orders if order.id not in refused)
        if len(kept) == len(orders):
            return False  # Le refus ne nomme aucun ordre du lot : rien à retirer.
        orders = kept
    return app.submit(account, turn, ()).receipt is not None
