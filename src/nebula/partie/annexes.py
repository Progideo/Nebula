"""Carnet privé du joueur : notes, rappels écartés, fichiers Nebutil importés, messages anonymes (NBL-D371 à NBL-D373)
et fiches de mondes envoyées (NBL-D476).

Rien de ce fichier n'entre dans l'arbitrage. Il est séparé de la partie, des brouillons et des conversations, et se crée
à l'ouverture : une partie déjà installée le reçoit sans être recréée.
"""

from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, replace
from datetime import datetime
import json
from pathlib import Path
from secrets import token_hex
import sqlite3
from typing import Callable, Iterable, Mapping, Optional, Union

from nebula.regles.research import CLASSES
from .turn_records import utc

_FORMAT = 1
MAX_CELL = 99  # Plus grande case, en valeur absolue, où un joueur place un monde.
MAX_TEXT, MAX_FILES, MAX_NOTES, MAX_ANONYMOUS = 2000, 12, 2000, 10
MAX_REPLIES = 20  # Réponses d'un joueur à l'arbitre en 24 heures.
SAME_LETTER = 600  # Secondes pendant lesquelles un message identique de l'arbitre est tenu pour un second clic.
MAX_SHEETS, SHOWN_SHEETS = 30, 100  # Fiches de mondes : envoyées en 24 heures, relues par le destinataire.
# Du plus sûr au plus dangereux. « inconnu » tant que le joueur n'a rien noté.
TRUST = {"allie": "Allié sûr", "fiable": "Plutôt fiable", "inconnu": "Inconnu", "mefiance": "Méfiance", "hostile": "Hostile"}


class AnnexError(RuntimeError):
    """Le carnet n'est pas lisible ou pas inscriptible."""


def _letter(text) -> str:
    """Le texte d'un message, avec les retours à la ligne du navigateur comptés pour un."""
    text = text.replace("\r\n", "\n").strip() if type(text) is str else ""
    if not text or len(text) > MAX_TEXT:
        raise ValueError("message_invalide")
    return text


def _level(value) -> bool:
    return value is None or type(value) is int and 1 <= value <= 12


@dataclass(frozen=True)
class PlayerNote:
    role: Optional[str] = None
    trust: str = "inconnu"
    attack: Optional[int] = None
    defence: Optional[int] = None
    text: str = ""

    def __post_init__(self):
        if (self.role is not None and self.role not in CLASSES or self.trust not in TRUST
                or not _level(self.attack) or not _level(self.defence)
                or type(self.text) is not str or len(self.text) > MAX_TEXT):
            raise ValueError("note_invalide")


@dataclass(frozen=True)
class WorldNote:
    text: str = ""
    home: bool = False  # Marqué par le joueur comme monde de départ.
    x: Optional[int] = None  # Case choisie par le joueur, utilisée seulement sans coordonnées officielles.
    y: Optional[int] = None

    def __post_init__(self):
        cells = (self.x, self.y)
        if (type(self.text) is not str or len(self.text) > MAX_TEXT or type(self.home) is not bool
                or (self.x is None) != (self.y is None)
                or any(cell is not None and (type(cell) is not int or not -MAX_CELL <= cell <= MAX_CELL) for cell in cells)):
            raise ValueError("note_invalide")


_KINDS = {"joueur": PlayerNote, "monde": WorldNote}


@dataclass(frozen=True)
class StoredFile:
    id: str
    name: str
    kind: str
    at: datetime
    content: str = ""


@dataclass(frozen=True)
class AnonymousMessage:
    at: datetime
    text: str


@dataclass(frozen=True)
class RefereeMessage:
    """Un message entre l'arbitre et un seul joueur (NBL-D500)."""

    player: str
    from_player: bool
    at: datetime
    text: str
    read: bool  # Lu par son destinataire.


@dataclass(frozen=True)
class SheetRow:
    id: int
    sender: str  # Compte de l'expéditeur : jamais affiché.
    world: str
    turn: int
    at: datetime
    kept: bool


class Annexes:
    """Une base SQLite, une connexion par opération. Chaque lecture est limitée au compte et à la partie demandés."""

    def __init__(self, path: Union[Path, str], clock: Callable[[], datetime]):
        self._path, self._clock = Path(path).resolve(), clock

    @classmethod
    def open(cls, path: Union[Path, str], *, clock: Callable[[], datetime]) -> "Annexes":
        store = cls(path, clock)
        try:
            store._path.touch(mode=0o600, exist_ok=True)
        except OSError as error:
            raise AnnexError("carnet_indisponible") from error
        with store._transaction(write=True, check=False) as db:
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_schema WHERE type = 'table'")}
            if not tables:
                db.execute("CREATE TABLE meta (id INTEGER PRIMARY KEY CHECK (id = 1), version INTEGER NOT NULL)")
                db.execute("INSERT INTO meta VALUES (1, ?)", (_FORMAT,))
                db.execute("CREATE TABLE note (account TEXT NOT NULL, game TEXT NOT NULL, kind TEXT NOT NULL, "
                           "key TEXT NOT NULL, value TEXT NOT NULL, PRIMARY KEY (account, game, kind, key)) WITHOUT ROWID")
                db.execute("CREATE TABLE file (id TEXT PRIMARY KEY NOT NULL, account TEXT NOT NULL, name TEXT NOT NULL, "
                           "kind TEXT NOT NULL, at TEXT NOT NULL, content TEXT NOT NULL)")
                db.execute("CREATE TABLE anonymous (id INTEGER PRIMARY KEY, game TEXT NOT NULL, author TEXT NOT NULL, "
                           "recipient TEXT NOT NULL, at TEXT NOT NULL, body TEXT NOT NULL)")
            # Ajoutée après coup : une base existante la reçoit aussi, et une version antérieure du site l'ignore.
            if not tables or "meta" in tables:
                db.execute("CREATE TABLE IF NOT EXISTS sheet (id INTEGER PRIMARY KEY, game TEXT NOT NULL, sender TEXT NOT NULL, "
                           "recipient TEXT NOT NULL, world TEXT NOT NULL, turn INTEGER NOT NULL, at TEXT NOT NULL, "
                           "kept INTEGER NOT NULL DEFAULT 0, UNIQUE (game, sender, recipient, world, turn))")
                db.execute("CREATE TABLE IF NOT EXISTS referee (id INTEGER PRIMARY KEY, game TEXT NOT NULL, player TEXT NOT NULL, "
                           "from_player INTEGER NOT NULL, at TEXT NOT NULL, body TEXT NOT NULL, read INTEGER NOT NULL DEFAULT 0)")
        with store._transaction():
            pass
        return store

    @contextmanager
    def _transaction(self, *, write=False, check=True):
        try:
            with closing(sqlite3.connect(self._path.as_uri() + "?mode=rw", uri=True, isolation_level=None,
                                         timeout=10)) as db:
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                try:
                    if check and db.execute("SELECT version FROM meta WHERE id = 1").fetchone() != (_FORMAT,):
                        raise AnnexError("carnet_indisponible")
                    yield db
                    db.execute("COMMIT")
                except BaseException:
                    db.execute("ROLLBACK")
                    raise
        except (OSError, sqlite3.Error) as error:
            raise AnnexError("carnet_indisponible") from error

    # ------------------------------------------------------------------------------------------------- notes

    def notes(self, account: str, game: str, kind: str) -> dict:
        form = _KINDS[kind]
        with self._transaction() as db:
            rows = db.execute("SELECT key, value FROM note WHERE account = ? AND game = ? AND kind = ?",
                              (account, game, kind)).fetchall()
        try:
            return {key: form(**json.loads(value)) for key, value in rows}
        except (TypeError, ValueError) as error:
            raise AnnexError("carnet_indisponible") from error

    def save_note(self, account: str, game: str, kind: str, key: str, note) -> None:
        """Une note vide efface la ligne."""
        if type(note) is not _KINDS[kind] or type(key) is not str or not 0 < len(key) <= 200:
            raise ValueError("note_invalide")
        self._set(account, game, kind, key, None if note == _KINDS[kind]() else json.dumps(asdict(note), ensure_ascii=False))

    def place_worlds(self, account: str, game: str, places: Mapping[str, tuple[int, int]]) -> None:
        """Garde la place de tous les mondes d'un coup ; sans aucune place, la carte redevient automatique."""
        with self._transaction(write=True) as db:
            rows = dict(db.execute("SELECT key, value FROM note WHERE account = ? AND game = ? AND kind = 'monde'", (account, game)))
            for key in rows.keys() | places.keys():
                x, y = places.get(key, (None, None))
                note = replace(WorldNote(**json.loads(rows[key])) if key in rows else WorldNote(), x=x, y=y)
                db.execute("DELETE FROM note WHERE account = ? AND game = ? AND kind = 'monde' AND key = ?", (account, game, key))
                if note != WorldNote():
                    db.execute("INSERT INTO note VALUES (?, ?, 'monde', ?, ?)",
                               (account, game, key, json.dumps(asdict(note), ensure_ascii=False)))

    def marks(self, account: str, game: str, kind: str) -> dict[str, str]:
        """Petites marques du joueur : `ecarte:TOUR` (rappels et suggestions), `envoi` (révision envoyée par tour) et
        `partage` (joueurs à qui il montre sa carte), `accord` (ce qu'un joueur lui a accordé), `saisie` (son mode de
        saisie des ordres)."""
        with self._transaction() as db:
            return dict(db.execute("SELECT key, value FROM note WHERE account = ? AND game = ? AND kind = ?",
                                   (account, game, f"marque:{kind}")))

    def mark(self, account: str, game: str, kind: str, key: str, value: Optional[str]) -> None:
        if type(key) is not str or not 0 < len(key) <= 500 or value is not None and len(value) > 100:
            raise ValueError("marque_invalide")
        self._set(account, game, f"marque:{kind}", key, value)

    def holders(self, game: str, kind: str, key: str) -> tuple[str, ...]:
        """Comptes d'une partie qui ont posé cette marque : ici, qui montre sa carte au joueur `key` (NBL-D427)."""
        with self._transaction() as db:
            return tuple(row[0] for row in db.execute(
                "SELECT account FROM note WHERE game = ? AND kind = ? AND key = ? ORDER BY account", (game, f"marque:{kind}", key)))

    def _set(self, account, game, kind, key, value):
        with self._transaction(write=True) as db:
            if kind.startswith("marque:ecarte:"):  # Un rappel écarté ne sert que pendant son tour.
                db.execute("DELETE FROM note WHERE account = ? AND game = ? AND kind LIKE 'marque:ecarte:%' AND kind != ?",
                           (account, game, kind))
            if value is None:
                db.execute("DELETE FROM note WHERE account = ? AND game = ? AND kind = ? AND key = ?",
                           (account, game, kind, key))
                return
            # La limite porte sur les ajouts, par sorte : une note se corrige toujours, et les marques ne prennent pas sa place.
            count, = db.execute("SELECT count(*) FROM note WHERE account = ? AND game = ? AND kind = ? AND key != ?",
                                (account, game, kind, key)).fetchone()
            if count >= MAX_NOTES and not db.execute(
                    "SELECT 1 FROM note WHERE account = ? AND game = ? AND kind = ? AND key = ?", (account, game, kind, key)).fetchone():
                raise ValueError("carnet_plein")
            db.execute("INSERT INTO note VALUES (?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET value = excluded.value",
                       (account, game, kind, key, value))

    # ------------------------------------------------------------------------------------- texte des ordres

    def order_text(self, account: str, game: str, turn: int) -> Optional[str]:
        """Les ordres du tour tels que le joueur les a écrits en mode Legacy, commentaires compris (NBL-D505)."""
        with self._transaction() as db:
            row = db.execute("SELECT value FROM note WHERE account = ? AND game = ? AND kind = 'texte-ordres' "
                             "AND key = ?", (account, game, str(turn))).fetchone()
        return None if row is None else row[0]

    def save_order_text(self, account: str, game: str, turn: int, text: str) -> None:
        """Seul le texte du tour en cours est gardé. Un texte vide l'efface : le pré-remplissage revient."""
        with self._transaction(write=True) as db:
            db.execute("DELETE FROM note WHERE account = ? AND game = ? AND kind = 'texte-ordres'", (account, game))
            if text.strip():
                db.execute("INSERT INTO note VALUES (?, ?, 'texte-ordres', ?, ?)", (account, game, str(turn), text))

    # ---------------------------------------------------------------------------------------------- fichiers

    def files(self, account: str) -> tuple[StoredFile, ...]:
        with self._transaction() as db:
            rows = db.execute("SELECT id, name, kind, at FROM file WHERE account = ? ORDER BY at DESC, id",
                              (account,)).fetchall()
        return tuple(StoredFile(ident, name, kind, datetime.fromisoformat(at)) for ident, name, kind, at in rows)

    def file(self, account: str, ident: str) -> Optional[StoredFile]:
        with self._transaction() as db:
            row = db.execute("SELECT id, name, kind, at, content FROM file WHERE account = ? AND id = ?",
                             (account, ident)).fetchone()
        return None if row is None else StoredFile(row[0], row[1], row[2], datetime.fromisoformat(row[3]), row[4])

    def add_file(self, account: str, name: str, kind: str, content: str) -> StoredFile:
        stored = StoredFile(token_hex(8), name[:120], kind, utc(self._clock()), content)
        with self._transaction(write=True) as db:
            if db.execute("SELECT count(*) FROM file WHERE account = ?", (account,)).fetchone()[0] >= MAX_FILES:
                raise ValueError("trop_de_fichiers")
            db.execute("INSERT INTO file VALUES (?, ?, ?, ?, ?, ?)",
                       (stored.id, account, stored.name, kind, stored.at.isoformat(), content))
        return stored

    def remove_file(self, account: str, ident: str) -> None:
        with self._transaction(write=True) as db:
            db.execute("DELETE FROM file WHERE account = ? AND id = ?", (account, ident))

    # ------------------------------------------------------------------------------------- messages anonymes

    def send_anonymous(self, account: str, game: str, recipient: str, text: str) -> None:
        """L'appelant a déjà vérifié la rencontre. Le compte auteur reste interne : aucune lecture ne le rend."""
        text, now = _letter(text), utc(self._clock())
        with self._transaction(write=True) as db:
            sent = [row[0] for row in db.execute("SELECT at FROM anonymous WHERE game = ? AND author = ?", (game, account))]
            if sum((now - datetime.fromisoformat(at)).total_seconds() < 86400 for at in sent) >= MAX_ANONYMOUS:
                raise ValueError("trop_de_messages")
            db.execute("INSERT INTO anonymous (game, author, recipient, at, body) VALUES (?, ?, ?, ?, ?)",
                       (game, account, recipient, now.isoformat(), text))

    def anonymous_for(self, game: str, player: str) -> tuple[AnonymousMessage, ...]:
        with self._transaction() as db:
            rows = db.execute("SELECT at, body FROM anonymous WHERE game = ? AND recipient = ? ORDER BY id DESC",
                              (game, player)).fetchall()
        return tuple(AnonymousMessage(datetime.fromisoformat(at), body) for at, body in rows)

    # ------------------------------------------------------------------------------------- messages de l'arbitre

    def write_players(self, game: str, players: Iterable[str], text: str) -> tuple[str, ...]:
        """L'arbitre écrit à un ou plusieurs joueurs, chacun dans sa propre conversation : tous le reçoivent, ou aucun. Rend ceux à qui
        le message est vraiment nouveau : un second clic ne l'envoie pas deux fois. L'appelant a vérifié qui écrit et à qui."""
        text, now, told = _letter(text), utc(self._clock()), []
        with self._transaction(write=True) as db:
            for player in players:
                last = db.execute("SELECT at, body FROM referee WHERE game = ? AND player = ? AND from_player = 0 ORDER BY id DESC LIMIT 1", (game, player)).fetchone()
                if last is None or last[1] != text or (now - datetime.fromisoformat(last[0])).total_seconds() >= SAME_LETTER:
                    db.execute("INSERT INTO referee (game, player, from_player, at, body) VALUES (?, ?, 0, ?, ?)", (game, player, now.isoformat(), text))
                    told.append(player)
        return tuple(told)

    def answer_referee(self, game: str, player: str, text: str, *, first: bool = False) -> None:
        """Un joueur répond à l'arbitre. `first` : il peut aussi lui écrire le premier."""
        text, now = _letter(text), utc(self._clock())
        with self._transaction(write=True) as db:
            past = db.execute("SELECT from_player, at FROM referee WHERE game = ? AND player = ?", (game, player)).fetchall()
            if not first and all(mine for mine, _ in past):
                raise ValueError("message_invalide")
            if sum(bool(mine) and (now - datetime.fromisoformat(at)).total_seconds() < 86400 for mine, at in past) >= MAX_REPLIES:
                raise ValueError("trop_de_reponses")
            db.execute("INSERT INTO referee (game, player, from_player, at, body) VALUES (?, ?, 1, ?, ?)", (game, player, now.isoformat(), text))

    def referee_messages(self, game: str, player: Optional[str] = None) -> tuple[RefereeMessage, ...]:
        """Du plus ancien au plus récent. Sans joueur : ceux de toute la partie, pour l'arbitre."""
        with self._transaction() as db:
            rows = db.execute("SELECT player, from_player, at, body, read FROM referee WHERE game = ? AND (? IS NULL OR player = ?) "
                              "ORDER BY id", (game, player, player)).fetchall()
        return tuple(RefereeMessage(name, bool(mine), datetime.fromisoformat(at), body, bool(read)) for name, mine, at, body, read in rows)

    def letters_to_referee(self) -> int:
        """Ce que l'arbitre n'a pas lu. Le carnet ne sert qu'une partie."""
        with self._transaction() as db:
            return db.execute("SELECT count(*) FROM referee WHERE from_player = 1 AND read = 0").fetchone()[0]

    def read_referee(self, game: str, player: str, *, by_player: bool) -> None:
        """Marque comme lus les messages reçus par l'un ou par l'autre."""
        with self._transaction(write=True) as db:
            db.execute("UPDATE referee SET read = 1 WHERE game = ? AND player = ? AND from_player = ? AND read = 0",
                       (game, player, int(not by_player)))

    # ------------------------------------------------------------------------------------- fiches de mondes

    def send_sheet(self, account: str, game: str, recipient: str, world: str, turn: int) -> None:
        """L'appelant a déjà vérifié la rencontre et le monde. Renvoyer la même fiche ne fait rien."""
        now = utc(self._clock())
        with self._transaction(write=True) as db:
            if db.execute("SELECT 1 FROM sheet WHERE game = ? AND sender = ? AND recipient = ? AND world = ? AND turn = ?",
                          (game, account, recipient, world, turn)).fetchone():
                return
            sent = [row[0] for row in db.execute("SELECT at FROM sheet WHERE game = ? AND sender = ?", (game, account))]
            if sum((now - datetime.fromisoformat(at)).total_seconds() < 86400 for at in sent) >= MAX_SHEETS:
                raise ValueError("trop_de_fiches")
            db.execute("INSERT INTO sheet (game, sender, recipient, world, turn, at) VALUES (?, ?, ?, ?, ?, ?)",
                       (game, account, recipient, world, turn, now.isoformat()))

    def sheets_for(self, game: str, player: str) -> tuple[SheetRow, ...]:
        """De la plus récente à la plus ancienne : les cent dernières, et toutes celles posées sur la carte."""
        with self._transaction() as db:
            rows = db.execute("SELECT id, sender, world, turn, at, kept FROM sheet WHERE game = ? AND recipient = ? "
                              "AND (kept OR id IN (SELECT id FROM sheet WHERE game = ? AND recipient = ? ORDER BY id DESC LIMIT ?)) "
                              "ORDER BY id DESC", (game, player, game, player, SHOWN_SHEETS)).fetchall()
        return tuple(SheetRow(ident, sender, world, turn, datetime.fromisoformat(at), bool(kept))
                     for ident, sender, world, turn, at, kept in rows)

    def keep_sheet(self, game: str, player: str, ident: int, kept: bool) -> bool:
        with self._transaction(write=True) as db:
            return db.execute("UPDATE sheet SET kept = ? WHERE id = ? AND game = ? AND recipient = ?",
                              (int(kept), ident, game, player)).rowcount == 1
