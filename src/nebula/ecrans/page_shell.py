"""L'enveloppe HTML de tout écran : feuille de style et script de confort, autorisés par leur empreinte (NBL-D371).

Les fichiers sont dans `charte/`. Sans script, chaque écran reste complet : liens et formulaires ordinaires. Le script
ne fait que garder la vue de la carte pendant la navigation, zoomer, filtrer, choisir une destination d'un clic,
afficher et lire les heures locales, et décocher la diplomatie d'une partie CRUEL.
"""

from base64 import b64encode
from hashlib import sha256
from html import escape
from pathlib import Path

_FILES = Path(__file__).parent / "charte"


def _read(name: str) -> str:
    return (_FILES / name).read_text("utf-8")


def _digest(text: str) -> str:
    return b64encode(sha256(text.encode("utf-8")).digest()).decode("ascii")


BASE_STYLE = _read("1-base.css")
# L'ordre compte : une règle plus loin l'emporte sur une règle de même poids.
BOARD_STYLE = "\n".join((BASE_STYLE, *map(_read, (
    "2-cadre.css", "3-carte.css", "4-panneau.css", "5-pages.css", "6-petits-ecrans.css", "7-site.css",
    "8-textes.css"))))
SCRIPT = _read("confort.js")

BASE_POLICY = (f"default-src 'none'; style-src 'sha256-{_digest(BASE_STYLE)}'; "
               "base-uri 'none'; form-action {forms}; frame-ancestors 'none'")
POLICY = (f"default-src 'none'; style-src 'sha256-{_digest(BOARD_STYLE)}'; script-src 'sha256-{_digest(SCRIPT)}'; "
          "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


def _document(title: str, style: str, body: str) -> str:
    return ('<!doctype html><html lang="fr"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>Nebula · {escape(title)}</title><style>{style}</style></head>{body}</html>')


def shell(title: str, body: str) -> str:
    """Une page sans script, avec le seul style de base."""
    return _document(title, BASE_STYLE, body)


def page(title: str, body: str) -> str:
    return _document(title, BOARD_STYLE, f"{body}<script>{SCRIPT}</script>")
