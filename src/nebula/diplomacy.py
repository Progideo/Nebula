"""Conversations privées en mémoire, sans transport externe."""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Callable, Protocol
from uuid import uuid4

from .publication import PlayerAccessDenied, PublishedReport


class DiplomacySource(Protocol):
    def report(self, account: str) -> PublishedReport:
        ...

    def authorize_exchange(self, account: str, recipients: tuple[str, ...]) -> None:
        ...


class InvalidMessage(ValueError):
    pass


class ConversationStorageError(RuntimeError):
    """Le stockage privé n'est pas disponible."""


@dataclass(frozen=True)
class Message:
    author: str
    at: datetime
    text: str


@dataclass(frozen=True)
class Conversation:
    id: str
    participants: tuple[str, ...]
    messages: tuple[Message, ...]


class Conversations:
    """Une instance associée à la source de rapports de la partie."""

    def __init__(self, source: DiplomacySource, clock: Callable[[], datetime]):
        self._source = source
        self._clock = clock
        self._rooms: dict[tuple[str, str], Conversation] = {}
        self._lock = Lock()

    def uses_source(self, source: DiplomacySource) -> bool:
        return source is self._source

    def _identity(self, account: str) -> tuple[str, str]:
        view = self._source.report(account).knowledge
        return view.game, view.player

    def _message(self, author: str, text: str) -> Message:
        if type(text) is not str or not text.strip():
            raise InvalidMessage("message_vide")
        time = self._clock()
        if type(time) is not datetime or time.utcoffset() != timedelta(0):
            raise InvalidMessage("heure_utc_requise")
        return Message(author, time.astimezone(timezone.utc), text)

    def _authorize_room(self, account: str, player: str, room: Conversation):
        if player not in room.participants:
            raise PlayerAccessDenied()
        self._source.authorize_exchange(account, tuple(name for name in room.participants
                                                       if name != player))

    def _read(self, account, game, player, ident) -> Conversation:
        room = self._rooms.get((game, ident)) if type(ident) is str else None
        if room is None:
            raise PlayerAccessDenied()
        self._authorize_room(account, player, room)
        return room

    def start(self, account: str, recipients: tuple[str, ...], text: str) -> Conversation:
        with self._lock:
            game, player = self._identity(account)
            self._source.authorize_exchange(account, recipients)
            message = self._message(player, text)
            ident = uuid4().hex
            while (game, ident) in self._rooms:
                ident = uuid4().hex
            room = Conversation(ident, tuple(sorted((player, *recipients))), (message,))
            self._rooms[game, ident] = room
            return room

    def reply(self, account: str, ident: str, text: str) -> Conversation:
        with self._lock:
            game, player = self._identity(account)
            previous = self._read(account, game, player, ident)
            room = replace(previous, messages=(*previous.messages, self._message(player, text)))
            self._rooms[game, ident] = room
            return room

    def read(self, account: str, ident: str) -> Conversation:
        with self._lock:
            game, player = self._identity(account)
            return self._read(account, game, player, ident)

    def list(self, account: str) -> tuple[Conversation, ...]:
        with self._lock:
            game, player = self._identity(account)
            rooms = []
            for (origin, _), room in self._rooms.items():
                if origin != game or player not in room.participants:
                    continue
                try:
                    self._authorize_room(account, player, room)
                except PlayerAccessDenied:
                    continue
                rooms.append(room)
            return tuple(sorted(rooms, key=lambda room: (room.messages[-1].at, room.id), reverse=True))
