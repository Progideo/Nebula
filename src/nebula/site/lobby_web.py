"""Adresses du hall et de son administration (NBL-D404 à NBL-D408, NBL-D490). Le compte vient de la connexion, jamais
du formulaire."""

from functools import partial
from hmac import compare_digest

from nebula.comptes.access import AccessStorageError
from nebula.ecrans.draft_web import _body, _number, _params
from nebula.ecrans.help import public_help
from nebula.ecrans.rulebook import READINGS, reading_links
from nebula.ecrans.page_frame import action_link
from nebula.ecrans.page_shell import POLICY, page
from nebula.ecrans.web import _response
from nebula.partie.publication import PlayerAccessDenied
from .game_pages import GamePages
from .lobby_actions import LobbyActions
from .lobby_records import LobbyError
from .lobby_texts import DELETION
from .player_pages import PlayerPages
from .user_pages import FILTERS, UserPages


_BODY_LIMIT = 32768  # Une liste d'adresses à inviter est longue.
_CONFLICTS = ("trop_tard", "complete", "pseudonyme_pris", "effectif_change", "tour_deja_clos")
# Actions des écrans « Utilisateurs ».
_PEOPLE = ("/admin/nommer", "/admin/destituer", "/admin/bloquer", "/admin/debloquer")


class LobbyPages(PlayerPages, UserPages, GamePages, LobbyActions):
    """Choisit l'écran ou l'action d'une adresse, et vérifie d'abord le droit d'administrer sous `/admin`."""

    def __call__(self, environ, start_response):
        method, account = environ["REQUEST_METHOD"], environ["REMOTE_USER"]
        location = None
        try:
            if method == "POST":
                status, body, location = self._post(environ, account)
            elif method in ("GET", "HEAD"):
                status, body = "200 OK", self._get(environ, account)
            else:
                status, body = "405 Method Not Allowed", self._screen(account, "Méthode non autorisée", "")
        except (PlayerAccessDenied, ValueError):
            back = action_link(f"{self._home}/", "Revenir aux parties", "retour", "bouton principal")
            status, body = "404 Not Found", self._screen(
                account, "Page introuvable", f'<div class="gros-boutons court">{back}</div>',
                lead="Cette page n’existe pas ou n’est plus à jour.")
        except AccessStorageError:
            status, body = "503 Service Unavailable", page("Service indisponible", (
                '<body class="page"><main><h1>Service indisponible</h1><p>Réessayez dans un instant.</p></main>'
                '</body>'))
        return _response(start_response, status, body, method=method, forms=True, policy=POLICY, location=location)

    def _get(self, environ, account: str) -> str:
        path, query = environ["PATH_INFO"], _params(environ.get("QUERY_STRING", ""), 1024)
        code = query.pop("avis", None)
        screen = {  # Par adresse et réglage attendu : aucun autre n'est admis.
            ("/",): lambda: self._lobby_page(account, code),
            ("/aide",): lambda: self._screen(account, "Comment jouer", public_help(), None, "/aide",
                                             lead="Les règles simplifiées.", actions=reading_links()),
            **{(path,): partial(self._screen, account, page.title, page.body, None, "/aide", **page.head)
               for path, page in READINGS.items()},
            ("/inscription", "partie"): lambda: self._entry_page(account, _number(query["partie"]), code),
            ("/compte",): lambda: self._account_page(account, code),
            ("/historique",): lambda: self._history_page(account),
            ("/historique", "partie"): lambda: self._past_game_page(account, _number(query["partie"])),
            ("/admin",): lambda: self._admin_page(account, code),
            ("/admin/nouvelle",): lambda: self._new_page(account, code),
            ("/admin/partie", "id"): lambda: self._game_page(account, _number(query["id"]), code),
            ("/admin/utilisateurs",): lambda: self._users_page(account, code),
            ("/admin/utilisateur", "compte"): lambda: self._user_page(account, query["compte"], code),
            ("/admin/blocage", "compte"): lambda: self._block_page(account, query["compte"]),
        }.get((path, *query))
        if screen is None:
            raise PlayerAccessDenied()
        if path.startswith("/admin"):
            self._administrator(account)
        return screen()

    def _post(self, environ, account: str):
        path = environ["PATH_INFO"]
        fields = _body(environ, max_fields=12, limit=_BODY_LIMIT)
        if not compare_digest(fields.pop("jeton", "").encode("utf-8"), self._token(account).encode("ascii")):
            raise PlayerAccessDenied()
        if path.startswith("/admin"):
            self._administrator(account)
        if path == "/admin/utilisateurs":
            # Une recherche ne change rien ; en POST, l'adresse cherchée n'entre pas dans les journaux du serveur.
            if fields.keys() != {"cherche", "montrer"} or fields["montrer"] not in FILTERS:
                raise PlayerAccessDenied()
            return "200 OK", self._users_page(account, None, sought=fields["cherche"], shown=fields["montrer"]), None
        action = self._actions().get(path)
        if action is None:
            raise PlayerAccessDenied()
        try:
            target = action(account, fields)
        except KeyError as error:
            raise PlayerAccessDenied() from error
        except LobbyError as error:
            code = error.args[0]
            status = "409 Conflict" if code in _CONFLICTS else "400 Bad Request"
            return status, self._refused(account, path, code, fields), None
        return "303 See Other", "", f"{self._home}{target}"

    def _refused(self, account: str, path: str, code: str, fields: dict[str, str]) -> str:
        """L'écran d'où vient l'action refusée, avec ce que la personne avait saisi."""
        if code in DELETION:
            return self._account_page(account, code)
        if path == "/inscription":
            return self._entry_page(account, _number(fields["partie"]), code, fields)
        if not path.startswith("/admin"):
            return self._lobby_page(account, code)
        if path in _PEOPLE:
            return self._users_page(account, code, fields, path)
        if "partie" in fields:
            return self._game_page(account, _number(fields["partie"]), code, fields)
        if path == "/admin/creer":
            return self._new_page(account, code, fields)
        return self._admin_page(account, code, fields)
