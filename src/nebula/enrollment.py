"""Préférences privées par partie. Aucun compte ni lancement n'est créé ici."""

from contextlib import closing, contextmanager
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
from typing import Optional, Union
from unicodedata import category, normalize

from .publication import PlayerAccessDenied
from .start_setup import CLASSIC_ROLES, EntryChoice
from .turns import Mode


PSEUDONYM_LIMIT = 80
_FORMAT = 1
_MAX_INT = (1 << 63) - 1


class InvalidEnrollment(ValueError):
    pass


class EnrollmentConflict(ValueError):
    pass


class EnrollmentStorageError(RuntimeError):
    pass


@dataclass(frozen=True)
class EnrollmentConfig:
    game: str
    rules: str
    mode: Mode
    cadence_days: int
    duration_min: int
    duration_max: int


@dataclass(frozen=True)
class RecordedPreferences:
    revision: int
    choices: tuple[EntryChoice, ...]


@dataclass(frozen=True)
class EnrollmentView:
    config: EnrollmentConfig
    sealed: bool
    latest: Optional[RecordedPreferences]


@dataclass(frozen=True)
class EnrollmentSnapshot:
    """Lecture de préparation réservée à un appelant interne habilité."""

    config: EnrollmentConfig
    entries: tuple[tuple[str, RecordedPreferences], ...]


def _label(value, limit):
    return (type(value) is str and 0 < len(value) <= limit and value == value.strip()
            and not any(category(char) in ("Cc", "Cs") for char in value))


def _key(label):
    return normalize("NFKC", label).casefold()


def _check_config(config):
    if (type(config) is not EnrollmentConfig or not _label(config.game, 256)
            or config.rules != "classique-2002/1.0" or type(config.mode) is not Mode
            or any(type(n) is not int or not 1 <= n <= _MAX_INT
                   for n in (config.cadence_days, config.duration_min, config.duration_max))
            or config.duration_min > config.duration_max):
        raise InvalidEnrollment("inscription_indisponible")


def _check_choices(config, account, choices):
    if (type(choices) is not tuple or len(choices) != 3 or any(
        type(choice) is not EntryChoice or type(choice.role) is not str or choice.role not in CLASSIC_ROLES
        or not _label(choice.pseudonym, PSEUDONYM_LIMIT) or _key(choice.pseudonym) == _key(account)
        or type(choice.final_turn) is not int or not config.duration_min <= choice.final_turn <= config.duration_max
        for choice in choices
    )):
        raise InvalidEnrollment("preferences_invalides")


class DurableEnrollment:
    """Service local, une partie par fichier. Tous les accès joueur sont propres au compte."""

    def __init__(self, path):
        self._path = Path(path).resolve()

    @contextmanager
    def _transaction(self, *, write=False):
        try:
            with closing(sqlite3.connect(self._path.as_uri() + "?mode=rw", uri=True,
                                         isolation_level=None)) as db, db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield db
        except sqlite3.Error as exc:
            raise EnrollmentStorageError("inscription_indisponible") from exc

    @classmethod
    def create(cls, path: Union[Path, str], config: EnrollmentConfig,
               eligible_accounts: tuple[str, ...]) -> "DurableEnrollment":
        _check_config(config)
        if (type(eligible_accounts) is not tuple or not eligible_accounts
                or any(not _label(a, 512) for a in eligible_accounts)
                or len({_key(a) for a in eligible_accounts}) != len(eligible_accounts)):
            raise InvalidEnrollment("inscription_indisponible")
        store = cls(path)
        try:
            store._path.touch(mode=0o600, exist_ok=False)
        except OSError as exc:
            raise EnrollmentStorageError("inscription_indisponible") from exc
        try:
            with store._transaction(write=True) as db:
                db.execute("""CREATE TABLE enrollment (id INTEGER PRIMARY KEY CHECK (id = 1),
                    version INTEGER NOT NULL, game TEXT NOT NULL, rules TEXT NOT NULL, mode TEXT NOT NULL,
                    cadence INTEGER NOT NULL, duration_min INTEGER NOT NULL, duration_max INTEGER NOT NULL,
                    sealed INTEGER NOT NULL CHECK (sealed IN (0,1)))""")
                db.execute("""CREATE TABLE candidates (account TEXT PRIMARY KEY NOT NULL,
                    revision INTEGER NOT NULL DEFAULT 0, choices TEXT,
                    CHECK ((revision = 0 AND choices IS NULL) OR (revision > 0 AND choices IS NOT NULL)))""")
                db.execute("INSERT INTO enrollment VALUES (1, ?, ?, ?, ?, ?, ?, ?, 0)",
                           (_FORMAT, config.game, config.rules, config.mode.value, config.cadence_days,
                            config.duration_min, config.duration_max))
                db.executemany("INSERT INTO candidates(account) VALUES (?)", ((a,) for a in eligible_accounts))
        except EnrollmentStorageError:
            store._path.unlink(missing_ok=True)
            raise
        return store

    @classmethod
    def reopen(cls, path: Union[Path, str]) -> "DurableEnrollment":
        store = cls(path)
        store.private_snapshot()
        return store

    @staticmethod
    def _meta(db):
        row = db.execute("SELECT version, game, rules, mode, cadence, duration_min, duration_max, sealed "
                         "FROM enrollment WHERE id = 1").fetchone()
        if row is None or row[0] != _FORMAT or row[-1] not in (0, 1):
            raise EnrollmentStorageError("inscription_indisponible")
        _, game, rules, mode, cadence, low, high, sealed = row
        try:
            config = EnrollmentConfig(game, rules, Mode(mode), cadence, low, high)
            _check_config(config)
        except ValueError as exc:
            raise EnrollmentStorageError("inscription_indisponible") from exc
        return config, bool(sealed)

    @staticmethod
    def _row(db, account):
        if not _label(account, 512):
            raise PlayerAccessDenied()
        row = db.execute("SELECT revision, choices FROM candidates WHERE account = ?", (account,)).fetchone()
        if row is None:
            raise PlayerAccessDenied()
        return row

    @staticmethod
    def _decode(config, account, revision, encoded):
        if revision == 0 and encoded is None:
            return None
        try:
            raw = json.loads(encoded)
            if type(revision) is not int or revision <= 0 or not isinstance(raw, list) or any(
                type(item) is not list or len(item) != 3 for item in raw
            ):
                raise ValueError
            choices = tuple(EntryChoice(*item) for item in raw)
            _check_choices(config, account, choices)
        except (TypeError, ValueError, RecursionError) as exc:
            raise EnrollmentStorageError("inscription_indisponible") from exc
        return RecordedPreferences(revision, choices)

    def read(self, account: str) -> EnrollmentView:
        with self._transaction() as db:
            row = self._row(db, account)
            config, sealed = self._meta(db)
            return EnrollmentView(config, sealed, self._decode(config, account, *row))

    def save(self, account: str, choices: tuple[EntryChoice, ...], *,
             expected_revision: int) -> RecordedPreferences:
        with self._transaction(write=True) as db:
            row = self._row(db, account)
            config, sealed = self._meta(db)
            self._decode(config, account, *row)
            revision = row[0]
            if sealed or type(expected_revision) is not int or expected_revision != revision or revision >= _MAX_INT:
                raise EnrollmentConflict("preferences_non_modifiees")
            _check_choices(config, account, choices)
            encoded = json.dumps([(c.role, c.pseudonym, c.final_turn) for c in choices], ensure_ascii=False)
            db.execute("UPDATE candidates SET revision = ?, choices = ? WHERE account = ?",
                       (revision + 1, encoded, account))
        return RecordedPreferences(revision + 1, choices)

    def _snapshot(self, db, config):
        rows = db.execute("SELECT account, revision, choices FROM candidates ORDER BY account")
        entries = []
        accounts = set()
        for account, revision, encoded in rows:
            if not _label(account, 512) or _key(account) in accounts:
                raise EnrollmentStorageError("inscription_indisponible")
            accounts.add(_key(account))
            result = self._decode(config, account, revision, encoded)
            if result is not None:
                entries.append((account, result))
        if not accounts:
            raise EnrollmentStorageError("inscription_indisponible")
        return EnrollmentSnapshot(config, tuple(entries))

    def private_snapshot(self) -> EnrollmentSnapshot:
        """Appel interne de préparation. Ne jamais servir ce dossier aux joueurs."""
        with self._transaction() as db:
            config, _ = self._meta(db)
            return self._snapshot(db, config)

    def seal(self, expected_snapshot: EnrollmentSnapshot) -> None:
        """Verrouille cette capture exacte sans choisir de préférence ni ouvrir de tour."""
        with self._transaction(write=True) as db:
            self._seal_snapshot(db, expected_snapshot)

    def _seal_snapshot(self, db, expected_snapshot):
        """Partage la transaction englobante avec la préparation locale."""
        config, sealed = self._meta(db)
        if type(expected_snapshot) is not EnrollmentSnapshot or expected_snapshot != self._snapshot(db, config):
            raise EnrollmentConflict("preferences_non_modifiees")
        if not sealed:
            db.execute("UPDATE enrollment SET sealed = 1 WHERE id = 1")
