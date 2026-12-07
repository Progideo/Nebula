"""Stockage privé SQLite des conversations, sans service de notification."""

from contextlib import contextmanager
from datetime import datetime, timedelta
import os
from pathlib import Path
import sqlite3
from uuid import uuid4

from .diplomacy import Conversation, ConversationStorageError, Conversations, Message
from .publication import PlayerAccessDenied


_SCHEMA = (
    """CREATE TABLE threads (
        game TEXT NOT NULL, id TEXT NOT NULL, PRIMARY KEY (game, id)
    ) WITHOUT ROWID""",
    """CREATE TABLE members (
        game TEXT NOT NULL, id TEXT NOT NULL, player TEXT NOT NULL, PRIMARY KEY (game, id, player),
        FOREIGN KEY (game, id) REFERENCES threads(game, id)
    ) WITHOUT ROWID""",
    """CREATE TABLE messages (
        game TEXT NOT NULL, id TEXT NOT NULL, ordinal INTEGER NOT NULL CHECK (ordinal > 0),
        author TEXT NOT NULL, at TEXT NOT NULL, body TEXT NOT NULL,
        PRIMARY KEY (game, id, ordinal), FOREIGN KEY (game, id, author) REFERENCES members(game, id, player)
    ) WITHOUT ROWID""",
    "CREATE INDEX member_threads ON members(game, player, id)",
    "PRAGMA user_version = 1",
)


class DurableConversations(Conversations):
    """Même autorisation à chaque commande, identités liées à la source courante."""

    def __init__(self, path, source, clock):
        super().__init__(source, clock)
        self._path = Path(path)

    @classmethod
    def create(cls, path, source, clock):
        store = cls(path, source, clock)
        fd = os.open(store._path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
        try:
            with store._transaction(write=True) as db:
                for statement in _SCHEMA:
                    db.execute(statement)
        except BaseException:
            store._path.unlink(missing_ok=True)
            raise
        return store

    @classmethod
    def reopen(cls, path, source, clock):
        store = cls(path, source, clock)
        with store._transaction(write=False) as db:
            version = db.execute("PRAGMA user_version").fetchone()
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
            if version != (1,) or tables != {"threads", "members", "messages"}:
                raise ConversationStorageError("conversations_indisponibles")
        return store

    @contextmanager
    def _transaction(self, *, write):
        db = None
        try:
            db = sqlite3.connect(self._path.absolute().as_uri() + "?mode=rw", uri=True, timeout=2)
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except sqlite3.Error as error:
            raise ConversationStorageError("conversations_indisponibles") from error
        finally:
            if db is not None:
                db.close()

    @staticmethod
    def _insert(db, game, ident, position, message):
        db.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)",
                   (game, ident, position, message.author, message.at.isoformat(), message.text))

    @staticmethod
    def _messages(db, game, empty):
        messages = []
        for author, at, body in db.execute(
            "SELECT author, at, body FROM messages WHERE game=? AND id=? ORDER BY ordinal", (game, empty.id)
        ):
            try:
                instant = datetime.fromisoformat(at)
                if (instant.utcoffset() != timedelta(0) or instant.isoformat() != at
                        or type(body) is not str or not body.strip() or author not in empty.participants):
                    raise ValueError
            except (TypeError, ValueError) as error:
                raise ConversationStorageError("conversations_indisponibles") from error
            messages.append(Message(author, instant, body))
        if not messages:
            raise ConversationStorageError("conversations_indisponibles")
        return Conversation(empty.id, empty.participants, tuple(messages))

    def _check_room(self, db, account, game, player, ident):
        if type(ident) is not str or not db.execute(
            "SELECT 1 FROM members WHERE game=? AND id=? AND player=?", (game, ident, player)
        ).fetchone():
            raise PlayerAccessDenied()
        members = tuple(row[0] for row in db.execute(
            "SELECT player FROM members WHERE game=? AND id=? ORDER BY player", (game, ident)
        ))
        empty = Conversation(ident, members, ())
        self._authorize_room(account, player, empty)
        return empty

    def start(self, account, recipients, text):
        game, player = self._identity(account)
        with self._transaction(write=True) as db:
            self._source.authorize_exchange(account, recipients)
            message = self._message(player, text)
            ident = uuid4().hex
            while db.execute("SELECT 1 FROM threads WHERE game=? AND id=?", (game, ident)).fetchone():
                ident = uuid4().hex
            participants = tuple(sorted((player, *recipients)))
            db.execute("INSERT INTO threads VALUES (?, ?)", (game, ident))
            db.executemany("INSERT INTO members VALUES (?, ?, ?)", ((game, ident, p) for p in participants))
            self._insert(db, game, ident, 1, message)
            return Conversation(ident, participants, (message,))

    def reply(self, account, ident, text):
        game, player = self._identity(account)
        with self._transaction(write=True) as db:
            empty = self._check_room(db, account, game, player, ident)
            room = self._messages(db, game, empty)
            message = self._message(player, text)
            position, = db.execute("SELECT MAX(ordinal) FROM messages WHERE game=? AND id=?", (game, ident)).fetchone()
            self._insert(db, game, ident, position + 1, message)
            return Conversation(ident, room.participants, (*room.messages, message))

    def read(self, account, ident):
        game, player = self._identity(account)
        with self._transaction(write=False) as db:
            empty = self._check_room(db, account, game, player, ident)
            return self._messages(db, game, empty)

    def list(self, account):
        game, player = self._identity(account)
        with self._transaction(write=False) as db:
            rooms = []
            for ident, in db.execute("SELECT id FROM members WHERE game=? AND player=?", (game, player)):
                try:
                    empty = self._check_room(db, account, game, player, ident)
                except PlayerAccessDenied:
                    continue
                rooms.append(self._messages(db, game, empty))
            return tuple(sorted(rooms, key=lambda room: (room.messages[-1].at, room.id), reverse=True))
