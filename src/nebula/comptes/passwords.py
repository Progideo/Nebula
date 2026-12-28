"""Empreinte et choix d'un mot de passe (NBL-D424)."""

from functools import lru_cache
from hashlib import scrypt
from hmac import compare_digest
from pathlib import Path
from secrets import token_bytes
from threading import BoundedSemaphore
from typing import Optional
from unicodedata import normalize

MIN_LENGTH, MAX_LENGTH = 12, 128
# Réglage scrypt de l'OWASP qui demande 16 Mio par calcul ; deux calculs à la fois, pour borner mémoire et processeur du conteneur.
_LOG_N, _R, _P = 14, 8, 5
_SLOTS = BoundedSemaphore(2)
_ROWS = ("abcdefghijklmnopqrstuvwxyz", "azertyuiopqsdfghjklmwxcvbn", "qwertyuiopasdfghjklzxcvbnm", "01234567890123456789",
         "12345678901234567890")


def _compute(password: str, salt: bytes, log_n: int, r: int, p: int) -> bytes:
    with _SLOTS:
        return scrypt(normalize("NFC", password).encode("utf-8"), salt=salt, n=1 << log_n, r=r, p=p, dklen=32,
                      maxmem=(128 << log_n) * r * 2)


def hashed(password: str) -> str:
    salt = token_bytes(16)
    return f"scrypt${_LOG_N}${_R}${_P}${salt.hex()}${_compute(password, salt, _LOG_N, _R, _P).hex()}"


DUMMY = f"scrypt${_LOG_N}${_R}${_P}${'00' * 16}${'00' * 32}"  # Pour une adresse sans compte : même calcul, jamais juste.


def matches(password: str, secret: str) -> bool:
    if len(password) > MAX_LENGTH:
        password = ""  # Jamais accepté au choix : inutile de le calculer.
    _, log_n, r, p, salt, expected = secret.split("$")
    return compare_digest(_compute(password, bytes.fromhex(salt), int(log_n), int(r), int(p)), bytes.fromhex(expected))


@lru_cache(maxsize=1)
def _common() -> frozenset:
    """Mots de passe d'au moins douze caractères parmi les 100 000 plus courants relevés par le NCSC britannique."""
    return frozenset(Path(__file__).with_name("mots-de-passe-courants.txt").read_text("utf-8").splitlines())


def weakness(password: str, address: str) -> Optional[str]:
    """Ce qui empêche de choisir ce mot de passe, en une phrase, ou rien. Aucun chiffre ni symbole n'est imposé."""
    password = normalize("NFC", password)
    if len(password) < MIN_LENGTH:
        return f"Choisissez au moins {MIN_LENGTH} caractères. Une phrase convient."
    if len(password) > MAX_LENGTH:
        return f"Choisissez {MAX_LENGTH} caractères au plus."
    low = password.casefold()
    rest = low
    for word in (address, address.partition("@")[0], "nebula"):
        if len(word) >= 4:
            rest = rest.replace(word, "")
    if low in _common() or len(set(low)) < 5 or len(rest) < 6 or any(low in row or low in row[::-1] for row in _ROWS):
        return "Ce mot de passe est trop facile à deviner. Choisissez-en un autre, par exemple une phrase."
    return None
