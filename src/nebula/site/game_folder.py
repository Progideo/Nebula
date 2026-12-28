"""Le dossier d’une partie : le créer, faire avancer ses tours, servir ses écrans et envoyer ses courriels."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic
from typing import Callable, Optional

from nebula.comptes.access import AccessStore
from nebula.comptes.access_web import with_access
from nebula.comptes.courier import MailServerDown, deliver_mail, queue_notices
from nebula.creation.first_turn import provision_pilot
from nebula.creation.launch import Seat, prepare_start
from nebula.ecrans.web import create_app
from nebula.ia.seats import play_virtual_seats
from nebula.partie.annexes import Annexes
from nebula.partie.durable import DurableGame
from nebula.partie.durable_conversations import DurableConversations
from nebula.partie.durable_drafts import DurableDraftStore
from nebula.partie.notices import NoticeLedger, early_reminder
from nebula.partie.runner import ScheduledOpening, run_scheduled_cycle
from nebula.partie.turn_records import utc
from nebula.regles.orders import game_profile
from .arbiter_web import ArbiterPages
from .game_source import GameSource


_LOG = logging.getLogger("nebula")
_GAME, _NOTICES, _ACCESS = "partie.sqlite3", "avis.sqlite3", "comptes.sqlite3"
_DRAFTS, _TALKS, _SETTINGS = "brouillons.sqlite3", "conversations.sqlite3", "reglages.json"
_ANNEXES = "carnets.sqlite3"  # Créé à l'ouverture du site : une partie installée avant lui n'en a pas encore.
_BASES = (_GAME, _NOTICES, _ACCESS, _DRAFTS, _TALKS, _ANNEXES)
MAIL_EVERY, TURN_EVERY, RETRY_EVERY = 5, 60, 300  # Secondes. Relire une longue partie prend du temps ; un lien de connexion est attendu.


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class Settings:
    name: str
    base_url: str
    turn_hours: int

    @classmethod
    def read(cls, folder: Path) -> "Settings":
        return cls(**json.loads((folder / _SETTINGS).read_text("utf-8")))

    @property
    def secure(self) -> bool:
        return self.base_url.startswith("https://")


# --------------------------------------------------------------------------------------------- création


def read_players(path: Path) -> tuple[dict, ...]:
    """Liste JSON d'objets : `courriel`, `pseudonyme`, `classe` et, au choix, `tour_final` (souhait du joueur)."""
    rows = json.loads(path.read_text("utf-8"))
    if type(rows) is not list or not all(
            type(row) is dict and {"courriel", "pseudonyme", "classe"} <= row.keys()
            and row.keys() <= {"courriel", "pseudonyme", "classe", "tour_final"} for row in rows):
        raise ValueError("liste_de_joueurs_invalide")
    return tuple(rows)


def write_game(folder: Path, settings: Settings, seats: tuple[Seat, ...], first_deadline: datetime, *,
               worlds: Optional[int] = None, clock: Callable[[], datetime] = _now, seed: Optional[int] = None,
               thing: bool = True, cruel: bool = False, diplomacy: Optional[bool] = None) -> None:
    """Écrit les fichiers de jeu dans un dossier existant, sans compte ni courriel."""
    start, treasures = prepare_start(settings.name, seats, worlds=worlds, seed=seed, thing=thing, cruel=cruel)
    with provision_pilot(folder / _GAME, start, game_profile(cruel=cruel, diplomacy=diplomacy), first_deadline, "tour-1",
                         clock=clock, treasure_setup=treasures) as game:
        play_virtual_seats(game)
    NoticeLedger(folder / _NOTICES).__exit__()
    DurableDraftStore.create(folder / _DRAFTS)
    DurableConversations.create(folder / _TALKS, GameSource(folder / _GAME, clock), clock)
    (folder / _SETTINGS).write_text(json.dumps(vars(settings), ensure_ascii=False), "utf-8")


def create_game(folder: Path, settings: Settings, players: tuple[dict, ...], first_deadline: datetime, *,
                worlds: Optional[int] = None, clock: Callable[[], datetime] = _now, seed: Optional[int] = None,
                thing: bool = True, cruel: bool = False, diplomacy: Optional[bool] = None) -> None:
    """Crée tout le dossier, ou rien. Les courriels d'accueil attendent dans la file."""
    folder = Path(folder).resolve()
    if type(settings.turn_hours) is not int or settings.turn_hours < 1 or utc(first_deadline) <= clock():
        raise ValueError("calendrier_invalide")
    if folder.exists():
        raise ValueError("dossier_existant")
    with TemporaryDirectory(dir=folder.parent, prefix=".nebula-creation-") as private:
        staged = Path(private) / "partie"
        staged.mkdir(mode=0o700)
        access = AccessStore.create(staged / _ACCESS, clock=clock)
        # Contrôle de l'adresse publique : invalide, elle est refusée avant la création.
        with_access(None, access, settings.base_url, secure=settings.secure)
        seats = tuple(Seat(access.invite(row["courriel"]), row["pseudonyme"], row["classe"], row.get("tour_final", 20))
                      for row in players)
        write_game(staged, settings, seats, first_deadline, worlds=worlds, clock=clock, seed=seed, thing=thing, cruel=cruel,
                   diplomacy=diplomacy)
        limit = utc(first_deadline).strftime("%d/%m/%Y à %H h %M (UTC)")
        for seat in seats:
            access.queue_mail(seat.account, "Nebula : la partie commence",
                              f"Bonjour,\n\nVotre partie de Nebula est ouverte. Vous pouvez donner vos premiers ordres "
                              f"jusqu'au {limit}.\n\n{access.way_in(seat.account, settings.base_url)}\n")
        staged.rename(folder)


# --------------------------------------------------------------------------------------------- marche


def _next_deadline(previous: datetime, hours: int, now: datetime) -> datetime:
    """Échéance suivante au même rythme. Après une panne, chacun garde au moins la moitié d'un tour pour jouer."""
    step = timedelta(hours=hours)
    late = now + step / 2 - previous
    return previous + step * max(1, -(-late // step))


def advance(folder: Path, *, clock: Callable[[], datetime] = _now, access: Optional[AccessStore] = None,
            title: str = "Nebula") -> int:
    """Clôt, résout, publie et ouvre ce qui est dû, puis met les avis en file. Rend le nombre d'avis ajoutés.

    `access` : les comptes du site qui porte la partie ; sinon ceux du dossier.
    """
    settings = Settings.read(folder)
    with DurableGame.reopen(folder / _GAME, clock=clock) as game, NoticeLedger(folder / _NOTICES) as ledger:
        app, _, _ = game._state()
        number = max(app._turns)
        opening = ScheduledOpening(_next_deadline(app._turns[number].deadline, settings.turn_hours, clock()),
                                   f"tour-{number + 1}")
        early = early_reminder(settings.turn_hours)
        run_scheduled_cycle(game, ledger, number, opening, early=early)
        play_virtual_seats(game)
        if access is None:
            access = AccessStore.reopen(folder / _ACCESS, clock=clock)
        return queue_notices(game, ledger, access, settings.base_url, title=title, early=early)


def game_app(folder: Path, *, clock: Callable[[], datetime] = _now, home: Optional[str] = None, source: Optional[GameSource] = None):
    """Les écrans d'une partie, sans la connexion : l'appelant fournit un `REMOTE_USER` vérifié."""
    source = GameSource(folder / _GAME, clock) if source is None else source
    return create_app(source, DurableDraftStore.reopen(folder / _DRAFTS), DurableConversations.reopen(folder / _TALKS, source, clock),
                      Annexes.open(folder / _ANNEXES, clock=clock), clock=clock, home=home)


def arbiter_app(source: GameSource, folder: Path, home: str, manage: str, tell, *, clock: Callable[[], datetime] = _now):
    """Les écrans de l'arbitre. L'appelant a vérifié que `REMOTE_USER` arbitre cette partie (NBL-D499). `tell(comptes, texte)` envoie les courriels."""
    return ArbiterPages(source, Annexes.open(folder / _ANNEXES, clock=clock), home, manage, tell)


def letters_to_referee(folder: Path, clock: Callable[[], datetime]) -> int:
    """Messages des joueurs que l'arbitre n'a pas encore lus."""
    return Annexes.open(folder / _ANNEXES, clock=clock).letters_to_referee()


def with_health(app):
    def answer(environ, start_response):
        if environ.get("PATH_INFO") == "/sante":
            start_response("200 OK", [("Content-Type", "text/plain; charset=utf-8"), ("Content-Length", "2")])
            return [b"ok"]
        return app(environ, start_response)

    return answer


def build_site(folder: Path, *, clock: Callable[[], datetime] = _now, mail: bool = True):
    """`mail` : l'envoi des courriels est réglé. Sinon la page de connexion le dit, au lieu de promettre un lien."""
    settings = Settings.read(folder)
    return with_health(with_access(game_app(folder, clock=clock), AccessStore.reopen(folder / _ACCESS, clock=clock),
                                   settings.base_url, secure=settings.secure, mail=mail))


def run_clock(folder: Path, send, stop: Event, *, clock: Callable[[], datetime] = _now,
              mail_every: float = MAIL_EVERY, turn_every: float = TURN_EVERY,
              step: Optional[Callable[[], object]] = None) -> None:
    """`step` remplace l'avancement de la partie du dossier. Boucle de fond. Une erreur est journalisée puis réessayée : ni la partie ni le site ne s'arrêtent."""
    turn_due = mail_due = monotonic()
    while not stop.is_set():
        try:
            if monotonic() >= turn_due:
                turn_due = monotonic() + turn_every
                if step is None:
                    advance(folder, clock=clock)
                else:
                    step()
        except Exception:
            _LOG.exception("tour : nouvel essai dans %s s", turn_every)
        try:
            if send is not None and monotonic() >= mail_due:
                deliver_mail(AccessStore.reopen(folder / _ACCESS, clock=clock), send)
        except MailServerDown as error:  # Serveur en panne ou mot de passe faux : insister ferait bloquer la boîte.
            mail_due = monotonic() + RETRY_EVERY
            _LOG.error("envoi des courriels impossible (%s), nouvel essai dans %s s", error, RETRY_EVERY)
        except Exception:
            _LOG.exception("courriels : nouvel essai dans %s s", mail_every)
        stop.wait(mail_every)


# --------------------------------------------------------------------------------------------- exploitation


def status(folder: Path, *, clock: Callable[[], datetime] = _now) -> str:
    with DurableGame.reopen(folder / _GAME, clock=clock) as game:
        app, _, _ = game._state()
        number = max(app._turns)
        done = app._publication._progress(number)[1]
        count = sum(game.receipt(account, number) is not None for account in app._members)
        deadline = utc(app._turns[number].deadline).isoformat(timespec="minutes")
    return f"tour={number} {'termine' if done else f'cloture={deadline} depots={count}/{len(app._members)}'}"


def entry_link(folder: Path, pseudonym: str, *, clock: Callable[[], datetime] = _now) -> str:
    """Lien de connexion remis par l'exploitant, si un courriel n'arrive pas. Il vaut celui que le joueur recevrait."""
    with DurableGame.reopen(folder / _GAME, clock=clock) as game:
        accounts = {player: account for account, player in game._state()[0]._members.items()}
    if pseudonym not in accounts:
        raise ValueError("pseudonyme_inconnu")
    token = AccessStore.reopen(folder / _ACCESS, clock=clock).operator_link(accounts[pseudonym])
    return f"{Settings.read(folder).base_url.rstrip('/')}/entrer?jeton={token}"
