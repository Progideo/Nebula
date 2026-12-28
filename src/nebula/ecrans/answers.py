"""Ce qu’un écran répond : le statut HTTP, la page, et s’il y a lieu l’adresse où aller ou le fichier à remettre."""

from typing import NamedTuple, Optional
from urllib.parse import urlencode


class Answer(NamedTuple):
    status: str
    page: str
    location: Optional[str] = None
    file_name: Optional[str] = None  # `page` est alors un texte à enregistrer sous ce nom, pas une page.


def ok(page: str) -> Answer:
    return Answer("200 OK", page)


def download(file_name: str, text: str) -> Answer:
    """`file_name` : lettres, chiffres, tirets et points seulement."""
    return Answer("200 OK", text, file_name=file_name)


def go(route: str, **values) -> Answer:
    """Redirection. Une valeur absente ne s'écrit pas dans l'adresse."""
    kept = {key: value for key, value in values.items() if value is not None}
    return Answer("303 See Other", "", f"{route}?{urlencode(kept)}" if kept else route)
