"""Adresses du tutoriel, derrière la connexion du site. L’écran de jeu ne reçoit que le compte fictif."""

from functools import cache
from hmac import digest
from importlib import import_module
import logging
from pkgutil import iter_modules
from secrets import token_bytes

from nebula.ecrans.board_web import PATHS
from nebula.ecrans.draft_web import _body
from nebula.ecrans.page_shell import POLICY, page
from nebula.ecrans.web import _response
import nebula.tutoriel.scenarios as scenarios
import nebula.tutoriel.introduction as introduction
from .games import Games
from .guide import Forms, Guide, confirmation, insert, styled, unavailable
from .progress import lesson, progress
from .scenario import ACCOUNT

_LOG = logging.getLogger("nebula")
_ACTIONS = {"demarrer", "jouer", "continuer", "recommencer", "refaire"}
_READ_ONLY = {"", *introduction.PAGES}
_ROUTES = _READ_ONLY | _ACTIONS | {path.removeprefix("/") for path in PATHS}


@cache
def _catalogue():
    """Seuls les fichiers livrés dans scenarios/ sont des scénarios. Aucune adresse ne sert de nom de module."""
    return {name: f"{scenarios.__name__}.{name}" for _, name, package in iter_modules(scenarios.__path__)
            if not package and name.isidentifier() and not name.startswith("_")}


class Reply:
    """Retenir les en-têtes jusqu’à ce que le guide et la longueur de la page soient connus."""

    def __init__(self, method):
        self.method = method

    def start(self, status, headers):
        self.status, self.headers = status, headers

    def message(self, status, html="", location=None):
        self.body = b"".join(_response(self.start, status, html, method=self.method, policy=POLICY,
                                       forms=True, location=location))
        return self

    def redirect(self, location):
        return self.message("303 See Other", location=location)

    def reject(self, status="404 Not Found"):
        return self.message(status, page("Tutoriel", '<body class="page"><main><h1>Demande indisponible</h1>'
                                        '<p>Revenez au tutoriel depuis Mes parties.</p></main></body>'))

    def send(self, start_response):
        start_response(self.status, self.headers)
        return [b"" if self.method == "HEAD" else self.body]


class Tutorial:
    def __init__(self, folder, source, clock, home):
        self._home, self._secret = home, token_bytes(32)
        self._games = Games(folder, source, clock, home)

    def __call__(self, environ, start_response):
        reply = Reply(environ["REQUEST_METHOD"])
        try:
            self._route(environ, reply)
        except Exception:
            # Un support en panne ou un scénario illisible ne coupe ni la connexion ni les autres parties.
            _LOG.exception("tutoriel : demande impossible")
            reply.reject("503 Service Unavailable")
        return reply.send(start_response)

    def _route(self, environ, reply):
        account = environ.get("REMOTE_USER")
        path = environ.get("PATH_INFO", "")
        if not account or not (path == "/tutoriel" or path.startswith("/tutoriel/")):
            return reply.reject()
        name, _, rest = path.removeprefix("/tutoriel").removeprefix("/").partition("/")
        module = _catalogue().get(name or "general")
        if not module or (not name and rest) or rest not in _ROUTES:
            return reply.reject()
        if (rest in _ACTIONS and reply.method != "POST"
                or rest in _READ_ONLY and reply.method not in ("GET", "HEAD")):
            return reply.reject("405 Method Not Allowed")
        fields = {}
        if rest in _ACTIONS:
            try:
                fields = _body(environ, max_fields=2, limit=256)
            except ValueError:
                return reply.reject("403 Forbidden")
            if fields.keys() != {"jeton", "tour"} or not fields["jeton"]:
                return reply.reject("403 Forbidden")
        scenario = import_module(module)
        base = f"{self._home}/tutoriel/{name or 'general'}"
        inside = {**environ, "SCRIPT_NAME": base, "PATH_INFO": "/" + rest, "REMOTE_USER": ACCOUNT}
        with self._games.session(account, scenario) as session:
            def forms(number):
                key = digest(self._secret, f"{account}\0{session.generation}".encode(), "sha256")
                return Forms(base, key, number)

            visit = Visit(session, scenario, forms, reply, self._home)
            try:
                return visit.answer(inside, rest, fields)
            except Exception:
                _LOG.exception("tutoriel %s : partie illisible ou en panne", name or "general")
                return reply.message("503 Service Unavailable", unavailable(forms(0), self._home))


class Visit:
    def __init__(self, session, scenario, forms, reply, home):
        self.session, self.scenario, self.forms = session, scenario, forms
        self.reply, self.home = reply, home

    def answer(self, environ, action, fields):
        if action in introduction.PAGES:
            html = introduction.present(action, self.forms(0), self.scenario, self.home, self.session.started)
            self.reply.message("200 OK", html)
            self.reply.body, self.reply.headers = styled(html, self.reply.headers, introduction.STYLE)
            return self.reply
        if action == "demarrer":
            if self.session.started or not self.forms(0).accepts(fields, action):
                return self.reply.reject("403 Forbidden")
            self.session.restart()
            return self.reply.redirect(self.forms(1).base + "/carte")
        if action in _ACTIONS:
            if action == "recommencer" and self.forms(0).accepts(fields, action):
                # Le formulaire de récupération reste utilisable sans ouvrir la partie endommagée.
                self.session.restart()
                return self.reply.redirect(self.forms(1).base + "/carte")
            if not self.session.started:
                return self.reply.reject("403 Forbidden")
            return self._act(environ, action, fields)
        if not self.session.started:
            return self.reply.redirect(self.forms(0).base + "/introduction")
        game = self.session.open()
        if not action:
            end = game.source.own_archive(ACCOUNT)
            return self.reply.redirect(self.forms(1).base + ("/classement" if end else "/carte"))
        return self._screen(game, environ)

    def _act(self, environ, action, fields):
        game = self.session.open()
        state = progress(game)
        forms = self.forms(state.number)
        sign = confirmation(state) if action == "continuer" else action
        if not forms.accepts(fields, sign):
            return self.reply.reject("403 Forbidden")
        if action == "recommencer":
            self.session.restart()
            return self.reply.redirect(forms.base + "/carte")
        if action == "refaire" and self.session.can_retry:
            self.session.retry()
            return self.reply.redirect(forms.base + "/carte")
        if action not in ("jouer", "continuer") or state.number > self.scenario.TURNS:
            return self.reply.reject()
        if action == "jouer" and state.unsent:
            review = dict(environ, REQUEST_METHOD="GET", PATH_INFO="/envoi", QUERY_STRING="")
            return self._screen(game, review, warning=True)
        game.play(state.number)
        return self.reply.redirect(forms.base + ("/classement" if state.number == self.scenario.TURNS else "/bilan"))

    def _screen(self, game, environ, warning=False):
        reply = self.reply
        # Pour HEAD, calculer la même longueur que pour GET sans enregistrer de lecture dans le guide.
        request = dict(environ, REQUEST_METHOD="GET") if reply.method == "HEAD" else environ
        reply.body = b"".join(game.app(request, reply.start))
        if reply.status.startswith("503"):
            _LOG.error("tutoriel : écran %s indisponible", environ["PATH_INFO"])
            return reply.message(reply.status, unavailable(self.forms(0), self.home))
        if b'<header id="entete">' not in reply.body or "text/html" not in dict(reply.headers)["Content-Type"]:
            return reply
        state = progress(game)
        guide = Guide(self.forms(state.number), self.scenario.TURNS, self.home, self.session.can_retry)
        step = lesson(game, self.scenario, state, environ)
        reply.body, reply.headers = insert(reply.body, reply.headers, guide.render(step, state, warning))
        return reply
