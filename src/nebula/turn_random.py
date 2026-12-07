"""Graine versionnée pour les tirages adressés par clé d'un lot exact."""

from hashlib import shake_256
from itertools import count
import json
from re import fullmatch

from .coloniser import DrawKey


SEED_VERSION = "graine-shake256/1"


def valid_seed(value) -> bool:
    return type(value) is str and fullmatch(r"[0-9a-f]{64}", value) is not None


def joint_seed_value(seed: str, digest: str, key: DrawKey, bound: int) -> int:
    """SHAKE256 avec rejet du reste, donc sans biais de réduction modulo."""
    if not valid_seed(seed) or not valid_seed(digest) or type(bound) is not int or bound < 1:
        raise ValueError("entree_tirage_invalide")
    width = max(1, ((bound - 1).bit_length() + 7) // 8)
    possibilities = 1 << (width * 8)
    cutoff = possibilities - possibilities % bound
    scope = json.dumps((SEED_VERSION, digest, key, bound), ensure_ascii=True,
                       separators=(",", ":")).encode("ascii")
    for counter in count():
        block = shake_256(bytes.fromhex(seed) + scope + b":" + str(counter).encode("ascii"))
        value = int.from_bytes(block.digest(width), "big")
        if value < cutoff:
            return value % bound
    raise AssertionError("tirage_non_attribue")
