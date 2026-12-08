"""Recette manuelle de Nebula sur une partie temporaire et des rôles fictifs."""

from argparse import ArgumentParser
from contextlib import ExitStack, contextmanager
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from queue import Empty, Queue
from re import fullmatch
from selectors import DefaultSelector, EVENT_READ
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from typing import Optional
from urllib.parse import unquote, urlsplit
from wsgiref.simple_server import WSGIRequestHandler, make_server

from nebula.coloniser import (
    COMPLETION_PROFILE, MP_CONTENTION_PROFILE, MP_LOAD_REPORT_PROFILE, PROBE_CAPTURE_PILOT_PROFILE, TRADE_PILOT_PROFILE,
    TREASURE_BLACK_HOLE_PROFILE, TREASURE_WEB_PROFILE, Profile, treasure_web_supported,
)
from nebula.drafts import DraftStorageError
from nebula.durable import DurableGame
from nebula.durable_drafts import DurableDraftStore
from nebula.enrollment import DurableEnrollment, EnrollmentConfig
from nebula.local_pilot import open_next, provision_pilot
from nebula.preparation import DurablePreparation
from nebula.runner import run_due
from nebula.start_setup import Resources, StartSettings
from nebula.treasure_plan import load_treasure_plan
from nebula.treasure_setup import TreasureSetup, TreasureSetupError
from nebula.turns import Mode
from nebula.web import create_app


HOST = "127.0.0.1"
ROLES = {
    "joueur-a": ("recette-compte-a", "/inscription"),
    "joueur-b": ("recette-compte-b", "/inscription"),
    "admin": ("recette-compte-admin", "/preparation"),
    "arbitre": ("recette-compte-arbitre", "/preparation"),
}
_DEADLINE = datetime(2099, 1, 1, 12, tzinfo=timezone.utc)
_DELAY = timedelta(days=7)
_CREATION = frozenset(("/preparation", "/inscription"))
_PROFILES = {
    "v1": COMPLETION_PROFILE, "v6": TRADE_PILOT_PROFILE, "v7": PROBE_CAPTURE_PILOT_PROFILE,
    "tresors": TREASURE_WEB_PROFILE,
    "tresors-trou-noir": TREASURE_BLACK_HOLE_PROFILE,
    "chargements-mp-concurrents": MP_CONTENTION_PROFILE,
    "rapport-chargements-mp": MP_LOAD_REPORT_PROFILE,
}


class Session:
    """Sources fictives partagées. Une seule boucle utilise la connexion SQLite."""

    def __init__(self, root: Path, profile: Profile = COMPLETION_PROFILE, *,
                 treasure_setup: Optional[TreasureSetup] = None):
        if (treasure_web_supported(profile) != (treasure_setup is not None)
                or treasure_setup is not None and type(treasure_setup) is not TreasureSetup):
            raise TreasureSetupError("plan_tresors_incompatible")
        self._treasure_setup = treasure_setup
        game = "nebula-recette-multirole"
        config = EnrollmentConfig(game, "classique-2002/1.0", Mode.REFEREED, 7, 1, 3)
        accounts = tuple(ROLES[role][0] for role in ("joueur-a", "joueur-b"))
        self._enrollment = DurableEnrollment.create(root / "creation.sqlite3", config, accounts)
        home = Resources(7, 10, 3, 9, 0, vi=int(profile == PROBE_CAPTURE_PILOT_PROFILE))
        settings = StartSettings(game, home, Resources(0, 0, 0, 0, 0),
                                 initial_rad=1, fleet_vc=1, duration_min=1, duration_max=3, mode=config.mode)
        self._admin, self._referee = ROLES["admin"][0], ROLES["arbitre"][0]
        self._preparation = DurablePreparation.create(
            self._enrollment, settings, administrators=(self._admin,), referee=self._referee,
        )
        self._creation = create_app(enrollment=self._enrollment, preparation=self._preparation)
        self._path = root / "partie.sqlite3"
        self._profile = profile
        self._draft_path = root / "brouillons.sqlite3"
        self._drafts = DurableDraftStore.create(self._draft_path)
        self._game = self._application = None
        self._number = 0
        self._deadline = _DEADLINE
        self._now = _DEADLINE - timedelta(seconds=1)

    def _clock(self):
        return self._now

    def _game_app(self, game, drafts):
        return create_app(game, drafts=drafts, clock=self._clock, enable_submissions=True,
                          enable_refereeing=True, enable_archive=True)

    def for_role(self, role):
        actor, entry = ROLES[role]

        def app(environ, start_response):
            path = environ.get("PATH_INFO")
            target = entry if path == "/" else path
            source = self._creation if target in _CREATION or self._application is None else self._application
            return source({**environ, "PATH_INFO": target, "REMOTE_USER": actor}, start_response)

        return app

    def command(self, command: str) -> str:
        """Transition d'opérateur, jamais accessible à une requête HTTP."""
        if command == "etat":
            return f"tour={self._number}"
        if command == "lancer":
            if self._game is not None:
                raise ValueError("partie_deja_initialisee")
            start = self._preparation.frozen_dossier(self._referee)
            try:
                self._game = provision_pilot(
                    self._path, start, self._profile, self._deadline, "recette-1", clock=self._clock,
                    administrators=(self._admin,), referee=self._referee, treasure_setup=self._treasure_setup,
                )
            except TreasureSetupError:
                raise ValueError("placement_tresors_indisponible") from None
            self._treasure_setup = None
            self._application = self._game_app(self._game, self._drafts)
            self._number = 1
            return "tour=1"
        if command not in ("clore", "publier", "suivant", "reprendre"):
            raise ValueError("commande_inconnue")
        if self._game is None:
            raise ValueError("partie_non_initialisee")
        game, number = self._game, self._number
        if command == "reprendre":
            try:
                drafts = DurableDraftStore.reopen(self._draft_path)
            except DraftStorageError as error:
                raise ValueError("brouillons_indisponibles") from error
            with ExitStack() as stack:
                resumed = stack.enter_context(DurableGame.reopen(self._path, clock=self._clock))
                application = self._game_app(resumed, drafts)
                stack.pop_all()
            self._game, self._drafts, self._application = resumed, drafts, application
            game.close_connection()
            return f"tour={number}"
        if command == "clore":
            self._now = self._deadline
            game.close(number)
            return f"lot_gele={number}"
        if command == "publier":
            seed = sha256(f"nebula-recette-fictive/{number}".encode()).hexdigest()
            return run_due(game, number, seed=seed).value
        deadline = self._deadline + _DELAY
        opened = open_next(game, number, deadline, f"recette-{number + 1}")
        self._number, self._deadline = opened.turn, deadline
        return f"tour={self._number}"

    def close(self):
        if self._game is not None:
            self._game.close_connection()


@contextmanager
def fictional_session(profile: Profile = COMPLETION_PROFILE, *, treasure_setup: Optional[TreasureSetup] = None):
    with TemporaryDirectory(prefix="nebula-recette-multirole-") as folder:
        session = Session(Path(folder), profile, treasure_setup=treasure_setup)
        del treasure_setup
        try:
            yield session
        finally:
            session.close()


class _NonLocalLocation(ValueError):
    pass


def _local_location(value):
    if not isinstance(value, str) or not fullmatch(r"/(?:[A-Za-z0-9._~!$&'()*+,;=:@/?#-]|%[0-9A-Fa-f]{2})*", value):
        return False
    try:
        parsed = urlsplit(value)
        decoded = unquote(value, errors="strict")
    except ValueError:
        return False
    return not (parsed.scheme or parsed.netloc or decoded.startswith("//") or "\\" in decoded
                or any(ord(c) < 32 or ord(c) == 127 for c in decoded))


def _bound_to_host(application, port):
    expected = f"{HOST}:{port}"
    neutral_headers = [("Content-Type", "text/plain; charset=utf-8"), ("Cache-Control", "no-store")]

    def app(environ, start_response):
        if environ.get("HTTP_HOST") != expected:
            start_response("404 Not Found", list(neutral_headers))
            return [b"Nebula"]

        def guarded_start(status, headers, exc_info=None):
            targets = [value for name, value in headers if name.lower() == "location"]
            if targets and (len(targets) != 1 or not _local_location(targets[0])):
                raise _NonLocalLocation()
            if exc_info is None:
                return start_response(status, headers)
            return start_response(status, headers, exc_info)

        def body():
            response = None
            try:
                response = application(environ, guarded_start)
                yield from response
            except _NonLocalLocation:
                # WSGI remplace les en-têtes seulement s'ils n'ont pas déjà été envoyés.
                start_response("502 Bad Gateway", list(neutral_headers), sys.exc_info())
                yield b"Nebula"
            finally:
                if hasattr(response, "close"):
                    response.close()

        return body()

    return app


class _QuietHandler(WSGIRequestHandler):
    def log_message(self, format, *args):
        pass


def _read_console(queue, stream):
    for line in stream:
        queue.put(line.strip())
    queue.put("quitter")


def _serve(session, stream):
    with ExitStack() as stack:
        selector = stack.enter_context(DefaultSelector())
        addresses = {}
        for role, (_, path) in ROLES.items():
            app = session.for_role(role)
            server = stack.enter_context(make_server(HOST, 0, app, handler_class=_QuietHandler))
            port = server.server_port
            server.set_app(_bound_to_host(app, port))
            selector.register(server, EVENT_READ)
            addresses[role] = f"http://{HOST}:{port}{path}"
        for role, address in addresses.items():
            print(f"{role} {address}", flush=True)
        print("Commandes locales : lancer, clore, publier, suivant, reprendre, etat, quitter", flush=True)
        commands = Queue()
        # Le lecteur ne touche jamais à la partie ou à SQLite.
        Thread(target=_read_console, args=(commands, stream), daemon=True).start()
        while True:
            for key, _ in selector.select(timeout=0.25):
                key.fileobj.handle_request()
            while True:
                try:
                    command = commands.get_nowait()
                except Empty:
                    break
                if not command:
                    continue
                if command == "quitter":
                    return
                try:
                    status = session.command(command)
                except (ValueError, PermissionError) as error:
                    print(f"REFUS {command} {error}", flush=True)
                else:
                    print(f"OK {command} {status}", flush=True)


class _RecipeArguments(ArgumentParser):
    def error(self, message):
        # argparse peut répéter une valeur fournie si la commande est mal formée.
        super().error("arguments de la recette invalides")


def main(argv=None):
    parser = _RecipeArguments(description="Recette locale et fictive de Nebula")
    parser.add_argument("--profil", choices=tuple(_PROFILES), default="v1",
                        help="profil du pilote fictif (v1 par défaut)")
    plan_profiles = ", ".join(name for name, profile in _PROFILES.items() if treasure_web_supported(profile))
    parser.add_argument("--plan-tresors", metavar="FICHIER", action="append",
                        help=f"plan privé JSON requis avec ces profils uniquement : {plan_profiles}")
    args = parser.parse_args(argv)
    profile = _PROFILES[args.profil]
    paths = args.plan_tresors or ()
    if len(paths) != int(treasure_web_supported(profile)):
        parser.exit(2, f"Nebula · un seul --plan-tresors est requis avec ces profils : {plan_profiles}\n")
    setup = None
    if paths:
        try:
            setup = load_treasure_plan(Path(paths[0]))
        except TreasureSetupError:
            parser.exit(2, "Nebula · plan de trésors indisponible ou invalide\n")
    del args, paths
    try:
        with fictional_session(profile, treasure_setup=setup) as session:
            del setup
            _serve(session, sys.stdin)
    except KeyboardInterrupt:
        return 0
    except OSError as error:
        print(f"Nebula · boucle locale indisponible ({error.strerror or error})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
