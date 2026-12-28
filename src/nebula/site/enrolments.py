"""S’inscrire à une partie, se retirer, supprimer son compte."""

import json
from typing import Optional

from nebula.creation.launch import CRUEL_PLAYERS, CRUEL_ROLE, MAX_TURNS, MIN_TURNS
from nebula.partie.publication import PlayerAccessDenied
from nebula.regles.orders import CRUEL_TURNS
from nebula.regles.research import CLASSES
from .lobby_records import (
    CHOICES, DELETED, PSEUDONYM_LIMIT, Entry, Game, LobbyError, State, checked_number, checked_text, pseudonym_key,
    spoken_date, start_plan,
)
from .lobby_store import AUTOMATIC_FIRST, OPEN_TO_ALL, LobbyStore


class Enrolments(LobbyStore):
    """Ce qu’un joueur voit et fait dans le hall."""

    def proposed(self) -> list[Game]:
        """Les parties ouvertes à tous : la standard, la CRUEL, puis celles qu'un administrateur a créées."""
        with self._access._transaction() as db:
            return self._games(db, f"WHERE {OPEN_TO_ALL} AND g.state = 'inscription' {AUTOMATIC_FIRST}")

    def for_player(self, account: str) -> list[tuple[Game, Optional[Entry], bool]]:
        """Parties que ce compte peut voir : les parties ouvertes à tous, ses invitations et ses inscriptions.

        Rend la partie, sa propre inscription et s'il en a été retiré. Jamais l'inscription d'un autre. Une partie
        archivée n'y est plus : ses joueurs la relisent depuis l'historique.
        """
        with self._access._transaction() as db:
            games = self._games(db, f"WHERE g.state != 'annulee' AND s.kind IS NULL AND ({OPEN_TO_ALL} "
                                    "AND g.state = 'inscription' "
                                "OR g.id IN (SELECT game FROM entry WHERE account = ?) OR g.state = 'inscription' "
                                f"AND g.id IN (SELECT game FROM invitation WHERE account = ?)) {AUTOMATIC_FIRST}",
                                (account, account))
            return [(game, next((e for e in self._entries(db, game.id) if e.account == account), None),
                     self._has(db, "removed", game.id, account)) for game in games]

    def plays(self, account: str, number: int) -> bool:
        with self._access._transaction() as db:
            return db.execute("SELECT 1 FROM entry JOIN game ON game.id = entry.game WHERE game = ? AND account = ? "
                              "AND state IN ('en_cours', 'terminee')", (number, account)).fetchone() is not None

    def enroll(self, account: str, number: int, pseudonym: str, roles: tuple[str, ...] = (),
               final_turn: Optional[int] = None,
               minimum: Optional[int] = None) -> None:
        """Inscrit le compte ou modifie son inscription. Une partie privée ne demande pas de minimum : tous ses inscrits
        commencent ensemble.

        Une partie CRUEL ne demande que le pseudonyme : tout le reste y est fixe (NBL-D468).
        """
        pseudonym = checked_text(pseudonym, PSEUDONYM_LIMIT, "pseudonyme")
        if "@" in pseudonym or pseudonym_key(pseudonym).startswith("compte-"):
            raise LobbyError("pseudonyme")  # Ni une adresse, ni un numéro de compte : l'inscription est anonyme.
        with self._access._transaction() as db:
            game = self._game(db, number)
            if not game.cruel:
                _check_wishes(roles, final_turn)
            self._check_right(db, game, account)
            if game.cruel:
                roles, final_turn, minimum = (CRUEL_ROLE,), CRUEL_TURNS, CRUEL_PLAYERS
            elif game.private:
                minimum = game.minimum
            else:
                checked_number(minimum, game.minimum, game.maximum, "minimum")
            known = self._has(db, "entry", number, account)
            if not known and game.count >= game.maximum:
                raise LobbyError("complete")
            if db.execute("SELECT 1 FROM entry WHERE game = ? AND key = ? AND account != ?",
                          (number, pseudonym_key(pseudonym), account)).fetchone() is not None:
                raise LobbyError("pseudonyme_pris")
            values = (pseudonym, pseudonym_key(pseudonym), json.dumps(roles), final_turn, minimum)
            if known:
                db.execute("UPDATE entry SET pseudonym = ?, key = ?, roles = ?, final_turn = ?, minimum = ? "
                           "WHERE game = ? AND account = ?", (*values, number, account))
                return
            db.execute("INSERT INTO entry(pseudonym, key, roles, final_turn, minimum, game, account, created) "
                       "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (*values, number, account, self._now()))
            self._name_referees(db)  # Un arbitre qui s'inscrit cède sa place.
            # Une seule confirmation par partie : s'inscrire et se retirer en boucle n'envoie rien de plus.
            if db.execute("INSERT OR IGNORE INTO greeted VALUES (?, ?)", (number, account)).rowcount:
                self._mail(db, account, f"Nebula : inscription à « {game.label} »",
                           f"Votre inscription à « {game.label} » est enregistrée. {game.cruel_words}\n\n"
                           f"{self._start_words(game)} "
                           "Vous recevrez un courriel au départ.\n\nVous pouvez la modifier ou la retirer d'ici là :"
                           f"\n\n{self._root}/")

    def _check_right(self, db, game: Game, account: str) -> None:
        """Le compte peut avoir été supprimé ou bloqué pendant que sa demande arrivait."""
        row = db.execute("SELECT address FROM member WHERE account = ?", (account,)).fetchone()
        if row is None or "@" not in row[0] or self._access._is_blocked(db, row[0]):
            raise PlayerAccessDenied()
        if game.private and not self._has(db, "invitation", game.id,
                                          account) or self._has(db, "removed", game.id, account):
            raise PlayerAccessDenied()
        if game.state is not State.OPEN:
            raise LobbyError("trop_tard")

    def _start_words(self, game: Game) -> str:
        """Quand la partie partira, dit au nouvel inscrit."""
        if game.due is not None and game.due.timestamp() <= self._now():
            return "La partie commence dès qu'assez de joueurs acceptent d'y participer."
        if game.start is not None:
            return f"{start_plan(game.start)} L'administrateur peut la lancer plus tôt."
        if game.cruel and not game.private:
            return f"La partie commence dès qu'elle réunit {CRUEL_PLAYERS} joueurs."
        if game.private:
            return "L'administrateur lancera la partie."
        if game.due is None:
            return (f"La partie commence dès qu'elle réunit {game.maximum} joueurs, ou quand l'administrateur la "
                    "lance.")
        return (f"La partie commence dès qu'elle réunit {game.maximum} joueurs, ou à partir du {spoken_date(game.due)} "
                "si assez de joueurs acceptent d'y participer.")

    def withdraw(self, account: str, number: int) -> None:
        with self._access._transaction() as db:
            if not self._has(db, "entry", number, account):
                raise PlayerAccessDenied()
            self._game(db, number, state=State.OPEN)
            db.execute("DELETE FROM entry WHERE game = ? AND account = ?", (number, account))
            self._name_referees(db)

    def delete_account(self, account: str) -> None:
        """Supprime le compte à la demande de la personne : son adresse est effacée, ses sessions et ses liens fermés.

        Refusé à un administrateur et à qui joue une partie en cours : la partie a besoin de sa place. Les parties
        terminées gardent son pseudonyme et ce qu'il y a joué, sans adresse ; plus personne ne peut se connecter à ce
        compte (NBL-D418).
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
            # Le classement garde le pseudonyme seul.
            db.execute("UPDATE result SET account = NULL WHERE account = ?", (account,))
            self._access._close(db, account)
            db.execute("DELETE FROM password WHERE account = ?", (account,))
            if db.execute("SELECT 1 FROM entry WHERE account = ?", (account,)).fetchone() is None:
                db.execute("DELETE FROM member WHERE account = ?", (account,))
            else:  # Une partie terminée garde la place : le compte reste, sans adresse.
                db.execute("UPDATE member SET address = ? WHERE account = ?", (f"{DELETED} {account}", account))


def _check_wishes(roles, final_turn) -> None:
    if type(roles) is not tuple or len(roles) != CHOICES or len(set(roles)) != CHOICES or not set(roles) <= CLASSES:
        raise LobbyError("classes")
    checked_number(final_turn, MIN_TURNS, MAX_TURNS, "tour_final")
