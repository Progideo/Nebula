"""Ce qu’un écran répond : le statut HTTP, la page et l’adresse où aller, s’il y en a une."""

from typing import Optional
from urllib.parse import urlencode


Answer = tuple[str, str, Optional[str]]


def ok(page: str) -> Answer:
    return "200 OK", page, None


def go(route: str, **values) -> Answer:
    """Redirection. Une valeur absente ne s'écrit pas dans l'adresse."""
    kept = {key: value for key, value in values.items() if value is not None}
    return "303 See Other", "", f"{route}?{urlencode(kept)}" if kept else route
