"""Comptes, mots de passe, liens à usage unique, sessions et courriels à envoyer (NBL-D343, NBL-D424).

Se connecter n'envoie aucun courriel. Un lien reçu par courriel sert seulement à choisir un mot de passe : premier accès,
oubli ou invitation. Une adresse saisie par un inconnu ne devient un compte qu'à ce moment. La base ne garde que l'empreinte
des mots de passe, des liens et des sessions. Un lien en clair n'existe que dans le courriel en attente, effacé dès l'envoi.
"""

from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
from secrets import token_hex, token_urlsafe
import sqlite3
from typing import Callable, Optional, Union

from nebula.partie.turn_records import utc
from .passwords import DUMMY, hashed, matches

SESSION_LIFETIME = timedelta(days=30)
# Courriels qu'une adresse saisie peut faire partir, et durée de leur lien (NBL-D424).
CONFIRM, RECOVER, INVITE = "confirmation", "oubli", "invitation"
LIFETIMES = {CONFIRM: timedelta(days=1), RECOVER: timedelta(hours=1), INVITE: timedelta(days=7)}
_SPOKEN = {CONFIRM: "un jour", RECOVER: "une heure", INVITE: "sept jours"}
# Plafonds : (période en secondes, nombre) par adresse, puis nombre par jour pour tout le site. Une invitation : une par partie.
PER_ADDRESS = {CONFIRM: ((86400, 1), (30 * 86400, 2)), RECOVER: ((3600, 1), (86400, 3))}
PER_SITE = {CONFIRM: 60, RECOVER: 60, INVITE: 100}
MEMORY = 30 * 86400  # Secondes pendant lesquelles un envoi et un lien « Ne plus m'écrire » sont retenus.
RETRY_DELAY = timedelta(minutes=5)
MAIL_LIFETIME = timedelta(days=7)
_FORMAT = 1
# Créées aussi à la réouverture : une base antérieure ne les a pas (NBL-D407, NBL-D424). Les tables `link` et `signup` d'une telle
# base ne servent plus ; elles restent, pour qu'une version antérieure puisse encore l'ouvrir.
_TABLES = (
    "CREATE TABLE IF NOT EXISTS blocked (address TEXT PRIMARY KEY NOT NULL)",
    "CREATE TABLE IF NOT EXISTS password (account TEXT PRIMARY KEY NOT NULL, hash TEXT NOT NULL)",
    # Lien pour choisir un mot de passe. Il porte une adresse, pas un compte : le compte peut ne pas exister encore.
    "CREATE TABLE IF NOT EXISTS ticket (mark TEXT PRIMARY KEY NOT NULL, address TEXT NOT NULL, expires REAL NOT NULL)",
    "CREATE TABLE IF NOT EXISTS stop (mark TEXT PRIMARY KEY NOT NULL, address TEXT NOT NULL, created REAL NOT NULL)",
    "CREATE TABLE IF NOT EXISTS sent (kind TEXT NOT NULL, mark TEXT NOT NULL, created REAL NOT NULL)",  # `mark` : empreinte.
)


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
            db.execute("CREATE TABLE session (mark TEXT PRIMARY KEY NOT NULL, account TEXT NOT NULL, "
                       "created REAL NOT NULL)")
            db.execute("CREATE TABLE mail (id INTEGER PRIMARY KEY AUTOINCREMENT, address TEXT NOT NULL, "
                       "subject TEXT NOT NULL, body TEXT NOT NULL, expires REAL NOT NULL, "
                       "after REAL NOT NULL DEFAULT 0, reserved INTEGER NOT NULL DEFAULT 0)")
            for table in _TABLES:
                db.execute(table)
        return store

    @classmethod
    def reopen(cls, path: Union[Path, str], *, clock: Callable[[], datetime]) -> "AccessStore":
        store = cls(path, clock)
        with store._transaction() as db:
            if db.execute("SELECT version FROM meta WHERE id = 1").fetchone() != (_FORMAT,):
                raise AccessStorageError("acces_indisponible")
            for table in _TABLES:
                db.execute(table)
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
        return utc(self._clock()).timestamp()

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
        db.execute("DELETE FROM ticket WHERE address = (SELECT address FROM member WHERE account = ?)", (account,))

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
        db.execute("DELETE FROM ticket WHERE address = ?", (address,))  # Même sans compte.
        row = db.execute("SELECT account FROM member WHERE address = ?", (address,)).fetchone()
        if row is None:
            return None
        self._close(db, row[0])
        return row[0]

    # ------------------------------------------------------------------ liens par courriel

    @staticmethod
    def _site_full(db, kind: str, now: float, more: int = 1) -> bool:
        count, = db.execute("SELECT count(*) FROM sent WHERE kind = ? AND created > ?", (kind, now - 86400)).fetchone()
        return count + more > PER_SITE[kind]

    def full(self, kind: str) -> bool:
        """Le plafond du jour de ce courriel est atteint pour tout le site. Ne dit rien d'une adresse."""
        with self._transaction() as db:
            return self._site_full(db, kind, self._now())

    @staticmethod
    def _password(db, account: str) -> Optional[str]:
        row = db.execute("SELECT hash FROM password WHERE account = ?", (account,)).fetchone()
        return None if row is None else row[0]

    def has_password(self, account: str) -> bool:
        with self._transaction() as db:
            return self._password(db, account) is not None

    def _ticket(self, db, address: str, kind: str, now: float) -> str:
        token = token_urlsafe(32)
        db.execute("DELETE FROM ticket WHERE expires <= ?", (now,))
        db.execute("INSERT INTO ticket VALUES (?, ?, ?)", (_mark(token), address, now + LIFETIMES[kind].total_seconds()))
        return token

    @staticmethod
    def _stop_text(db, address: str, root: str, now: float) -> str:
        token = token_urlsafe(32)
        db.execute("DELETE FROM stop WHERE created <= ?", (now - MEMORY,))
        db.execute("INSERT INTO stop VALUES (?, ?, ?)", (_mark(token), address, now))
        return f"\n\nNe plus recevoir de courriel de ce site :\n\n{root}/ne-plus-ecrire?jeton={token}"

    def request_link(self, address: str, root: str, *, signup: bool = False) -> bool:
        """Met en file le lien pour choisir un mot de passe. `signup` : une adresse inconnue en reçoit un aussi, sans compte encore.

        Rend `False` si rien ne part : adresse inconnue ou bloquée, plafond atteint. L'appelant web répond toujours la même chose.
        """
        try:
            address = canonical_address(address)
        except ValueError:
            return False
        now, root = self._now(), root.rstrip("/")
        with self._transaction() as db:
            db.execute("DELETE FROM sent WHERE created <= ? AND kind != ?", (now - MEMORY, INVITE))
            row = db.execute("SELECT account FROM member WHERE address = ?", (address,)).fetchone()
            if self._is_blocked(db, address) or row is None and not signup:
                return False
            # Un compte sans mot de passe n'a encore rien prouvé : mêmes plafonds qu'une adresse inconnue.
            kind = RECOVER if row is not None and self._password(db, row[0]) is not None else CONFIRM
            mark = _mark(address)
            if self._site_full(db, kind, now) or any(
                    db.execute("SELECT count(*) FROM sent WHERE kind = ? AND mark = ? AND created > ?",
                               (kind, mark, now - span)).fetchone()[0] >= limit for span, limit in PER_ADDRESS[kind]):
                return False
            db.execute("INSERT INTO sent VALUES (?, ?, ?)", (kind, mark, now))
            token = self._ticket(db, address, kind, now)
            self._queue(db, address, "Nebula : choisissez votre mot de passe",
                        f"Bonjour,\n\nPour choisir votre mot de passe et entrer dans Nebula, ouvrez ce lien :\n\n"
                        f"{root}/entrer?jeton={token}\n\nIl fonctionne une seule fois, pendant {_SPOKEN[kind]}. Si vous n'avez rien "
                        "demandé, ignorez ce message : rien ne change."
                        # Seulement à une adresse sans compte : ce lien bloque l'adresse, il ne doit pas écarter un joueur.
                        + (self._stop_text(db, address, root, now) if row is None else "") + "\n",
                        now + LIFETIMES[kind].total_seconds())
        return True

    def _way_in(self, db, account: str, root: str, *, new: bool = False) -> str:
        """Comment entrer, pour un courriel d'invitation. `new` : l'adresse était inconnue, elle peut refuser tout courriel."""
        if self._password(db, account) is not None:
            return f"Connectez-vous sur :\n\n{root}/"
        address, = db.execute("SELECT address FROM member WHERE account = ?", (account,)).fetchone()
        now = self._now()
        return (f"Pour choisir votre mot de passe et entrer, ouvrez ce lien :\n\n{root}/entrer?jeton="
                f"{self._ticket(db, address, INVITE, now)}\n\nIl fonctionne une seule fois, pendant {_SPOKEN[INVITE]}. Ensuite, demandez-en "
                f"un autre par « Mot de passe oublié » sur {root}/connexion"
                + (self._stop_text(db, address, root, now) if new else ""))

    def way_in(self, account: str, root: str) -> str:
        with self._transaction() as db:
            return self._way_in(db, account, root.rstrip("/"))

    def operator_link(self, account: str) -> str:
        """Jeton d'un lien remis à la main par l'exploitant : usage unique, même durée qu'après un oubli."""
        with self._transaction() as db:
            row = db.execute("SELECT address FROM member WHERE account = ?", (account,)).fetchone()
            if row is None or "@" not in row[0]:
                raise ValueError("compte_inconnu")
            if self._is_blocked(db, row[0]):
                raise ValueError("adresse_bloquee")
            return self._ticket(db, row[0], RECOVER, self._now())

    def stop(self, token: str) -> bool:
        """« Ne plus m'écrire » : bloque l'adresse, comme le ferait un administrateur. Sans effet si elle a un compte confirmé."""
        now = self._now()
        with self._transaction() as db:
            row = db.execute("SELECT address FROM stop WHERE mark = ? AND created > ?", (_mark(token), now - MEMORY)).fetchone()
            if row is None or db.execute("SELECT 1 FROM member JOIN password USING (account) WHERE address = ?",
                                         row).fetchone() is not None:
                return False
            db.execute("DELETE FROM stop WHERE address = ?", row)
            self._block(db, row[0])
        return True

    # ------------------------------------------------------------------ mots de passe et sessions

    def ticket_address(self, token: str) -> Optional[str]:
        """Adresse d'un lien encore valable, sans l'utiliser."""
        with self._transaction() as db:
            row = db.execute("SELECT address FROM ticket WHERE mark = ? AND expires > ?", (_mark(token), self._now())).fetchone()
            return None if row is None or self._is_blocked(db, row[0]) else row[0]

    def enter(self, token: str, password: str) -> Optional[str]:
        """Échange un lien encore valable contre un mot de passe et une session, une seule fois. Crée le compte au besoin.

        Ferme les autres sessions du compte et annule ses autres liens. L'appelant a contrôlé le mot de passe (`weakness`).
        """
        if self.ticket_address(token) is None:
            return None
        secret = hashed(password)  # Lent exprès : hors de la transaction.
        with self._transaction() as db:
            row = db.execute("DELETE FROM ticket WHERE mark = ? AND expires > ? RETURNING address",
                             (_mark(token), self._now())).fetchone()
            if row is None or self._is_blocked(db, row[0]):
                return None
            account = self._member(db, row[0])
            self._close(db, account)
            db.execute("INSERT OR REPLACE INTO password VALUES (?, ?)", (account, secret))
            return self._open(db, account)

    def login(self, address: str, password: str) -> Optional[str]:
        """Session si l'adresse et le mot de passe vont ensemble. Une adresse inconnue demande le même calcul qu'une autre."""
        try:
            address = canonical_address(address)
        except ValueError:
            address = ""
        with self._transaction() as db:
            row = db.execute("SELECT account, hash FROM member JOIN password USING (account) WHERE address = ? "
                             "AND address NOT IN (SELECT address FROM blocked)", (address,)).fetchone()
        account, secret = row or (None, None)
        if not matches(password, secret or DUMMY) or account is None:
            return None
        with self._transaction() as db:  # Changé, bloqué ou supprimé pendant le calcul : refusé.
            if self._password(db, account) != secret or self._is_blocked(db, address):
                return None
            return self._open(db, account)

    def change_password(self, account: str, session: str, current: str, password: str) -> bool:
        """Remplace le mot de passe et ferme les autres sessions. Un compte qui n'en a pas encore n'a rien à prouver de plus."""
        with self._transaction() as db:
            before = self._password(db, account)
        if before is not None and not matches(current, before):
            return False
        secret = hashed(password)
        with self._transaction() as db:
            if self._password(db, account) != before or db.execute(
                    "SELECT 1 FROM session WHERE mark = ? AND account = ?", (_mark(session), account)).fetchone() is None:
                return False
            db.execute("INSERT OR REPLACE INTO password VALUES (?, ?)", (account, secret))
            db.execute("DELETE FROM session WHERE account = ? AND mark != ?", (account, _mark(session)))
            db.execute("DELETE FROM ticket WHERE address = (SELECT address FROM member WHERE account = ?)", (account,))
        return True

    def _open(self, db, account: str) -> str:
        now, session = self._now(), token_urlsafe(32)
        db.execute("DELETE FROM session WHERE created <= ?", (now - SESSION_LIFETIME.total_seconds(),))
        db.execute("INSERT INTO session VALUES (?, ?, ?)", (_mark(session), account, now))
        return session

    def open_session(self, account: str) -> str:
        """Session d'un compte déjà vérifié par l'appelant."""
        with self._transaction() as db:
            return self._open(db, account)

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
        limit = self._now() + MAIL_LIFETIME.total_seconds() if expires is None else utc(expires).timestamp()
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
