"""Lire un formulaire qui porte un fichier."""

from re import fullmatch
from typing import Optional

from nebula.partie.nbt import MAX_BYTES
from .draft_web import _number


def multipart(environ) -> dict[str, tuple[str, bytes]]:
    """Champs d'un envoi de fichier : (nom de fichier, contenu). Le corps entier tient en mémoire, borné."""
    kind, _, options = environ.get("CONTENT_TYPE", "").partition(";")
    boundary = fullmatch(r'\s*boundary="?([\x21-\x7e ]{1,70}?)"?\s*', options)
    size = _number(environ.get("CONTENT_LENGTH", ""))
    if kind.strip().lower() != "multipart/form-data" or boundary is None or not 0 < size <= MAX_BYTES + 4096:
        raise ValueError("envoi_invalide")
    raw = environ["wsgi.input"].read(size)
    mark = b"--" + boundary[1].encode("ascii")
    parts = (b"\r\n" + raw).split(b"\r\n" + mark)
    if len(raw) != size or not 2 < len(parts) <= 10:
        raise ValueError("envoi_invalide")
    fields = {}
    for part in parts[1:-1]:
        head, _, content = part.partition(b"\r\n\r\n")
        text = head.decode("utf-8")
        name = _attribute(text, "name")
        if name is None or name in fields:
            raise ValueError("envoi_invalide")
        fields[name] = (_attribute(text, "filename") or "", content)
    return fields


def _attribute(head: str, name: str) -> Optional[str]:
    for part in head.replace("\r\n", ";").split(";"):
        key, _, value = part.strip().partition("=")
        if key.lower() == name:
            return value.strip('"')
    return None
