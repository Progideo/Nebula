"""Registre interne des avis. Aucun transport externe n'est fourni."""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import sqlite3
from typing import Optional
from uuid import uuid4

from .durable import DurableGame


class NoticeState(str, Enum):
    PENDING = "a_traiter"
    UNCONFIRMED = "issue_non_confirmee"
    DELIVERED = "confirme"


@dataclass(frozen=True)
class NoticeKey:
    game: str
    turn: int
    player: str
    kind: str

    def values(self):
        if (any(type(s) is not str or not s.strip() for s in (self.game, self.player, self.kind))
                or type(self.turn) is not int or self.turn < 0):
            raise ValueError("cle_avis_invalide")
        return self.game, self.turn, self.player, self.kind


class NoticeLedger:
    """Une connexion par instance. Une réserve sans résultat empêche le renvoi."""

    def __init__(self, path: Path):
        path = Path(path)
        try:
            path.touch(mode=0o600, exist_ok=False)
        except FileExistsError:
            pass
        self._connection = sqlite3.connect(path, isolation_level="IMMEDIATE")
        try:
            with self._connection:
                self._connection.execute("PRAGMA synchronous=FULL")
                self._connection.execute("""
                    CREATE TABLE IF NOT EXISTS notice (
                        game TEXT NOT NULL,
                        turn INTEGER NOT NULL,
                        player TEXT NOT NULL,
                        kind TEXT NOT NULL,
                        state TEXT NOT NULL CHECK(state IN ('a_traiter','issue_non_confirmee','confirme')),
                        token TEXT,
                        PRIMARY KEY (game, turn, player, kind)
                    )
                """)
        except BaseException:
            self._connection.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self._connection.close()

    def enqueue(self, keys: tuple[NoticeKey, ...]) -> int:
        ready = tuple((*key.values(), NoticeState.PENDING.value) for key in keys)
        with self._connection:
            return self._connection.executemany(
                "INSERT OR IGNORE INTO notice(game, turn, player, kind, state) VALUES (?, ?, ?, ?, ?)",
                ready,
            ).rowcount

    def state(self, key: NoticeKey) -> Optional[NoticeState]:
        row = self._connection.execute(
            "SELECT state FROM notice WHERE game=? AND turn=? AND player=? AND kind=?",
            key.values(),
        ).fetchone()
        return None if row is None else NoticeState(row[0])

    def unconfirmed_attempt(self, key: NoticeKey) -> Optional[str]:
        """Référence interne à vérifier auprès du transport, pas un droit de renvoi."""
        row = self._connection.execute("""
            SELECT token FROM notice
            WHERE game=? AND turn=? AND player=? AND kind=? AND state=?
        """, (*key.values(), NoticeState.UNCONFIRMED.value)).fetchone()
        return None if row is None else row[0]

    def reserve(self, key: NoticeKey) -> Optional[str]:
        token = uuid4().hex
        with self._connection:
            updated = self._connection.execute("""
                UPDATE notice SET state=?, token=?
                WHERE game=? AND turn=? AND player=? AND kind=? AND state=?
            """, (NoticeState.UNCONFIRMED.value, token, *key.values(), NoticeState.PENDING.value))
            reserved = updated.rowcount == 1
        return token if reserved else None

    def record(self, key: NoticeKey, token: str, result: NoticeState) -> bool:
        """Confirme, ou relâche seulement après preuve certaine de non-remise."""
        if type(result) is not NoticeState or result is NoticeState.UNCONFIRMED:
            raise ValueError("issue_avis_invalide")
        if type(token) is not str or not token:
            return False
        with self._connection:
            updated = self._connection.execute("""
                UPDATE notice SET state=?, token=NULL
                WHERE game=? AND turn=? AND player=? AND kind=? AND state=? AND token=?
            """, (result.value, *key.values(), NoticeState.UNCONFIRMED.value, token))
            return updated.rowcount == 1


def seed_publication_notices(game: DurableGame, ledger: NoticeLedger, turn: int) -> int:
    """Seul un rapport commité déclenche la préparation de ses avis."""
    app, _, _ = game._read()
    entry = app._turn(turn)
    if not app._publication._progress(turn)[1]:
        return 0
    return ledger.enqueue(tuple(NoticeKey(entry.initial.game, turn, player, "rapport_publie")
                                for player in app._players))


def reconcile_publication_notices(game: DurableGame, ledger: NoticeLedger) -> int:
    """Prépare les avis manquants à partir d'une lecture cohérente du service."""
    app, _, _ = game._read()
    keys = tuple(NoticeKey(turn.initial.game, number, player, "rapport_publie")
                 for number, turn in sorted(app._turns.items())
                 if app._publication._progress(number)[1]
                 for player in app._players)
    return ledger.enqueue(keys)
