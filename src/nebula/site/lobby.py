"""Inscriptions aux parties : réglages du site, partie publique toujours ouverte, parties privées (NBL-D404 à D408).

Tout tient dans la base des comptes : une inscription, un départ et leurs courriels sont enregistrés ensemble, ou pas du
tout. Ce module décide qui joue et quand ; `nebula.site` crée ensuite les fichiers de la partie.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from itertools import count
import json
from random import Random, SystemRandom
from typing import Optional
from unicodedata import normalize
from unicodedata import category

from nebula.comptes.access import INVITE, MAIL_LIFETIME, AccessStore, _mark, canonical_address
from nebula.creation.launch import (
    CRUEL_PLAYERS, CRUEL_ROLE, MAX_PLAYERS, MAX_TURNS, MAX_WORLDS_PER_PLAYER, MIN_PLAYERS, MIN_TURNS,
    MIN_WORLDS_PER_PLAYER, WORLDS_PER_PLAYER, Seat,
)
from nebula.partie.publication import PlayerAccessDenied
from nebula.regles.orders import CRUEL_TURNS
from nebula.regles.research import CLASSES

DELETED = "compte supprimé"  # Tient lieu d'adresse à un compte supprimé qui garde une place dans une partie finie.
ARCHIVED, ERASED = "archivee", "supprimee"  # Une partie terminée rangée hors des listes, ou effacée (NBL-D428).
_PUBLIC, _PRIVATE, _CRUEL = 0, 1, 2  # Colonne `private` : une version antérieure du site lit une partie CRUEL comme privée.
CHOICES = 3  # Classes demandées, de la préférée à la troisième (R02, formulaire d'inscription).
PSEUDONYM_LIMIT, LABEL_LIMIT = 40, 60
MAX_TURN_DAYS, MAX_DELAY_DAYS = 30, 365
_RANK_COST, _OTHER_COST, _EXTRA_COST = (0, 1, 3), 10, 1000


@dataclass(frozen=True)
class Result:
    """Une ligne du classement final gardé d'une partie terminée. `account` est vide pour une place sans joueur."""

    game: int
    player: str
    role: str
    total: int
    position: int
    tied: bool
    history: tuple[int, ...]
    account: Optional[str]
    ended: datetime
    played: bool = True  # Faux pour une place sans joueur (« Absent »).


@dataclass(frozen=True)
class User:
    """Une personne vue par un administrateur (NBL-D490). `account` est vide pour une adresse bloquée sans compte."""

    account: Optional[str]
    address: str
    administrator: bool
    blocked: bool
    password: bool  # Faux tant que la personne n'a pas choisi de mot de passe, par exemple après une invitation.
    waiting: int  # Inscriptions à des parties qui n'ont pas commencé.
    running: int
    ended: int


class LobbyError(ValueError):
    """Demande refusée. Le code correspond à un message de l'écran."""


class State(str, Enum):
    OPEN = "inscription"
    LAUNCHING = "lancement"
    RUNNING = "en_cours"
    ENDED = "terminee"
    CANCELLED = "annulee"


@dataclass(frozen=True)
class Rules:
    """Réglages généraux. `delay_days` compte depuis l'ouverture des inscriptions."""

    turn_days: int = 3
    delay_days: int = 14
    minimum: int = MIN_PLAYERS
    maximum: int = MAX_PLAYERS


@dataclass(frozen=True)
class Entry:
    account: str
    pseudonym: str
    roles: tuple[str, ...]
    final_turn: int
    minimum: int
    role: Optional[str] = None  # Classe attribuée au départ.


@dataclass(frozen=True)
class Game:
    id: int
    label: str
    private: bool
    state: State
    opened: datetime
    turn_days: int
    minimum: int
    maximum: int
    worlds: int  # Par joueur.
    count: int
    delay_days: Optional[int] = None  # Aucune pour une partie privée : son départ est manuel.
    turn: Optional[int] = None
    deadline: Optional[datetime] = None
    forced: bool = False  # Lancée de force : l'administrateur peut en clore les tours.
    closing: Optional[int] = None  # Tour dont il a demandé la clôture.
    shelved: Optional[str] = None  # `ARCHIVED` ou `ERASED` (NBL-D428).
    thing: bool = True  # La Chose est parmi les trésors (NBL-D467).
    cruel: bool = False  # Huit Empereurs, vingt tours, sans diplomatie (NBL-D468).

    @property
    def absent(self) -> int:
        """Places tenues par personne dans une partie lancée de force (NBL-D408)."""
        return 0 if self.state in (State.OPEN, State.CANCELLED) else max(0, self.places - self.count)

    @property
    def places(self) -> int:
        """Départs au moins, même lancée de force avec moins de joueurs."""
        return CRUEL_PLAYERS if self.cruel else MIN_PLAYERS

    @property
    def due(self) -> Optional[datetime]:
        return None if self.delay_days is None else self.opened + timedelta(days=self.delay_days)


def _key(pseudonym: str) -> str:
    """Deux pseudonymes de même clé se confondraient à l'écran : majuscules, lettres larges ou accents composés."""
    return normalize("NFKC", pseudonym).casefold()


def participants(minimums: list[int], low: int, high: int) -> tuple[int, ...]:
    """Rangs des joueurs de la plus grande partie dont chacun accepte la taille ; vide si aucune n'est possible.

    Un minimum supérieur au maximum de la partie vaut ce maximum : une partie pleine convient à tous.
    """
    for size in range(min(high, len(minimums)), low - 1, -1):
        willing = [i for i, wanted in enumerate(minimums) if min(wanted, high) <= size]
        if len(willing) >= size:
            return tuple(willing[:size])
    return ()


def assign_roles(wishes: list[tuple[str, ...]], rng: Random) -> tuple[str, ...]:
    """Répartit les sept classes à une près, au plus près des préférences. Les égalités sont tirées au sort."""
    count, roles = len(wishes), sorted(CLASSES)
    if count < len(roles):
        raise ValueError("sept_classes_requises")
    slots = [(role, 0) for role in roles for _ in range(count // len(roles))]
    slots += [(role, _EXTRA_COST) for role in roles] if count % len(roles) else []
    rng.shuffle(slots)
    order = rng.sample(range(count), count)
    costs = [[extra + (_RANK_COST[wishes[i].index(role)] if role in wishes[i] else _OTHER_COST) for role, extra in slots]
             for i in order]
    return tuple(slots[column][0] for _, column in sorted(zip(order, _cheapest(costs))))


def _cheapest(costs: list[list[int]]) -> list[int]:
    """Colonne de chaque ligne dans l'affectation de coût minimal (méthode hongroise, lignes <= colonnes)."""
    rows, columns = len(costs), len(costs[0])
    row_price, column_price = [0] * (rows + 1), [0] * (columns + 1)
    owner, back = [0] * (columns + 1), [0] * (columns + 1)
    for row in range(1, rows + 1):
        owner[0], current = row, 0
        slack, seen = [float("inf")] * (columns + 1), [False] * (columns + 1)
        while owner[current]:
            seen[current] = True
            line, step, following = owner[current], float("inf"), 0
            for column in range(1, columns + 1):
                if seen[column]:
                    continue
                price = costs[line - 1][column - 1] - row_price[line] - column_price[column]
                if price < slack[column]:
                    slack[column], back[column] = price, current
                if slack[column] < step:
                    step, following = slack[column], column
            for column in range(columns + 1):
                if seen[column]:
                    row_price[owner[column]] += step
                    column_price[column] -= step
                else:
                    slack[column] -= step
            current = following
        while current:
            owner[current], current = owner[back[current]], back[current]
    found = [0] * rows
    for column in range(1, columns + 1):
        if owner[column]:
            found[owner[column] - 1] = column - 1
    return found


def _text(value, limit: int, code: str) -> str:
    text = " ".join(value.split()) if type(value) is str else ""
    if not 0 < len(text) <= limit or any(category(char).startswith("C") for char in text):
        raise LobbyError(code)
    return text


def _within(value, low: int, high: int, code: str) -> int:
    if type(value) is not int or not low <= value <= high:
        raise LobbyError(code)
    return value


def _address(value) -> str:
    try:
        return canonical_address(value)
    except ValueError as error:
        raise LobbyError("adresse") from error


def _check_sizes(minimum, maximum):
    _within(minimum, MIN_PLAYERS, MAX_PLAYERS, "joueurs")
    _within(maximum, minimum, MAX_PLAYERS, "joueurs")


_GAME = ("SELECT g.id, g.label, g.private, g.state, g.opened, g.turn_days, g.minimum, g.maximum, g.worlds, g.turn, g.deadline, "
         "(SELECT count(*) FROM entry e WHERE e.game = g.id), f.game IS NOT NULL, f.closing, s.kind, t.game IS NULL "
         "FROM game g LEFT JOIN forced f ON f.game = g.id LEFT JOIN shelf s ON s.game = g.id "
         "LEFT JOIN without_thing t ON t.game = g.id ")


def _date(stamp: float) -> datetime:
    return datetime.fromtimestamp(stamp, timezone.utc)


def _when(moment: datetime) -> str:
    return moment.strftime("%d/%m/%Y à %H h %M (UTC)")


class Lobby:
    """Utilisable depuis plusieurs fils d'exécution : une transaction par appel, comme `AccessStore`."""

    def __init__(self, access: AccessStore, base_url: str):
        self._access, self._root = access, base_url.rstrip("/")
        with access._transaction() as db:  # Absente d'une base d'avant NBL-D408.
            db.execute("CREATE TABLE IF NOT EXISTS forced (game INTEGER PRIMARY KEY, closing INTEGER)")
            # Alertes déjà envoyées aux administrateurs (NBL-D417) ; absente d'une base antérieure.
            db.execute("CREATE TABLE IF NOT EXISTS alert (game INTEGER NOT NULL, key TEXT NOT NULL, PRIMARY KEY (game, key))")
            # NBL-D428 : une table à part, pour qu'une version antérieure du site lise encore cette base.
            db.execute("CREATE TABLE IF NOT EXISTS shelf (game INTEGER PRIMARY KEY, kind TEXT NOT NULL, at REAL NOT NULL)")
            # NBL-D499 : l'arbitre de chaque partie, à part aussi.
            db.execute("CREATE TABLE IF NOT EXISTS referee (game INTEGER PRIMARY KEY, account TEXT NOT NULL)")
            if db.execute("SELECT 1 FROM sqlite_master WHERE name = 'game'").fetchone() is not None:
                self._ensure_open(db)  # Une base d'avant le mode CRUEL n'en propose pas encore (NBL-D472).
            db.execute("CREATE TABLE IF NOT EXISTS without_thing (game INTEGER PRIMARY KEY)")  # NBL-D467, à part aussi.
            # NBL-D419 : classement final de chaque partie terminée, gardé ici pour l'historique et les statistiques.
            db.execute("CREATE TABLE IF NOT EXISTS result (game INTEGER NOT NULL, pseudonym TEXT NOT NULL, role TEXT NOT NULL, "
                       "total INTEGER NOT NULL, position INTEGER NOT NULL, tied INTEGER NOT NULL, history TEXT NOT NULL, "
                       "account TEXT, ended REAL NOT NULL, played INTEGER NOT NULL, PRIMARY KEY (game, pseudonym))")

    @classmethod
    def create(cls, access: AccessStore, base_url: str, administrator: str) -> "Lobby":
        lobby, account = cls(access, base_url), access.invite(administrator)
        with access._transaction() as db:
            db.execute("CREATE TABLE rules (id INTEGER PRIMARY KEY CHECK (id = 1), turn_days INTEGER NOT NULL, "
                       "delay_days INTEGER NOT NULL, minimum INTEGER NOT NULL, maximum INTEGER NOT NULL)")
            rules = Rules()
            db.execute("INSERT INTO rules VALUES (1, ?, ?, ?, ?)",
                       (rules.turn_days, rules.delay_days, rules.minimum, rules.maximum))
            db.execute("CREATE TABLE administrator (account TEXT PRIMARY KEY NOT NULL)")
            db.execute("INSERT INTO administrator VALUES (?)", (account,))
            # Une partie publique garde des réglages vides tant qu'elle est ouverte : les réglages généraux s'appliquent.
            db.execute("CREATE TABLE game (id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT NOT NULL, "
                       "private INTEGER NOT NULL, state TEXT NOT NULL, opened REAL NOT NULL, turn_days INTEGER, "
                       "minimum INTEGER, maximum INTEGER, worlds INTEGER NOT NULL, warned INTEGER NOT NULL DEFAULT 0, "
                       "turn INTEGER, deadline REAL)")
            db.execute("CREATE UNIQUE INDEX one_public ON game(private) WHERE private = 0 AND state = 'inscription'")
            db.execute("CREATE TABLE entry (game INTEGER NOT NULL, account TEXT NOT NULL, pseudonym TEXT NOT NULL, "
                       "key TEXT NOT NULL, roles TEXT NOT NULL, final_turn INTEGER NOT NULL, minimum INTEGER NOT NULL, "
                       "created REAL NOT NULL, role TEXT, PRIMARY KEY (game, account), UNIQUE (game, key))")
            for name in ("invitation", "removed", "greeted"):  # Invités ; retirés par l'administrateur ; confirmations envoyées.
                db.execute(f"CREATE TABLE {name} (game INTEGER NOT NULL, account TEXT NOT NULL, PRIMARY KEY (game, account))")
            lobby._ensure_open(db)
        return lobby

    # ------------------------------------------------------------------------------------------- lecture

    def _now(self) -> float:
        return self._access._now()

    @staticmethod
    def _rules(db) -> Rules:
        return Rules(*db.execute("SELECT turn_days, delay_days, minimum, maximum FROM rules").fetchone())

    def _games(self, db, where: str = "", values=()) -> list[Game]:
        rules, games = self._rules(db), []
        for (number, label, private, state, opened, days, low, high, worlds, turn, deadline,
             joined, forced, closing, shelved, thing) in db.execute(_GAME + where, values).fetchall():
            waiting = private != _PRIVATE and state == State.OPEN
            if waiting:
                days = rules.turn_days
                low, high = (CRUEL_PLAYERS,) * 2 if private == _CRUEL else (rules.minimum, rules.maximum)
            games.append(Game(number, label, private == _PRIVATE, State(state), _date(opened), days, low, high, worlds, joined,
                              rules.delay_days if waiting and private == _PUBLIC else None, turn, None if deadline is None else _date(deadline),
                              bool(forced), closing, shelved, bool(thing), private == _CRUEL))
        return games

    def _game(self, db, number: int, *, state: Optional[State] = None, private: Optional[bool] = None) -> Game:
        found = self._games(db, "WHERE g.id = ?", (number,))
        if not found or private is not None and found[0].private is not private:
            raise PlayerAccessDenied()
        if state is not None and found[0].state is not state:
            raise LobbyError("trop_tard")
        return found[0]

    @staticmethod
    def _entries(db, number: int) -> list[Entry]:
        return [Entry(account, name, tuple(json.loads(roles)), last, low, role) for account, name, roles, last, low, role in
                db.execute("SELECT account, pseudonym, roles, final_turn, minimum, role FROM entry WHERE game = ? "
                           "ORDER BY created, rowid", (number,))]

    @staticmethod
    def _has(db, table: str, number: int, account: str) -> bool:
        return db.execute(f"SELECT 1 FROM {table} WHERE game = ? AND account = ?", (number, account)).fetchone() is not None

    def rules(self) -> Rules:
        with self._access._transaction() as db:
            return self._rules(db)

    def games(self) -> list[Game]:
        """Toutes les parties, pour l'administrateur et l'horloge."""
        with self._access._transaction() as db:
            return self._games(db, "ORDER BY g.id DESC")

    def public_game(self) -> Game:
        with self._access._transaction() as db:
            return self._games(db, "WHERE g.private = 0 AND g.state = 'inscription'")[0]

    def proposed(self) -> list[Game]:
        """Les parties ouvertes à tous : la partie standard, puis la partie CRUEL."""
        with self._access._transaction() as db:
            return self._games(db, "WHERE g.private != 1 AND g.state = 'inscription' ORDER BY g.private")

    def for_player(self, account: str) -> list[tuple[Game, Optional[Entry], bool]]:
        """Parties que ce compte peut voir : les parties ouvertes à tous, ses invitations et ses inscriptions.

        Rend la partie, sa propre inscription et s'il en a été retiré. Jamais l'inscription d'un autre. Une partie archivée
        n'y est plus : ses joueurs la relisent depuis l'historique.
        """
        with self._access._transaction() as db:
            games = self._games(db, "WHERE g.state != 'annulee' AND s.kind IS NULL AND (g.private != 1 AND g.state = 'inscription' "
                                "OR g.id IN (SELECT game FROM entry WHERE account = ?) OR g.state = 'inscription' "
                                "AND g.id IN (SELECT game FROM invitation WHERE account = ?)) ORDER BY g.private = 1, g.private, g.id",
                                (account, account))
            return [(game, next((e for e in self._entries(db, game.id) if e.account == account), None),
                     self._has(db, "removed", game.id, account)) for game in games]

    def plays(self, account: str, number: int) -> bool:
        with self._access._transaction() as db:
            return db.execute("SELECT 1 FROM entry JOIN game ON game.id = entry.game WHERE game = ? AND account = ? "
                              "AND state IN ('en_cours', 'terminee')", (number, account)).fetchone() is not None

    # NBL-D499 : un arbitre désigné ne vaut que tant qu'il est administrateur, sans blocage et sans jouer la partie.
    _ABLE = ("SELECT a.account, m.address FROM administrator a JOIN member m USING (account) WHERE m.address NOT IN (SELECT address FROM blocked) "
             "AND NOT EXISTS (SELECT 1 FROM entry e WHERE e.game = ? AND e.account = a.account) ")

    def _referee(self, db, number: int) -> Optional[tuple[str, str]]:
        return db.execute(self._ABLE + "AND a.account = (SELECT account FROM referee WHERE game = ?)", (number, number)).fetchone()

    def referee(self, number: int) -> Optional[tuple[str, str]]:
        """Compte et adresse de l'arbitre d'une partie ; rien si aucun administrateur ne peut l'être."""
        with self._access._transaction() as db:
            return self._referee(db, number)

    def able_referees(self, number: int) -> list[tuple[str, str]]:
        """Administrateurs qui peuvent arbitrer cette partie : ceux qui n'y jouent pas."""
        with self._access._transaction() as db:
            return db.execute(self._ABLE + "ORDER BY m.address", (number,)).fetchall()

    def arbitrates(self, account: str, number: int) -> bool:
        """Vrai pour le seul arbitre d'une partie commencée. Vérifié à chaque demande : le droit se perd aussitôt."""
        with self._access._transaction() as db:
            found = self._referee(db, number)
            return (found is not None and found[0] == account and db.execute(
                "SELECT 1 FROM game LEFT JOIN shelf ON shelf.game = id WHERE id = ? AND state IN ('en_cours', 'terminee') "
                "AND kind IS NOT 'supprimee'", (number,)).fetchone() is not None)

    def arbitrated(self, account: str) -> list[Game]:
        """Parties en cours dont ce compte est l'arbitre."""
        with self._access._transaction() as db:
            games = self._games(db, "WHERE g.state = 'en_cours' AND g.id IN (SELECT game FROM referee WHERE account = ?) ORDER BY g.deadline", (account,))
            return [game for game in games if (self._referee(db, game.id) or ("",))[0] == account]

    def _name_referees(self, db, actor: str = "") -> None:
        """Donne un arbitre à chaque partie ouverte ou en cours qui n'en a pas : un administrateur qui n'y est pas inscrit, celui qui en
        arbitre le moins. S'il n'y en a aucun, la partie se joue sans arbitre jusqu'à ce qu'un administrateur puisse l'être.
        `actor` : qui vient d'écarter l'ancien arbitre ne prend sa place que s'il est le seul possible. En cours de partie, tous les
        administrateurs sont prévenus : personne ne se fait arbitre en silence."""
        for number, running in db.execute("SELECT id, state = 'en_cours' FROM game WHERE state IN ('inscription', 'lancement', 'en_cours') ORDER BY id").fetchall():
            if self._referee(db, number) is not None:
                continue
            able = db.execute(self._ABLE + "ORDER BY a.account = ?, (SELECT count(*) FROM referee r JOIN game g ON g.id = r.game WHERE r.account = a.account "
                              "AND g.state IN ('inscription', 'lancement', 'en_cours')), a.rowid LIMIT 1", (number, actor)).fetchone()
            former = db.execute("SELECT account FROM referee WHERE game = ?", (number,)).fetchone()
            if able is None:
                db.execute("DELETE FROM referee WHERE game = ?", (number,))
                continue
            db.execute("INSERT OR REPLACE INTO referee VALUES (?, ?)", (number, able[0]))
            if running:
                label = self._game(db, number).label
                told = {account for account, in db.execute("SELECT account FROM administrator").fetchall()} | ({former[0]} if former else set())
                for account in sorted(told):
                    self._mail(db, account, f"Nebula : l'arbitre de « {label} » est désigné",
                               f"La partie « {label} », déjà commencée, n'avait plus d'arbitre. {able[1]} est maintenant son arbitre, désigné d'office : "
                               f"cet administrateur peut suivre toute la partie et écrire à ses joueurs.\n\n{self._root}/")

    def choose_referee(self, actor: str, number: int, account: str) -> None:
        """Un administrateur désigne l'arbitre avant le départ. Ensuite, il ne change plus, sauf s'il ne peut plus l'être : personne ne
        se nomme donc arbitre pour voir une partie en cours. Le nouveau et l'ancien sont prévenus, sauf celui qui agit."""
        with self._access._transaction() as db:
            game, former = self._game(db, number, state=State.OPEN), self._referee(db, number)
            if account not in {able for able, _ in db.execute(self._ABLE, (number,))}:
                raise LobbyError("arbitre_inscrit")
            if former is not None and former[0] == account:
                return
            db.execute("INSERT OR REPLACE INTO referee VALUES (?, ?)", (number, account))
            if account != actor:
                self._mail(db, account, f"Nebula : vous arbitrez « {game.label} »",
                           f"Vous êtes l'arbitre de la partie « {game.label} ». Vous seul pouvez la suivre pendant qu'elle se joue, et vous pouvez "
                           f"écrire à ses joueurs. Vous ne pouvez pas y jouer.\n\n{self._root}/admin/partie?id={number}")
            if former is not None and former[0] != actor:
                self._mail(db, former[0], f"Nebula : vous n'arbitrez plus « {game.label} »",
                           f"Un autre administrateur arbitre maintenant la partie « {game.label} ».\n\n{self._root}/admin/partie?id={number}")

    def is_administrator(self, account: str) -> bool:
        with self._access._transaction() as db:
            return db.execute("SELECT 1 FROM administrator WHERE account = ?", (account,)).fetchone() is not None

    def address(self, account: str) -> str:
        return self._access.address(account) or ""

    def has_password(self, account: str) -> bool:
        return self._access.has_password(account)

    def users(self) -> list[User]:
        """Pour l'administrateur : chaque compte qui a une adresse, puis les adresses bloquées sans compte, par ordre alphabétique.

        Un compte supprimé et un joueur d'une partie importée n'ont pas d'adresse : ils n'y sont pas."""
        with self._access._transaction() as db:
            rows = db.execute(
                "SELECT m.account, m.address, a.account IS NOT NULL, b.address IS NOT NULL, p.account IS NOT NULL, "
                "coalesce(sum(g.state = 'inscription'), 0), coalesce(sum(g.state IN ('lancement', 'en_cours')), 0), "
                "coalesce(sum(g.state = 'terminee'), 0) FROM member m LEFT JOIN administrator a USING (account) "
                "LEFT JOIN blocked b USING (address) LEFT JOIN password p USING (account) LEFT JOIN entry e USING (account) "
                "LEFT JOIN game g ON g.id = e.game WHERE instr(m.address, '@') > 0 GROUP BY m.account "
                "UNION ALL SELECT NULL, address, 0, 1, 0, 0, 0, 0 FROM blocked WHERE address NOT IN (SELECT address FROM member) "
                "ORDER BY 2").fetchall()
        return [User(account, address, bool(chief), bool(blocked), bool(password), *games)
                for account, address, chief, blocked, password, *games in rows]

    def user(self, account: str) -> tuple[User, list[tuple[Game, str]]]:
        """Pour l'administrateur : une personne, et ses parties avec le pseudonyme qu'elle y porte, de la plus récente à la plus ancienne."""
        found = next((user for user in self.users() if user.account == account), None)
        if found is None:
            raise PlayerAccessDenied()
        with self._access._transaction() as db:
            names = dict(db.execute("SELECT game, pseudonym FROM entry WHERE account = ?", (account,)).fetchall())
            games = self._games(db, "WHERE g.state != 'annulee' AND g.id IN (SELECT game FROM entry WHERE account = ?) ORDER BY g.id DESC", (account,))
        return found, [(game, names[game.id]) for game in games]

    def account_at(self, address: str) -> Optional[str]:
        """Compte d'une adresse, sans le créer."""
        with self._access._transaction() as db:
            row = db.execute("SELECT account FROM member WHERE address = ?", (_address(address),)).fetchone()
        return None if row is None else row[0]

    def roster(self, number: int):
        """Pour l'administrateur : la partie, ses inscrits, les invités sans réponse et les retirés, avec leurs adresses."""
        with self._access._transaction() as db:
            game, entries = self._game(db, number), self._entries(db, number)
            address = dict(db.execute("SELECT account, address FROM member").fetchall())
            invited, removed = ([(a, address[a]) for a, in db.execute(f"SELECT account FROM {table} WHERE game = ?", (number,))]
                                for table in ("invitation", "removed"))
        known = {entry.account for entry in entries}
        return (game, [(entry, address[entry.account]) for entry in entries],
                sorted((row for row in invited if row[0] not in known), key=lambda row: row[1]),
                sorted(removed, key=lambda row: row[1]))

    # -------------------------------------------------------------------------------------------- joueur

    def enroll(self, account: str, number: int, pseudonym: str, roles: tuple[str, ...] = (), final_turn: Optional[int] = None,
               minimum: Optional[int] = None) -> None:
        """Inscrit le compte ou modifie son inscription. Une partie privée ne demande pas de minimum : son départ est manuel.

        Une partie CRUEL ne demande que le pseudonyme : tout le reste y est fixe (NBL-D468)."""
        pseudonym = _text(pseudonym, PSEUDONYM_LIMIT, "pseudonyme")
        if "@" in pseudonym or _key(pseudonym).startswith("compte-"):
            raise LobbyError("pseudonyme")  # Ni une adresse, ni un numéro de compte : l'inscription est anonyme.
        with self._access._transaction() as db:
            game = self._game(db, number)
            if game.cruel:
                roles, final_turn, minimum = (CRUEL_ROLE,), CRUEL_TURNS, CRUEL_PLAYERS
            else:
                if type(roles) is not tuple or len(set(roles)) != CHOICES or len(roles) != CHOICES or not set(roles) <= CLASSES:
                    raise LobbyError("classes")
                _within(final_turn, MIN_TURNS, MAX_TURNS, "tour_final")
            row = db.execute("SELECT address FROM member WHERE account = ?", (account,)).fetchone()
            if row is None or "@" not in row[0]:  # Compte supprimé pendant que sa demande arrivait.
                raise PlayerAccessDenied()
            address, = row
            if self._access._is_blocked(db, address):  # Bloquée pendant que sa demande arrivait.
                raise PlayerAccessDenied()
            if game.private and not self._has(db, "invitation", number, account) or self._has(db, "removed", number, account):
                raise PlayerAccessDenied()
            if game.state is not State.OPEN:
                raise LobbyError("trop_tard")
            minimum = game.minimum if game.private else _within(minimum, game.minimum, game.maximum, "minimum")
            known = self._has(db, "entry", number, account)
            if not known and game.count >= game.maximum:
                raise LobbyError("complete")
            if db.execute("SELECT 1 FROM entry WHERE game = ? AND key = ? AND account != ?",
                          (number, _key(pseudonym), account)).fetchone() is not None:
                raise LobbyError("pseudonyme_pris")
            values = (pseudonym, _key(pseudonym), json.dumps(roles), final_turn, minimum)
            if known:
                db.execute("UPDATE entry SET pseudonym = ?, key = ?, roles = ?, final_turn = ?, minimum = ? "
                           "WHERE game = ? AND account = ?", (*values, number, account))
                return
            db.execute("INSERT INTO entry(pseudonym, key, roles, final_turn, minimum, game, account, created) "
                       "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (*values, number, account, self._now()))
            self._name_referees(db)  # Un arbitre qui s'inscrit cède sa place.
            # Une seule confirmation par partie : s'inscrire et se retirer en boucle n'envoie rien de plus.
            if db.execute("INSERT OR IGNORE INTO greeted VALUES (?, ?)", (number, account)).rowcount:
                start = (f"La partie commence dès qu'elle réunit {CRUEL_PLAYERS} joueurs." if game.cruel else
                         "L'administrateur lancera la partie." if game.due is None else
                         "La partie commence dès qu'assez de joueurs acceptent d'y participer."
                         if game.due.timestamp() <= self._now() else
                         f"La partie commence dès qu'elle réunit {game.maximum} joueurs, ou à partir du {_when(game.due)} "
                         "si assez de joueurs acceptent d'y participer.")
                self._mail(db, account, f"Nebula : inscription à « {game.label} »",
                           f"Votre inscription à « {game.label} » est enregistrée.\n\n{start} Vous recevrez un courriel au départ."
                           f"\n\nVous pouvez la modifier ou la retirer d'ici là :\n\n{self._root}/")

    def withdraw(self, account: str, number: int) -> None:
        with self._access._transaction() as db:
            if not self._has(db, "entry", number, account):
                raise PlayerAccessDenied()
            self._game(db, number, state=State.OPEN)
            db.execute("DELETE FROM entry WHERE game = ? AND account = ?", (number, account))
            self._name_referees(db)

    def delete_account(self, account: str) -> None:
        """Supprime le compte à la demande de la personne : son adresse est effacée, ses sessions et ses liens fermés.

        Refusé à un administrateur et à qui joue une partie en cours : la partie a besoin de sa place. Les parties terminées
        gardent son pseudonyme et ce qu'il y a joué, sans adresse ; plus personne ne peut se connecter à ce compte (NBL-D418).
        """
        with self._access._transaction() as db:
            if db.execute("SELECT 1 FROM administrator WHERE account = ?", (account,)).fetchone() is not None:
                raise LobbyError("supprimer_administrateur")
            if db.execute("SELECT 1 FROM entry JOIN game ON game.id = entry.game WHERE account = ? AND state IN "
                          "('lancement', 'en_cours')", (account,)).fetchone() is not None:
                raise LobbyError("supprimer_en_partie")
            row = db.execute("SELECT address FROM member WHERE account = ?", (account,)).fetchone()
            if row is None or "@" not in row[0]:
                raise PlayerAccessDenied()
            db.execute("DELETE FROM entry WHERE account = ? AND game IN (SELECT id FROM game WHERE state IN "
                       "('inscription', 'annulee'))", (account,))
            for table in ("invitation", "removed", "greeted", "referee"):
                db.execute(f"DELETE FROM {table} WHERE account = ?", (account,))
            db.execute("DELETE FROM mail WHERE address = ?", row)
            db.execute("UPDATE result SET account = NULL WHERE account = ?", (account,))  # Le classement garde le pseudonyme seul.
            self._access._close(db, account)
            db.execute("DELETE FROM password WHERE account = ?", (account,))
            if db.execute("SELECT 1 FROM entry WHERE account = ?", (account,)).fetchone() is None:
                db.execute("DELETE FROM member WHERE account = ?", (account,))
            else:  # Une partie terminée garde la place : le compte reste, sans adresse.
                db.execute("UPDATE member SET address = ? WHERE account = ?", (f"{DELETED} {account}", account))

    # ------------------------------------------------------------------------------------ administrateur

    def configure(self, rules: Rules) -> None:
        """Vaut pour la partie publique ouverte et les suivantes. Une partie commencée garde ses réglages."""
        _within(rules.turn_days, 1, MAX_TURN_DAYS, "duree_du_tour")
        _within(rules.delay_days, 1, MAX_DELAY_DAYS, "delai")
        _check_sizes(rules.minimum, rules.maximum)
        with self._access._transaction() as db:
            db.execute("UPDATE rules SET turn_days = ?, delay_days = ?, minimum = ?, maximum = ?",
                       (rules.turn_days, rules.delay_days, rules.minimum, rules.maximum))
            # Un délai prolongé donne droit à un nouvel avis quand il passera.
            db.execute("UPDATE game SET warned = 0 WHERE private = 0 AND state = 'inscription' AND opened > ?",
                       (self._now() - 86400 * rules.delay_days,))

    def create_private(self, label: str, turn_days: int, minimum: int, maximum: int,
                       worlds: int = WORLDS_PER_PLAYER, *, thing: bool = True, creator: Optional[str] = None) -> int:
        """`creator` : l'administrateur qui la crée en est l'arbitre, sauf s'il s'y inscrit ou en choisit un autre."""
        label = _text(label, LABEL_LIMIT, "nom")
        _within(turn_days, 1, MAX_TURN_DAYS, "duree_du_tour")
        _check_sizes(minimum, maximum)
        _within(worlds, MIN_WORLDS_PER_PLAYER, MAX_WORLDS_PER_PLAYER, "mondes")
        with self._access._transaction() as db:
            number = db.execute("INSERT INTO game(label, private, state, opened, turn_days, minimum, maximum, worlds) "
                                "VALUES (?, 1, 'inscription', ?, ?, ?, ?, ?)",
                                (label, self._now(), turn_days, minimum, maximum, worlds)).lastrowid
            self._set_thing(db, number, thing)
            if creator is not None:
                db.execute("INSERT INTO referee VALUES (?, ?)", (number, creator))
            self._name_referees(db)
            return number

    @staticmethod
    def _set_thing(db, number: int, present: bool) -> None:
        db.execute("DELETE FROM without_thing WHERE game = ?" if present else "INSERT OR IGNORE INTO without_thing VALUES (?)", (number,))

    def choose_thing(self, number: int, present: bool) -> None:
        """L'administrateur garde ou retire la Chose, jusqu'au départ de la partie, publique ou privée."""
        with self._access._transaction() as db:
            self._game(db, number, state=State.OPEN)
            self._set_thing(db, number, present)

    def invite(self, number: int, addresses: tuple[str, ...]) -> int:
        """Invite des adresses à une partie privée, toutes ou aucune. Rend le nombre de nouveaux invités."""
        try:
            addresses = tuple(dict.fromkeys(canonical_address(address) for address in addresses))
        except ValueError as error:
            raise LobbyError("adresses") from error
        if not addresses:
            raise LobbyError("adresses")
        invited = 0
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.OPEN, private=True)
            if any(self._access._is_blocked(db, address) for address in addresses):
                raise LobbyError("invite_bloque")
            for address in addresses:
                new = db.execute("SELECT 1 FROM member WHERE address = ?", (address,)).fetchone() is None
                account = self._access._member(db, address)
                db.execute("DELETE FROM removed WHERE game = ? AND account = ?", (number, account))
                if db.execute("INSERT OR IGNORE INTO invitation VALUES (?, ?)", (number, account)).rowcount:
                    invited += 1
                    # Un seul courriel par adresse et par partie, même retirée puis invitée de nouveau (NBL-D424).
                    sent = (INVITE, _mark(f"{number}/{address}"))
                    if db.execute("SELECT 1 FROM sent WHERE kind = ? AND mark = ?", sent).fetchone() is not None:
                        continue
                    if self._access._site_full(db, INVITE, self._now()):
                        raise LobbyError("trop_d_invitations")
                    db.execute("INSERT INTO sent VALUES (?, ?, ?)", (*sent, self._now()))
                    self._mail(db, account, f"Nebula : invitation à « {game.label} »",
                               f"Vous êtes invité à une partie privée de Nebula, « {game.label} » : {game.minimum} à "
                               f"{game.maximum} joueurs, {game.turn_days} jour{'s' if game.turn_days > 1 else ''} par tour.\n\n"
                               f"{self._access._way_in(db, account, self._root, new=new)}")
        return invited

    def remove(self, number: int, account: str) -> None:
        """Retire un inscrit ou un invité. Il ne peut plus s'inscrire à cette partie, sauf `readmit` ou nouvelle invitation."""
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.OPEN)
            gone = [db.execute(f"DELETE FROM {table} WHERE game = ? AND account = ?", (number, account)).rowcount
                    for table in ("entry", "invitation")]
            if not any(gone):
                raise PlayerAccessDenied()
            db.execute("INSERT OR IGNORE INTO removed VALUES (?, ?)", (number, account))
            self._mail(db, account, f"Nebula : retrait de « {game.label} »",
                       f"L'administrateur vous a retiré de « {game.label} ». Vous n'y êtes plus inscrit.\n\n{self._root}/")

    def readmit(self, number: int, account: str) -> None:
        """Autorise de nouveau un joueur retiré d'une partie publique. En privé, il faut l'inviter de nouveau."""
        with self._access._transaction() as db:
            self._game(db, number, state=State.OPEN, private=False)
            if not db.execute("DELETE FROM removed WHERE game = ? AND account = ?", (number, account)).rowcount:
                raise PlayerAccessDenied()

    def cancel(self, number: int) -> None:
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.OPEN, private=True)
            db.execute("UPDATE game SET state = 'annulee' WHERE id = ?", (number,))
            for account, in db.execute("SELECT account FROM invitation WHERE game = ?", (number,)).fetchall():
                self._mail(db, account, f"Nebula : « {game.label} » est annulée",
                           f"L'administrateur a annulé la partie privée « {game.label} ».\n\n{self._root}/")

    def add_administrator(self, address: str) -> None:
        """Donne à une adresse les mêmes droits qu'aux autres administrateurs, et la prévient."""
        address = _address(address)
        with self._access._transaction() as db:
            if self._access._is_blocked(db, address):
                raise LobbyError("adresse_bloquee")
            account = self._access._member(db, address)
            if db.execute("INSERT OR IGNORE INTO administrator VALUES (?)", (account,)).rowcount:
                self._name_referees(db)
                self._mail(db, account, "Nebula : vous êtes administrateur",
                           "Vous pouvez maintenant administrer Nebula : réglages, parties privées, inscriptions, adresses bloquées."
                           f"\n\n{self._access._way_in(db, account, self._root)}")

    def remove_administrator(self, actor: str, account: str) -> None:
        """Personne ne se retire soi-même : il reste donc toujours un administrateur, même si deux se retirent ensemble."""
        with self._access._transaction() as db:
            if db.execute("SELECT 1 FROM administrator WHERE account = ?", (actor,)).fetchone() is None:
                raise PlayerAccessDenied()
            if actor == account:
                raise LobbyError("soi_meme")
            if not db.execute("DELETE FROM administrator WHERE account = ?", (account,)).rowcount:
                raise PlayerAccessDenied()
            self._name_referees(db, actor)

    def block(self, address: str) -> None:
        """Bloque une adresse, connue ou non, et la retire des parties non commencées. Une partie commencée la garde."""
        address = _address(address)
        with self._access._transaction() as db:
            if db.execute("SELECT 1 FROM administrator JOIN member USING (account) WHERE address = ?",
                          (address,)).fetchone() is not None:
                raise LobbyError("bloquer_administrateur")
            account = self._access._block(db, address)
            for table in ("entry", "invitation"):
                db.execute(f"DELETE FROM {table} WHERE account = ? AND game IN "
                           "(SELECT id FROM game WHERE state = 'inscription')", (account,))

    def unblock(self, address: str) -> None:
        """Rend l'accès à une adresse. Ses anciennes inscriptions ne reviennent pas."""
        with self._access._transaction() as db:
            if not db.execute("DELETE FROM blocked WHERE address = ?", (address,)).rowcount:
                raise PlayerAccessDenied()
            db.execute("DELETE FROM mail WHERE address = ?", (address,))  # Rien de ce qui datait du blocage ne part après.

    def restore_administrator(self, address: str) -> None:
        """Pour l'exploitant : débloque l'adresse et la rend administratrice, si les administrateurs l'ont écartée."""
        with self._access._transaction() as db:
            db.execute("DELETE FROM blocked WHERE address = ?", (_address(address),))
        self.add_administrator(address)

    # -------------------------------------------------------------------------------------------- départ

    def launch(self, number: int, *, force: bool = False, expected: Optional[int] = None) -> None:
        """Départ demandé par l'administrateur, avec tous les inscrits.

        `force` : dès un inscrit, publique ou privée, sans regarder les minimums (NBL-D408).
        `expected` : nombre d'inscrits que l'administrateur a vu ; s'il a changé, rien ne part.
        """
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.OPEN, private=None if force else True)
            if game.count < (1 if force else game.minimum):
                raise LobbyError("aucun_inscrit" if force else "pas_assez")
            if expected not in (None, game.count):
                raise LobbyError("effectif_change")
            if force:
                db.execute("INSERT INTO forced(game) VALUES (?)", (number,))
            self._freeze(db, game, self._entries(db, number))
            self._ensure_open(db)
            for account, in db.execute("SELECT account FROM invitation WHERE game = ?1 AND account NOT IN "
                                       "(SELECT account FROM entry WHERE game = ?1)", (number,)).fetchall():
                self._mail(db, account, f"Nebula : « {game.label} » commence sans vous",
                           f"La partie privée « {game.label} » commence. Vous étiez invité, mais pas inscrit.\n\n{self._root}/")

    def freeze_due(self) -> Optional[int]:
        """Fige la partie publique si elle est pleine ou si son délai est passé et que ses joueurs en acceptent la taille.

        Les joueurs écartés par leur minimum passent dans la partie suivante, ouverte dans la même transaction.
        """
        with self._access._transaction() as db:
            self._ensure_open(db)
            game, = self._games(db, "WHERE g.private = 0 AND g.state = 'inscription'")
            late = self._now() >= game.due.timestamp()
            if game.count < game.maximum and not late:
                return None
            entries = self._entries(db, game.id)
            chosen = {entries[i].account for i in participants([e.minimum for e in entries], game.minimum, game.maximum)}
            if not chosen:
                if entries and db.execute("UPDATE game SET warned = 1 WHERE id = ? AND warned = 0", (game.id,)).rowcount:
                    for entry in entries:
                        self._mail(db, entry.account, f"Nebula : « {game.label} » attend des joueurs",
                                   f"La partie « {game.label} » n'a pas encore assez de joueurs pour commencer. "
                                   "Votre inscription est gardée : elle commencera dès que possible.\n\n"
                                   f"Pour la modifier, par exemple votre nombre minimum de joueurs :\n\n{self._root}/")
                return None
            self._freeze(db, game, [entry for entry in entries if entry.account in chosen])
            following = self._ensure_open(db)
            for entry in entries:
                if entry.account in chosen:
                    continue
                db.execute("UPDATE entry SET game = ? WHERE game = ? AND account = ?", (following, game.id, entry.account))
                why = (f"avec {len(chosen)} joueurs, moins que votre minimum de {entry.minimum}"
                       if entry.minimum > len(chosen) else "au complet, avant votre tour")
                self._mail(db, entry.account, "Nebula : inscription reportée à la partie suivante",
                           f"La partie « {game.label} » commence {why}. Vous êtes inscrit d'office à la suivante, avec les "
                           f"mêmes choix.\n\nPour les modifier ou vous retirer :\n\n{self._root}/")
            return game.id

    def freeze_cruel(self) -> Optional[int]:
        """Fige la partie CRUEL dès qu'elle a ses huit joueurs. La suivante ouvre dans la même transaction (NBL-D472)."""
        with self._access._transaction() as db:
            self._ensure_open(db)
            game, = self._games(db, "WHERE g.private = 2 AND g.state = 'inscription'")
            if game.count < game.maximum:
                return None
            self._freeze(db, game, self._entries(db, game.id))
            self._ensure_open(db)
            return game.id

    def _ensure_open(self, db) -> int:
        """Une partie standard et une partie CRUEL sont toujours ouvertes. Rend le numéro de la première."""
        # Index créé ici : une base d'avant le mode CRUEL ne l'a pas.
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_cruel ON game(private) WHERE private = 2 AND state = 'inscription'")
        standard = self._open_standard(db)
        if db.execute("SELECT 1 FROM game WHERE private = 2 AND state = 'inscription'").fetchone() is None:
            rank = db.execute("SELECT count(*) FROM game WHERE private = 2").fetchone()[0] + 1
            # Réglages écrits, pour une version antérieure du site ; celle-ci suit les réglages généraux jusqu'au départ.
            db.execute("INSERT INTO game(label, private, state, opened, turn_days, minimum, maximum, worlds) "
                       "VALUES (?, 2, 'inscription', ?, ?, ?, ?, ?)", (f"CRUEL n° {rank}", self._now(), self._rules(db).turn_days,
                                                                       CRUEL_PLAYERS, CRUEL_PLAYERS, WORLDS_PER_PLAYER))
        self._name_referees(db)
        return standard

    def _open_standard(self, db) -> int:
        row = db.execute("SELECT id FROM game WHERE private = 0 AND state = 'inscription'").fetchone()
        if row is not None:
            return row[0]
        rank = db.execute("SELECT count(*) FROM game WHERE private = 0").fetchone()[0] + 1
        return db.execute("INSERT INTO game(label, private, state, opened, worlds) VALUES (?, 0, 'inscription', ?, ?)",
                          (f"Partie n° {rank}", self._now(), WORLDS_PER_PLAYER)).lastrowid

    @staticmethod
    def _freeze(db, game: Game, entries: list[Entry]) -> None:
        wishes = [entry.roles for entry in entries] + [()] * (MIN_PLAYERS - len(entries))  # Un absent ne préfère rien.
        roles = [CRUEL_ROLE] * len(entries) if game.cruel else assign_roles(wishes, SystemRandom())
        for entry, role in zip(entries, roles):
            db.execute("UPDATE entry SET role = ? WHERE game = ? AND account = ?", (role, game.id, entry.account))
        db.execute("UPDATE game SET state = 'lancement', turn_days = ?, minimum = ?, maximum = ? WHERE id = ?",
                   (game.turn_days, game.minimum, game.maximum, game.id))

    def seats(self, number: int) -> tuple[Seat, ...]:
        """Places d'une partie figée, dans un ordre sans rapport avec les inscriptions.

        Sous sept inscrits, un absent tient chaque classe restante ; en CRUEL, un absent tient chaque place vide sur huit : aucun compte ne lui correspond, il ne joue jamais.
        """
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.LAUNCHING)
            entries = self._entries(db, number)
        seats = [Seat(e.account, e.pseudonym, e.role, e.final_turn) for e in entries]
        if len(seats) < game.places:
            taken, final = {_key(e.pseudonym) for e in entries}, sum(e.final_turn for e in entries)
            final = (2 * final + len(entries)) // (2 * len(entries))  # Moyenne arrondie comme au départ (NBL-D06).
            names = (name for rank in count(1) if _key(name := f"Absent {rank}") not in taken)
            empty = game.places - len(entries)
            seats += ([Seat(f"absent-{rank}", next(names), CRUEL_ROLE, CRUEL_TURNS) for rank in range(1, empty + 1)] if game.cruel else
                      [Seat(f"absent-{role}", next(names), role, final)
                       for role in SystemRandom().sample(sorted(CLASSES - {e.role for e in entries}), empty)])
        return tuple(sorted(seats, key=lambda seat: seat.account))

    def started(self, number: int, deadline: datetime) -> None:
        """La partie existe : elle est ouverte à ses joueurs, qui en sont avertis, une seule fois."""
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.LAUNCHING)
            db.execute("UPDATE game SET state = 'en_cours', turn = 1, deadline = ? WHERE id = ?",
                       (deadline.timestamp(), number))
            players = f"{game.count} joueur{'s' if game.count > 1 else ''}" + (
                f" et {game.absent} place{'s' if game.absent > 1 else ''} sans joueur" if game.absent else "")
            for entry in self._entries(db, number):
                why = (f"L'administrateur a décidé de la lancer maintenant, avec moins de joueurs que votre minimum de {entry.minimum}. "
                       if game.forced and not game.private and not game.cruel and entry.minimum > game.count else "")
                self._mail(db, entry.account, f"Nebula : « {game.label} » commence",
                           f"La partie « {game.label} » commence avec {players}. {why}Vous pouvez donner vos premiers "
                           f"ordres jusqu'au {_when(deadline)}."
                           f"{' L’administrateur peut clore un tour plus tôt : envoyez vos ordres sans attendre.' if game.forced else ''}\n\n{self._root}/partie/{number}/")
            for account, in db.execute("SELECT account FROM administrator").fetchall():
                self._mail(db, account, f"Nebula, administration : « {game.label} » a commencé",
                           f"La partie « {game.label} » a commencé avec {players}.\n\n{self._root}/admin")

    def close_turn(self, number: int, turn: int) -> None:
        """Demande la clôture du tour affiché d'une partie lancée de force. L'horloge du site l'exécute."""
        with self._access._transaction() as db:
            game = self._game(db, number)
            if not game.forced:
                raise PlayerAccessDenied()
            if game.state is not State.RUNNING or game.turn != turn:
                raise LobbyError("tour_deja_clos")
            db.execute("UPDATE forced SET closing = ? WHERE game = ?", (turn, number))

    def stalled(self, number: int) -> None:
        """Le départ a échoué : l'administrateur est prévenu une fois. Le site réessaie de lui-même."""
        with self._access._transaction() as db:
            game = self._game(db, number)
            if not db.execute("UPDATE game SET warned = 2 WHERE id = ? AND state = 'lancement' AND warned != 2", (number,)).rowcount:
                return
            for account, in db.execute("SELECT account FROM administrator").fetchall():
                self._mail(db, account, f"Nebula, administration : « {game.label} » ne démarre pas",
                           f"La création de la partie « {game.label} » a échoué. Le site réessaie toutes les cinq minutes ; la cause "
                           f"est dans le journal du service.\n\n{self._root}/admin")

    def alert(self, number: int, key: str, subject: str, text: str) -> bool:
        """Prévient les administrateurs d'une panne, une seule fois par partie et par `key` (NBL-D417). 0 : le site entier."""
        with self._access._transaction() as db:
            if not db.execute("INSERT OR IGNORE INTO alert VALUES (?, ?)", (number, key)).rowcount:
                return False
            for account, in db.execute("SELECT account FROM administrator").fetchall():
                self._mail(db, account, f"Nebula, administration : {subject}", f"{text}\n\n{self._root}/admin")
            return True

    def turn_stalled(self, number: int, turn: int) -> bool:
        """Le calcul d'un tour a échoué : les administrateurs le savent dès le premier échec. Le site réessaie de lui-même."""
        with self._access._transaction() as db:
            label = self._game(db, number).label
        return self.alert(number, f"tour:{turn}", f"le tour {turn} de « {label} » ne passe pas",
                          f"Le passage du tour {turn} de la partie « {label} » a échoué, ou sa suite n'a pas pu être "
                          "enregistrée. La partie n'avance plus tant que la panne dure. Le site réessaie chaque minute ; la cause est dans le journal du "
                          "service. Vous ne recevrez pas d'autre courriel pour ce tour.")

    def progressed(self, number: int, turn: int, deadline: datetime, ended: bool) -> None:
        with self._access._transaction() as db:
            db.execute("UPDATE game SET turn = ?, deadline = ?, state = ? WHERE id = ? AND state = 'en_cours'",
                       (turn, deadline.timestamp(), (State.ENDED if ended else State.RUNNING).value, number))

    def record_results(self, number: int, standings, accounts: dict[str, str]) -> bool:
        """Garde le classement final d'une partie terminée, une seule fois. `accounts` : compte de chaque pseudonyme joué."""
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.ENDED)
            if db.execute("SELECT 1 FROM result WHERE game = ?", (number,)).fetchone() is not None:
                return False
            # Un compte supprimé depuis la fin ne se rattache pas : le classement garde son pseudonyme seul (NBL-D418).
            live = {account for account, in db.execute("SELECT account FROM member WHERE instr(address, '@') > 0")}
            ended = (game.deadline or _date(self._now())).timestamp()  # L'échéance du dernier tour, pas le moment de l'écriture.
            db.executemany("INSERT INTO result VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", [
                (number, s.player, s.role, s.total, s.position, int(s.tied), json.dumps(s.history),
                 accounts.get(s.player) if accounts.get(s.player) in live else None, ended, int(s.player in accounts))
                for s in standings])
            return True

    def archive(self, number: int) -> None:
        """Range une partie terminée hors des listes. Rien n'est effacé : `unarchive` la remet (NBL-D428)."""
        with self._access._transaction() as db:
            self._game(db, number, state=State.ENDED)
            if db.execute("SELECT 1 FROM result WHERE game = ?", (number,)).fetchone() is None:
                raise LobbyError("classement_absent")  # Sans lui, l'historique ne la montrerait pas non plus.
            db.execute("INSERT OR IGNORE INTO shelf VALUES (?, ?, ?)", (number, ARCHIVED, self._now()))

    def unarchive(self, number: int) -> None:
        with self._access._transaction() as db:
            self._game(db, number, state=State.ENDED)
            db.execute("DELETE FROM shelf WHERE game = ? AND kind = ?", (number, ARCHIVED))

    def erase(self, number: int, label: str, *, keep: bool) -> None:
        """Supprime définitivement une partie terminée, confirmée par son nom. Le site efface ensuite ses fichiers (NBL-D428).

        `keep` : son classement reste dans l'historique et les statistiques. La ligne de la partie reste, comme annulée, pour
        que son numéro ne resserve pas.
        """
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.ENDED)
            if " ".join(label.split()).casefold() != " ".join(game.label.split()).casefold():
                raise LobbyError("nom_different")
            if keep and db.execute("SELECT 1 FROM result WHERE game = ?", (number,)).fetchone() is None:
                raise LobbyError("classement_absent")
            db.execute("UPDATE game SET state = 'annulee' WHERE id = ?", (number,))
            db.execute("INSERT OR REPLACE INTO shelf VALUES (?, ?, ?)", (number, ERASED, self._now()))
            for table in ("entry", "invitation", "removed", "greeted", "alert", "without_thing", "referee", *(() if keep else ("result",))):
                db.execute(f"DELETE FROM {table} WHERE game = ?", (number,))
            # Un compte supprimé n'était gardé, sans adresse, que pour sa place dans une partie terminée.
            db.execute("DELETE FROM member WHERE instr(address, '@') = 0 AND account NOT IN (SELECT account FROM entry)")

    def unrecorded(self) -> list[int]:
        """Parties terminées dont le classement n'est pas encore gardé."""
        with self._access._transaction() as db:
            return [number for number, in db.execute(
                "SELECT id FROM game WHERE state = 'terminee' AND id NOT IN (SELECT game FROM result) ORDER BY id")]

    def results(self, number: int) -> list[Result]:
        """Classement final gardé d'une partie, du premier au dernier ; vide tant qu'elle n'est pas terminée."""
        with self._access._transaction() as db:
            return self._results(db, "WHERE game = ?", (number,))

    def history(self, account: str) -> list[tuple[Game, list[Result]]]:
        """Parties terminées que ce compte peut relire, de la plus récente à la plus ancienne, chacune avec son classement.

        Les parties publiques et CRUEL sont à tous ; une partie privée, à ses joueurs et aux administrateurs. Une partie supprimée y reste
        si son classement a été gardé.
        """
        with self._access._transaction() as db:
            games = self._games(db, "WHERE (g.state = 'terminee' OR s.kind = 'supprimee') AND g.id IN (SELECT game FROM result) AND (g.private != 1 "
                                "OR g.id IN (SELECT game FROM result WHERE account = ?) "
                                "OR ? IN (SELECT account FROM administrator)) ORDER BY g.id DESC", (account, account))
            return [(game, self._results(db, "WHERE game = ?", (game.id,))) for game in games]

    def public_results(self) -> list[Result]:
        """Places jouées des parties publiques terminées, hors CRUEL et hors parties lancées de force (essais) : la matière des statistiques."""
        with self._access._transaction() as db:
            return self._results(db, "WHERE played = 1 AND game IN (SELECT id FROM game WHERE private = 0 AND (state = 'terminee' "
                                 "OR id IN (SELECT game FROM shelf WHERE kind = 'supprimee'))) "
                                 "AND game NOT IN (SELECT game FROM forced)")

    @staticmethod
    def _results(db, where: str, values=()) -> list[Result]:
        return [Result(*row[:5], bool(row[5]), tuple(json.loads(row[6])), row[7], _date(row[8]), bool(row[9])) for row in db.execute(
            f"SELECT game, pseudonym, role, total, position, tied, history, account, ended, played FROM result {where} "
            "ORDER BY game, position, pseudonym", values)]

    def tell_players(self, number: int, accounts, text: str) -> int:
        """Un courriel à chaque joueur à qui l'arbitre écrit (NBL-D501). Aucun ne montre l'adresse de l'arbitre ni celle d'un autre joueur.
        Rend le nombre de courriels en route."""
        with self._access._transaction() as db:
            label = self._game(db, number).label
            return sum([self._mail(db, account, f"Nebula, {label} : message de l'arbitre",
                           f"L'arbitre de la partie « {label} » vous écrit :\n\n{text}\n\n"
                           f"Pour lui répondre, passez par le site, pas par ce courriel :\n{self._root}/partie/{number}/messages")
                        for account in accounts])

    def _mail(self, db, account: str, subject: str, text: str) -> bool:
        row = db.execute("SELECT address FROM member WHERE account = ?", (account,)).fetchone()
        if row is None or "@" not in row[0]:  # Compte supprimé : plus d'adresse où écrire.
            return False
        address, = row
        self._access._queue(db, address, subject, f"Bonjour,\n\n{text}\n", self._now() + MAIL_LIFETIME.total_seconds())
        return True
