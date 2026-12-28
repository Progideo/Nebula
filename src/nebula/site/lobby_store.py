"""La base des inscriptions : ses tables, leur lecture, et ce que toute écriture doit tenir vrai."""

import json
from typing import Optional, Self

from nebula.comptes.access import MAIL_LIFETIME, AccessStore
from nebula.creation.launch import CRUEL_PLAYERS, WORLDS_PER_PLAYER
from nebula.partie.publication import PlayerAccessDenied
from .lobby_records import CREATED, CRUEL, PUBLIC, Entry, Game, LobbyError, Rules, State, utc_date


GAME_QUERY = ("SELECT g.id, g.label, g.private, g.state, g.opened, g.turn_days, g.minimum, g.maximum, g.worlds, "
              "g.turn, g.deadline, (SELECT count(*) FROM entry e WHERE e.game = g.id), "
              "f.game IS NOT NULL, a.turn, s.kind, t.game IS NULL, d.game IS NULL, c.public, c.cruel, c.start "
              "FROM game g LEFT JOIN forced f ON f.game = g.id LEFT JOIN shelf s ON s.game = g.id "
              "LEFT JOIN without_thing t ON t.game = g.id LEFT JOIN other_diplomacy d ON d.game = g.id "
              "LEFT JOIN closing a ON a.game = g.id LEFT JOIN created c ON c.game = g.id ")
# À employer après `GAME_QUERY` : les parties où tout compte peut s'inscrire, puis leur ordre dans les listes.
OPEN_TO_ALL = "(g.private != 1 OR c.public IS 1)"
AUTOMATIC_FIRST = "ORDER BY g.private = 1, g.private, g.id"


class LobbyStore:
    """Utilisable depuis plusieurs fils d'exécution : une transaction par appel, comme `AccessStore`.

    `_ensure_open` et `_name_referees` tiennent deux choses vraies : une partie standard et une partie CRUEL sont
    ouvertes aux inscriptions, et chaque partie a un arbitre si un administrateur peut l'être. Les écritures qui
    peuvent les rompre les appellent ; l'horloge du site les rétablit sinon.
    """

    def __init__(self, access: AccessStore, base_url: str):
        self._access, self._root = access, base_url.rstrip("/")
        with access._transaction() as db:  # Absente d'une base d'avant NBL-D408.
            # `closing` n'y sert plus : voir la table du même nom.
            db.execute("CREATE TABLE IF NOT EXISTS forced (game INTEGER PRIMARY KEY, closing INTEGER)")
            # Alertes déjà envoyées aux administrateurs (NBL-D417) ; absente d'une base antérieure.
            db.execute("CREATE TABLE IF NOT EXISTS alert (game INTEGER NOT NULL, key TEXT NOT NULL, "
                       "PRIMARY KEY (game, key))")
            # Une table à part, pour qu'une version antérieure du site lise encore cette base (NBL-D428).
            db.execute("CREATE TABLE IF NOT EXISTS shelf (game INTEGER PRIMARY KEY, kind TEXT NOT NULL, "
                       "at REAL NOT NULL)")
            # L'arbitre de chaque partie, à part aussi (NBL-D499).
            db.execute("CREATE TABLE IF NOT EXISTS referee (game INTEGER PRIMARY KEY, account TEXT NOT NULL)")
            # Parties qui s'écartent de l'usage : standard sans diplomatie, ou CRUEL avec (NBL-D510).
            db.execute("CREATE TABLE IF NOT EXISTS other_diplomacy (game INTEGER PRIMARY KEY)")
            # Parties créées par un administrateur (NBL-D513). Sans ligne ici : privée, standard et sans date.
            db.execute("CREATE TABLE IF NOT EXISTS created (game INTEGER PRIMARY KEY, public INTEGER NOT NULL, "
                       "cruel INTEGER NOT NULL, start REAL)")
            # Tour dont l'arbitre demande la clôture.
            db.execute("CREATE TABLE IF NOT EXISTS closing (game INTEGER PRIMARY KEY, turn INTEGER NOT NULL)")
            if db.execute("SELECT 1 FROM sqlite_master WHERE name = 'game'").fetchone() is not None:
                self._ensure_open(db)  # Une base d'avant le mode CRUEL n'en propose pas encore (NBL-D472).
            db.execute("CREATE TABLE IF NOT EXISTS without_thing (game INTEGER PRIMARY KEY)")  # NBL-D467, à part aussi.
            # Classement final de chaque partie terminée, gardé ici pour l'historique et les statistiques (NBL-D419).
            db.execute("CREATE TABLE IF NOT EXISTS result (game INTEGER NOT NULL, pseudonym TEXT NOT NULL, "
                       "role TEXT NOT NULL, total INTEGER NOT NULL, position INTEGER NOT NULL, tied INTEGER NOT NULL, "
                       "history TEXT NOT NULL, account TEXT, ended REAL NOT NULL, played INTEGER NOT NULL, "
                       "PRIMARY KEY (game, pseudonym))")

    @classmethod
    def create(cls, access: AccessStore, base_url: str, administrator: str) -> Self:
        lobby, account = cls(access, base_url), access.invite(administrator)
        with access._transaction() as db:
            db.execute("CREATE TABLE rules (id INTEGER PRIMARY KEY CHECK (id = 1), turn_days INTEGER NOT NULL, "
                       "delay_days INTEGER NOT NULL, minimum INTEGER NOT NULL, maximum INTEGER NOT NULL)")
            rules = Rules()
            db.execute("INSERT INTO rules VALUES (1, ?, ?, ?, ?)",
                       (rules.turn_days, rules.delay_days, rules.minimum, rules.maximum))
            db.execute("CREATE TABLE administrator (account TEXT PRIMARY KEY NOT NULL)")
            db.execute("INSERT INTO administrator VALUES (?)", (account,))
            # Une partie publique garde des réglages vides tant qu'elle est ouverte : les réglages généraux
            # s'appliquent.
            db.execute("CREATE TABLE game (id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT NOT NULL, "
                       "private INTEGER NOT NULL, state TEXT NOT NULL, opened REAL NOT NULL, turn_days INTEGER, "
                       "minimum INTEGER, maximum INTEGER, worlds INTEGER NOT NULL, warned INTEGER NOT NULL DEFAULT 0, "
                       "turn INTEGER, deadline REAL)")
            db.execute("CREATE UNIQUE INDEX one_public ON game(private) WHERE private = 0 AND state = 'inscription'")
            db.execute("CREATE TABLE entry (game INTEGER NOT NULL, account TEXT NOT NULL, pseudonym TEXT NOT NULL, "
                       "key TEXT NOT NULL, roles TEXT NOT NULL, final_turn INTEGER NOT NULL, minimum INTEGER NOT NULL, "
                       "created REAL NOT NULL, role TEXT, PRIMARY KEY (game, account), UNIQUE (game, key))")
            # Invités ; retirés par l'administrateur ; confirmations envoyées.
            for name in ("invitation", "removed", "greeted"):
                db.execute(f"CREATE TABLE {name} (game INTEGER NOT NULL, account TEXT NOT NULL, "
                           "PRIMARY KEY (game, account))")
            lobby._ensure_open(db)
        return lobby

    def _now(self) -> float:
        return self._access._now()

    @staticmethod
    def _rules(db) -> Rules:
        return Rules(*db.execute("SELECT turn_days, delay_days, minimum, maximum FROM rules").fetchone())

    def _games(self, db, where: str = "", values=()) -> list[Game]:
        rules, games = self._rules(db), []
        for (number, label, private, state, opened, days, low, high, worlds, turn, deadline,
             joined, forced, closing, shelved, thing, usual, public, cruel,
             start) in db.execute(GAME_QUERY + where, values).fetchall():
            automatic, cruel = private != CREATED, private == CRUEL or bool(cruel)
            waiting = automatic and state == State.OPEN
            if waiting:
                days = rules.turn_days
                low, high = (CRUEL_PLAYERS,) * 2 if cruel else (rules.minimum, rules.maximum)
            games.append(Game(number, label, not automatic and not public, State(state), utc_date(opened), days, low,
                              high, worlds, joined,
                              rules.delay_days if waiting and private == PUBLIC else None, turn,
                              None if deadline is None else utc_date(deadline),
                              bool(forced), closing, shelved, bool(thing), cruel,
                              diplomacy=bool(usual) != cruel, automatic=automatic,
                              start=None if start is None else utc_date(start)))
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
        return [Entry(account, name, tuple(json.loads(roles)), last, low, role) for account, name, roles, last, low,
                role in
                db.execute("SELECT account, pseudonym, roles, final_turn, minimum, role FROM entry WHERE game = ? "
                           "ORDER BY created, rowid", (number,))]

    @staticmethod
    def _has(db, table: str, number: int, account: str) -> bool:
        return db.execute(f"SELECT 1 FROM {table} WHERE game = ? AND account = ?",
                          (number, account)).fetchone() is not None

    # Un arbitre désigné ne vaut que tant qu'il est administrateur, sans blocage et sans jouer la partie (NBL-D499).
    _ABLE = ("SELECT a.account, m.address FROM administrator a JOIN member m USING (account) "
             "WHERE m.address NOT IN (SELECT address FROM blocked) AND NOT EXISTS (SELECT 1 FROM entry e "
             "WHERE e.game = ? AND e.account = a.account) ")

    def _referee(self, db, number: int) -> Optional[tuple[str, str]]:
        return db.execute(self._ABLE + "AND a.account = (SELECT account FROM referee WHERE game = ?)",
                          (number, number)).fetchone()

    def _name_referees(self, db, actor: str = "") -> None:
        """Donne un arbitre à chaque partie ouverte ou en cours qui n'en a pas : un administrateur qui n'y est pas
        inscrit, celui qui en arbitre le moins. S'il n'y en a aucun, la partie se joue sans arbitre jusqu'à ce qu'un
        administrateur puisse l'être. `actor` : qui vient d'écarter l'ancien arbitre ne prend sa place que s'il est le
        seul possible. En cours de partie, tous les administrateurs sont prévenus : personne ne se fait arbitre en
        silence."""
        for number, running in db.execute("SELECT id, state = 'en_cours' FROM game WHERE state IN ('inscription', "
                                          "'lancement', 'en_cours') ORDER BY id").fetchall():
            if self._referee(db, number) is not None:
                continue
            able = db.execute(self._ABLE + "ORDER BY a.account = ?, (SELECT count(*) FROM referee r JOIN game g "
                                           "ON g.id = r.game WHERE r.account = a.account "
                              "AND g.state IN ('inscription', 'lancement', 'en_cours')), a.rowid LIMIT 1",
                              (number, actor)).fetchone()
            former = db.execute("SELECT account FROM referee WHERE game = ?", (number,)).fetchone()
            if able is None:
                db.execute("DELETE FROM referee WHERE game = ?", (number,))
                continue
            db.execute("INSERT OR REPLACE INTO referee VALUES (?, ?)", (number, able[0]))
            if running:
                label = self._game(db, number).label
                told = {account for account, in db.execute("SELECT account FROM administrator").fetchall()}
                if former:
                    told.add(former[0])
                for account in sorted(told):
                    self._mail(db, account, f"Nebula : l'arbitre de « {label} » est désigné",
                               f"La partie « {label} », déjà commencée, n'avait plus d'arbitre. {able[1]} est "
                               "maintenant son arbitre, désigné d'office : cet administrateur peut suivre toute la "
                               f"partie et écrire à ses joueurs.\n\n{self._root}/")

    def _ensure_open(self, db) -> int:
        """Une partie standard et une partie CRUEL sont toujours ouvertes. Rend le numéro de la première."""
        # Index créé ici : une base d'avant le mode CRUEL ne l'a pas.
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_cruel ON game(private) WHERE private = 2 "
                   "AND state = 'inscription'")
        standard = self._open_standard(db)
        if db.execute("SELECT 1 FROM game WHERE private = 2 AND state = 'inscription'").fetchone() is None:
            # Réglages écrits, pour une version antérieure du site ; celle-ci suit les réglages généraux jusqu'au
            # départ.
            self._name_by_number(db, db.execute(
                "INSERT INTO game(label, private, state, opened, turn_days, minimum, maximum, worlds) "
                "VALUES ('', 2, 'inscription', ?, ?, ?, ?, ?)",
                (self._now(), self._rules(db).turn_days, CRUEL_PLAYERS, CRUEL_PLAYERS, WORLDS_PER_PLAYER)).lastrowid)
        self._name_referees(db)
        return standard

    def _open_standard(self, db) -> int:
        row = db.execute("SELECT id FROM game WHERE private = 0 AND state = 'inscription'").fetchone()
        if row is not None:
            return row[0]
        number = db.execute("INSERT INTO game(label, private, state, opened, worlds) "
                            "VALUES ('', 0, 'inscription', ?, ?)", (self._now(), WORLDS_PER_PLAYER)).lastrowid
        self._name_by_number(db, number)
        return number

    @staticmethod
    def _name_by_number(db, number: int) -> None:
        """Nom d'une partie que le site ouvre d'office, jusqu'à ce qu'un administrateur la renomme (NBL-D514)."""
        db.execute("UPDATE game SET label = ? WHERE id = ?", (f"Partie {number}", number))

    @staticmethod
    def _set_thing(db, number: int, present: bool) -> None:
        db.execute("DELETE FROM without_thing WHERE game = ?" if present
                   else "INSERT OR IGNORE INTO without_thing VALUES (?)", (number,))

    @staticmethod
    def _set_diplomacy(db, game: Game, allowed: bool) -> None:
        db.execute("DELETE FROM other_diplomacy WHERE game = ?" if allowed != game.cruel
                   else "INSERT OR IGNORE INTO other_diplomacy VALUES (?)", (game.id,))

    def _mail(self, db, account: str, subject: str, text: str) -> bool:
        row = db.execute("SELECT address FROM member WHERE account = ?", (account,)).fetchone()
        if row is None or "@" not in row[0]:  # Compte supprimé : plus d'adresse où écrire.
            return False
        address, = row
        self._access._queue(db, address, subject, f"Bonjour,\n\n{text}\n", self._now() + MAIL_LIFETIME.total_seconds())
        return True
