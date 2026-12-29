"""Dossiers privés du tutoriel. Un seul exemplaire de secours, pour refaire le tour précédent."""

from contextlib import closing, contextmanager, suppress
from dataclasses import asdict, dataclass
from datetime import timedelta
from hashlib import sha256
import json
from os import utime
from pathlib import Path
from re import fullmatch
from secrets import token_hex
from shutil import rmtree
import sqlite3
from threading import Lock


GAME, DRAFTS, TALKS, NOTES = "partie.sqlite3", "brouillons.sqlite3", "conversations.sqlite3", "carnets.sqlite3"
_BASES = GAME, DRAFTS, TALKS, NOTES
_LIFETIME = timedelta(days=30).total_seconds()
_LOCKS = tuple(Lock() for _ in range(64))


def _lock(folder):
    """Même verrou pour les deux clics d'un joueur, sans garder de table des comptes en mémoire."""
    return _LOCKS[int(folder.name[:8], 16) % len(_LOCKS)]


class Folders:
    def __init__(self, root, clock, forget):
        self.root, self.clock, self.forget = root, clock, forget
        self._next_check = None
        self._lock = Lock()

    def _expire(self, folder):
        if folder.is_symlink():
            raise ValueError("dossier_invalide")
        if folder.is_dir() and self.clock().timestamp() - folder.stat().st_mtime >= _LIFETIME:
            self.forget(folder)
            rmtree(folder)

    def _sweep(self):
        """Au premier accès puis au plus une fois par heure. Un dossier abîmé ne bloque pas les autres."""
        with self._lock:
            now = self.clock()
            if self._next_check is not None and now < self._next_check:
                return
            self._next_check = now + timedelta(hours=1)
        for scenario in self.root.iterdir():
            if scenario.is_symlink() or not scenario.is_dir():
                continue
            with suppress(OSError):
                for folder in scenario.iterdir():
                    if fullmatch("[0-9a-f]{64}", folder.name) and not folder.is_symlink():
                        with _lock(folder):
                            self._expire(folder)

    @contextmanager
    def visit(self, account, scenario):
        self.root.mkdir(mode=0o700, exist_ok=True)
        if self.root.is_symlink():
            raise ValueError("dossier_invalide")
        self._sweep()
        # Le nom vient du module retenu par le serveur, jamais du chemin HTTP.
        directory = self.root / scenario.__name__.split(".")[-1]
        directory.mkdir(mode=0o700, exist_ok=True)
        if directory.is_symlink():
            raise ValueError("dossier_invalide")
        folder = directory / sha256(account.encode()).hexdigest()
        with _lock(folder):
            self._expire(folder)
            folder.mkdir(mode=0o700, exist_ok=True)
            try:
                yield folder
            finally:
                now = self.clock().timestamp()
                utime(folder, (now, now))


def _identifier(value):
    return isinstance(value, str) and fullmatch("[0-9a-f]{32}", value)


@dataclass(frozen=True)
class Checkpoint:
    """Le numéro demandé est enregistré avant la clôture, même si celle-ci doit reprendre après un arrêt."""

    version: str
    current: str
    previous: str = ""
    requested: int = 0

    @classmethod
    def read(cls, folder):
        path = folder / "reprise.json"
        if path.is_symlink():
            raise ValueError("reprise_invalide")
        if not path.exists():
            # Des fichiers sans marqueur peuvent encore contenir le dernier envoi du joueur.
            if any(_identifier(entry.name) for entry in folder.iterdir()):
                raise ValueError("reprise_absente")
            return None
        data = cls(**json.loads(path.read_text("utf-8")))
        if (not fullmatch("[0-9a-f]{64}", data.version) or not _identifier(data.current)
                or type(data.requested) is not int or data.requested < 0
                or data.previous != "" and not _identifier(data.previous)
                or bool(data.previous) != bool(data.requested)):
            raise ValueError("reprise_invalide")
        return data

    def save(self, folder):
        # Une seule bascule pour les quatre bases. Si elle échoue, l'ancienne partie reste entière.
        pending = folder / "reprise.tmp"
        pending.unlink(missing_ok=True)
        with pending.open("x", encoding="utf-8") as stream:
            json.dump(asdict(self), stream)
        pending.replace(folder / "reprise.json")
        for path in folder.iterdir():
            if _identifier(path.name) and path.name not in (self.current, self.previous):
                if path.is_symlink():
                    path.unlink()
                else:
                    rmtree(path, ignore_errors=True)


def new_folder(parent: Path) -> Path:
    folder = parent / token_hex(16)
    folder.mkdir(mode=0o700)
    return folder


def check_folder(folder):
    """Un lien symbolique peut sortir du dossier privé, même après la première ouverture des écrans."""
    if folder.is_symlink() or any((folder / name).is_symlink() for name in _BASES):
        raise ValueError("dossier_invalide")


def backup(folder):
    """La visite est exclusive. SQLite copie aussi les dernières écritures commitées de chaque base."""
    check_folder(folder)
    target = new_folder(folder.parent)
    for name in _BASES:
        uri = (folder / name).resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as source, closing(sqlite3.connect(target / name)) as copy:
            source.backup(copy)
    return target
