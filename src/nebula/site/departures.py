"""Le départ des parties : figer les inscrits, donner les classes et les places, puis suivre les tours."""

from datetime import datetime
from fractions import Fraction
from itertools import count
from random import SystemRandom
from typing import Optional

from nebula.creation.launch import CRUEL_ROLE, MIN_PLAYERS, Seat
from nebula.partie.publication import PlayerAccessDenied
from nebula.regles.orders import CRUEL_TURNS
from nebula.regles.research import CLASSES
from .lobby_records import Entry, Game, LobbyError, State, pseudonym_key, spoken_date
from .lobby_store import LobbyStore
from .role_draw import assign_roles, participants


class Departures(LobbyStore):
    """`freeze_due`, `freeze_cruel` ou `launch` fige une partie ; l’horloge du site crée ses fichiers, puis appelle
    `started`."""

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
                           f"La partie privée « {game.label} » commence. Vous étiez invité, "
                           f"mais pas inscrit.\n\n{self._root}/")

    def freeze_due(self) -> Optional[int]:
        """Fige la partie publique si elle est pleine ou si son délai est passé et que ses joueurs en acceptent la
        taille.

        Les joueurs écartés par leur minimum passent dans la partie suivante, ouverte dans la même transaction.
        """
        with self._access._transaction() as db:
            self._ensure_open(db)
            game, = self._games(db, "WHERE g.private = 0 AND g.state = 'inscription'")
            late = self._now() >= game.due.timestamp()
            if game.count < game.maximum and not late:
                return None
            entries = self._entries(db, game.id)
            kept = participants([entry.minimum for entry in entries], game.minimum, game.maximum)
            chosen = {entries[rank].account for rank in kept}
            if not chosen:
                if entries and db.execute("UPDATE game SET warned = 1 WHERE id = ? AND warned = 0",
                                          (game.id,)).rowcount:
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
                db.execute("UPDATE entry SET game = ? WHERE game = ? AND account = ?",
                           (following, game.id, entry.account))
                why = (f"avec {len(chosen)} joueurs, moins que votre minimum de {entry.minimum}"
                       if entry.minimum > len(chosen) else "au complet, avant votre tour")
                self._mail(db, entry.account, "Nebula : inscription reportée à la partie suivante",
                           f"La partie « {game.label} » commence {why}. Vous êtes inscrit d'office à la suivante, "
                           f"avec les mêmes choix.\n\nPour les modifier ou vous retirer :\n\n{self._root}/")
            return game.id

    def freeze_cruel(self) -> Optional[int]:
        """Fige la partie CRUEL dès qu'elle a ses huit joueurs. La suivante ouvre dans la même transaction (NBL-D472).
        """
        with self._access._transaction() as db:
            self._ensure_open(db)
            game, = self._games(db, "WHERE g.private = 2 AND g.state = 'inscription'")
            if game.count < game.maximum:
                return None
            self._freeze(db, game, self._entries(db, game.id))
            self._ensure_open(db)
            return game.id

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

        Sous sept inscrits, un absent tient chaque classe restante ; en CRUEL, un absent tient chaque place vide sur
        huit : aucun compte ne lui correspond, il ne joue jamais.
        """
        with self._access._transaction() as db:
            game = self._game(db, number, state=State.LAUNCHING)
            entries = self._entries(db, number)
        seats = [Seat(e.account, e.pseudonym, e.role, e.final_turn) for e in entries]
        if len(seats) < game.places:
            taken = {pseudonym_key(e.pseudonym) for e in entries}
            # Un absent ne pèse pas : son vœu est la moyenne des inscrits, arrondie comme la création arrondira celle de
            # toutes les places. Les deux tombent alors sur le même tour (NBL-D512).
            final = round(Fraction(sum(e.final_turn for e in entries), len(entries)))
            names = (name for rank in count(1) if pseudonym_key(name := f"Absent {rank}") not in taken)
            empty = game.places - len(entries)
            seats += ([Seat(f"absent-{rank}", next(names), CRUEL_ROLE, CRUEL_TURNS) for rank in range(1, empty + 1)]
                      if game.cruel else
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
            sooner = (" L’administrateur peut clore un tour plus tôt : envoyez vos ordres sans attendre."
                      if game.forced else "")
            for entry in self._entries(db, number):
                why = (f"L'administrateur a décidé de la lancer maintenant, avec moins de joueurs que votre minimum "
                       f"de {entry.minimum}. "
                       if game.forced and not game.private and not game.cruel and entry.minimum > game.count else "")
                self._mail(db, entry.account, f"Nebula : « {game.label} » commence",
                           f"La partie « {game.label} » commence avec {players}. {why}Vous pouvez donner vos premiers "
                           f"ordres jusqu'au {spoken_date(deadline)}."
                           f"{sooner}\n\n{self._root}/partie/{number}/")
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
            if not db.execute("UPDATE game SET warned = 2 WHERE id = ? AND state = 'lancement' AND warned != 2",
                              (number,)).rowcount:
                return
            for account, in db.execute("SELECT account FROM administrator").fetchall():
                self._mail(db, account, f"Nebula, administration : « {game.label} » ne démarre pas",
                           f"La création de la partie « {game.label} » a échoué. Le site réessaie toutes les cinq "
                           f"minutes ; la cause est dans le journal du service.\n\n{self._root}/admin")

    def alert(self, number: int, key: str, subject: str, text: str) -> bool:
        """Prévient les administrateurs d'une panne, une seule fois par partie et par `key` (NBL-D417). 0 : le site
        entier."""
        with self._access._transaction() as db:
            if not db.execute("INSERT OR IGNORE INTO alert VALUES (?, ?)", (number, key)).rowcount:
                return False
            for account, in db.execute("SELECT account FROM administrator").fetchall():
                self._mail(db, account, f"Nebula, administration : {subject}", f"{text}\n\n{self._root}/admin")
            return True

    def turn_stalled(self, number: int, turn: int) -> bool:
        """Le calcul d'un tour a échoué : les administrateurs le savent dès le premier échec. Le site réessaie de
        lui-même."""
        with self._access._transaction() as db:
            label = self._game(db, number).label
        return self.alert(number, f"tour:{turn}", f"le tour {turn} de « {label} » ne passe pas",
                          f"Le passage du tour {turn} de la partie « {label} » a échoué, ou sa suite n'a pas pu être "
                          "enregistrée. La partie n'avance plus tant que la panne dure. Le site réessaie chaque "
                          "minute ; la cause est dans le journal du service. Vous ne recevrez pas d'autre courriel "
                          "pour ce tour.")

    def progressed(self, number: int, turn: int, deadline: datetime, ended: bool) -> None:
        with self._access._transaction() as db:
            db.execute("UPDATE game SET turn = ?, deadline = ?, state = ? WHERE id = ? AND state = 'en_cours'",
                       (turn, deadline.timestamp(), (State.ENDED if ended else State.RUNNING).value, number))
