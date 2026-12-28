"""Point d'entrée HTTP d'une partie : contrôle de la méthode et du joueur, en-têtes de sécurité, pages d'erreur."""

from datetime import datetime
from typing import Callable, Optional
from urllib.parse import quote_from_bytes

from nebula.partie.annexes import AnnexError, Annexes
from nebula.partie.diplomacy import Conversations, ConversationStorageError
from nebula.partie.drafts import DraftStorage, DraftStorageError, DraftUnavailable
from nebula.partie.durable import DurabilityError
from nebula.partie.publication import PlayerAccessDenied
from nebula.partie.turn_records import AuthorizationDenied
from .board_web import PATHS, Board
from .page_shell import BASE_POLICY, POLICY, page as board_page, shell


_METHOD = shell("Méthode non autorisée", "<main><h1>Méthode non autorisée</h1></main>")


def _response(start_response, status: str, page: str, *, method: str,
              forms: bool = False, location: Optional[str] = None, policy: Optional[str] = None,
              file_name: Optional[str] = None):
    body = page.encode("utf-8")
    form_action = "'self'" if forms else "'none'"
    headers = [
        ("Content-Type", f"text/{'html' if file_name is None else 'plain'}; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "private, no-store"),
        ("Referrer-Policy", "no-referrer"),
        ("X-Content-Type-Options", "nosniff"),
        ("Content-Security-Policy", policy or BASE_POLICY.format(forms=form_action)),
    ]
    if status == "405 Method Not Allowed":
        headers.append(("Allow", "GET, HEAD, POST" if forms else "GET, HEAD"))
    if file_name is not None:
        headers.append(("Content-Disposition", f'attachment; filename="{file_name}"'))
    if location is not None:
        headers.append(("Location", location))
    start_response(status, headers)
    return [b"" if method == "HEAD" else body]


def _base(environ) -> str:
    prefix = quote_from_bytes(environ.get("SCRIPT_NAME", "").encode("latin-1").strip(b"/"), safe="/")
    return f"/{prefix}" if prefix else ""


def create_app(source, drafts: DraftStorage, conversations: Conversations, annexes: Annexes, *,
               clock: Callable[[], datetime], home: Optional[str] = None):
    """Les écrans d'une partie. Attend un `REMOTE_USER` vérifié par l'appelant.

    `home` : préfixe du site qui porte la partie, pour y revenir et s'y déconnecter.
    """
    if not conversations.uses_source(source):
        raise TypeError("source_de_conversations_incompatible")
    board = Board(source, drafts, annexes, conversations, clock, home)

    def app(environ, start_response):
        method = environ["REQUEST_METHOD"]
        reply = dict(method=method, forms=True, policy=POLICY)
        base = _base(environ)
        if method not in ("GET", "HEAD", "POST"):
            return _response(start_response, "405 Method Not Allowed", _METHOD, method=method, forms=True)
        account = environ.get("REMOTE_USER")
        if account and environ.get("PATH_INFO") in PATHS:
            try:
                answer = board.handle(environ, account, base)
                return _response(start_response, answer.status, answer.page, location=answer.location,
                                 file_name=answer.file_name, **reply)
            except (AnnexError, ConversationStorageError, DraftStorageError, DurabilityError):
                said = ("Vos ordres n’ont pas été envoyés. Le brouillon est conservé" if (method, environ["PATH_INFO"]) == ("POST", "/envoi")
                        else "Votre dernière action n’a peut-être pas été enregistrée")
                return _response(start_response, "503 Service Unavailable", board_page("Service indisponible", (
                    f'<body class="page"><main><h1>Service indisponible</h1><p>{said} : réessayez dans un instant.</p>'
                    f'<p><a href="{base}/carte">Revenir à la carte</a></p></main></body>')), **reply)
            except (AuthorizationDenied, DraftUnavailable, PlayerAccessDenied, ValueError):
                pass
        return _response(start_response, "404 Not Found", board_page("Page introuvable", (
            '<body class="page"><main><h1>Page introuvable</h1><p>Cette page n’existe pas ou n’est plus à jour.</p>'
            f'<p><a href="{base}/carte">Revenir à la carte</a></p></main></body>')), **reply)

    return app
