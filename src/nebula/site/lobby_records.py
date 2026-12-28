"""Ce que la base des inscriptions rend : parties, inscriptions, personnes, résultats ; et les bornes des réglages."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Optional
from unicodedata import normalize
from unicodedata import category

from nebula.comptes.access import canonical_address
from nebula.creation.launch import CRUEL_PLAYERS, MAX_PLAYERS, MIN_PLAYERS


DELETED = "compte supprimé"  # Tient lieu d'adresse à un compte supprimé qui garde une place dans une partie finie.
ARCHIVED, ERASED = "archivee", "supprimee"  # Une partie terminée rangée hors des listes, ou effacée (NBL-D428).
# Colonne `private` : une version antérieure du site lit une partie CRUEL comme privée.
PUBLIC, PRIVATE, CRUEL = 0, 1, 2
CHOICES = 3  # Classes demandées, de la préférée à la troisième (R02, formulaire d'inscription).
PSEUDONYM_LIMIT, LABEL_LIMIT = 40, 60
MAX_TURN_DAYS, MAX_DELAY_DAYS = 30, 365


@dataclass(frozen=True)
class Result:
    """Une ligne du classement final gardé d'une partie terminée. `account` est vide pour une place sans joueur."""

    game: int
    player: str
    role: str
    total: int
    position: int
    tied: bool
    history: tuple[int, ...]
    account: Optional[str]
    ended: datetime
    played: bool = True  # Faux pour une place sans joueur (« Absent »).


@dataclass(frozen=True)
class User:
    """Une personne vue par un administrateur (NBL-D490). `account` est vide pour une adresse bloquée sans compte."""

    account: Optional[str]
    address: str
    administrator: bool
    blocked: bool
    password: bool  # Faux tant que la personne n'a pas choisi de mot de passe, par exemple après une invitation.
    waiting: int  # Inscriptions à des parties qui n'ont pas commencé.
    running: int
    ended: int


class LobbyError(ValueError):
    """Demande refusée. Le code correspond à un message de l'écran."""


class State(str, Enum):
    OPEN = "inscription"
    LAUNCHING = "lancement"
    RUNNING = "en_cours"
    ENDED = "terminee"
    CANCELLED = "annulee"


@dataclass(frozen=True)
class Rules:
    """Réglages généraux. `delay_days` compte depuis l'ouverture des inscriptions."""

    turn_days: int = 3
    delay_days: int = 14
    minimum: int = MIN_PLAYERS
    maximum: int = MAX_PLAYERS


@dataclass(frozen=True)
class Entry:
    account: str
    pseudonym: str
    roles: tuple[str, ...]
    final_turn: int
    minimum: int
    role: Optional[str] = None  # Classe attribuée au départ.


@dataclass(frozen=True)
class Game:
    id: int
    label: str
    private: bool
    state: State
    opened: datetime
    turn_days: int
    minimum: int
    maximum: int
    worlds: int  # Par joueur.
    count: int
    delay_days: Optional[int] = None  # Aucune pour une partie privée : son départ est manuel.
    turn: Optional[int] = None
    deadline: Optional[datetime] = None
    forced: bool = False  # Lancée de force : l'administrateur peut en clore les tours.
    closing: Optional[int] = None  # Tour dont il a demandé la clôture.
    shelved: Optional[str] = None  # `ARCHIVED` ou `ERASED` (NBL-D428).
    thing: bool = True  # La Chose est parmi les trésors (NBL-D467).
    cruel: bool = False  # Huit Empereurs, vingt tours (NBL-D468).
    diplomacy: bool = True  # Messages, accords et cadeaux entre joueurs (NBL-D510).

    @property
    def absent(self) -> int:
        """Places tenues par personne dans une partie lancée de force (NBL-D408)."""
        return 0 if self.state in (State.OPEN, State.CANCELLED) else max(0, self.places - self.count)

    @property
    def places(self) -> int:
        """Départs au moins, même lancée de force avec moins de joueurs."""
        return CRUEL_PLAYERS if self.cruel else MIN_PLAYERS

    @property
    def due(self) -> Optional[datetime]:
        return None if self.delay_days is None else self.opened + timedelta(days=self.delay_days)


def pseudonym_key(pseudonym: str) -> str:
    """Deux pseudonymes de même clé se confondraient à l'écran : majuscules, lettres larges ou accents composés."""
    return normalize("NFKC", pseudonym).casefold()


def checked_text(value, limit: int, code: str) -> str:
    text = " ".join(value.split()) if type(value) is str else ""
    if not 0 < len(text) <= limit or any(category(char).startswith("C") for char in text):
        raise LobbyError(code)
    return text


def checked_number(value, low: int, high: int, code: str) -> int:
    if type(value) is not int or not low <= value <= high:
        raise LobbyError(code)
    return value


def checked_address(value) -> str:
    try:
        return canonical_address(value)
    except ValueError as error:
        raise LobbyError("adresse") from error


def check_sizes(minimum, maximum):
    checked_number(minimum, MIN_PLAYERS, MAX_PLAYERS, "joueurs")
    checked_number(maximum, minimum, MAX_PLAYERS, "joueurs")


def utc_date(stamp: float) -> datetime:
    return datetime.fromtimestamp(stamp, timezone.utc)


def spoken_date(moment: datetime) -> str:
    return moment.strftime("%d/%m/%Y à %H h %M (UTC)")
