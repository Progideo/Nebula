"""Site à inscriptions : plusieurs parties, une seule base de comptes, une seule adresse (NBL-D404).

    DOSSIER/site.json            adresse publique
    DOSSIER/comptes.sqlite3      comptes, inscriptions, réglages et courriels en attente
    DOSSIER/parties/N/           les fichiers de la partie N, comme pour une partie seule

Une partie figée (`State.LAUNCHING`) dont le dossier existe déjà est une partie créée juste avant un arrêt. Personne n'y a
encore eu accès : elle est refaite, pour que son premier tour soit entier.
"""

from datetime import datetime, timedelta, timezone
from functools import partial
import json
import logging
from pathlib import Path
from shutil import rmtree
from tempfile import TemporaryDirectory
from threading import Event, Lock
from typing import Callable, Optional
from urllib.parse import urlsplit

from nebula.comptes.access import CONFIRM, PER_SITE, RECOVER, AccessStore, canonical_address
from nebula.comptes.access_web import with_access
from nebula.ia.seats import is_virtual
from nebula.partie.durable import DurableGame
from nebula.partie.notices import LAST_REMINDER, early_reminder
from nebula.partie.turn_records import Receipt, utc
from nebula.tutoriel.web import Tutorial
from .backups import COPY_EVERY, back_up, copy_base, daily_copy
from .game_folder import (
    _ACCESS, _GAME, RETRY_EVERY, Settings, _now, advance, arbiter_app, game_app, letters_to_referee, run_clock,
    with_health, write_game,
)
from .game_source import GameSource
from .lobby import Lobby
from .lobby_frame import openings
from .lobby_records import ERASED, Game, State
from .lobby_web import LobbyPages

_LOG = logging.getLogger("nebula")
_SITE, _GAMES = "site.json", "parties"
_EXTERNAL = "copie-externe"  # Témoin écrit par le script du serveur : heure du dernier envoi réussi hors du serveur.
EXTERNAL_LATE = timedelta(days=2)
LAUNCH_EVERY = 10  # Secondes : une partie pleine ou lancée à la main commence aussitôt.


def is_site(folder: Path) -> bool:
    return (Path(folder) / _SITE).is_file()


class Site:
    def __init__(self, folder: Path, *, clock: Callable[[], datetime] = _now):
        self.folder, self._clock = Path(folder).resolve(), clock
        self.base_url = json.loads((self.folder / _SITE).read_text("utf-8"))["base_url"].rstrip("/")
        self.access = AccessStore.reopen(self.folder / _ACCESS, clock=clock)
        self.lobby = Lobby(self.access, self.base_url)
        self._sources, self._apps, self._arbiters, self._lock = {}, {}, {}, Lock()
        self._files = Lock()  # Une copie en cours et l'effacement d'une partie s'attendent.
        self._retry = {}  # Départ manqué : heure du prochain essai.
        self._wake = {}  # Partie en cours : prochaine heure où elle a quelque chose à faire.
        self._results_retry = {}  # Partie terminée dont le classement n'a pas pu être gardé : prochain essai.

    @classmethod
    def create(cls, folder: Path, base_url: str, administrator: str, *,
               clock: Callable[[], datetime] = _now) -> "Site":
        """Crée tout le dossier, ou rien, avec une première partie publique ouverte."""
        folder = Path(folder).resolve()
        if folder.exists():
            raise ValueError("dossier_existant")
        with TemporaryDirectory(dir=folder.parent, prefix=".nebula-creation-") as private:
            staged = Path(private) / "site"
            staged.mkdir(mode=0o700)
            (staged / _GAMES).mkdir(mode=0o700)
            access = AccessStore.create(staged / _ACCESS, clock=clock)
            with_access(None, access, base_url, secure=base_url.startswith("https://"))  # Refuse une adresse invalide.
            Lobby.create(access, base_url, administrator)
            (staged / _SITE).write_text(json.dumps({"base_url": base_url}), "utf-8")
            staged.rename(folder)
        return cls(folder, clock=clock)

    def game_folder(self, number: int) -> Path:
        return self.folder / _GAMES / str(number)

    # ------------------------------------------------------------------------------------------- horloge

    def launch(self) -> list[int]:
        """Fige les parties dont l'heure est venue, puis crée les parties figées. Rend les parties commencées."""
        self._sweep()
        self.lobby.freeze_due()
        self.lobby.freeze_cruel()
        self.lobby.freeze_created()
        started = []
        for game in self.lobby.games():
            if game.state is not State.LAUNCHING or self._retry.get(game.id, self._clock()) > self._clock():
                continue
            try:
                self._build(game)
                self.lobby.started(game.id, self._progress(game.id)[1])
                started.append(game.id)
            except Exception:
                self._retry[game.id] = self._clock() + timedelta(seconds=RETRY_EVERY)
                self.lobby.stalled(game.id)
                _LOG.exception("partie %s : départ impossible, nouvel essai dans %s s", game.id, RETRY_EVERY)
        return started

    def _forget(self, number: int) -> None:
        """Libère la mémoire d'une partie rangée ou supprimée. Une partie archivée se recharge si un joueur la relit."""
        with self._lock:
            for kept in (self._sources, self._apps, self._arbiters):
                kept.pop(number, None)

    def _sweep(self) -> None:
        """Efface les fichiers des parties supprimées (NBL-D428). Un échec est repris au passage suivant."""
        gone = [game.id for game in self.lobby.games() if game.shelved == ERASED and self.game_folder(game.id).exists()]
        if not gone or not self._files.acquire(blocking=False):  # Une copie est en cours : au prochain passage.
            return
        try:
            for number in gone:
                self._forget(number)
                try:
                    rmtree(self.game_folder(number))
                    _LOG.info("partie %s : fichiers effacés", number)
                except OSError:
                    _LOG.exception("partie %s : fichiers non effacés, nouvel essai au prochain passage", number)
        finally:
            self._files.release()

    def _build(self, game: Game) -> None:
        folder = self.game_folder(game.id)
        if folder.exists():
            rmtree(folder)
        seats = self.lobby.seats(game.id)
        settings = Settings(game.label, f"{self.base_url}/partie/{game.id}/", 24 * game.turn_days)
        with TemporaryDirectory(dir=self.folder, prefix=".nebula-creation-") as private:
            staged = Path(private) / "partie"
            staged.mkdir(mode=0o700)
            write_game(staged, settings, seats, self._clock() + timedelta(days=game.turn_days),
                       worlds=game.worlds * len(seats), clock=self._clock, thing=game.thing, cruel=game.cruel,
                       diplomacy=game.diplomacy)
            staged.rename(folder)

    def _progress(self, number: int) -> tuple[int, datetime, bool]:
        """Tour en cours, son échéance, et si la partie est terminée."""
        with DurableGame.reopen(self.game_folder(number) / _GAME, clock=self._clock) as game:
            app, _, _ = game._state()
            turn = max(app._turns)
            state = app._turns[turn]
            return (turn, utc(state.deadline),
                    app._publication._progress(turn)[1] and state.initial.turn == state.initial.final_turn)

    def submissions(self, number: int) -> tuple[int, dict[str, Receipt]]:
        """Tour ouvert d'une partie, et l'accusé de chaque compte qui a déjà envoyé ses ordres. Aucun ordre n'en sort."""
        with DurableGame.reopen(self.game_folder(number) / _GAME, clock=self._clock) as game:
            app, _, _ = game._state()
        turn = max(app._turns)
        sent = app._turns[turn].submissions
        return turn, {account: sent[player].receipt for account, player in app._members.items() if player in sent}

    def advance(self) -> None:
        """Fait avancer chaque partie en cours. Une partie en panne n'arrête pas les autres."""
        for game in self.lobby.games():
            asked = game.closing is not None and game.closing == game.turn
            if game.state is not State.RUNNING or not asked and self._wake.get(game.id, self._clock()) > self._clock():
                continue
            try:
                if asked:
                    with DurableGame.reopen(self.game_folder(game.id) / _GAME, clock=self._clock) as opened:
                        opened.cut(game.closing)
                advance(self.game_folder(game.id), clock=self._clock, access=self.access,
                        title=f"Nebula, {self.lobby.game_name(game.id)}")
                turn, deadline, ended = self._progress(game.id)
                self.lobby.progressed(game.id, turn, deadline, ended)
                # Entre deux heures utiles, ne pas relire la partie : clôture et rappels sont les seules.
                early = early_reminder(24 * game.turn_days)
                self._wake[game.id] = min((moment for moment in (deadline - early, deadline - LAST_REMINDER)
                                           if moment > self._clock()), default=deadline)
            except Exception:
                _LOG.exception("partie %s : nouvel essai au prochain passage", game.id)
                try:  # Une panne de tour ne reste pas dans le seul journal (NBL-D417).
                    self.lobby.turn_stalled(game.id, game.turn)
                except Exception:
                    _LOG.exception("partie %s : alerte impossible", game.id)
        self.record_results()

    def record_results(self) -> None:
        """Garde le classement de chaque partie terminée qui ne l'a pas encore (NBL-D419). Une panne n'arrête pas les autres."""
        for number in self.lobby.unrecorded():
            if self._results_retry.get(number, self._clock()) > self._clock():
                continue
            try:
                with DurableGame.reopen(self.game_folder(number) / _GAME, clock=self._clock) as game:
                    app, _, _ = game._state()
                standings = app._publication.standings()
                if standings is not None:
                    self.lobby.record_results(number, standings, {
                        player: account for account, player in app._members.items() if not is_virtual(account)})
            except Exception:
                self._results_retry[number] = self._clock() + timedelta(hours=1)
                _LOG.exception("partie %s : classement final non gardé, nouvel essai dans une heure", number)

    # ---------------------------------------------------------------------------------------------- site

    def _source(self, number: int) -> GameSource:
        """À appeler sous verrou. Une seule lecture de la partie pour ses joueurs et son arbitre : elle pèse lourd en mémoire."""
        if number not in self._sources:
            self._sources[number] = GameSource(self.game_folder(number) / _GAME, self._clock,
                                               lambda: self.lobby.referee(number) is not None,
                                               partial(self.lobby.game_name, number))
        return self._sources[number]

    def _game_app(self, number: int, home: str):
        with self._lock:
            if number not in self._apps:
                self._apps[number] = game_app(self.game_folder(number), clock=self._clock, home=home, source=self._source(number))
            return self._apps[number]

    def _arbiter_app(self, number: int, home: str):
        with self._lock:
            if number not in self._arbiters:
                self._arbiters[number] = arbiter_app(self._source(number), self.game_folder(number), home,
                                                     f"{home}/admin/partie?id={number}",
                                                     partial(self.lobby.tell_players, number), clock=self._clock)
            return self._arbiters[number]

    def app(self, *, mail: bool = True):
        home = urlsplit(self.base_url).path
        tutorial = Tutorial(self.folder / "tutoriels", GameSource, self._clock, home)
        pages = LobbyPages(self.lobby, home, submissions=self.submissions, forget=self._forget,
                           letters=lambda number: letters_to_referee(self.game_folder(number), self._clock))

        def answer(environ, start_response):
            # /partie/N/… pour ses joueurs, /arbitre/N/… pour son seul arbitre ; le droit se vérifie à chaque demande.
            _, kind, number, *path = (*environ.get("PATH_INFO", "").split("/", 3), "", "")[:4]
            if kind == "tutoriel":
                return tutorial(environ, start_response)
            allowed, screens = {"partie": (self.lobby.plays, self._game_app), "arbitre": (self.lobby.arbitrates, self._arbiter_app)}.get(kind, (None, None))
            if (allowed is not None and environ["PATH_INFO"].count("/") >= 3 and number.isascii() and number.isdecimal()
                    and len(number) < 10 and str(int(number)) == number and allowed(environ["REMOTE_USER"], int(number))):
                inside = {**environ, "SCRIPT_NAME": f"{home}/{kind}/{number}", "PATH_INFO": f"/{path[0]}"}
                return screens(int(number), home)(inside, start_response)
            return pages(environ, start_response)

        return with_health(with_access(
            answer, self.access, self.base_url, secure=self.base_url.startswith("https://"), mail=mail, signup=True,
            intro=lambda: openings(self.lobby.proposed()), full=self._mail_full))

    def _mail_full(self, kind: str) -> None:
        """Prévient les administrateurs, une fois par jour, qu'un plafond de courriels est atteint (NBL-D424)."""
        what, effect = {
            CONFIRM: ("créations de compte", "Personne ne peut plus créer de compte pour l'instant ; les joueurs inscrits se connectent "
                                             "normalement, et vos invitations partent toujours."),
            RECOVER: ("mots de passe oubliés", "Qui a oublié son mot de passe doit attendre ; les autres joueurs se connectent normalement.")}[kind]
        self.lobby.alert(0, f"plafond:{kind}:{self._clock():%Y-%m-%d}", f"plafond de courriels atteint, {what}",
                         f"Le site a envoyé {PER_SITE[kind]} courriels de ce type en 24 heures ({what}), son maximum. {effect} Si vous "
                         "n'attendiez pas autant de monde, quelqu'un saisit sans doute des adresses en boucle.")

    # -------------------------------------------------------------------------------------- exploitation

    def status(self) -> str:
        return "\n".join(f"partie={g.id} {'cruel' if g.cruel else 'privee' if g.private else 'publique'} {g.state.value} joueurs={g.count}"
                         + (f" ia={g.virtual}" if g.virtual else "")
                         + (f" tour={g.turn} cloture={g.deadline.isoformat(timespec='minutes')}" if g.turn else "")
                         for g in self.lobby.games())

    def entry_link(self, address: str) -> str:
        """Lien de connexion remis par l'exploitant ; crée le compte au besoin."""
        if self.access.is_blocked(address):
            raise ValueError("adresse_bloquee")
        token = self.access.operator_link(self.access.invite(canonical_address(address)))
        return f"{self.base_url}/entrer?jeton={token}"

    def back_up(self, destination: Path) -> None:
        """Copie, service en marche. Les comptes d'abord : seules les parties qu'ils disent commencées sont copiées ensuite."""
        destination = Path(destination).resolve()
        with self._files, TemporaryDirectory(dir=destination.parent, prefix=".nebula-copie-") as private:
            staged = Path(private) / "site"
            (staged / _GAMES).mkdir(mode=0o700, parents=True)
            staged.chmod(0o700)
            copy_base(self.folder / _ACCESS, staged / _ACCESS)
            (staged / _SITE).write_bytes((self.folder / _SITE).read_bytes())
            for game in Site(staged, clock=self._clock).lobby.games():
                if game.state in (State.RUNNING, State.ENDED):
                    back_up(self.game_folder(game.id), staged / _GAMES / str(game.id))
            if destination.exists():
                raise ValueError("dossier_existant")
            staged.rename(destination)


    def daily_copy(self, keep: int) -> Optional[Path]:
        """Copie du jour, si elle manque (NBL-D417). Un échec prévient les administrateurs une fois par jour, puis remonte."""
        try:
            return daily_copy(self.folder, keep, self.back_up, clock=self._clock)
        except Exception:
            day = self._clock().strftime("%Y-%m-%d")
            self.lobby.alert(0, f"copie:{day}", "la sauvegarde du jour a échoué",
                             f"La copie automatique du {day} n'a pas pu être faite. Les parties continuent, mais sans copie récente. "
                             "La cause est dans le journal du service ; le site réessaie chaque heure.")
            raise

    def external_copy(self) -> bool:
        """Prévient les administrateurs, une fois par jour, si aucune copie n'a quitté le serveur depuis deux jours (NBL-D422).

        Sans témoin, le serveur n'envoie pas de copie ailleurs : rien à surveiller. Rend vrai si l'envoi est en retard ou son état illisible.
        """
        witness, now = self.folder.parent / _EXTERNAL, utc(self._clock())
        try:
            last = datetime.strptime(witness.read_text("ascii").strip(), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            if last > now + timedelta(hours=1):
                raise ValueError("temoin_dans_le_futur")
        except FileNotFoundError:
            return False
        except (OSError, ValueError) as error:  # Illisible, il ne prouve ni un envoi ni un retard : le dire tel quel.
            _LOG.warning("témoin de la copie externe illisible : %s", error)
            subject, text = "l'état des copies externes est illisible", (
                f"Le fichier « {_EXTERNAL} », où le serveur note l'heure de son dernier envoi de sauvegarde, ne se lit pas ou porte une heure "
                "impossible. Le site ne sait donc plus si les copies partent du serveur. À vérifier sur le serveur : ce fichier, ses droits de "
                "lecture et le journal du script d'envoi. Vous recevrez ce courriel chaque jour tant que l'état reste illisible.")
        else:
            if now - last <= EXTERNAL_LATE:
                return False
            _LOG.warning("aucune copie externe depuis le %s", last.isoformat())
            subject, text = "aucune copie n'est partie du serveur depuis deux jours", (
                f"Le dernier envoi réussi d'une sauvegarde hors du serveur date du {last:%d/%m/%Y} à {last:%H:%M} (UTC). Les parties continuent, "
                "mais une perte du serveur ferait perdre ce qui a été joué depuis. La cause est dans le journal du script d'envoi, sur le "
                "serveur. Vous recevrez ce courriel chaque jour tant qu'aucun envoi ne réussit.")
        self.lobby.alert(0, f"externe:{now:%Y-%m-%d}", subject, text)
        return True

    def watch_copies(self, keep: int) -> None:
        """Passage de la boucle des copies : une copie du jour qui échoue n'empêche pas de surveiller les envois."""
        try:
            self.external_copy()
        finally:
            self.daily_copy(keep)


def open_site(folder: Path, send, stop: Event, keep: int = 0):
    """L'application et ses boucles : les départs et les courriels n'attendent pas le calcul d'un long tour, ni une copie."""
    site = Site(folder)
    tasks = [
        lambda: run_clock(folder, None, stop, step=site.advance),
        lambda: run_clock(folder, send, stop, step=site.launch, turn_every=LAUNCH_EVERY)]
    if keep:
        tasks.append(lambda: run_clock(folder, None, stop, step=lambda: site.watch_copies(keep),
                                       turn_every=COPY_EVERY))
    return site.app(mail=send is not None), tasks
