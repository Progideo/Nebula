"""Adaptateur SQLite local pour les brouillons, sans état de partie ni reçu."""

from contextlib import closing, contextmanager
import json
from pathlib import Path
from re import fullmatch
import sqlite3
from typing import Optional, Union

from .coloniser import Action, MP_ACTIONS, POPULATION_CARGO_ACTIONS, Order, RouteOrder, WorldNameOrder, order_shape
from .drafts import (
    DRAFT_ACTIONS, REQUIRED_QUANTITY, TARGETED_ORDERS, Draft, DraftStorageError, DraftUnavailable,
    _change_draft, _check_draft, _new_draft,
)
from .knowledge import Knowledge


_FORMAT = 1
_MAX_INT = (1 << 63) - 1
_FAILURE = "brouillons_indisponibles"


def _key(account: str, view: Knowledge) -> tuple[str, str, int]:
    if (any(type(value) is not str or not value.strip() for value in (account, view.game, view.player))
            or type(view.turn) is not int or not 0 <= view.turn <= _MAX_INT):
        raise DraftUnavailable()
    return account, view.game, view.turn


def _encode_order(order: Order, player: str) -> list:
    if (type(order) not in (Order, RouteOrder, WorldNameOrder) or order.player != player or type(order.action) is not Action
            or order.action not in DRAFT_ACTIONS or not order_shape(order)
            or (order.action in TARGETED_ORDERS) != (order.target is not None)
            or order.target is not None and (type(order.target) is not str or not order.target.strip())
            or order.action in REQUIRED_QUANTITY and order.amount is None
            or order.amount is not None and (order.action not in (REQUIRED_QUANTITY | MP_ACTIONS
                                                                  | POPULATION_CARGO_ACTIONS)
                                             or type(order.amount) is not int or order.amount <= 0)):
        raise ValueError
    fields = [order.id, order.action.value, order.subject, order.target, order.amount]
    if isinstance(order, RouteOrder):
        fields.append(list(order.path))
    elif isinstance(order, WorldNameOrder):
        fields.append(order.name)
    return fields


def _decode_orders(encoded, player, next_id):
    raw = json.loads(encoded)
    if type(raw) is not list:
        raise ValueError
    last, orders = 0, []
    for values in raw:
        if type(values) is not list or len(values) not in (5, 6):
            raise ValueError
        ident, action, subject, target, amount, *steps = values
        if type(ident) is not str or not fullmatch(r"o[0-9]{3,19}", ident):
            raise ValueError
        number = int(ident[1:])
        if not last < number < next_id or f"o{number:03d}" != ident:
            raise ValueError
        action = Action(action)
        if steps:
            extension = steps[0]
            if action is Action.ROUTE and type(extension) is list:
                order = RouteOrder(ident, player, action, subject, target, amount, path=tuple(extension))
            elif action is Action.NAME_WORLD and type(extension) is str:
                order = WorldNameOrder(ident, player, action, subject, target, amount, name=extension)
            else:
                raise ValueError
        else:
            order = Order(ident, player, action, subject, target, amount)
        _encode_order(order, player)  # Les mêmes invariants à l'écriture et à la reprise.
        orders.append(order)
        last = number
    return tuple(orders)


class DurableDraftStore:
    """Un fichier séparé du service de tours, une connexion courte par opération."""

    def __init__(self, path: Union[Path, str]):
        self._path = Path(path).resolve()

    @contextmanager
    def _transaction(self, *, write=False, initialize=False):
        try:
            with closing(sqlite3.connect(self._path.as_uri() + "?mode=rw", uri=True,
                                         isolation_level=None)) as db, db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                if not initialize:
                    version = db.execute("SELECT version FROM nebula_draft_format WHERE id = 1").fetchone()
                    if version != (_FORMAT,):
                        raise DraftStorageError(_FAILURE)
                yield db
        except (OSError, sqlite3.Error) as error:
            raise DraftStorageError(_FAILURE) from error

    @classmethod
    def create(cls, path: Union[Path, str]) -> "DurableDraftStore":
        store = cls(path)
        try:
            store._path.touch(mode=0o600, exist_ok=False)
        except OSError as error:
            raise DraftStorageError(_FAILURE) from error
        try:
            with store._transaction(write=True, initialize=True) as db:
                db.execute("CREATE TABLE nebula_draft_format (id INTEGER PRIMARY KEY CHECK (id = 1), "
                           "version INTEGER NOT NULL)")
                db.execute("INSERT INTO nebula_draft_format VALUES (1, ?)", (_FORMAT,))
                db.execute("""CREATE TABLE nebula_drafts (
                    account TEXT NOT NULL, game TEXT NOT NULL, report INTEGER NOT NULL CHECK (report >= 0),
                    player TEXT NOT NULL, revision INTEGER NOT NULL CHECK (revision >= 0),
                    preview_revision INTEGER CHECK (preview_revision BETWEEN 0 AND revision),
                    token TEXT NOT NULL, next_id INTEGER NOT NULL CHECK (next_id >= 1),
                    orders TEXT NOT NULL, PRIMARY KEY (account, game, report)
                ) WITHOUT ROWID""")
        except DraftStorageError:
            store._path.unlink(missing_ok=True)
            raise
        return store

    @classmethod
    def reopen(cls, path: Union[Path, str]) -> "DurableDraftStore":
        store = cls(path)
        with store._transaction() as db:
            db.execute("SELECT account, game, report, player, revision, preview_revision, token, next_id, orders "
                       "FROM nebula_drafts LIMIT 0")
        return store

    @staticmethod
    def _read(db, key, player) -> Optional[Draft]:
        saved = db.execute("SELECT player, revision, preview_revision, token, next_id, orders "
                           "FROM nebula_drafts WHERE account = ? AND game = ? AND report = ?", key).fetchone()
        if saved is None:
            return None
        owner, revision, preview, token, next_id, encoded = saved
        if owner != player:
            raise DraftUnavailable()
        try:
            if (type(revision) is not int or not 0 <= revision <= _MAX_INT
                    or type(next_id) is not int or not 1 <= next_id <= min(revision + 1, _MAX_INT)
                    or preview is not None and (type(preview) is not int or not 0 <= preview <= revision)
                    or type(token) is not str or not fullmatch(r"[A-Za-z0-9_-]{43}", token)):
                raise ValueError
            return Draft(revision, _decode_orders(encoded, player, next_id), preview, token, next_id)
        except (TypeError, ValueError, RecursionError) as error:
            raise DraftStorageError(_FAILURE) from error

    def peek(self, account: str, view: Knowledge) -> Optional[Draft]:
        key = _key(account, view)
        with self._transaction() as db:
            return self._read(db, key, view.player)

    def read(self, account: str, view: Knowledge) -> Draft:
        existing = self.peek(account, view)
        if existing is not None:
            return existing
        key = _key(account, view)
        # Une première lecture concurrente ne doit pas créer deux jetons.
        with self._transaction(write=True) as db:
            existing = self._read(db, key, view.player)
            if existing is not None:
                return existing
            draft = _new_draft()
            db.execute("INSERT INTO nebula_drafts VALUES (?, ?, ?, ?, ?, ?, ?, ?, '[]')",
                       (*key, view.player, draft.revision, draft.preview_revision, draft.token, draft._next_id))
            return draft

    def checked(self, account: str, view: Knowledge, *, revision: int, token: str) -> Draft:
        key = _key(account, view)
        with self._transaction() as db:
            return _check_draft(self._read(db, key, view.player), revision, token)

    def change(
        self, account: str, view: Knowledge, *, revision: int, token: str, operation: str,
        row: Optional[str] = None, order: Optional[Order] = None,
    ) -> Draft:
        key = _key(account, view)
        with self._transaction(write=True) as db:
            draft = _check_draft(self._read(db, key, view.player), revision, token)
            result = _change_draft(draft, operation, row, order)
            if result.revision > _MAX_INT or result._next_id > _MAX_INT:
                raise DraftStorageError(_FAILURE)
            try:
                encoded = json.dumps([_encode_order(line, view.player) for line in result.orders],
                                     ensure_ascii=False, separators=(",", ":"))
            except (TypeError, ValueError) as error:
                raise DraftUnavailable() from error
            db.execute("UPDATE nebula_drafts SET revision = ?, preview_revision = ?, next_id = ?, orders = ? "
                       "WHERE account = ? AND game = ? AND report = ?",
                       (result.revision, result.preview_revision, result._next_id, encoded, *key))
            return result
