"""Adaptateur SQLite local et transactionnel de GameTurns (une partie par fichier)."""

from datetime import datetime
from hashlib import sha256
from os import link
from pathlib import Path
from secrets import token_hex
import sqlite3
from tempfile import TemporaryDirectory
from threading import RLock
from typing import Callable, Mapping, Optional, Union

from nebula.regles.orders import Order
from nebula.regles.result import DrawKey
from nebula.regles.state import Snapshot
from nebula.regles.turn_random import SEED_VERSION
from .checkpoint import VERSION, capture, restore
from .draw_plans import DRAW_VERSION, DrawPlan, PlannedDraw, RandomPlan, SeedPlan, valid_plan
from .publication import OwnArchive, PublishedReport, seed_treasure_reports
from .turn_account import TurnAccount
from .turn_records import (
    Authorization, BatchRef, ClosedBatch, Mode, PlayerTurn, Receipt, SubmissionResult, TurnFlowError, utc,
)
from .turns import GameTurns


class DurabilityError(ValueError):
    """Point de reprise absent, incohérent ou incompatible, ou écriture échouée."""


# Une seule partie entière en texte à la fois dans le processus (NBL-D434). Toujours pris avant le verrou de SQLite,
# jamais après.
_heavy = RLock()


def _digest(payload: str) -> str:
    found = sha256()
    for start in range(0, len(payload), 1 << 20):  # Par morceaux : l'état d'une longue partie dépasse cent mégaoctets (NBL-D432).
        found.update(payload[start:start + (1 << 20)].encode("utf-8"))
    return found.hexdigest()


class DurableGame:
    """Commandes internes et opérations joueur identiques à la frontière en mémoire.

    Une connexion SQLite par instance, à fermer après usage. Chaque transaction
    repart du dernier état commité, y compris entre deux connexions indépendantes.
    Les mêmes identités authentifiées que pour GameTurns viennent du transport.
    """

    def __init__(self, connection: sqlite3.Connection, clock: Callable[[], datetime]):
        self._connection, self._clock = connection, clock

    @classmethod
    def _connect(cls, path: Path, clock: Callable[[], datetime], *, read_only=False) -> "DurableGame":
        if not callable(clock):
            raise DurabilityError("horloge_requise")
        try:
            connection = sqlite3.connect(path.resolve().as_uri() + ("?mode=ro" if read_only else "?mode=rw"), uri=True,
                                         isolation_level=None, timeout=30)  # Dépôts groupés avant une clôture.
        except sqlite3.Error as exc:
            raise DurabilityError("stockage_indisponible") from exc
        try:
            if not read_only:
                connection.execute("PRAGMA synchronous=FULL")
            return cls(connection, clock)
        except sqlite3.Error as exc:
            connection.close()
            raise DurabilityError("stockage_indisponible") from exc

    @classmethod
    def create(
        cls, path: Union[Path, str], members: Mapping[str, str],
        initial_reports: tuple[PublishedReport, ...], *, clock: Callable[[], datetime],
        mode: Mode, administrators: tuple[str, ...] = (), referee: Optional[str] = None,
        first_turn: Optional[tuple[Snapshot, datetime]] = None,
    ) -> "DurableGame":
        """Enregistre les premiers rapports et, le cas échéant, la fenêtre suivante ensemble."""
        if first_turn is not None:
            initial_reports = seed_treasure_reports(first_turn[0], initial_reports)
        app = GameTurns(members, initial_reports, clock=clock, mode=mode,
                        administrators=administrators, referee=referee)
        if first_turn is not None:
            app.open(*first_turn)
        payload = cls._payload(app, {}, clock)
        installed = Path(path)
        cls._install_checkpoint(installed, payload, clock)
        return cls.reopen(installed, clock=clock)

    @classmethod
    def _install_checkpoint(cls, path: Path, payload: str, clock: Callable[[], datetime]) -> None:
        try:
            # Créer sur le même volume, à l'abri d'un dossier privé. Le chemin
            # final n'apparaît qu'après la clôture du premier commit SQLite.
            with TemporaryDirectory(dir=path.parent, prefix=".nebula-amorce-") as private:
                staged = Path(private) / "checkpoint.sqlite"
                staged.touch(mode=0o600, exist_ok=False)
                with cls._connect(staged, clock) as game, game._connection:
                    game._connection.execute("BEGIN IMMEDIATE")
                    game._connection.execute("""
                        CREATE TABLE nebula_checkpoint (
                            id INTEGER PRIMARY KEY CHECK (id = 1),
                            version INTEGER NOT NULL,
                            payload TEXT NOT NULL,
                            digest TEXT NOT NULL
                        )
                    """)
                    game._connection.execute("INSERT INTO nebula_checkpoint VALUES (1, ?, ?, ?)",
                                             (VERSION, payload, _digest(payload)))
                link(staged, path)
        except FileExistsError as exc:
            raise DurabilityError("stockage_existant") from exc
        except OSError as exc:
            raise DurabilityError("stockage_indisponible") from exc
        except sqlite3.Error as exc:
            raise DurabilityError("ecriture_impossible") from exc
        # Toutes les connexions suivantes et leurs journaux utilisent le nom final.

    def backup_to(self, path: Union[Path, str]) -> None:
        """Copie interne du dernier état officiel commité, vers un fichier neuf."""
        with _heavy:
            _, _, payload = self._read()
            self._install_checkpoint(Path(path), payload, self._clock)

    @classmethod
    def restore_copy(cls, backup: Union[Path, str], destination: Union[Path, str], *,
                     clock: Callable[[], datetime]) -> None:
        """Valide et restaure localement une copie sans modifier la source ni écraser une partie."""
        with cls._connect(Path(backup), clock, read_only=True) as source:
            _, _, payload = source._read()
        cls._install_checkpoint(Path(destination), payload, clock)

    @classmethod
    def reopen(cls, path: Union[Path, str], *, clock: Callable[[], datetime]) -> "DurableGame":
        game = cls._connect(Path(path), clock)
        try:
            game._state()
        except BaseException:
            game.close_connection()
            raise
        return game

    def __enter__(self) -> "DurableGame":
        return self

    def __exit__(self, *exc):
        self.close_connection()

    def close_connection(self) -> None:
        self._connection.close()

    @staticmethod
    def _restore(payload: str, clock: Callable[[], datetime]):
        try:
            return restore(payload, clock)
        except (ValueError, TypeError, OverflowError, RecursionError) as exc:
            raise DurabilityError("etat_corrompu") from exc

    @classmethod
    def _payload(cls, app: GameTurns, plans: dict[int, RandomPlan], clock: Callable[[], datetime],
                 known: Optional[str] = None) -> str:
        """`known` : empreinte de l'état relu, pour ne pas revérifier un état inchangé."""
        try:
            payload = capture(app, plans)
        except (ValueError, TypeError, OverflowError, RecursionError) as exc:
            raise DurabilityError("etat_invalide") from exc
        if known is None or _digest(payload) != known:
            cls._restore(payload, clock)  # Ne jamais commiter un état non restaurable.
        return payload

    def _read(self):
        """(partie, plans, texte entier). Préférer `_state`, qui ne retient pas le texte."""
        return self._fetch()[:3]

    def _state(self):
        """(partie, plans, empreinte enregistrée)."""
        with _heavy:
            app, plans, _, digest = self._fetch()
            return app, plans, digest

    def _fetch(self):
        try:
            row = self._connection.execute(
                "SELECT version, payload, digest FROM nebula_checkpoint WHERE id = 1"
            ).fetchone()
        except sqlite3.Error as exc:
            raise DurabilityError("etat_corrompu") from exc
        if row is None:
            raise DurabilityError("etat_corrompu")
        version, payload, digest = row
        if type(version) is not int or version != VERSION:
            raise DurabilityError("version_etat_incompatible")
        if type(payload) is not str or _digest(payload) != digest:
            raise DurabilityError("etat_corrompu")
        app, plans = self._restore(payload, self._clock)
        return app, plans, payload, digest

    def mark(self) -> str:
        """Empreinte enregistrée du dernier état commité, sans le relire."""
        try:
            return self._connection.execute("SELECT digest FROM nebula_checkpoint WHERE id = 1").fetchone()[0]
        except (sqlite3.Error, TypeError) as exc:
            raise DurabilityError("etat_corrompu") from exc

    def _write_row(self, payload: str) -> None:
        self._connection.execute(
            "UPDATE nebula_checkpoint SET payload = ?, digest = ? WHERE id = 1",
            (payload, _digest(payload)),
        )

    def _apply(self, command):
        try:
            with _heavy, self._connection:
                self._connection.execute("BEGIN IMMEDIATE")
                app, plans, known = self._state()
                response = command(app, plans)
                payload = self._payload(app, plans, self._clock, known)
                if _digest(payload) != known:
                    self._write_row(payload)
        except sqlite3.Error as exc:
            raise DurabilityError("ecriture_impossible") from exc
        return response  # Un reçu n'est retourné qu'après le commit.

    def open(self, initial: Snapshot, deadline: datetime) -> None:
        self._apply(lambda app, plans: app.open(initial, deadline))

    def open_future(self, initial: Snapshot, deadline: datetime) -> bool:
        """Ouverture interne non rétroactive, répétable sous le verrou du checkpoint."""
        if type(initial) is not Snapshot:
            raise TurnFlowError("instantane_invalide")
        deadline = utc(deadline)

        def command(app, _plans):
            existing = initial.turn in app._turns
            if not existing and deadline <= utc(self._clock()):
                raise TurnFlowError("echeance_suivante_expiree")
            app.open(initial, deadline)
            return not existing

        return self._apply(command)

    def submit(self, account: str, number: int, orders: tuple[Order, ...]) -> SubmissionResult:
        def command(app, plans):
            try:
                return app.submit(account, number, orders)
            except TurnFlowError as exc:
                if exc.args != ("depot_tardif",):
                    raise
                # Un refus peut avoir mémorisé le premier franchissement de H.
                # Faire commiter cet effet avant de retourner le refus au client.
                return exc

        response = self._apply(command)
        if isinstance(response, TurnFlowError):
            raise response
        return response

    def player_turn(self, account: str) -> Optional[PlayerTurn]:
        app, _, _ = self._state()
        return app.player_turn(account)

    def receipt(self, account: str, number: int) -> Optional[Receipt]:
        app, _, _ = self._state()
        return app.receipt(account, number)

    def cut(self, number: int) -> None:
        """Avance l'échéance d'un tour ouvert à maintenant (NBL-D408). Les dépôts reçus restent ; sans effet sur un tour échu."""
        def command(app, _plans):
            turn, now = app._turn(number), utc(self._clock())
            if turn.batch is not None or turn.cutoff_observed_at is not None or now >= turn.deadline:
                return
            if any(entry.receipt.registered_at >= now for entry in turn.submissions.values()):
                raise TurnFlowError("horloge_en_recul")
            turn.deadline = turn.cutoff_observed_at = now

        self._apply(command)

    def close(self, number: int) -> ClosedBatch:
        return self._apply(lambda app, plans: app.close(number))

    def authorize(self, actor: str, reference: BatchRef, reason: str) -> Authorization:
        return self._apply(lambda app, plans: app.authorize(actor, reference, reason))

    def prepare_draws(self, number: int, entries: Mapping[DrawKey, tuple[int, int]]) -> None:
        """Fixe et commite le plan (clé → (borne, valeur)) sans aucun calcul moteur."""
        def command(app, plans):
            batch = app._turn(number).batch
            if batch is None:
                raise TurnFlowError("tour_non_gele")
            try:
                draws = tuple(PlannedDraw(key, *values) for key, values in sorted(entries.items()))
            except (AttributeError, TypeError, ValueError) as exc:
                raise DurabilityError("plan_de_tirages_invalide") from exc
            plan = DrawPlan(batch.reference, DRAW_VERSION, draws)
            if not valid_plan(plan, batch.reference):
                raise DurabilityError("plan_de_tirages_invalide")
            if number in plans and plans[number] != plan:
                raise DurabilityError("plan_de_tirages_deja_fixe")
            plans[number] = plan

        self._apply(command)

    def prepare_seed(self, number: int, seed: str) -> None:
        """Fixe une graine pour le lot exact, avant le premier calcul."""
        def command(app, plans):
            batch = app._turn(number).batch
            if batch is None:
                raise TurnFlowError("tour_non_gele")
            plan = SeedPlan(batch.reference, SEED_VERSION, seed)
            if not valid_plan(plan, batch.reference):
                raise DurabilityError("graine_tirage_invalide")
            if number in plans and plans[number] != plan:
                raise DurabilityError("plan_de_tirages_deja_fixe")
            plans[number] = plan

        self._apply(command)

    def ensure_random_plan(self, number: int) -> None:
        """Fixe un aléa privé si nécessaire, sans remplacer un plan déjà commité."""
        def command(app, plans):
            turn = app._turn(number)
            batch = turn.batch
            if batch is None:
                raise TurnFlowError("tour_non_gele")
            if number not in plans:
                grant = turn.authorization
                if batch.required_role is not None and (grant is None or
                        (grant.reference, grant.role) != (batch.reference, batch.required_role)):
                    raise TurnFlowError("autorisation_requise")
                plan = SeedPlan(batch.reference, SEED_VERSION, token_hex(32))
                if not valid_plan(plan, batch.reference):
                    raise DurabilityError("graine_de_tirages_invalide")
                plans[number] = plan

        self._apply(command)

    def resolve(self, number: int) -> None:
        def command(app, plans):
            app._turn(number)  # Même validation d'identité que le service en mémoire.
            if number not in plans:
                raise DurabilityError("plan_de_tirages_requis")
            app.resolve(number, plans[number].draw)

        self._apply(command)

    def publish(self, number: int) -> None:
        self._apply(lambda app, plans: app.publish(number))

    def report(self, account: str, number: Optional[int] = None) -> PublishedReport:
        app, _, _ = self._state()
        return app.report(account, number)

    def turn_account(self, account: str, number: int) -> Optional[TurnAccount]:
        app, _, _ = self._state()
        return app.turn_account(account, number)

    def own_archive(self, account: str) -> Optional[OwnArchive]:
        app, _, _ = self._state()
        return app.own_archive(account)

    def final_standings(self, account: str):
        app, _, _ = self._state()
        return app.final_standings(account)

    def own_fiche(self, account: str):
        app, _, _ = self._state()
        return app.own_fiche(account)

    def replay(self, account: str, turn: int):
        app, _, _ = self._state()
        return app.replay(account, turn)

    def is_cruel(self, account: str) -> bool:
        app, _, _ = self._state()
        return app.is_cruel(account)

    def has_diplomacy(self, account: str) -> bool:
        app, _, _ = self._state()
        return app.has_diplomacy(account)

    def player_numbers(self, account: str) -> dict[str, int]:
        app, _, _ = self._state()
        return app.player_numbers(account)

    def interim_standing(self, account: str, turn: int):
        app, _, _ = self._state()
        return app.interim_standing(account, turn)

    def authorize_exchange(self, account: str, recipients: tuple[str, ...]) -> None:
        app, _, _ = self._state()
        app.authorize_exchange(account, recipients)
