"""Adresses de l'écran de jeu : à chacune son écran ou son action (NBL-D370).

Tout vient du rapport publié au joueur, de son brouillon et de son carnet privé. Le service de tours reste seul juge du
dépôt. Une commande refusée ramène à l'écran avec un message : elle ne coupe jamais le jeu.
"""

import logging
from functools import partial
from typing import Optional
from urllib.parse import parse_qs, urlencode

from nebula.partie.annexes import Annexes
from nebula.partie.drafts import DraftStorage, DraftUnavailable
from nebula.partie.durable import DurabilityError
from nebula.partie.forecast import ForecastUnavailable, forecast
from nebula.partie.nbt import NbtError, clean, decode, parse
from nebula.partie.publication import PlayerAccessDenied
from . import board_pages as pages
from .answers import Answer, go, ok
from .board_actions import Actions
from .desk import Desk
from .desks import Desks, Stale
from .diplomacy_web import diplomacy_page
from .draft_web import _body, _number, _params
from .faith_odds import FIELDS as FAITH_FIELDS
from .legacy_web import POSTS as LEGACY_POSTS, legacy_post
from .map_page import map_page
from .order_actions import change_draft, send_orders
from .replay_web import replay_screen
from .rulebook import READINGS
from .team import team_page
from .uploads import multipart


_SCREENS = frozenset(("/bilan", "/carte", "/envoi", "/joueurs", "/messages", "/aide", *READINGS, "/simulation",
                      "/equipe", "/simulateur", "/fichiers", "/fichiers/voir", "/classement", "/revoir"))
_POSTS = frozenset(("/carte", "/carte/note", "/carte/ecarter", "/carte/placer", "/carte/envoyer", "/carte/mode",
                    "/envoi", "/joueurs/note", "/joueurs/declarer", "/messages", "/messages/anonyme", "/messages/fiche",
                    "/messages/arbitre", "/equipe/partager", "/fichiers", "/fichiers/retirer")) | LEGACY_POSTS
# Adresses de l'ancienne interface, gardées pour les signets.
_OLD_REPORTS = frozenset(("/", "/rapport", "/ordres", "/archive"))
_MOVED = {"/depot": "/envoi", "/diplomatie": "/messages"}
PATHS = _SCREENS | _POSTS | _OLD_REPORTS | _MOVED.keys()

_LOG = logging.getLogger("nebula")
_RETURNS = {"envoi": "/envoi", "joueurs": "/joueurs", "equipe": "/equipe"}
_REFUSALS = {  # Refus du carnet, et le message à montrer.
    "carnet_plein": "plein", "trop_de_fichiers": "plein", "trop_de_messages": "trop",
    "trop_de_fiches": "trop_fiches", "trop_de_reponses": "trop_reponses",
}


class Board:
    def __init__(self, source, drafts: DraftStorage, annexes: Annexes, conversations, clock,
                 home: Optional[str] = None):
        self._desks = Desks(source, drafts, annexes, conversations, clock, home)
        self._actions = Actions(self._desks)
        self._screens = {
            "/aide": self._help, "/simulateur": self._simulator, "/fichiers": self._files,
            "/fichiers/voir": self._imported, "/equipe": self._team, "/joueurs": self._players, "/envoi": self._sending,
            "/simulation": self._simulation,
            **{path: partial(self._reading, reading) for path, reading in READINGS.items()},
        }

        # Ces adresses lisent elles-mêmes ce que le navigateur envoie : un fichier, une conversation, un long texte.
        self._readers = {
            "/fichiers": self._upload, "/messages": lambda environ, desk: self._messages(environ, desk, None, {}),
            **dict.fromkeys(LEGACY_POSTS, lambda environ, desk: legacy_post(self._desks, desk, environ)),
        }

    def handle(self, environ, account: str, base: str) -> Answer:
        """Lève `PlayerAccessDenied`, `DraftUnavailable` ou `ValueError` si rien n'est à montrer."""
        path = environ["PATH_INFO"]
        if environ["REQUEST_METHOD"] == "POST":
            if path not in _POSTS:
                raise PlayerAccessDenied()
            return self._post(environ, path, account, base)
        query = environ.get("QUERY_STRING", "")
        if path in ("/classement", "/revoir") or path in ("/", "/archive") and not query:
            finished = self._finished_game(path, query, account, base)
            if finished is not None:
                return finished
        moved = _moved(path, query)
        if moved is not None:
            return go(f"{base}{moved[0]}", **moved[1])
        values = _params(query, 4096, max_fields=16, allow_blank=True)
        code = values.pop("avis", None)
        if path == "/carte":
            return map_page(self._desks, values, code, account, base)
        if path == "/bilan":
            if values.keys() - {"tour"}:
                raise PlayerAccessDenied()
            turn = _number(values["tour"]) if values else None
            return ok(pages.account_page(self._desks.desk(base, account, turn)))
        desk = self._desks.desk(base, account)
        if path == "/messages":
            return self._messages(environ, desk, code, values)
        return self._screens[path](desk, code, values)

    # ---------------------------------------------------------------------------------------------- lectures

    def _finished_game(self, path: str, query: str, account: str, base: str) -> Optional[Answer]:
        """Classement et relecture d'une partie terminée. Rien pour l'accueil d'une partie en cours."""
        source = self._desks.source
        if path == "/revoir":
            read, last = getattr(source, "replay", None), source.own_archive(account)
            if not callable(read) or last is None:  # Partie en cours : rien de l'univers entier ne se lit.
                return go(f"{base}/carte")
            title, head, body = replay_screen(source, lambda turn: read(account, turn), base, query, last.turn)
            return ok(pages.replay_page(self._desks.desk(base, account), title, body, **head))
        read = getattr(source, "final_standings", None)  # Refusé à qui ne joue pas cette partie.
        standings = read(account) if callable(read) else None
        if path != "/classement":  # Partie terminée : l'accueil de la partie est son classement.
            return None if standings is None else go(f"{base}/classement")
        if standings is None:
            return go(f"{base}/carte")
        return ok(pages.standings_page(self._desks.desk(base, account), standings))

    @staticmethod
    def _alone(values: dict[str, str]) -> None:
        """Cet écran ne prend aucun réglage dans son adresse."""
        if values:
            raise PlayerAccessDenied()

    def _help(self, desk: Desk, code: Optional[str], values: dict[str, str]) -> Answer:
        self._alone(values)
        return ok(pages.help_page(desk))

    def _reading(self, reading, desk: Desk, code: Optional[str], values: dict[str, str]) -> Answer:
        self._alone(values)
        return ok(pages.reading_page(desk, reading))

    def _players(self, desk: Desk, code: Optional[str], values: dict[str, str]) -> Answer:
        if "joueur" not in values or values.keys() - {"joueur", "voir"}:
            self._alone(values)
            return ok(pages.players_page(desk, code))
        if values["joueur"] not in pages.known_players(desk):
            return go(f"{desk.base}/joueurs")
        return ok(pages.players_page(desk, code, values["joueur"], values.get("voir", "observations")))

    def _team(self, desk: Desk, code: Optional[str], values: dict[str, str]) -> Answer:
        if desk.archive is not None or not desk.diplomacy:  # Partie terminée : « Revoir » montre l'univers entier.
            return go(f"{desk.base}/carte")
        if values.keys() - {"monde"}:
            raise PlayerAccessDenied()
        others = self._desks.shared_reports(desk)
        starts = frozenset(filter(None, map(self._desks.start, others)))
        return ok(team_page(desk, tuple(others.values()), values.get("monde"), code, starts))

    def _sending(self, desk: Desk, code: Optional[str], values: dict[str, str]) -> Answer:
        self._alone(values)
        return go(f"{desk.base}/carte") if desk.context is None else ok(pages.send_page(desk, code))

    def _simulation(self, desk: Desk, code: Optional[str], values: dict[str, str]) -> Answer:
        self._alone(values)
        return go(f"{desk.base}/carte") if desk.context is None else ok(pages.forecast_page(desk, self._forecast(desk)))

    def _forecast(self, desk: Desk):
        """Le tour simulé sur ce que sait le joueur (NBL-D425), ou rien si le moteur ne sait pas le jouer."""
        fiche = self._desks.source.own_fiche(desk.account)
        if fiche is None:
            return None
        blocked = frozenset(ident for d in desk.review.diagnostics if d.severity == "erreur" for ident in d.orders)
        try:
            return forecast(desk.report, desk.profile, fiche, desk.draft.orders, desk.player_notes, blocked=blocked)
        except ForecastUnavailable:
            _LOG.info("simulation impossible", exc_info=True)
            return None

    def _simulator(self, desk: Desk, code: Optional[str], values: dict[str, str]) -> Answer:
        """Les champs vides prennent leur valeur de départ ; les autres sont ramenés entre leurs bornes."""
        asked, converting = "cas" in values, values.pop("calcul", None) == "conversion"
        faith_asked = converting and any(row[0] in values for row in FAITH_FIELDS)
        faith = {name: _bounded(values.pop(name, ""), low, high, start) for name, _, low, high, start in FAITH_FIELDS}
        numbers = {}
        for side, car in (("a", desk.car or 1), ("b", 1)):
            starts = {"car": car, "vc": 0, "vt": 0, "cargo": 0}
            for name, _, low, high in pages.SIDES:
                numbers[f"{side}_{name}"] = _bounded(values.pop(f"{side}_{name}", ""), low, high, starts.get(name, 1))
        case = values.pop("cas", "echange")
        if values or case not in pages.CASES:
            raise PlayerAccessDenied()
        return ok(pages.simulator_page(desk, numbers, case, asked, faith, faith_asked, converting))

    def _files(self, desk: Desk, code: Optional[str], values: dict[str, str]) -> Answer:
        self._alone(values)
        return ok(pages.files_page(desk, self._desks.annexes.files(desk.account), code))

    def _imported(self, desk: Desk, code: Optional[str], values: dict[str, str]) -> Answer:
        stored = self._desks.annexes.file(desk.account, values.get("id", ""))
        if stored is None or values.keys() - {"id", "monde"}:
            raise PlayerAccessDenied()
        if stored.kind == "txt":
            return ok(pages.text_page(desk, stored))
        return ok(pages.imported_page(desk, stored, parse(stored.content), values.get("monde")))

    def _messages(self, environ, desk: Desk, code: Optional[str], values: dict[str, str]) -> Answer:
        reading = environ["REQUEST_METHOD"] == "GET"
        if not desk.may_talk:  # Sans diplomatie, ou partie terminée : seul l'arbitre est joignable.
            if not desk.may_write_referee or environ["REQUEST_METHOD"] == "POST" or values:
                return go(f"{desk.base}/carte")
            if reading:
                self._desks.mark_read(desk, "arbitre")
            return ok(pages.referee_page(desk, code))
        environ = {**environ, "QUERY_STRING": urlencode(values)}
        desk.anonymous = self._desks.annexes.anonymous_for(desk.view.game, desk.view.player)
        tab = pages.messages_tab(desk, code, "fil" in values)
        if reading and (tab != "conversations" or values.get("fil") in desk.unread):
            self._desks.mark_read(desk, tab, values.get("fil"))
        return diplomacy_page(environ, self._desks.source, self._desks.talks, desk.account, f"{desk.base}/messages",
                              self._desks.secret, pages.messages_page(desk, code, tab))

    # ---------------------------------------------------------------------------------------------- écritures

    def _post(self, environ, path: str, account: str, base: str) -> Answer:
        desk = self._desks.desk(base, account)
        if path in self._readers:
            return self._readers[path](environ, desk)
        form = _body(environ, max_fields=16, limit=32768)
        back = form.pop("retour", "") if path in ("/carte", "/carte/ecarter", "/equipe/partager") else ""
        target = f"{base}{_RETURNS.get(back, '/carte')}"
        extra = self._origin(desk, form, back)
        screen = target if path == "/carte" else f"{base}/{path.split('/')[1]}"
        try:
            if path == "/carte":
                return change_draft(self._desks, desk, form, target, extra)
            if path == "/envoi":
                return send_orders(self._desks, desk, form)
            code, place = self._actions.table[path](desk, form)
        except Stale:
            return go(target, **extra, avis="perime")
        except DurabilityError:  # Une panne d'écriture est un `ValueError`, pas une saisie fautive.
            raise
        except (DraftUnavailable, PlayerAccessDenied):
            return go(target, **extra, avis="indisponible")
        except (ValueError, KeyError) as error:
            placing = path == "/carte/placer"
            if placing:  # Le mode et le monde choisi restent, pour corriger la saisie.
                extra = {"placer": form.get("monde") or "oui"}
            return go(screen, **extra, avis=_refusal(error, placing=placing))
        if path == "/carte/ecarter" or path == "/equipe/partager" and back == "joueurs":
            return go(target, **extra, **place, avis=code)
        return go(screen, **place, avis=code)

    @staticmethod
    def _origin(desk: Desk, form: dict[str, str], back: str) -> dict:
        """L'onglet d'où vient l'action, et sur l'écran « Joueurs » la fiche du joueur : la page suivante y revient."""
        if back == "ordres":
            return {"voir": "ordres"}
        if back != "joueurs":
            return {}
        name = form.get("joueur") or form.get("cible")
        if name is None and desk.draft is not None:
            name = next((o.target for o in desk.draft.orders if o.id == form.get("ordre")), None)
        if name not in pages.known_players(desk):
            return {}
        return {"joueur": name, "voir": "partage" if "joueur" in form else "ordres"}

    def _upload(self, environ, desk: Desk) -> Answer:
        try:
            fields = multipart(environ)
            name, raw = fields.pop("fichier")
            self._desks.check(desk, {key: value.decode("utf-8") for key, (_, value) in fields.items()}, "fichier")
            text = decode(raw)
            try:
                turn = parse(text)
                kind, text = "nba" if turn.whole else "nbt", clean(text)
            except NbtError:
                if "[GENERAL]" in text or not text.strip():
                    raise
                kind, text = "txt", clean(text)
            name = name.replace("\\", "/").rpartition("/")[2].strip() or "sans nom"
            stored = self._desks.annexes.add_file(desk.account, name, kind, text)
        except Stale:
            return go(f"{desk.base}/fichiers", avis="perime")
        except (ValueError, KeyError) as error:
            full = error.args and error.args[0] == "trop_de_fichiers"
            return go(f"{desk.base}/fichiers", avis="plein" if full else "illisible")
        return go(f"{desk.base}/fichiers/voir", id=stored.id)


def _moved(path: str, query: str) -> Optional[tuple[str, dict]]:
    """Où mène maintenant une adresse qui n'est pas celle d'un écran."""
    if path in _OLD_REPORTS:
        old = parse_qs(query[:4096])
        return "/carte", {key: old[key][0] for key in ("tour", "monde") if key in old}
    if path in _MOVED:
        return _MOVED[path], {}
    if path in _POSTS and path.count("/") == 2:  # Adresse d'une action, rechargée après une panne.
        return f"/{path.split('/')[1]}", {}
    return None


def _refusal(error: Exception, *, placing: bool) -> str:
    """Le code du message à montrer pour une action refusée."""
    reason = error.args[0] if error.args else None
    if placing and reason in ("case_prise", "case_invalide", "perime"):
        return reason
    return _REFUSALS.get(reason, "saisie")


def _bounded(raw: str, low: int, high: int, start: int) -> int:
    return min(high, max(low, _number(raw, digits=9))) if raw else start
