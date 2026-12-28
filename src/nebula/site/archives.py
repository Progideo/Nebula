"""Les parties terminées : classement gardé, historique, archivage et suppression."""

import json

from .lobby_records import ARCHIVED, ERASED, Game, LobbyError, Result, State, utc_date
from .lobby_store import OPEN_TO_ALL, LobbyStore


class Archives(LobbyStore):
    """Une partie supprimée garde sa ligne, comme annulée, pour que son numéro ne resserve pas."""

    def record_results(self, number: int, standings, accounts: dict[str, str]) -> bool:
        """Garde le classement final d'une partie terminée, une seule fois. `accounts` : compte de chaque pseudonyme
        joué."""
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.ENDED)
            if db.execute("SELECT 1 FROM result WHERE game = ?", (number,)).fetchone() is not None:
                return False
            # Un compte supprimé depuis la fin ne se rattache pas : le classement garde son pseudonyme seul (NBL-D418).
            live = {account for account, in db.execute("SELECT account FROM member WHERE instr(address, '@') > 0")}
            # L'échéance du dernier tour, pas le moment de l'écriture.
            ended = (game.deadline or utc_date(self._now())).timestamp()
            db.executemany("INSERT INTO result VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", [
                (number, s.player, s.role, s.total, s.position, int(s.tied), json.dumps(s.history),
                 accounts.get(s.player) if accounts.get(s.player) in live else None, ended, int(s.player in accounts))
                for s in standings])
            return True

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
        """Parties terminées que ce compte peut relire, de la plus récente à la plus ancienne, chacune avec son
        classement.

        Les parties publiques et CRUEL sont à tous ; une partie privée, à ses joueurs et aux administrateurs. Une
        partie supprimée y reste si son classement a été gardé.
        """
        with self._access._transaction() as db:
            games = self._games(db, "WHERE (g.state = 'terminee' OR s.kind = 'supprimee') AND g.id IN (SELECT game "
                                    f"FROM result) AND ({OPEN_TO_ALL} "
                                "OR g.id IN (SELECT game FROM result WHERE account = ?) "
                                "OR ? IN (SELECT account FROM administrator)) ORDER BY g.id DESC", (account, account))
            return [(game, self._results(db, "WHERE game = ?", (game.id,))) for game in games]

    def public_results(self) -> list[Result]:
        """Places jouées des parties publiques terminées, hors CRUEL et hors parties lancées de force (essais) : la
        matière des statistiques."""
        with self._access._transaction() as db:
            return self._results(db, "WHERE played = 1 AND game IN (SELECT id FROM game WHERE (private = 0 "
                                     "OR id IN (SELECT game FROM created WHERE public = 1 AND cruel = 0)) "
                                     "AND (state = 'terminee' "
                                 "OR id IN (SELECT game FROM shelf WHERE kind = 'supprimee'))) "
                                 "AND game NOT IN (SELECT game FROM forced)")

    @staticmethod
    def _results(db, where: str, values=()) -> list[Result]:
        return [Result(*row[:5], bool(row[5]), tuple(json.loads(row[6])), row[7], utc_date(row[8]), bool(row[9]))
                for row in db.execute(
            f"SELECT game, pseudonym, role, total, position, tied, history, account, ended, played FROM result {where} "
            "ORDER BY game, position, pseudonym", values)]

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
        """Supprime définitivement une partie terminée, confirmée par son nom. Le site efface ensuite ses fichiers
        (NBL-D428).

        `keep` : son classement reste dans l'historique et les statistiques. La ligne de la partie reste, comme
        annulée, pour que son numéro ne resserve pas.
        """
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.ENDED)
            if " ".join(label.split()).casefold() != " ".join(game.label.split()).casefold():
                raise LobbyError("nom_different")
            if keep and db.execute("SELECT 1 FROM result WHERE game = ?", (number,)).fetchone() is None:
                raise LobbyError("classement_absent")
            db.execute("UPDATE game SET state = 'annulee' WHERE id = ?", (number,))
            db.execute("INSERT OR REPLACE INTO shelf VALUES (?, ?, ?)", (number, ERASED, self._now()))
            for table in ("entry", "invitation", "removed", "greeted", "alert", "without_thing", "other_diplomacy",
                          "referee", "closing",
                          *(() if keep else ("result",))):
                db.execute(f"DELETE FROM {table} WHERE game = ?", (number,))
            # Un compte supprimé n'était gardé, sans adresse, que pour sa place dans une partie terminée.
            db.execute("DELETE FROM member WHERE instr(address, '@') = 0 AND account NOT IN (SELECT account "
                       "FROM entry)")
