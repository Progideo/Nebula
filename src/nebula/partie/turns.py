"""Le déroulement d’une partie : ouvrir un tour, recevoir les ordres, clore, résoudre et publier."""

from dataclasses import replace
from datetime import datetime
from threading import Lock
from typing import Callable, Mapping, Optional

from nebula.regles.orders import Order, Profile, diplomacy_supported, is_cruel
from nebula.regles.result import DrawSource
from nebula.regles.state import Snapshot
from .deposit_review import review_deposit
from .own_fiche import OwnFiche, own_fiche, own_research
from .player_numbers import player_numbers
from .publication import GamePublication, OwnArchive, PlayerAccessDenied, PublishedReport
from .turn_account import TurnAccount, fleet_paths, turn_account, whole_facts
from .turn_closing import close_batch
from .turn_opening import check_continuity, check_opening
from .turn_records import (
    AcceptedSubmission, Authorization, AuthorizationDenied, BatchRef, ClosedBatch, Mode, OpenTurn, PlayerTurn,
    Receipt, Role, SubmissionResult, TurnFlowError, is_label, utc,
)


class GameTurns:
    """Frontière applicative de confiance pour une partie, dans un processus.

    Le transport fournit les comptes depuis des sessions authentifiées. Seuls
    submit, receipt, player_turn, report et authorize_exchange sont des opérations joueur.
    L'horloge fournie par le serveur est consultée sous verrou, jamais par le moteur.
    """

    def __init__(
        self, members: Mapping[str, str], initial_reports: tuple[PublishedReport, ...],
        *, clock: Callable[[], datetime], mode: Mode, administrators: tuple[str, ...] = (),
        referee: Optional[str] = None,
    ):
        if type(mode) is not Mode or not callable(clock):
            raise TurnFlowError("configuration_gestion_invalide")
        if type(administrators) is not tuple or any(not is_label(a) for a in administrators):
            raise TurnFlowError("administrateurs_invalides")
        if (referee is not None or mode is Mode.REFEREED) and not is_label(referee):
            raise TurnFlowError("arbitre_designe_requis")
        if mode is Mode.AUTOMATED_ONR and not administrators:
            raise TurnFlowError("administrateur_habilite_requis")
        self._members = dict(members)
        validation_accounts = (
            (referee,) if mode is Mode.REFEREED else
            administrators if mode is Mode.AUTOMATED_ONR else ()
        )
        if self._members.keys() & set(validation_accounts):
            raise TurnFlowError("compte_joueur_et_role_d_arbitrage_incompatibles")
        self._publication = GamePublication(self._members, initial_reports)
        self._players = tuple(sorted(self._members.values()))
        self._mode, self._clock = mode, clock
        self._administrators, self._referee = frozenset(administrators), referee
        self._turns: dict[int, OpenTurn] = {}
        self._lock = Lock()

    def _player(self, account: str) -> str:
        if type(account) is not str or account not in self._members:
            raise PlayerAccessDenied()
        return self._members[account]

    def _turn(self, number: int) -> OpenTurn:
        if type(number) is not int or number not in self._turns:
            raise TurnFlowError("tour_non_ouvert")
        return self._turns[number]

    def _observe_time(self, turn: OpenTurn) -> datetime:
        """À appeler sous verrou. Une échéance observée ne peut être rouverte."""
        now = utc(self._clock())
        if turn.cutoff_observed_at is None and now >= turn.deadline:
            turn.cutoff_observed_at = now
        return now

    def _may_authorize(self, actor: str, role: Optional[Role]) -> bool:
        return actor not in self._members and (
            (role is Role.ADMINISTRATOR and actor in self._administrators)
            or (role is Role.REFEREE and actor == self._referee)
        )

    def open(self, initial: Snapshot, deadline: datetime) -> None:
        """Enregistre l'instantané et l'échéance déjà décidés par l'orchestrateur."""
        deadline = utc(deadline)
        with self._lock:
            if (type(initial) is not Snapshot or type(initial.turn) is not int
                    or type(initial.final_turn) is not int or initial.final_turn < 1
                    or not is_label(initial.revision)):
                raise TurnFlowError("instantane_invalide")
            last = self._publication.report(next(iter(self._members))).knowledge
            if initial.game != last.game:
                raise TurnFlowError("instantane_d_une_autre_partie")
            existing = self._turns.get(initial.turn)
            if existing is not None:
                if (existing.initial, existing.deadline) != (initial, deadline):
                    raise TurnFlowError("tour_deja_ouvert")
                return
            if initial.turn != last.turn + 1:
                raise TurnFlowError("tour_non_suivant")
            prior = self._publication._resolved.get(last.turn)
            check_opening(initial, self._players, self._publication._published[last.turn], prior)
            self._publication._previous_names_at(initial)
            if prior is not None:
                check_continuity(initial, prior)
            self._turns[initial.turn] = OpenTurn(initial, deadline)

    def submit(self, account: str, number: int, orders: tuple[Order, ...]) -> SubmissionResult:
        """Tente d'enregistrer une révision explicite, éventuellement vide."""
        with self._lock:
            player = self._player(account)
            turn = self._turn(number)
            if turn.batch is not None:
                raise TurnFlowError("tour_gele")
            if turn.cutoff_observed_at is not None or self._observe_time(turn) >= turn.deadline:
                raise TurnFlowError("depot_tardif")
            published = self._publication.report(account, number - 1)
            me = next(p for p in turn.initial.players if p.id == player)
            review = review_deposit(orders, published, turn.initial, me)
            previous = turn.submissions.get(player)
            revision = 1 if previous is None else previous.receipt.revision + 1
            registered_at = self._observe_time(turn)
            if registered_at >= turn.deadline:
                raise TurnFlowError("depot_tardif")
            if not review.accepted:
                return SubmissionResult(review)
            receipt = Receipt(number, revision, registered_at, len(orders))
            turn.submissions[player] = AcceptedSubmission(player, receipt, orders)
            return SubmissionResult(review, receipt)

    def player_turn(self, account: str) -> Optional[PlayerTurn]:
        """Lit la fenêtre suivante et le dernier reçu propre, sans effet sur l'heure."""
        with self._lock:
            player = self._player(account)
            view = self._publication.report(account).knowledge
            number = view.turn + 1
            turn = self._turns.get(number)
            if turn is None:
                return None
            submission = turn.submissions.get(player)
            me = next(p for p in turn.initial.players if p.id == player)
            return PlayerTurn(number, turn.deadline, view, turn.initial.profile,
                              None if submission is None else submission.receipt,
                              turn.batch is not None, turn.cutoff_observed_at is not None, me.role, me.car,
                              own_research(me))

    def receipt(self, account: str, number: int) -> Optional[Receipt]:
        with self._lock:
            player = self._player(account)
            submission = self._turn(number).submissions.get(player)
            return None if submission is None else submission.receipt

    def close(self, number: int) -> ClosedBatch:
        """Gèle les révisions inscrites avant H. Un rejeu retrouve le même objet."""
        with self._lock:
            turn = self._turn(number)
            if turn.batch is None:
                now = self._observe_time(turn)
                observed = turn.cutoff_observed_at
                if observed is None:
                    raise TurnFlowError("avant_echeance")
                source = self._publication._previous_names_at(turn.initial)
                turn.batch = close_batch(turn, self._players, self._mode, max(now, observed), source)
            return turn.batch

    def authorize(self, actor: str, reference: BatchRef, reason: str) -> Authorization:
        """Inscrit l'autorisation sans exécuter le moteur ni publier."""
        with self._lock:
            if not (is_label(actor) and is_label(reason) and type(reference) is BatchRef
                    and type(reference.turn) is int):
                raise AuthorizationDenied()
            turn = self._turns.get(reference.turn)
            batch = turn.batch if turn is not None else None
            if batch is None or batch.reference != reference:
                raise AuthorizationDenied()
            role = batch.required_role
            if not self._may_authorize(actor, role):
                raise AuthorizationDenied()
            if turn.authorization is None:
                turn.authorization = Authorization(actor, role, reference, utc(self._clock()), reason)
            return turn.authorization

    def resolve(self, number: int, draw: DrawSource) -> None:
        with self._lock:
            turn = self._turn(number)
            batch = turn.batch
            if batch is None:
                raise TurnFlowError("tour_non_gele")
            if batch.required_role is not None:
                grant = turn.authorization
                if grant is None or (grant.reference, grant.role) != (batch.reference, batch.required_role):
                    raise TurnFlowError("autorisation_requise")
            self._publication._resolve(turn.initial, batch.engine_batch, draw, batch.local_order_ids)

    def publish(self, number: int) -> None:
        with self._lock:
            self._turn(number)
            self._publication.publish(number)

    def report(self, account: str, number: Optional[int] = None) -> PublishedReport:
        return self._publication.report(account, number)

    def turn_account(self, account: str, number: int) -> Optional[TurnAccount]:
        """Compte rendu détaillé d'un tour publié, pour ce seul joueur. Rien pour l'ouverture de la partie."""
        player = self._player(account)
        self._publication.report(account, number)  # Même refus qu'un rapport absent ou non publié.
        result = self._publication._published_result(number)
        if result is None:
            return None
        with self._lock:
            batch = self._turns[number].batch
        return turn_account(result, player, next((entry for entry in batch.accepted if entry.player == player), None))

    def own_archive(self, account: str) -> Optional[OwnArchive]:
        return self._publication.own_archive(account)

    def final_standings(self, account: str):
        return self._publication.final_standings(account)

    def replay(self, account: str, turn: int):
        frame = self._publication.replay(account, turn)  # Refusé à qui ne joue pas la partie, absent tant qu'elle dure.
        return None if frame is None else self._whole(frame)

    def observe(self, turn: int):
        """Tout ce que « Revoir » montre, même pendant la partie. Sans compte : le site n'y mène que l'arbitre de la partie (NBL-D499)."""
        with self._lock:
            start = self._turns[min(self._turns)].initial
        return self._whole(self._publication.observe(turn, start))

    def published(self) -> int:
        """Dernier tour publié."""
        return self._publication.latest()

    def open_deadline(self) -> Optional[datetime]:
        """Échéance du tour ouvert ; rien une fois la partie terminée."""
        with self._lock:
            return None if self._publication.standings() is not None else self._turns[max(self._turns)].deadline

    def member(self, player: str) -> str:
        """Compte d'un joueur : il sert à relire son compte rendu, et ne s'affiche jamais."""
        with self._lock:
            found = next((account for account, name in self._members.items() if name == player), None)
        if found is None:
            raise PlayerAccessDenied()
        return found

    def _whole(self, frame):
        """Ajoute à l'univers d'un tour publié ses faits, ses trajets et les ordres de tous."""
        turn, result = frame.turn, self._publication._published_result(frame.turn)
        if result is None:  # Position de départ.
            return frame
        with self._lock:
            sent = {entry.player: entry for entry in self._turns[turn].batch.accepted}
        members = {player: member for member, player in self._members.items()}
        return replace(frame, facts=whole_facts(result), paths=fleet_paths(result), orders=tuple(
            (player, turn_account(result, player, sent[player], facts=False), self._publication.report(members[player], turn - 1))
            for player, _ in frame.roles if player in sent))

    def own_fiche(self, account: str) -> Optional[OwnFiche]:
        """Ce que le joueur sait de lui-même au tour ouvert, pour sa simulation (NBL-D425)."""
        with self._lock:
            player = self._player(account)
            turn = self._turns.get(self._publication.report(account).knowledge.turn + 1)
            return None if turn is None else own_fiche(turn.initial, player)

    def is_cruel(self, account: str) -> bool:
        """Partie en mode CRUEL (NBL-D468) : tous Empereurs, vingt tours."""
        return is_cruel(self._profile(account))

    def has_diplomacy(self, account: str) -> bool:
        """Les joueurs peuvent-ils s'écrire, se montrer leur carte et déclarer des accords (NBL-D510) ?"""
        return diplomacy_supported(self._profile(account))

    def _profile(self, account: str) -> Profile:
        with self._lock:
            self._player(account)
            return self._turns[max(self._turns)].initial.profile

    def player_numbers(self, account: str) -> dict[str, int]:
        """Le numéro de tous les joueurs (NBL-D506) : l'appelant ne montre que ceux dont le compte connaît le nom."""
        return player_numbers(self._publication.report(account).knowledge.game, self._players)

    def interim_standing(self, account: str, turn: int) -> Optional[tuple[int, int]]:
        """Aux tours 10 et 15 d'une partie CRUEL : le score du premier, et la place du joueur (NBL-D471)."""
        return self._publication.interim_standing(account, turn) if self.is_cruel(account) else None

    def authorize_exchange(self, account: str, recipients: tuple[str, ...]) -> None:
        if not self.has_diplomacy(account):
            raise PlayerAccessDenied()
        self._publication.authorize_exchange(account, recipients)
