"""Comptes invités, liens de connexion à usage unique, sessions et courriels à envoyer (NBL-D343).

Aucun mot de passe : une adresse invitée reçoit un lien, valable une fois et peu de temps. La base ne garde que
l'empreinte des liens et des sessions. Un lien en clair n'existe que dans le courriel en attente, effacé dès l'envoi.
"""

from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
from secrets import token_hex, token_urlsafe
import sqlite3
from typing import Callable, Optional, Union

from .turns import _utc

LINK_LIFETIME = timedelta(minutes=30)
SESSION_LIFETIME = timedelta(days=30)
LINKS_PER_HOUR = 5
REPEAT_DELAY = timedelta(minutes=1)  # Un double clic, ou une page rechargée même après être entré, ne vaut qu'une demande.
# Comptes nouveaux sur tout le site : personne ne peut vider le quota d'envoi avec des adresses inventées.
SIGNUPS_PER_HOUR, SIGNUPS_PER_DAY = 60, 200
RETRY_DELAY = timedelta(minutes=5)
MAIL_LIFETIME = timedelta(days=7)
_FORMAT = 1
# Créée aussi à la réouverture : une base d'avant NBL-D407 ne l'a pas.
_BLOCKED = "CREATE TABLE IF NOT EXISTS blocked (address TEXT PRIMARY KEY NOT NULL)"


class AccessStorageError(RuntimeError):
    pass


@dataclass(frozen=True)
class Mail:
    id: int
    address: str
    subject: str
    body: str


def canonical_address(value) -> str:
    """Adresse comparable : sans espace autour, en minuscules. Refuse ce qui ne peut pas être un seul destinataire."""
    address = value.strip().lower() if type(value) is str else ""
    local, at, domain = address.partition("@")
    if (not at or not local or "." not in domain.strip(".") or domain != domain.strip(".") or len(address) > 254
            or not address.isascii() or any(c.isspace() or not c.isprintable() or c in ',;:<>()[]"\\@'
                                            for c in local + domain)):
        raise ValueError("adresse_invalide")
    return address


def _mark(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


class AccessStore:
    """Une base SQLite, une connexion par opération : utilisable depuis plusieurs fils d'exécution."""

    def __init__(self, path: Union[Path, str], clock: Callable[[], datetime]):
        self._path, self._clock = Path(path).resolve(), clock

    @classmethod
    def create(cls, path: Union[Path, str], *, clock: Callable[[], datetime]) -> "AccessStore":
        store = cls(path, clock)
        try:
            store._path.touch(mode=0o600, exist_ok=False)
        except OSError as exc:
            raise AccessStorageError("acces_indisponible") from exc
        with store._transaction() as db:
            db.execute("CREATE TABLE meta (id INTEGER PRIMARY KEY CHECK (id = 1), version INTEGER NOT NULL)")
            db.execute("INSERT INTO meta VALUES (1, ?)", (_FORMAT,))
            db.execute("CREATE TABLE member (account TEXT PRIMARY KEY NOT NULL, address TEXT NOT NULL UNIQUE)")
            db.execute("CREATE TABLE link (mark TEXT PRIMARY KEY NOT NULL, account TEXT NOT NULL, "
                       "created REAL NOT NULL, used INTEGER NOT NULL DEFAULT 0)")
            db.execute("CREATE TABLE session (mark TEXT PRIMARY KEY NOT NULL, account TEXT NOT NULL, "
                       "created REAL NOT NULL)")
            db.execute("CREATE TABLE mail (id INTEGER PRIMARY KEY AUTOINCREMENT, address TEXT NOT NULL, "
                       "subject TEXT NOT NULL, body TEXT NOT NULL, expires REAL NOT NULL, "
                       "after REAL NOT NULL DEFAULT 0, reserved INTEGER NOT NULL DEFAULT 0)")
            db.execute("CREATE TABLE signup (created REAL NOT NULL)")
            db.execute(_BLOCKED)
        return store

    @classmethod
    def reopen(cls, path: Union[Path, str], *, clock: Callable[[], datetime]) -> "AccessStore":
        store = cls(path, clock)
        with store._transaction() as db:
            if db.execute("SELECT version FROM meta WHERE id = 1").fetchone() != (_FORMAT,):
                raise AccessStorageError("acces_indisponible")
            db.execute(_BLOCKED)
        return store

    @contextmanager
    def _transaction(self):
        try:
            with closing(sqlite3.connect(self._path.as_uri() + "?mode=rw", uri=True, isolation_level=None,
                                         timeout=10)) as db, db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("PRAGMA secure_delete=ON")
                db.execute("BEGIN IMMEDIATE")
                yield db
        except sqlite3.Error as exc:
            raise AccessStorageError("acces_indisponible") from exc

    def _now(self) -> float:
        return _utc(self._clock()).timestamp()

    def invite(self, address: str) -> str:
        """Compte de l'adresse, créé au besoin. Le compte est un numéro privé, jamais l'adresse."""
        address = canonical_address(address)
        with self._transaction() as db:
            return self._member(db, address)

    @staticmethod
    def _member(db, address: str) -> str:
        row = db.execute("SELECT account FROM member WHERE address = ?", (address,)).fetchone()
        if row is not None:
            return row[0]
        account = "compte-" + token_hex(8)
        db.execute("INSERT INTO member VALUES (?, ?)", (account, address))
        return account

    def address(self, account: str) -> Optional[str]:
        with self._transaction() as db:
            row = db.execute("SELECT address FROM member WHERE account = ?", (account,)).fetchone()
        return None if row is None else row[0]

    def revoke(self, account: str) -> None:
        """Ferme les sessions du compte et annule ses liens. Le compte reste invité."""
        with self._transaction() as db:
            self._close(db, account)

    @staticmethod
    def _close(db, account: str) -> None:
        db.execute("DELETE FROM session WHERE account = ?", (account,))
        db.execute("UPDATE link SET used = 1 WHERE account = ?", (account,))

    @staticmethod
    def _is_blocked(db, address: str) -> bool:
        return db.execute("SELECT 1 FROM blocked WHERE address = ?", (address,)).fetchone() is not None

    def is_blocked(self, address: str) -> bool:
        with self._transaction() as db:
            return self._is_blocked(db, canonical_address(address))

    def _block(self, db, address: str) -> Optional[str]:
        """Interdit une adresse : ni lien, ni session, ni courriel, même déjà en file. Rend son compte, s'il existe."""
        db.execute("INSERT OR IGNORE INTO blocked VALUES (?)", (address,))
        db.execute("DELETE FROM mail WHERE address = ?", (address,))
        row = db.execute("SELECT account FROM member WHERE address = ?", (address,)).fetchone()
        if row is None:
            return None
        self._close(db, row[0])
        return row[0]

    @staticmethod
    def _signup_full(db, now: float) -> bool:
        db.execute("DELETE FROM signup WHERE created <= ?", (now - 86400,))
        return any(db.execute("SELECT count(*) FROM signup WHERE created > ?", (now - span,)).fetchone()[0] >= limit
                   for span, limit in ((3600, SIGNUPS_PER_HOUR), (86400, SIGNUPS_PER_DAY)))

    def signup_full(self) -> bool:
        """Plus aucun compte nouveau pour l'instant. Ne dit rien d'une adresse."""
        with self._transaction() as db:
            return self._signup_full(db, self._now())

    def request_link(self, address: str, entry_url: str, *, signup: bool = False) -> bool:
        """Prépare le courriel de connexion d'une adresse connue. Avec `signup`, une adresse nouvelle reçoit un compte.

        Rend `False` si l'adresse n'est pas invitée ou est bloquée, a déjà trop demandé ou a un lien
        de moins d'une minute (remis à la main compris). L'appelant web répond toujours la même chose.
        """
        try:
            address = canonical_address(address)
        except ValueError:
            return False
        now, token = self._now(), token_urlsafe(32)
        with self._transaction() as db:
            db.execute("DELETE FROM link WHERE created <= ?", (now - 3600,))
            if self._is_blocked(db, address):
                return False
            row = db.execute("SELECT account FROM member WHERE address = ?", (address,)).fetchone()
            if row is None and signup:
                if not self._signup_full(db, now):
                    db.execute("INSERT INTO signup VALUES (?)", (now,))
                    row = (self._member(db, address),)
            if row is None or db.execute("SELECT count(*) FROM link WHERE account = ?",
                                         row).fetchone()[0] >= LINKS_PER_HOUR:
                return False
            if db.execute("SELECT 1 FROM link WHERE account = ? AND created > ?",
                          (row[0], now - REPEAT_DELAY.total_seconds())).fetchone() is not None:
                return False
            db.execute("INSERT INTO link(mark, account, created) VALUES (?, ?, ?)", (_mark(token), row[0], now))
            minutes = int(LINK_LIFETIME.total_seconds() // 60)
            self._queue(db, address, "Nebula : votre lien de connexion",
                        f"Bonjour,\n\nPour entrer dans Nebula, ouvrez ce lien :\n\n{entry_url}?jeton={token}\n\n"
                        f"Il fonctionne une seule fois, pendant {minutes} minutes. Si vous n'avez rien demandé, "
                        "ignorez ce message.\n", now + LINK_LIFETIME.total_seconds())
        return True

    def operator_link(self, account: str) -> str:
        """Jeton d'un lien remis à la main par l'exploitant : même durée, même usage unique."""
        token = token_urlsafe(32)
        with self._transaction() as db:
            row = db.execute("SELECT address FROM member WHERE account = ?", (account,)).fetchone()
            if row is None:
                raise ValueError("compte_inconnu")
            if self._is_blocked(db, row[0]):
                raise ValueError("adresse_bloquee")
            db.execute("INSERT INTO link(mark, account, created) VALUES (?, ?, ?)", (_mark(token), account, self._now()))
        return token

    def enter(self, token: str) -> Optional[str]:
        """Échange un lien encore valable contre une session, une seule fois."""
        now = self._now()
        with self._transaction() as db:
            row = db.execute("UPDATE link SET used = 1 WHERE mark = ? AND used = 0 AND created > ? RETURNING account",
                             (_mark(token), now - LINK_LIFETIME.total_seconds())).fetchone()
            if row is None:
                return None
            session = token_urlsafe(32)
            db.execute("DELETE FROM session WHERE created <= ?", (now - SESSION_LIFETIME.total_seconds(),))
            db.execute("INSERT INTO session VALUES (?, ?, ?)", (_mark(session), row[0], now))
            return session

    def account(self, session: str) -> Optional[str]:
        with self._transaction() as db:
            row = db.execute("SELECT account FROM session WHERE mark = ? AND created > ?",
                             (_mark(session), self._now() - SESSION_LIFETIME.total_seconds())).fetchone()
        return None if row is None else row[0]

    def leave(self, session: str) -> None:
        with self._transaction() as db:
            db.execute("DELETE FROM session WHERE mark = ?", (_mark(session),))

    # ------------------------------------------------------------------ courriels à envoyer

    def queue_mail(self, account: str, subject: str, body: str, *, expires: Optional[datetime] = None) -> bool:
        """Ajoute un courriel pour un compte invité ; passé `expires`, ou sept jours, il ne partira plus."""
        limit = self._now() + MAIL_LIFETIME.total_seconds() if expires is None else _utc(expires).timestamp()
        with self._transaction() as db:
            row = db.execute("SELECT address FROM member WHERE account = ?", (account,)).fetchone()
            known = row is not None and "@" in row[0]  # Un compte supprimé garde sa place, sans adresse.
            if known:
                self._queue(db, row[0], subject, body, limit)
        return known

    @staticmethod
    def _queue(db, address, subject, body, expires):
        db.execute("INSERT INTO mail(address, subject, body, expires) VALUES (?, ?, ?, ?)",
                   (address, subject, body, expires))

    def reserve_mail(self) -> Optional[Mail]:
        """Prochain courriel à envoyer. Un envoi interrompu reste réservé et n'est pas refait : jamais de doublon."""
        with self._transaction() as db:
            now = self._now()
            db.execute("DELETE FROM mail WHERE expires <= ? OR address IN (SELECT address FROM blocked)", (now,))
            row = db.execute("UPDATE mail SET reserved = 1 WHERE id = (SELECT min(id) FROM mail WHERE reserved = 0 "
                             "AND after <= ?) RETURNING id, address, subject, body", (now,)).fetchone()
        return None if row is None else Mail(*row)

    def settle_mail(self, mail: Mail, *, sent: bool) -> None:
        """Efface un courriel remis au serveur d'envoi, ou le rend à la file, pour plus tard, s'il ne l'a pas pris."""
        with self._transaction() as db:
            if sent:
                db.execute("DELETE FROM mail WHERE id = ?", (mail.id,))
            else:
                db.execute("UPDATE mail SET reserved = 0, after = ? WHERE id = ?",
                           (self._now() + RETRY_DELAY.total_seconds(), mail.id))
