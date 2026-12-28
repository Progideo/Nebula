"""Copies de sauvegarde d’une partie, service en marche."""

from contextlib import closing
from datetime import datetime
from pathlib import Path
from re import fullmatch
from shutil import rmtree
import sqlite3
from tempfile import TemporaryDirectory
from typing import Callable, Optional

from nebula.partie.turn_records import utc
from .game_folder import _ACCESS, _ANNEXES, _BASES, _LOG, _SETTINGS, _now


COPY_EVERY, COPIES, _COPIES = 3600, 7, "sauvegardes"  # Une copie par jour, essayée chaque heure ; les sept dernières restent.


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
    target = shelf / f"{prefix}{utc(clock()).strftime('%Y-%m-%d')}"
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
