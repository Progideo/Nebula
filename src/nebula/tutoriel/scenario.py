"""Ce qu’un scénario partage avec la partie privée et le guide."""

from dataclasses import dataclass
from hashlib import sha256

from nebula.regles.orders import COMPLETE_PROFILE, Order, Profile

ACCOUNT = "pilote-prive"
OPPONENT = "rival-prive"


@dataclass(frozen=True)
class Step:
    """Une lecture se reconnaît à son écran, un ordre au contenu du brouillon."""

    title: str
    why: str
    hint: str
    solution: str
    order: Order | None = None
    link: str = "/carte"
    advance: bool = False


def seed(number: int) -> str:
    return sha256(f"nebula/tutoriel/{number}".encode()).hexdigest()


def profile() -> Profile:
    return COMPLETE_PROFILE
