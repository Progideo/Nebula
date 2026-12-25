"""Connexion par courriel devant une application WSGI, qui reçoit alors `REMOTE_USER` (NBL-D343)."""

from html import escape
import logging
from re import fullmatch
from urllib.parse import parse_qs, urlsplit

from ._draft_web import _body
from ._report_html import shell
from .access import SESSION_LIFETIME, AccessStorageError, AccessStore
from .publication import PlayerAccessDenied
from .web import _response

_LOG = logging.getLogger("nebula")
_HEADER = '<header><strong>Nebula</strong><span>Connexion</span></header>'


def _page(title, body):
    return shell(title, f'{_HEADER}<main class="enrollment"><section><h1>{title}</h1>{body}</section></main>')


def _request_form(route, notice="", *, mail=True, signup=False, intro=""):
    if not mail:
        return _page("Se connecter", f'{intro}{notice}<p>L’envoi des courriels est coupé sur ce site : aucun lien ne peut être '
                     'demandé ici. Demandez votre lien de connexion à l’organisateur de la partie.</p>')
    return _page("Se connecter ou créer un compte" if signup else "Se connecter",
                 f'{intro}{notice}<form method="post" class="order-form" action="{escape(route)}">'
                 '<label>Votre adresse de courriel <input type="email" name="adresse" autocomplete="email" '
                 'maxlength="254" required></label><button type="submit">Recevoir un lien</button></form>'
                 '<p class="muted">Nebula n’utilise pas de mot de passe : un lien arrive par courriel.'
                 f'{" Une adresse nouvelle reçoit un compte. Les autres joueurs ne la voient jamais." if signup else ""}</p>')


def with_access(app, store: AccessStore, base_url: str, *, secure: bool = True, mail: bool = True,
                signup: bool = False, intro=lambda: ""):
    """Protège `app`. Seule la session décide du compte : un `REMOTE_USER` reçu d'ailleurs est toujours retiré.

    `signup` ouvre la création de compte à toute adresse. `intro` rend le HTML placé au-dessus du formulaire.
    """
    base = urlsplit(base_url)
    if (base.scheme not in ("https", "http") or not base.netloc or base.query or base.fragment
            or secure and base.scheme != "https"):
        raise ValueError("adresse_publique_invalide")
    root = base_url.rstrip("/")
    prefix = base.path.rstrip("/")
    # Le préfixe `__Host-` interdit à un autre sous-domaine de poser ce cookie ; il exige HTTPS.
    cookie = "__Host-nebula" if secure else "nebula"

    def form_page(notice=""):
        return _request_form(f"{prefix}/connexion", notice, mail=mail, signup=signup, intro=intro())

    def session_of(environ):
        # Pas de `SimpleCookie` : un cookie mal formé d'un site voisin lui ferait ignorer celui-ci.
        for part in environ.get("HTTP_COOKIE", "").split(";"):
            name, _, value = part.strip().partition("=")
            if name == cookie and fullmatch(r"[A-Za-z0-9_-]{43}", value):
                return value
        return None

    def setting(start_response, value, age):
        flags = "; Secure" if secure else ""

        def start(status, headers, *exc):
            headers = [*headers, ("Set-Cookie", f"{cookie}={value}; Path=/; Max-Age={age}; HttpOnly; SameSite=Lax{flags}")]
            return start_response(status, headers, *exc)
        return start

    def answer(environ, start_response):
        method, path = environ["REQUEST_METHOD"], environ.get("PATH_INFO")
        environ = {key: value for key, value in environ.items() if key != "REMOTE_USER"}
        reply = dict(method=method, forms=True)
        if path not in ("/connexion", "/entrer", "/deconnexion"):
            session = session_of(environ)
            account = store.account(session) if session is not None else None
            if account is None:
                return _response(start_response, "303 See Other", "", location=f"{prefix}/connexion", **reply)
            environ["REMOTE_USER"] = account
            return app(environ, start_response)
        if method not in ("GET", "HEAD", "POST") or path == "/deconnexion" and method != "POST":
            return _response(start_response, "405 Method Not Allowed", _page("Méthode non autorisée", ""), **reply)
        if path == "/deconnexion":
            session = session_of(environ)
            if session is not None:
                store.leave(session)
            return _response(setting(start_response, "", 0), "303 See Other", "", location=f"{prefix}/connexion", **reply)
        field = "adresse" if path == "/connexion" else "jeton"
        value = ""
        if method == "POST":
            fields = _body(environ, max_fields=1, allow_blank=True)
            if fields.keys() != {field}:
                raise PlayerAccessDenied()
            value = fields[field]
        if path == "/connexion":
            if method != "POST":
                return _response(start_response, "200 OK", form_page(), **reply)
            if not mail:  # Ne rien mettre en file : le lien partirait longtemps après, au prochain réglage.
                return _response(start_response, "200 OK", form_page(), **reply)
            full = signup and store.signup_full()
            if full:
                _LOG.warning("création de comptes suspendue : trop de nouvelles adresses")
            store.request_link(value, f"{root}/entrer", signup=signup)
            # Même réponse pour toutes les adresses : ne pas révéler qui est invité.
            return _response(start_response, "200 OK", _page(
                "Consultez vos courriels", f"<p>Si cette adresse est {'valable' if signup else 'invitée'}, "
                "un lien de connexion lui est envoyé. "
                "Il fonctionne une seule fois, pendant 30 minutes.</p>"
                "<p>Rien reçu ? Regardez dans les indésirables, puis attendez une minute avant de redemander un lien.</p>" + (
                    "<p class=\"blocking\">Trop de comptes viennent d’être créés : si vous n’en avez pas encore, réessayez dans une "
                    "heure. Un compte existant reçoit son lien.</p>" if full else "")), **reply)
        if method != "POST":
            # Ouvrir le lien ne l'utilise pas : certaines messageries le visitent avant le joueur.
            token = parse_qs(environ.get("QUERY_STRING", "")[:4096]).get("jeton", [""])[0]
            return _response(start_response, "200 OK", _page(
                "Bienvenue sur Nebula", "<p>Appuyez sur « Entrer » pour vous connecter.</p>"
                f'<form method="post" class="order-form" action="{escape(prefix)}/entrer">'
                f'<input type="hidden" name="jeton" value="{escape(token, quote=True)}">'
                '<button type="submit">Entrer</button></form>'), **reply)
        session = store.enter(value)
        if session is None:
            return _response(start_response, "403 Forbidden", form_page(
                "<p>Ce lien a déjà servi ou n’est plus valable. Demandez-en un autre.</p>"), **reply)
        return _response(setting(start_response, session, int(SESSION_LIFETIME.total_seconds())), "303 See Other", "",
                         location=f"{prefix}/", **reply)

    def guarded(environ, start_response):
        try:
            return answer(environ, start_response)
        except (PlayerAccessDenied, ValueError):
            status, title = "400 Bad Request", "Demande invalide"
        except AccessStorageError:
            status, title = "503 Service Unavailable", "Connexion indisponible"
        return _response(start_response, status, _page(title, "<p>Réessayez dans un instant.</p>"),
                         method=environ["REQUEST_METHOD"], forms=True)

    return guarded
