"""Connexion par mot de passe devant une application WSGI, qui reçoit alors `REMOTE_USER` (NBL-D343, NBL-D424).

Un courriel ne part que pour créer un compte ou remplacer un mot de passe oublié. La demande passe trois contrôles
avant (NBL-D418) : une question simple, un champ piège que seul un robot remplit, et un nombre de demandes limité par
visiteur. `AccessStore` plafonne ensuite les envois par adresse et pour tout le site.
"""

import logging
from re import fullmatch
from urllib.parse import parse_qs, urlsplit

from nebula.ecrans.draft_web import _body
from nebula.ecrans.page_shell import POLICY
from nebula.ecrans.web import _response
from nebula.partie.publication import PlayerAccessDenied
from .access import CONFIRM, RECOVER, SESSION_LIFETIME, AccessStorageError, AccessStore
from .access_guards import REQUESTS_PER_VISITOR, TRIES_PER_ADDRESS, TRIES_PER_VISITOR, Gate, Limiter, visitor
from .access_pages import CHANGE, ENTER, LEAVE, LOGIN, SIGN_UP, STOP, AccessPages, alert
from .passwords import weakness

_LOG = logging.getLogger("nebula")
FORBIDDEN, UNUSABLE, TOO_MANY = "403 Forbidden", "422 Unprocessable Entity", "429 Too Many Requests"


def with_access(app, store: AccessStore, base_url: str, *, secure: bool = True, mail: bool = True,
                signup: bool = False, intro=lambda: "", full=lambda kind: None):
    """Protège `app`. Seule la session décide du compte : un `REMOTE_USER` reçu d'ailleurs est toujours retiré.

    `signup` ouvre la création de compte à toute adresse. `intro` rend le HTML placé sous le formulaire de connexion.
    `full` est appelé, avec le type de courriel, quand le plafond du site vient d'arrêter ou d'atteindre ses envois.
    """
    base = urlsplit(base_url)
    if (base.scheme not in ("https", "http") or not base.netloc or base.query or base.fragment
            or secure and base.scheme != "https"):
        raise ValueError("adresse_publique_invalide")
    pages = AccessPages(base.path.rstrip("/"), signup=signup, mail=mail, intro=intro)
    door = Door(app, store, base_url.rstrip("/"), pages, secure=secure, full=full)

    def guarded(environ, start_response):
        try:
            return door.answer(environ, start_response)
        except (PlayerAccessDenied, ValueError):
            status, title = "400 Bad Request", "Demande invalide"
        except AccessStorageError:
            status, title = "503 Service Unavailable", "Connexion indisponible"
        return _response(start_response, status, pages.page(title, "<p>Réessayez dans un instant.</p>"),
                         method=environ["REQUEST_METHOD"], forms=True)

    return guarded


class Visit:
    """Une demande reçue, et de quoi y répondre."""

    def __init__(self, environ, start_response):
        self.environ, self.start_response = environ, start_response
        self.method, self.path = environ["REQUEST_METHOD"], environ.get("PATH_INFO")
        self.posted = self.method == "POST"
        self.session = self.account = None

    def fields(self, *names):
        fields = _body(self.environ, max_fields=len(names))
        if fields.keys() != set(names):
            raise PlayerAccessDenied()
        return fields

    def token(self) -> str:
        """Le jeton du lien reçu par courriel."""
        return parse_qs(self.environ.get("QUERY_STRING", "")[:4096]).get("jeton", [""])[0]

    def reply(self, page, status="200 OK", *, location=None, cookie=None, policy=None):
        def start(status, headers):
            return self.start_response(status, [*headers, ("Set-Cookie", cookie)] if cookie else headers)

        return _response(start, status, page, method=self.method, forms=True, location=location, policy=policy)


class Door:
    """La porte du site : elle répond aux pages de connexion, et ne laisse passer le reste qu'avec une session."""

    def __init__(self, app, store, root, pages, *, secure, full):
        self.app, self.store, self.root, self.pages, self.full = app, store, root, pages, full
        self.prefix = urlsplit(root).path
        # Le préfixe `__Host-` interdit à un autre sous-domaine de poser ce cookie ; il exige HTTPS.
        self.cookie, self.flags = ("__Host-nebula", "; Secure") if secure else ("nebula", "")
        self.gate = Gate(store._now)
        self.requests = Limiter(store._now, REQUESTS_PER_VISITOR)
        self.tries, self.tries_on = Limiter(store._now, TRIES_PER_VISITOR), Limiter(store._now, TRIES_PER_ADDRESS)
        self.public = {LOGIN: self.login, ENTER: self.enter, STOP: self.stop, LEAVE: self.leave,
                       **{path: self.ask for path in pages.asking}}

    def answer(self, environ, start_response):
        visit = Visit({key: value for key, value in environ.items() if key != "REMOTE_USER"}, start_response)
        if visit.path not in self.public:
            visit.session = self.session_of(visit.environ)
            visit.account = self.store.account(visit.session) if visit.session is not None else None
            if visit.account is None:
                page = self.pages.open_page(visit.path) if visit.method in ("GET", "HEAD") else None
                if page is not None:
                    return visit.reply(page, policy=POLICY)
                return visit.reply("", "303 See Other", location=f"{self.prefix}{LOGIN}")
            if visit.path != CHANGE:
                visit.environ["REMOTE_USER"] = visit.account
                return self.app(visit.environ, start_response)
        if visit.method not in ("GET", "HEAD", "POST") or visit.path == LEAVE and not visit.posted:
            return visit.reply(self.pages.page("Méthode non autorisée", ""), "405 Method Not Allowed")
        # Un autre site, même voisin, ne connecte ni ne déconnecte personne. Un navigateur ancien n'envoie pas cet
        # en-tête.
        if visit.posted and visit.environ.get("HTTP_SEC_FETCH_SITE", "same-origin") not in ("same-origin", "none"):
            raise PlayerAccessDenied()
        return self.public.get(visit.path, self.change)(visit)

    def session_of(self, environ):
        # Pas de `SimpleCookie` : un cookie mal formé d'un site voisin lui ferait ignorer celui-ci.
        for part in environ.get("HTTP_COOKIE", "").split(";"):
            name, _, value = part.strip().partition("=")
            if name == self.cookie and fullmatch(r"[A-Za-z0-9_-]{43}", value):
                return value
        return None

    def session_cookie(self, value, age):
        return f"{self.cookie}={value}; Path=/; Max-Age={age}; HttpOnly; SameSite=Lax{self.flags}"

    def let_in(self, visit, session):
        cookie = self.session_cookie(session, int(SESSION_LIFETIME.total_seconds()))
        return visit.reply("", "303 See Other", location=f"{self.prefix}/", cookie=cookie)

    def leave(self, visit):
        session = self.session_of(visit.environ)
        if session is not None:
            self.store.leave(session)
        return visit.reply("", "303 See Other", location=f"{self.prefix}{LOGIN}", cookie=self.session_cookie("", 0))

    def login(self, visit):
        if not visit.posted:
            return visit.reply(self.pages.login())
        fields = visit.fields("adresse", "motdepasse")
        who, address = visitor(visit.environ), fields["adresse"].strip().lower()[:254]
        if not self.tries.allowed(who) or not self.tries_on.allowed(address):
            _LOG.warning("essais de mot de passe suspendus : trop d'essais")
            notice = alert("Trop d’essais. Réessayez dans un quart d’heure, ou passez par le lien du mot de passe "
                           "oublié.")
            return visit.reply(self.pages.login(notice, address), TOO_MANY)
        session = self.store.login(address, fields["motdepasse"])
        if session is None:  # Même réponse pour une adresse inconnue.
            notice = alert("Cette adresse et ce mot de passe ne vont pas ensemble.")
            return visit.reply(self.pages.login(notice, address), FORBIDDEN)
        self.tries.give_back(who)
        self.tries_on.forget(address)
        return self.let_in(visit, session)

    def ask(self, visit):
        """Demander un lien par courriel, pour créer un compte ou remplacer un mot de passe oublié."""
        if not visit.posted or not self.pages.mail:  # Envoi coupé : ne rien garder, le lien partirait longtemps après.
            return visit.reply(self.pages.ask(visit.path, self.gate.question))
        fields = visit.fields("adresse", "jeton", "reponse", "site")
        if not self.requests.allowed(visitor(visit.environ)):
            _LOG.warning("demandes de lien suspendues pour un visiteur : trop de demandes")
            return visit.reply(self.pages.page("Trop de demandes", (
                "<p>Trop de liens ont été demandés depuis votre accès. Réessayez plus tard.</p>")), TOO_MANY)
        if fields["site"]:  # Un robot a rempli le champ piège : même réponse qu'à tout le monde, sans rien envoyer.
            _LOG.warning("demande de lien écartée : champ piège rempli")
            return visit.reply(self.pages.sent(visit.path))
        if not self.gate.answered(fields["jeton"], fields["reponse"]):
            notice = alert("La réponse à la question n’est pas la bonne, ou la page était ouverte depuis trop "
                           "longtemps. Répondez à la nouvelle question.")
            page = self.pages.ask(visit.path, self.gate.question, notice, fields["adresse"][:254])
            return visit.reply(page, UNUSABLE)
        return visit.reply(self.pages.sent(visit.path, self.send_link(fields["adresse"], visit.path == SIGN_UP)))

    def send_link(self, address, creation) -> str:
        """Demande l'envoi. Rend l'avertissement à montrer si le plafond du jour était déjà atteint."""
        kinds = (CONFIRM, RECOVER)
        was_full = any([self.store.full(kind) for kind in kinds])
        self.store.request_link(address, self.root, signup=creation)
        for kind in kinds:
            if self.store.full(kind):
                _LOG.warning("plafond de courriels atteint pour aujourd'hui : %s", kind)
                self.full(kind)
        return alert("Le site a atteint son nombre de courriels du jour : si rien n’arrive, réessayez demain."
                     ) if was_full else ""

    def stop(self, visit):
        if not visit.posted:  # Ouvrir le lien ne fait rien : certaines messageries le visitent.
            return visit.reply(self.pages.stop(visit.token()))
        if self.store.stop(visit.fields("jeton")["jeton"]):
            return visit.reply(self.pages.stopped())
        return visit.reply(self.pages.not_stopped(), FORBIDDEN)

    def enter(self, visit):
        """Le lien reçu. L'ouvrir ne l'utilise pas : certaines messageries le visitent avant le joueur."""
        fields = visit.fields("jeton", "motdepasse", "encore") if visit.posted else {"jeton": visit.token()}
        token, address = fields["jeton"], self.store.ticket_address(fields["jeton"])
        if address is None:
            return visit.reply(self.pages.expired(), FORBIDDEN)
        if not visit.posted:
            return visit.reply(self.pages.choose(token, address))
        wrong = password_problem(fields, address)
        if wrong is not None:
            return visit.reply(self.pages.choose(token, address, alert(wrong)), UNUSABLE)
        session = self.store.enter(token, fields["motdepasse"])
        if session is None:
            return visit.reply(self.pages.expired(), FORBIDDEN)
        self.tries_on.forget(address)
        return self.let_in(visit, session)

    def change(self, visit):
        address, known = self.store.address(visit.account) or "", self.store.has_password(visit.account)
        if not visit.posted:
            return visit.reply(self.pages.change(address, known))
        fields = visit.fields("actuel", "motdepasse", "encore")
        wrong, status = password_problem(fields, address), UNUSABLE
        if wrong is None:
            if known and not self.tries_on.allowed(address):
                wrong, status = "Trop d’essais. Réessayez dans un quart d’heure.", TOO_MANY
            elif not self.store.change_password(visit.account, visit.session, fields["actuel"], fields["motdepasse"]):
                wrong, status = "Le mot de passe actuel n’est pas le bon.", FORBIDDEN
        if wrong is not None:
            return visit.reply(self.pages.change(address, known, alert(wrong)), status)
        self.tries_on.forget(address)
        return visit.reply(self.pages.changed())


def password_problem(fields, address):
    """Ce qui empêche de garder le mot de passe saisi, ou rien."""
    if fields["motdepasse"] != fields["encore"]:
        return "Les deux saisies sont différentes."
    return weakness(fields["motdepasse"], address)
