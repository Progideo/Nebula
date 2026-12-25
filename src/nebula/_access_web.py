"""Connexion par courriel devant une application WSGI, qui reçoit alors `REMOTE_USER` (NBL-D343).

Une demande de lien passe trois contrôles avant tout courriel (NBL-D418) : une question simple, un champ piège que seul
un robot remplit, et un nombre de demandes limité par visiteur.
"""

from collections import deque
from hmac import compare_digest, digest
from html import escape
from ipaddress import ip_address, ip_network
import logging
from re import fullmatch
from secrets import randbelow, token_bytes, token_urlsafe
from threading import Lock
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


QUESTION_LIFETIME = 1800  # Secondes pendant lesquelles un formulaire affiché peut être envoyé.
# Demandes par visiteur, toutes adresses confondues : (période en secondes, nombre). Un foyer ou un bureau partage une adresse.
REQUESTS_PER_VISITOR = ((600, 8), (86400, 30))
VISITORS = 20000  # Visiteurs suivis à la fois, pour borner la mémoire sous une attaque.
_NUMBERS = ("zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf")


def visitor(environ) -> str:
    """Adresse du visiteur, vue par le serveur frontal ; un réseau IPv6 /64 compte pour un seul visiteur.

    Le service n'écoute que le serveur frontal : la dernière adresse de `X-Forwarded-For` est celle qu'il a lui-même vue,
    les précédentes viennent du visiteur et ne comptent pas.
    """
    seen = environ.get("HTTP_X_FORWARDED_FOR", "").rpartition(",")[2].strip() or environ.get("REMOTE_ADDR", "")
    try:
        address = ip_address(seen)
    except ValueError:
        return "inconnu"
    address = getattr(address, "ipv4_mapped", None) or address  # `::ffff:192.0.2.1` est le visiteur 192.0.2.1.
    return str(ip_network((address, 64), strict=False).network_address) if address.version == 6 else str(address)


class Gate:
    """Question posée avec le formulaire, et compte des demandes par visiteur. En mémoire : un redémarrage les oublie."""

    def __init__(self, now):
        self._now, self._secret, self._lock = now, token_bytes(32), Lock()
        self._used, self._requests = {}, {}

    def _sign(self, issued: str, nonce: str, answer: str) -> str:
        return digest(self._secret, f"nebula/question/1/{issued}/{nonce}/{answer}".encode("utf-8"), "sha256").hex()

    def question(self) -> tuple[str, str]:
        """(question, jeton). Le jeton ne contient pas la réponse : il la signe."""
        a, b = 1 + randbelow(9), 1 + randbelow(9)
        issued, nonce = str(int(self._now())), token_urlsafe(9)
        return f"Combien font {_NUMBERS[a]} plus {_NUMBERS[b]} ?", f"{issued}.{nonce}.{self._sign(issued, nonce, str(a + b))}"

    def answered(self, token: str, answer: str) -> bool:
        """La réponse est juste, le formulaire récent, et ce jeton n'a encore jamais servi. Un essai, juste ou non, l'use."""
        issued, _, rest = token.partition(".")
        nonce, _, mark = rest.partition(".")
        answer, now = answer.strip(), self._now()
        if not fullmatch(r"[0-9]{1,12}", issued) or not 0 <= now - int(issued) <= QUESTION_LIFETIME:
            return False
        mark = mark.encode("utf-8")
        # Le jeton vient d'ici s'il signe une des sommes possibles : seul un tel jeton est retenu comme usé.
        fits = [value for value in range(2, 19) if compare_digest(mark, self._sign(issued, nonce, str(value)).encode("ascii"))]
        if not fits:
            return False
        with self._lock:
            for old in [key for key, limit in self._used.items() if limit < now]:
                del self._used[old]
            if nonce in self._used:
                return False
            self._used[nonce] = int(issued) + QUESTION_LIFETIME
        return bool(fullmatch(r"[0-9]{1,3}", answer)) and int(answer) == fits[0]

    def allowed(self, who: str) -> bool:
        """Compte cette demande, sauf si le visiteur en a déjà trop fait."""
        now, longest = self._now(), max(span for span, _ in REQUESTS_PER_VISITOR)
        with self._lock:
            while self._requests and next(iter(self._requests.values()))[-1] <= now - longest:
                del self._requests[next(iter(self._requests))]  # Rangé du plus ancien au plus récent : rien à parcourir.
            if who not in self._requests and len(self._requests) >= VISITORS:
                # Mémoire bornée : le visiteur vu depuis le plus longtemps est oublié, un nouveau venu n'est jamais refusé pour cela.
                del self._requests[next(iter(self._requests))]
            times = self._requests.pop(who, None) or deque()
            self._requests[who] = times  # Remis en fin : le dictionnaire reste rangé du plus ancien au plus récent.
            while times and times[0] <= now - longest:
                times.popleft()
            if any(sum(moment > now - span for moment in times) >= limit for span, limit in REQUESTS_PER_VISITOR):
                return False
            times.append(now)
            return True


def _request_form(route, notice="", *, mail=True, signup=False, intro="", question=("", ""), address=""):
    if not mail:
        return _page("Se connecter", f'{intro}{notice}<p>L’envoi des courriels est coupé sur ce site : aucun lien ne peut être '
                     'demandé ici. Demandez votre lien de connexion à l’organisateur de la partie.</p>')
    return _page("Se connecter ou créer un compte" if signup else "Se connecter",
                 f'{intro}{notice}<form method="post" class="order-form" action="{escape(route)}">'
                 '<label>Votre adresse de courriel <input type="email" name="adresse" autocomplete="email" '
                 f'maxlength="254" value="{escape(address, quote=True)}" required></label>'
                 f'<label>{escape(question[0])} Répondez en chiffres. <input type="text" name="reponse" inputmode="numeric" '
                 'maxlength="2" autocomplete="off" required></label>'
                 f'<input type="hidden" name="jeton" value="{escape(question[1], quote=True)}">'
                 # Champ piège : invisible et hors du parcours au clavier, seul un robot le remplit.
                 '<p hidden><label>Ne rien écrire ici <input type="text" name="site" tabindex="-1" autocomplete="off"></label></p>'
                 '<button type="submit">Recevoir un lien</button></form>'
                 '<p class="muted">Nebula n’utilise pas de mot de passe : un lien arrive par courriel.'
                 f'{" Une adresse nouvelle reçoit un compte. Les autres joueurs ne la voient jamais. Une fois connecté, l’écran « Mon compte » dit ce que le site garde et permet de supprimer le compte." if signup else ""}</p>')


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

    gate = Gate(store._now)

    def form_page(notice="", address=""):
        return _request_form(f"{prefix}/connexion", notice, mail=mail, signup=signup, intro=intro(),
                             question=gate.question() if mail else ("", ""), address=address)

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
        value, fields = "", {}
        if method == "POST":
            asked = {"adresse", "jeton", "reponse", "site"} if path == "/connexion" and mail else {field}
            fields = _body(environ, max_fields=len(asked), allow_blank=True)
            if fields.keys() != asked:
                raise PlayerAccessDenied()
            value = fields[field]
        if path == "/connexion":
            if method != "POST":
                return _response(start_response, "200 OK", form_page(), **reply)
            if not mail:  # Ne rien mettre en file : le lien partirait longtemps après, au prochain réglage.
                return _response(start_response, "200 OK", form_page(), **reply)
            if not gate.allowed(visitor(environ)):
                _LOG.warning("demandes de connexion suspendues pour un visiteur : trop de demandes")
                return _response(start_response, "429 Too Many Requests", _page(
                    "Trop de demandes", "<p>Trop de liens de connexion ont été demandés depuis votre accès. Réessayez "
                    "plus tard.</p>"), **reply)

            def sent(full=False):
                # Même réponse pour toutes les adresses : ne pas révéler qui est invité.
                return _response(start_response, "200 OK", _page(
                    "Consultez vos courriels", f"<p>Si cette adresse est {'valable' if signup else 'invitée'}, "
                    "un lien de connexion lui est envoyé. "
                    "Il fonctionne une seule fois, pendant 30 minutes.</p>"
                    "<p>Rien reçu ? Regardez dans les indésirables, puis attendez une minute avant de redemander un lien.</p>" + (
                        "<p class=\"blocking\">Trop de comptes viennent d’être créés : si vous n’en avez pas encore, réessayez dans une "
                        "heure. Un compte existant reçoit son lien.</p>" if full else "")), **reply)

            if fields["site"]:  # Un robot a rempli le champ piège : même réponse qu'à tout le monde, sans rien envoyer.
                _LOG.warning("demande de connexion écartée : champ piège rempli")
                return sent()
            if not gate.answered(fields["jeton"], fields["reponse"]):
                return _response(start_response, "422 Unprocessable Entity", form_page(
                    '<p class="blocking" role="alert">La réponse à la question n’est pas la bonne, ou la page était ouverte '
                    "depuis trop longtemps. Répondez à la nouvelle question.</p>", value[:254]), **reply)
            full = signup and store.signup_full()
            if full:
                _LOG.warning("création de comptes suspendue : trop de nouvelles adresses")
            store.request_link(value, f"{root}/entrer", signup=signup)
            return sent(full)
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
