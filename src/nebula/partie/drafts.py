"""Brouillons privés d’un joueur : ses ordres en préparation, séparés du lot déposé."""

from dataclasses import dataclass, replace
from secrets import compare_digest, token_urlsafe
from threading import Lock
from typing import Optional, Protocol

from nebula.regles.orders import Order
from .knowledge import Knowledge


class DraftUnavailable(LookupError):
    """Réponse commune à une demande inconnue ou non autorisée."""


class DraftRevisionConflict(ValueError):
    """Le formulaire ne correspond plus à la révision courante."""


class DraftStorageError(RuntimeError):
    """Stockage privé indisponible ou illisible, sans détail à publier."""


@dataclass(frozen=True)
class Draft:
    revision: int
    orders: tuple[Order, ...]
    preview_revision: Optional[int]
    token: str
    _next_id: int


class DraftStorage(Protocol):
    """Seule frontière utilisée par les formulaires. Le service de tours reste distinct."""

    def read(self, account: str, view: Knowledge) -> Draft:
        ...

    def peek(self, account: str, view: Knowledge) -> Optional[Draft]:
        """Lit un brouillon existant sans créer la révision zéro."""
        ...

    def checked(self, account: str, view: Knowledge, *, revision: int, token: str) -> Draft:
        ...

    def change(
        self, account: str, view: Knowledge, *, revision: int, token: str, operation: str,
        row: Optional[str] = None, order: Optional[Order] = None, orders: tuple[Order, ...] = (),
    ) -> Draft:
        """`remplacer` met `orders` à la place de tout le brouillon ; les autres opérations portent sur un ordre."""
        ...


def _new_draft() -> Draft:
    return Draft(0, (), None, token_urlsafe(32), 1)


def _check_draft(draft: Optional[Draft], revision: int, token: str) -> Draft:
    if draft is None or not compare_digest(draft.token.encode("ascii"), token.encode("utf-8")):
        raise DraftUnavailable()
    if revision != draft.revision:
        raise DraftRevisionConflict()
    return draft


def _change_draft(draft: Draft, operation: str, row: Optional[str], order: Optional[Order],
                  orders: tuple[Order, ...] = ()) -> Draft:
    if operation == "apercu":
        return replace(draft, preview_revision=draft.revision)
    if operation == "remplacer":
        if [replace(line, id="") for line in draft.orders] == [replace(line, id="") for line in orders]:
            return draft  # Rien n'a changé : un envoi à jour le reste.
        fresh = tuple(replace(line, id=f"o{number:03d}") for number, line in enumerate(orders, draft._next_id))
        # Un numéro d'ordre ne dépasse jamais la révision : elle avance d'autant (contrôlé à la relecture).
        return replace(draft, revision=draft.revision + max(1, len(fresh)), orders=fresh,
                       _next_id=draft._next_id + len(fresh))
    if operation == "ajouter" and order is not None:
        new = replace(order, id=f"o{draft._next_id:03d}")
        return replace(draft, revision=draft.revision + 1, orders=(*draft.orders, new),
                       _next_id=draft._next_id + 1)
    if operation == "enlever" or operation == "modifier" and order is not None:
        if not any(line.id == row for line in draft.orders):
            raise DraftUnavailable()
        if operation == "enlever":
            orders = tuple(line for line in draft.orders if line.id != row)
        else:
            orders = tuple(replace(order, id=line.id) if line.id == row else line for line in draft.orders)
        return replace(draft, revision=draft.revision + 1, orders=orders)
    raise DraftUnavailable()


class DraftStore:
    """Une copie par compte, partie et rapport publié, dans ce processus."""

    def __init__(self):
        self._drafts: dict[tuple[str, str, int], Draft] = {}
        self._lock = Lock()

    def _get(self, key: tuple[str, str, int]) -> Draft:
        if key not in self._drafts:
            self._drafts[key] = _new_draft()
        return self._drafts[key]

    def read(self, account: str, view: Knowledge) -> Draft:
        with self._lock:
            return self._get((account, view.game, view.turn))

    def peek(self, account: str, view: Knowledge) -> Optional[Draft]:
        with self._lock:
            return self._drafts.get((account, view.game, view.turn))

    def checked(self, account: str, view: Knowledge, *, revision: int, token: str) -> Draft:
        """Capture atomiquement la révision explicitement confirmée."""
        with self._lock:
            return _check_draft(self._get((account, view.game, view.turn)), revision, token)

    def change(
        self, account: str, view: Knowledge, *, revision: int, token: str, operation: str,
        row: Optional[str] = None, order: Optional[Order] = None, orders: tuple[Order, ...] = (),
    ) -> Draft:
        """Vérification et édition indivisibles. Ne reçoit aucun dépôt officiel."""
        key = account, view.game, view.turn
        with self._lock:
            draft = _check_draft(self._get(key), revision, token)
            result = _change_draft(draft, operation, row, order, orders)
            self._drafts[key] = result
            return result
