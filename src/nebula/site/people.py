"""Les administrateurs, les utilisateurs et les adresses bloquées."""

from typing import Optional

from nebula.partie.publication import PlayerAccessDenied
from .lobby_records import Game, LobbyError, User, checked_address
from .lobby_store import LobbyStore


class People(LobbyStore):
    """Ce qu’un administrateur sait et change des personnes."""

    def is_administrator(self, account: str) -> bool:
        with self._access._transaction() as db:
            return db.execute("SELECT 1 FROM administrator WHERE account = ?", (account,)).fetchone() is not None

    def address(self, account: str) -> str:
        return self._access.address(account) or ""

    def has_password(self, account: str) -> bool:
        return self._access.has_password(account)

    def users(self) -> list[User]:
        """Pour l'administrateur : chaque compte qui a une adresse, puis les adresses bloquées sans compte, par ordre
        alphabétique.

        Un compte supprimé et un joueur d'une partie importée n'ont pas d'adresse : ils n'y sont pas.
        """
        with self._access._transaction() as db:
            rows = db.execute(
                "SELECT m.account, m.address, a.account IS NOT NULL, b.address IS NOT NULL, p.account IS NOT NULL, "
                "coalesce(sum(g.state = 'inscription'), 0), coalesce(sum(g.state IN ('lancement', 'en_cours')), 0), "
                "coalesce(sum(g.state = 'terminee'), 0) FROM member m LEFT JOIN administrator a USING (account) "
                "LEFT JOIN blocked b USING (address) LEFT JOIN password p USING (account) LEFT "
                "JOIN entry e USING (account) LEFT JOIN game g ON g.id = e.game WHERE instr(m.address, '@') > 0 "
                "GROUP BY m.account UNION ALL SELECT NULL, address, 0, 1, 0, 0, 0, 0 FROM blocked "
                "WHERE address NOT IN (SELECT address FROM member) ORDER BY 2").fetchall()
        return [User(account, address, bool(chief), bool(blocked), bool(password), *games)
                for account, address, chief, blocked, password, *games in rows]

    def user(self, account: str) -> tuple[User, list[tuple[Game, str]]]:
        """Pour l'administrateur : une personne, et ses parties avec le pseudonyme qu'elle y porte, de la plus récente
        à la plus ancienne."""
        found = next((user for user in self.users() if user.account == account), None)
        if found is None:
            raise PlayerAccessDenied()
        with self._access._transaction() as db:
            names = dict(db.execute("SELECT game, pseudonym FROM entry WHERE account = ?", (account,)).fetchall())
            games = self._games(db, "WHERE g.state != 'annulee' AND g.id IN (SELECT game FROM entry "
                                    "WHERE account = ?) ORDER BY g.id DESC", (account,))
        return found, [(game, names[game.id]) for game in games]

    def account_at(self, address: str) -> Optional[str]:
        """Compte d'une adresse, sans le créer."""
        with self._access._transaction() as db:
            row = db.execute("SELECT account FROM member WHERE address = ?", (checked_address(address),)).fetchone()
        return None if row is None else row[0]

    def add_administrator(self, address: str) -> None:
        """Donne à une adresse les mêmes droits qu'aux autres administrateurs, et la prévient."""
        address = checked_address(address)
        with self._access._transaction() as db:
            if self._access._is_blocked(db, address):
                raise LobbyError("adresse_bloquee")
            account = self._access._member(db, address)
            if db.execute("INSERT OR IGNORE INTO administrator VALUES (?)", (account,)).rowcount:
                self._name_referees(db)
                self._mail(db, account, "Nebula : vous êtes administrateur",
                           "Vous pouvez maintenant administrer Nebula : réglages, création de parties, inscriptions, "
                           f"adresses bloquées.\n\n{self._access._way_in(db, account, self._root)}")

    def remove_administrator(self, actor: str, account: str) -> None:
        """Personne ne se retire soi-même : il reste donc toujours un administrateur, même si deux se retirent
        ensemble."""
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
        address = checked_address(address)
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
            # Rien de ce qui datait du blocage ne part après.
            db.execute("DELETE FROM mail WHERE address = ?", (address,))

    def restore_administrator(self, address: str) -> None:
        """Pour l'exploitant : débloque l'adresse et la rend administratrice, si les administrateurs l'ont écartée."""
        with self._access._transaction() as db:
            db.execute("DELETE FROM blocked WHERE address = ?", (checked_address(address),))
        self.add_administrator(address)
