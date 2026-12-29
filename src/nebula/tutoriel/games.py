"""Parties du tutoriel. Seul le joueur décide de la clôture, sans arbitre, avis ni horloge du hall."""

from collections import OrderedDict
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from threading import Lock

from nebula.creation.first_turn import provision_pilot
from nebula.ecrans.web import create_app
from nebula.partie.annexes import Annexes
from nebula.partie.durable import DurableGame
from nebula.partie.durable_conversations import DurableConversations
from nebula.partie.durable_drafts import DurableDraftStore
from nebula.partie.next_turn import next_snapshot
from nebula.partie.runner import Progress, run_due
from .scenario import ACCOUNT, OPPONENT, profile, seed
from .storage import DRAFTS, GAME, NOTES, TALKS, Checkpoint, Folders, backup, check_folder, new_folder


_DEADLINE = datetime(2100, 1, 1, tzinfo=timezone.utc)
_MAX_GAMES = 8


def received_at(number: int) -> datetime:
    """Les heures entrent dans l'empreinte du lot, donc dans les tirages, même à graine fixe."""
    return datetime(2099, 1, 1, tzinfo=timezone.utc) + timedelta(days=number - 1)


class _Clock:
    number = 1

    def __call__(self):
        return received_at(self.number)


class Games:
    def __init__(self, root, source, clock, home):
        self.source, self.clock, self.home = source, clock, home
        self._cache, self._lock = OrderedDict(), Lock()
        self._folders = Folders(root, clock, self._forget)

    @contextmanager
    def session(self, account, scenario):
        if not account:
            raise PermissionError()
        with self._folders.visit(account, scenario) as folder:
            yield Session(self, folder, scenario)

    def _forget(self, folder):
        with self._lock:
            self._cache.pop(folder, None)

    def screens(self, folder, scenario):
        """Garder l'application entre la page et le POST : les écrans signent leurs propres formulaires."""
        check_folder(folder)
        key = folder.parent
        with self._lock:
            found = self._cache.get(key)
            if found is not None and found.folder == folder:
                self._cache.move_to_end(key)
                return found
        game = Game(self, folder, scenario)
        with self._lock:
            self._cache[key] = game
            self._cache.move_to_end(key)
            while len(self._cache) > _MAX_GAMES:
                self._cache.popitem(last=False)
        return game


class Session:
    """Une visite sous verrou, y compris pendant la lecture et l'envoi des ordres sur les vrais écrans."""

    def __init__(self, games, folder, scenario):
        self._games, self._folder, self._scenario = games, folder, scenario
        self._version = sha256(Path(scenario.__file__).read_bytes()).hexdigest()

    @property
    def generation(self):
        try:
            point = Checkpoint.read(self._folder)
            return point.current if point else ""
        except (OSError, TypeError, ValueError, RecursionError):
            return ""  # Le formulaire de recommencement reste utilisable même sans point de reprise.

    @property
    def started(self):
        point = Checkpoint.read(self._folder)
        return point is not None and point.version == self._version

    @property
    def can_retry(self):
        point = Checkpoint.read(self._folder)
        return bool(point and point.previous)

    def open(self):
        point = Checkpoint.read(self._folder)
        if point is None or point.version != self._version:
            return self.restart()
        game = self._games.screens(self._folder / point.current, self._scenario)
        game.resume(point.requested)
        return game

    def restart(self):
        folder = new_folder(self._folder)
        clock = self._games.clock
        with provision_pilot(folder / GAME, self._scenario.start(), profile(), _DEADLINE, "tour-1", clock=_Clock()):
            DurableDraftStore.create(folder / DRAFTS)
            DurableConversations.create(folder / TALKS, self._games.source(folder / GAME, _Clock()), clock)
            Annexes.open(folder / NOTES, clock=clock)
        Checkpoint(self._version, folder.name).save(self._folder)
        return self.open()

    def retry(self):
        point = Checkpoint.read(self._folder)
        if not point or point.version != self._version or not point.previous:
            raise ValueError("aucun_tour_precedent")
        game = self._games.screens(self._folder / point.previous, self._scenario)
        game.resume(0)
        Checkpoint(self._version, point.previous).save(self._folder)
        return game


class Game:
    def __init__(self, games, folder, scenario):
        self.folder, self._scenario, self._clock = folder, scenario, _Clock()
        self.source = games.source(folder / GAME, self._clock)
        self.drafts = DurableDraftStore.reopen(folder / DRAFTS)
        self.annexes = Annexes.open(folder / NOTES, clock=games.clock)
        talks = DurableConversations.reopen(folder / TALKS, self.source, games.clock)
        self.app = create_app(self.source, self.drafts, talks, self.annexes, clock=games.clock, home=games.home)

    def play(self, number):
        check_folder(self.folder)
        current = self.source.player_turn(ACCOUNT)
        point = Checkpoint.read(self.folder.parent)
        if current is None or current.number != number or point.current != self.folder.name:
            raise ValueError("tour_perime")
        previous = backup(self.folder)
        Checkpoint(point.version, point.current, previous.name, number).save(self.folder.parent)
        self.resume(number)

    def resume(self, number):
        """Après une panne, achever la demande enregistrée, sans jamais clore le tour suivant."""
        last = self.source.published()
        self._clock.number = last + 1
        if not number:
            return
        if last == number - 1:
            self._close(number)
            self._clock.number = number + 1
        elif last != number:
            raise ValueError("tour_incoherent")
        if number < self._scenario.TURNS and self.source.player_turn(ACCOUNT) is None:
            with DurableGame.reopen(self.folder / GAME, clock=self._clock) as game:
                initial = next_snapshot(game, number, f"tour-{number + 1}")
                game.open_future(initial, _DEADLINE)

    def _close(self, number):
        current = self.source.player_turn(ACCOUNT)
        orders = self._scenario.opponent(number)
        if orders and not current.cutoff_observed and self.source.receipt(OPPONENT, number) is None:
            # Le joueur a pu neutraliser la flotte attendue. Un dépôt refusé laisse l'adversaire sans ordre.
            self.source.submit(OPPONENT, number, orders)
        cut = received_at(number) + timedelta(seconds=1)
        with DurableGame.reopen(self.folder / GAME, clock=lambda: cut) as game:
            if not current.cutoff_observed:
                game.cut(number)
            if run_due(game, number, seed=seed(number)) != Progress.PUBLISHED:
                raise ValueError("tour_non_publie")
