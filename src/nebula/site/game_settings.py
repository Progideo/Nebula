"""Réglages généraux du site, et préparation d’une partie avant son départ."""

from typing import Optional

from nebula.comptes.access import INVITE, _mark, canonical_address
from nebula.creation.launch import MAX_WORLDS_PER_PLAYER, MIN_WORLDS_PER_PLAYER, WORLDS_PER_PLAYER
from nebula.partie.publication import PlayerAccessDenied
from .lobby_records import (
    LABEL_LIMIT, MAX_DELAY_DAYS, MAX_TURN_DAYS, Game, LobbyError, Rules, State, check_sizes, checked_number,
    checked_text,
)
from .lobby_store import LobbyStore


class GameSettings(LobbyStore):
    """Ce qu’un administrateur règle tant qu’une partie n’a pas commencé."""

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

    def roster(self, number: int):
        """Pour l'administrateur : la partie, ses inscrits, les invités sans réponse et les retirés, avec leurs
        adresses."""
        with self._access._transaction() as db:
            game, entries = self._game(db, number), self._entries(db, number)
            address = dict(db.execute("SELECT account, address FROM member").fetchall())
            invited, removed = ([(a, address[a]) for a,
                                 in db.execute(f"SELECT account FROM {table} WHERE game = ?", (number,))]
                                for table in ("invitation", "removed"))
        known = {entry.account for entry in entries}
        return (game, [(entry, address[entry.account]) for entry in entries],
                sorted((row for row in invited if row[0] not in known), key=lambda row: row[1]),
                sorted(removed, key=lambda row: row[1]))

    def configure(self, rules: Rules) -> None:
        """Vaut pour la partie publique ouverte et les suivantes. Une partie commencée garde ses réglages."""
        checked_number(rules.turn_days, 1, MAX_TURN_DAYS, "duree_du_tour")
        checked_number(rules.delay_days, 1, MAX_DELAY_DAYS, "delai")
        check_sizes(rules.minimum, rules.maximum)
        with self._access._transaction() as db:
            db.execute("UPDATE rules SET turn_days = ?, delay_days = ?, minimum = ?, maximum = ?",
                       (rules.turn_days, rules.delay_days, rules.minimum, rules.maximum))
            # Un délai prolongé donne droit à un nouvel avis quand il passera.
            db.execute("UPDATE game SET warned = 0 WHERE private = 0 AND state = 'inscription' AND opened > ?",
                       (self._now() - 86400 * rules.delay_days,))

    def create_private(self, label: str, turn_days: int, minimum: int, maximum: int,
                       worlds: int = WORLDS_PER_PLAYER, *, thing: bool = True, diplomacy: bool = True,
                       creator: Optional[str] = None) -> int:
        """`creator` : l'administrateur qui la crée en est l'arbitre, sauf s'il s'y inscrit ou en choisit un autre."""
        label = checked_text(label, LABEL_LIMIT, "nom")
        checked_number(turn_days, 1, MAX_TURN_DAYS, "duree_du_tour")
        check_sizes(minimum, maximum)
        checked_number(worlds, MIN_WORLDS_PER_PLAYER, MAX_WORLDS_PER_PLAYER, "mondes")
        with self._access._transaction() as db:
            number = db.execute("INSERT INTO game(label, private, state, opened, turn_days, minimum, maximum, worlds) "
                                "VALUES (?, 1, 'inscription', ?, ?, ?, ?, ?)",
                                (label, self._now(), turn_days, minimum, maximum, worlds)).lastrowid
            self._set_thing(db, number, thing)
            self._set_diplomacy(db, self._game(db, number), diplomacy)
            if creator is not None:
                db.execute("INSERT INTO referee VALUES (?, ?)", (number, creator))
            self._name_referees(db)
            return number

    def choose_thing(self, number: int, present: bool) -> None:
        """L'administrateur garde ou retire la Chose, jusqu'au départ de la partie, publique ou privée."""
        with self._access._transaction() as db:
            self._game(db, number, state=State.OPEN)
            self._set_thing(db, number, present)

    def choose_diplomacy(self, number: int, allowed: bool) -> None:
        """L'administrateur ouvre ou ferme la diplomatie, jusqu'au départ de la partie, CRUEL comprise (NBL-D510)."""
        with self._access._transaction() as db:
            self._set_diplomacy(db, self._game(db, number, state=State.OPEN), allowed)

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
                               f"{game.maximum} joueurs, {game.turn_days} jour{'s' if game.turn_days > 1 else ''} par "
                               f"tour.\n\n{self._access._way_in(db, account, self._root, new=new)}")
        return invited

    def remove(self, number: int, account: str) -> None:
        """Retire un inscrit ou un invité. Il ne peut plus s'inscrire à cette partie, sauf `readmit` ou nouvelle
        invitation."""
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.OPEN)
            gone = [db.execute(f"DELETE FROM {table} WHERE game = ? AND account = ?", (number, account)).rowcount
                    for table in ("entry", "invitation")]
            if not any(gone):
                raise PlayerAccessDenied()
            db.execute("INSERT OR IGNORE INTO removed VALUES (?, ?)", (number, account))
            self._mail(db, account, f"Nebula : retrait de « {game.label} »",
                       f"L'administrateur vous a retiré de « {game.label} ». Vous n'y êtes plus "
                       f"inscrit.\n\n{self._root}/")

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
