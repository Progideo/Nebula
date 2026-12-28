"""La partie vue par les pages, depuis plusieurs fils d’exécution."""

from datetime import datetime
from pathlib import Path
import sqlite3
from threading import Lock
from typing import Callable, Optional

from nebula.partie.durable import DurabilityError, DurableGame


class GameSource:
    """La partie vue par le site, depuis plusieurs fils d'exécution.

    Une page lit la partie plusieurs fois et chaque relecture du fichier refait tout son contrôle. Les lectures
    partagent donc l'état déjà contrôlé tant que l'empreinte enregistrée n'a pas changé. Un dépôt relit toujours le
    fichier, dans sa transaction.

    L'empreinte est rangée après tout l'état : la lire parcourt le fichier, et une page la demandait des dizaines de fois
    (NBL-D431). Une connexion gardée ouverte demande donc d'abord à SQLite si une autre a écrit depuis.
    """

    def __init__(self, path: Path, clock: Callable[[], datetime], refereed: Callable[[], bool] = lambda: False,
                 name: Callable[[], Optional[str]] = lambda: None):
        """Ce que le site sait et que le fichier de la partie ne dit pas. `refereed` : a-t-elle un arbitre ? `name` :
        son nom actuel, celui du départ si une partie est servie seule."""
        self._path, self._clock, self._refereed, self._name = path, clock, refereed, name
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

    def has_referee(self, account):
        return self._refereed()

    def game_name(self):
        return self._name()

    def has_diplomacy(self, account):
        return self._current().has_diplomacy(account)

    def is_cruel(self, account):
        return self._current().is_cruel(account)

    def player_numbers(self, account):
        return self._current().player_numbers(account)

    def interim_standing(self, account, turn):
        return self._current().interim_standing(account, turn)

    def authorize_exchange(self, account, recipients):
        self._current().authorize_exchange(account, recipients)

    def submit(self, account, number, orders):
        with DurableGame._connect(self._path, self._clock) as game:
            return game.submit(account, number, orders)
