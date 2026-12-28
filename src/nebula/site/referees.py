"""L’arbitre d’une partie : un administrateur qui n’y joue pas (NBL-D499)."""

from typing import Optional

from .lobby_records import Game, LobbyError, State
from .lobby_store import LobbyStore


class Referees(LobbyStore):
    """Un arbitre désigné ne vaut que tant qu’il est administrateur, sans blocage et sans jouer la partie."""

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
                "SELECT 1 FROM game LEFT JOIN shelf ON shelf.game = id WHERE id = ? AND state IN ('en_cours', "
                "'terminee') AND kind IS NOT 'supprimee'", (number,)).fetchone() is not None)

    def arbitrated(self, account: str) -> list[Game]:
        """Parties en cours dont ce compte est l'arbitre."""
        with self._access._transaction() as db:
            games = self._games(db, "WHERE g.state = 'en_cours' AND g.id IN (SELECT game FROM referee "
                                    "WHERE account = ?) ORDER BY g.deadline", (account,))
            return [game for game in games if (self._referee(db, game.id) or ("",))[0] == account]

    def choose_referee(self, actor: str, number: int, account: str) -> None:
        """Un administrateur désigne l'arbitre avant le départ. Ensuite, il ne change plus, sauf s'il ne peut plus
        l'être : personne ne se nomme donc arbitre pour voir une partie en cours. Le nouveau et l'ancien sont
        prévenus, sauf celui qui agit."""
        with self._access._transaction() as db:
            game, former = self._game(db, number, state=State.OPEN), self._referee(db, number)
            if account not in {able for able, _ in db.execute(self._ABLE, (number,))}:
                raise LobbyError("arbitre_inscrit")
            if former is not None and former[0] == account:
                return
            db.execute("INSERT OR REPLACE INTO referee VALUES (?, ?)", (number, account))
            if account != actor:
                self._mail(db, account, f"Nebula : vous arbitrez « {game.label} »",
                           f"Vous êtes l'arbitre de la partie « {game.label} ». Vous seul pouvez la suivre pendant "
                           "qu'elle se joue, vous pouvez écrire à ses joueurs et clore un tour avant son "
                           f"échéance. Vous ne pouvez pas y jouer.\n\n{self._root}/admin/partie?id={number}")
            if former is not None and former[0] != actor:
                self._mail(db, former[0], f"Nebula : vous n'arbitrez plus « {game.label} »",
                           f"Un autre administrateur arbitre maintenant la partie « {game.label} "
                           f"».\n\n{self._root}/admin/partie?id={number}")

    def tell_players(self, number: int, accounts, text: str) -> int:
        """Un courriel à chaque joueur à qui l'arbitre écrit (NBL-D501). Aucun ne montre l'adresse de l'arbitre ni
        celle d'un autre joueur. Rend le nombre de courriels en route."""
        with self._access._transaction() as db:
            label = self._game(db, number).label
            return sum([self._mail(db, account, f"Nebula, {label} : message de l'arbitre",
                           f"L'arbitre de la partie « {label} » vous écrit :\n\n{text}\n\n"
                           "Pour lui répondre, passez par le site, pas par ce courriel "
                           f":\n{self._root}/partie/{number}/messages")
                        for account in accounts])
