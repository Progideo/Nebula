"""Service d'une partie : un dossier de fichiers, le site, l'horloge des tours et l'envoi des courriels (NBL-D345).

    python3 -m nebula.service creer DOSSIER --joueurs joueurs.json --adresse https://exemple.org --premier-tour 2027-01-10T20:00:00+00:00
    python3 -m nebula.service servir DOSSIER [--port 8000]
    python3 -m nebula.service etat DOSSIER
    python3 -m nebula.service lien DOSSIER PSEUDONYME
    python3 -m nebula.service sauver DOSSIER COPIE
    python3 -m nebula.service ouvrir DOSSIER --adresse https://exemple.org --administrateur courriel@exemple.org
    python3 -m nebula.service administrateur DOSSIER courriel@exemple.org

`ouvrir` crée un site à inscriptions, qui porte plusieurs parties (`nebula.site`, NBL-D404). `servir`, `etat`, `lien` (avec
une adresse de courriel) et `sauver` reconnaissent ce dossier. `administrateur` débloque une adresse
et la rend administratrice (NBL-D407). Les autres commandes portent sur une partie seule.

Le service écoute en HTTP simple, derrière un serveur frontal qui porte le certificat. Sans réglages SMTP, aucun
courriel ne part : tous attendent dans la file.
"""

from argparse import ArgumentParser
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
import logging
import os
from pathlib import Path
from re import fullmatch
from shutil import rmtree
from signal import SIGTERM, signal
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Event, Lock, Thread
from time import monotonic
from typing import Callable, Mapping, Optional

from ._access_web import with_access
from .access import AccessStore
from .annexes import Annexes
from .coloniser import COMPLETE_PROFILE, CRUEL_PROFILE
from .courier import MailServerDown, SmtpSettings, deliver_mail, queue_notices, smtp_sender
from .durable import DurabilityError, DurableGame
from .durable_conversations import DurableConversations
from .durable_drafts import DurableDraftStore
from .launch import Seat, prepare_start
from .local_pilot import provision_pilot
from .nbt import MAX_BYTES
from .notices import NoticeLedger, early_reminder
from .runner import ScheduledOpening, run_scheduled_cycle
from .turns import _utc
from .web import create_app

_LOG = logging.getLogger("nebula")
_GAME, _NOTICES, _ACCESS = "partie.sqlite3", "avis.sqlite3", "comptes.sqlite3"
_DRAFTS, _TALKS, _SETTINGS = "brouillons.sqlite3", "conversations.sqlite3", "reglages.json"
_ANNEXES = "carnets.sqlite3"  # Créé à l'ouverture du site : une partie installée avant lui n'en a pas encore.
_BASES = (_GAME, _NOTICES, _ACCESS, _DRAFTS, _TALKS, _ANNEXES)
COPY_EVERY, COPIES, _COPIES = 3600, 7, "sauvegardes"  # Une copie par jour, essayée chaque heure ; les sept dernières restent.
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


class GameSource:
    """La partie vue par le site, depuis plusieurs fils d'exécution.

    Une page lit la partie plusieurs fois et chaque relecture du fichier refait tout son contrôle. Les lectures
    partagent donc l'état déjà contrôlé tant que l'empreinte enregistrée n'a pas changé. Un dépôt relit toujours le
    fichier, dans sa transaction.

    L'empreinte est rangée après tout l'état : la lire parcourt le fichier, et une page la demandait des dizaines de fois
    (NBL-D431). Une connexion gardée ouverte demande donc d'abord à SQLite si une autre a écrit depuis.
    """

    def __init__(self, path: Path, clock: Callable[[], datetime]):
        self._path, self._clock = path, clock
        self._lock, self._mark, self._app = Lock(), None, None
        self._watch, self._file, self._seen = None, None, None

    def _version(self) -> tuple:
        """Change dès qu'une autre connexion a écrit dans le fichier, ou que le fichier a été remplacé."""
        try:
            found = self._path.stat()
            if self._watch is None or self._file != (found.st_dev, found.st_ino):
                if self._watch is not None:
                    self._watch.close()
                    self._watch = None
                self._watch = sqlite3.connect(self._path.resolve().as_uri() + "?mode=rw", uri=True, isolation_level=None,
                                              timeout=30, check_same_thread=False)  # Toujours sous le verrou.
                self._file = found.st_dev, found.st_ino
            return self._file, self._watch.execute("PRAGMA data_version").fetchone()[0]
        except (OSError, sqlite3.Error) as error:
            raise DurabilityError("stockage_indisponible") from error

    def _current(self):
        with self._lock:
            version = self._version()  # Avant la lecture : une écriture entre les deux fera relire, jamais manquer.
            if version != self._seen:
                with DurableGame._connect(self._path, self._clock) as game:
                    if game.mark() != self._mark:
                        self._app, _, self._mark = game._state()
                self._seen = version
            return self._app

    def __del__(self):
        if getattr(self, "_watch", None) is not None:
            self._watch.close()

    def report(self, account, turn=None):
        return self._current().report(account, turn)

    def player_turn(self, account):
        return self._current().player_turn(account)

    def receipt(self, account, number):
        return self._current().receipt(account, number)

    def turn_account(self, account, number):
        return self._current().turn_account(account, number)

    def own_archive(self, account):
        return self._current().own_archive(account)

    def final_standings(self, account):
        return self._current().final_standings(account)

    def own_fiche(self, account):
        return self._current().own_fiche(account)

    def replay(self, account, turn):
        return self._current().replay(account, turn)

    def observe(self, turn):
        return self._current().observe(turn)

    def published(self):
        return self._current().published()

    def open_deadline(self):
        return self._current().open_deadline()

    def member(self, player):
        return self._current().member(player)

    def is_cruel(self, account):
        return self._current().is_cruel(account)

    def interim_standing(self, account, turn):
        return self._current().interim_standing(account, turn)

    def authorize_exchange(self, account, recipients):
        self._current().authorize_exchange(account, recipients)

    def submit(self, account, number, orders):
        with DurableGame._connect(self._path, self._clock) as game:
            return game.submit(account, number, orders)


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
               thing: bool = True, cruel: bool = False) -> None:
    """Écrit les fichiers de jeu dans un dossier existant, sans compte ni courriel."""
    start, treasures = prepare_start(settings.name, seats, worlds=worlds, seed=seed, thing=thing, cruel=cruel)
    provision_pilot(folder / _GAME, start, CRUEL_PROFILE if cruel else COMPLETE_PROFILE, first_deadline, "tour-1", clock=clock,
                    treasure_setup=treasures).close_connection()
    NoticeLedger(folder / _NOTICES).__exit__()
    DurableDraftStore.create(folder / _DRAFTS)
    DurableConversations.create(folder / _TALKS, GameSource(folder / _GAME, clock), clock)
    (folder / _SETTINGS).write_text(json.dumps(vars(settings), ensure_ascii=False), "utf-8")


def create_game(folder: Path, settings: Settings, players: tuple[dict, ...], first_deadline: datetime, *,
                worlds: Optional[int] = None, clock: Callable[[], datetime] = _now, seed: Optional[int] = None,
                thing: bool = True, cruel: bool = False) -> None:
    """Crée tout le dossier, ou rien. Les courriels d'accueil attendent dans la file."""
    folder = Path(folder).resolve()
    if type(settings.turn_hours) is not int or settings.turn_hours < 1 or _utc(first_deadline) <= clock():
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
        write_game(staged, settings, seats, first_deadline, worlds=worlds, clock=clock, seed=seed, thing=thing, cruel=cruel)
        limit = _utc(first_deadline).strftime("%d/%m/%Y à %H h %M (UTC)")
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
        if access is None:
            access = AccessStore.reopen(folder / _ACCESS, clock=clock)
        return queue_notices(game, ledger, access, settings.base_url, title=title, early=early)


def game_app(folder: Path, *, clock: Callable[[], datetime] = _now, home: Optional[str] = None, source: Optional[GameSource] = None):
    """Les écrans d'une partie, sans la connexion : l'appelant fournit un `REMOTE_USER` vérifié."""
    source = GameSource(folder / _GAME, clock) if source is None else source
    return create_app(source, drafts=DurableDraftStore.reopen(folder / _DRAFTS), clock=clock, enable_submissions=True,
                      enable_diplomacy=True, enable_archive=True,
                      conversation_store=DurableConversations.reopen(folder / _TALKS, source, clock),
                      annexes=Annexes.open(folder / _ANNEXES, clock=clock), home=home)


def arbiter_app(source: GameSource, folder: Path, label: str, home: str, manage: str, tell, *, clock: Callable[[], datetime] = _now):
    """Les écrans de l'arbitre. L'appelant a vérifié que `REMOTE_USER` arbitre cette partie (NBL-D499). `tell(comptes, texte)` envoie les courriels."""
    from ._arbiter_web import ArbiterPages
    return ArbiterPages(source, Annexes.open(folder / _ANNEXES, clock=clock), label, home, manage, tell)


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


def serve(folder: Path, host: str, port: int, environ: Mapping[str, str]) -> None:
    from waitress import serve as listen  # Dépendance du conteneur seulement.

    from .site import is_site, open_site
    send = smtp_sender(SmtpSettings.from_environment(environ)) if environ.get("NEBULA_SMTP_HOTE") else None
    if send is None:
        _LOG.warning("aucun réglage SMTP : les courriels attendent dans la file")
    try:
        keep = int(environ.get("NEBULA_SAUVEGARDES", COPIES))
    except ValueError as error:
        raise ValueError("nombre_de_copies_invalide") from error
    if keep < 0:
        raise ValueError("nombre_de_copies_invalide")
    if not keep:
        _LOG.warning("NEBULA_SAUVEGARDES=0 : aucune copie automatique")
    stop = Event()
    if is_site(folder):
        app, tasks = open_site(folder, send, stop, keep)
    else:
        app, tasks = build_site(folder, mail=send is not None), [lambda: run_clock(folder, send, stop)]
        if keep:
            tasks.append(lambda: run_clock(folder, None, stop, step=lambda: daily_copy(folder, keep), turn_every=COPY_EVERY))
    # Premier processus du conteneur : sans cela, l'ordre d'arrêt serait ignoré jusqu'à l'arrêt forcé.
    signal(SIGTERM, lambda *_: sys.exit(0))
    workers = [Thread(target=task, daemon=True) for task in tasks]
    for worker in workers:
        worker.start()
    try:
        # Waitress efface sinon `X-Forwarded-For`, et tous les visiteurs partageraient la limite d'un seul (NBL-D418).
        listen(app, host=host, port=port, threads=8, ident=None, max_request_body_size=MAX_BYTES + 4096,
               clear_untrusted_proxy_headers=False)
    finally:
        stop.set()
        for worker in workers:
            worker.join(60)


# --------------------------------------------------------------------------------------------- exploitation


def status(folder: Path, *, clock: Callable[[], datetime] = _now) -> str:
    with DurableGame.reopen(folder / _GAME, clock=clock) as game:
        app, _, _ = game._state()
        number = max(app._turns)
        done = app._publication._progress(number)[1]
        count = sum(game.receipt(account, number) is not None for account in app._members)
        deadline = _utc(app._turns[number].deadline).isoformat(timespec="minutes")
    return f"tour={number} {'termine' if done else f'cloture={deadline} depots={count}/{len(app._members)}'}"


def entry_link(folder: Path, pseudonym: str, *, clock: Callable[[], datetime] = _now) -> str:
    """Lien de connexion remis par l'exploitant, si un courriel n'arrive pas. Il vaut celui que le joueur recevrait."""
    with DurableGame.reopen(folder / _GAME, clock=clock) as game:
        accounts = {player: account for account, player in game._state()[0]._members.items()}
    if pseudonym not in accounts:
        raise ValueError("pseudonyme_inconnu")
    token = AccessStore.reopen(folder / _ACCESS, clock=clock).operator_link(accounts[pseudonym])
    return f"{Settings.read(folder).base_url.rstrip('/')}/entrer?jeton={token}"


def copy_base(origin: Path, target: Path) -> None:
    target.touch(mode=0o600)
    with closing(sqlite3.connect(origin.resolve().as_uri() + "?mode=ro", uri=True)) as source, \
            closing(sqlite3.connect(target)) as copy:
        source.backup(copy)


def back_up(folder: Path, destination: Path) -> None:
    """Copie cohérente de chaque base, service en marche. Le dossier obtenu se sert tel quel."""
    destination = Path(destination).resolve()
    with TemporaryDirectory(dir=destination.parent, prefix=".nebula-copie-") as private:
        staged = Path(private) / "partie"
        staged.mkdir(mode=0o700)
        for name in _BASES:
            # Pas de comptes dans une partie portée par un site ; pas de carnet avant la première ouverture.
            if name in (_ACCESS, _ANNEXES) and not (folder / name).exists():
                continue
            copy_base(folder / name, staged / name)
        (staged / _SETTINGS).write_bytes((folder / _SETTINGS).read_bytes())
        if destination.exists():
            raise ValueError("dossier_existant")
        staged.rename(destination)


def daily_copy(folder: Path, keep: int, copy: Optional[Callable[[Path], None]] = None, *,
               clock: Callable[[], datetime] = _now) -> Optional[Path]:
    """Copie du jour dans `sauvegardes/`, à côté du dossier servi, puis retrait des plus anciennes (NBL-D417).

    Rend la copie faite, ou rien si celle du jour existe déjà. Le jour est celui de l'horloge, en UTC. Seules les copies
    que cette fonction nomme sont comptées et retirées. `copy` : la copie d'un site ; sinon celle d'une partie seule.
    """
    folder = Path(folder).resolve()
    if type(keep) is not int or keep < 1:
        raise ValueError("nombre_de_copies_invalide")
    shelf, prefix = folder.parent / _COPIES, f"{folder.name}-"
    shelf.mkdir(mode=0o700, exist_ok=True)
    for left in shelf.glob(".nebula-copie-*"):  # Reste d'une copie interrompue par un arrêt.
        rmtree(left, ignore_errors=True)
    target = shelf / f"{prefix}{_utc(clock()).strftime('%Y-%m-%d')}"
    if target.exists():
        return None
    (copy or (lambda destination: back_up(folder, destination)))(target)
    # La copie qui vient d'être faite reste toujours, même si l'horloge a reculé et que d'autres portent une date plus tardive.
    others = sorted(path for path in shelf.iterdir() if path != target and path.is_dir() and not path.is_symlink()
                    and path.name.startswith(prefix) and fullmatch(r"\d{4}-\d{2}-\d{2}", path.name[len(prefix):]))
    for old in others[:max(0, len(others) - keep + 1)]:
        rmtree(old)
    _LOG.info("copie du jour faite, %s gardée(s)", min(keep, len(others) + 1))
    return target


def main(argv=None) -> int:
    from .site import Site, is_site  # `site` s'appuie sur ce module.

    parser = ArgumentParser(prog="nebula.service", description="Héberger une partie de Nebula")
    commands = parser.add_subparsers(dest="command", required=True)
    parsers = {name: commands.add_parser(name) for name in ("creer", "ouvrir", "servir", "etat", "lien", "sauver", "administrateur")}
    for sub in parsers.values():
        sub.add_argument("dossier", type=Path)
    parsers["creer"].add_argument("--joueurs", type=Path, required=True)
    parsers["creer"].add_argument("--adresse", required=True)
    parsers["creer"].add_argument("--premier-tour", type=datetime.fromisoformat, required=True)
    parsers["creer"].add_argument("--heures-par-tour", type=int, default=72)
    parsers["creer"].add_argument("--nom", default="nebula")
    parsers["creer"].add_argument("--mondes", type=int, help="21 par joueur si absent")
    parsers["creer"].add_argument("--sans-la-chose", action="store_true", help="retirer ce trésor, présent sinon")
    parsers["creer"].add_argument("--cruel", action="store_true", help="mode CRUEL : huit Empereurs, vingt tours, sans diplomatie")
    parsers["ouvrir"].add_argument("--adresse", required=True)
    parsers["ouvrir"].add_argument("--administrateur", required=True, help="adresse de courriel")
    parsers["servir"].add_argument("--ecoute", default="127.0.0.1")
    parsers["servir"].add_argument("--port", type=int, default=8000)
    parsers["lien"].add_argument("pseudonyme", help="adresse de courriel pour un site à inscriptions")
    parsers["administrateur"].add_argument("courriel")
    parsers["sauver"].add_argument("copie", type=Path)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        if args.command == "creer":
            create_game(args.dossier, Settings(args.nom, args.adresse, args.heures_par_tour),
                        read_players(args.joueurs), args.premier_tour, worlds=args.mondes, thing=not args.sans_la_chose,
                        cruel=args.cruel)
            print(status(args.dossier))
        elif args.command == "ouvrir":
            Site.create(args.dossier, args.adresse, args.administrateur)
            print(Site(args.dossier).status())
        elif args.command == "servir":
            serve(args.dossier, args.ecoute, args.port, os.environ)
        elif is_site(args.dossier):
            site = Site(args.dossier)
            if args.command == "sauver":
                site.back_up(args.copie)
            elif args.command == "administrateur":
                site.lobby.restore_administrator(args.courriel)
            else:
                print(site.status() if args.command == "etat" else site.entry_link(args.pseudonyme))
        elif args.command == "administrateur":
            raise ValueError("site_a_inscriptions_requis")
        elif args.command == "etat":
            print(status(args.dossier))
        elif args.command == "lien":
            print(entry_link(args.dossier, args.pseudonyme))
        else:
            back_up(args.dossier, args.copie)
    except (ValueError, OSError, RuntimeError) as error:
        print(f"Nebula : {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
