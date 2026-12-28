"""Écrans de l'arbitre d'une partie : la suivre tour par tour et écrire à un joueur (NBL-D499 et D500).

Le site vérifie avant chaque demande que ce compte arbitre la partie et n'y joue pas. Rien ici ne change la partie. L'arbitre
ne voit que les tours publiés : ni les ordres du tour ouvert, ni les brouillons, ni les notes, ni les messages entre joueurs.
"""

from hmac import compare_digest, digest
from html import escape
from json import dumps
import logging
from secrets import token_bytes
from urllib.parse import urlencode

from nebula.comptes.access import AccessStorageError
from nebula.ecrans.board_html import NOTICES, plural
from nebula.ecrans.board_icons import icon
from nebula.ecrans.board_style import POLICY, page
from nebula.ecrans.deposit_html import _time
from nebula.ecrans.diplomacy_html import referee_thread
from nebula.ecrans.draft_html import _hidden
from nebula.ecrans.draft_web import _body, _params
from nebula.ecrans.page_frame import banner, heading, sign_out, top_bar, unread
from nebula.ecrans.replay_web import replay_screen
from nebula.ecrans.web import _base, _response
from nebula.partie.annexes import MAX_TEXT, AnnexError, Annexes
from nebula.partie.durable import DurabilityError
from nebula.partie.publication import PlayerAccessDenied

_LOG = logging.getLogger("nebula")
_ALL = "Tous les joueurs"
_NOTES = {
    "remis": ("ok", "Message remis sur le site. Le courriel part dans la minute."),
    "sans_adresse": ("ok", "Message remis sur le site. Aucun courriel : ce joueur n’a plus de compte ou d’adresse où écrire."),
    "deja": ("ok", "Ce message venait d’être remis : il n’est pas parti une seconde fois."),
    "sans_courriel": ("blocking", "Message remis sur le site, mais le courriel n’a pas pu partir. N’envoyez pas le même message une seconde fois."),
    "saisie": NOTICES["saisie"],
}


class ArbiterPages:
    def __init__(self, source, annexes: Annexes, label: str, home: str, manage: str, tell):
        """`manage` : la page d'administration de la partie. `tell(comptes, texte)` : envoie un courriel à chacun et en rend le nombre."""
        self._tell = tell
        self._source, self._annexes, self._label, self._home, self._manage = source, annexes, label, home, manage
        self._secret = token_bytes(32)

    def __call__(self, environ, start_response):
        method, base = environ["REQUEST_METHOD"], _base(environ)
        reply = dict(method=method, forms=True, policy=POLICY)
        try:
            if method not in ("GET", "HEAD", "POST"):
                return _response(start_response, "405 Method Not Allowed", self._plain("Méthode non autorisée", "", base), **reply)
            status, body, location = self._handle(environ, method, base, environ["REMOTE_USER"])
            return _response(start_response, status, body, location=location, **reply)
        except (AnnexError, DurabilityError):
            return _response(start_response, "503 Service Unavailable", self._plain(
                "Service indisponible", "Votre dernière action n’a peut-être pas été enregistrée : réessayez dans un instant.", base), **reply)
        except (PlayerAccessDenied, ValueError):
            return _response(start_response, "404 Not Found", self._plain("Page introuvable", "Cette page n’existe pas ou n’est plus à jour.", base), **reply)

    @staticmethod
    def _plain(title: str, text: str, base: str) -> str:
        return page(title, f'<body class="page"><main><h1>{title}</h1><p>{text}</p><p><a href="{base}/revoir">Revenir à la partie</a></p></main></body>')

    def _handle(self, environ, method: str, base: str, account: str):
        path, query = environ["PATH_INFO"], environ.get("QUERY_STRING", "")
        latest = self._source.published()
        game = self._source.observe(latest).state.game
        if method == "POST":
            if path != "/messages":
                raise PlayerAccessDenied()
            return self._write(environ, base, account, game, latest)
        if path == "/" and not query:
            return "303 See Other", "", f"{base}/revoir"
        if path == "/revoir":
            title, head, body = replay_screen(self._source, self._source.observe, base, query, latest)
            return "200 OK", self._screen(base, game, "revoir", title, (
                "" if self._source.open_deadline() is None else
                banner("archive", "Ce que vous lisez ici est secret pour les joueurs", f"Les ordres du tour {latest + 1} se liront une fois ce tour joué."))
                + body, **head), None
        if path == "/messages":
            asked = _params(query, 1024)
            code = asked.pop("avis", None)
            if asked.keys() - {"joueur", "tous"} or len(asked) > 1 or asked.get("tous", "oui") != "oui":
                raise PlayerAccessDenied()
            return "200 OK", self._messages(base, account, game, latest, _ALL if "tous" in asked else None, asked.get("joueur"), code, method == "GET"), None
        raise PlayerAccessDenied()

    # ------------------------------------------------------------------------------------------------ messages

    def _players(self, latest: int) -> list[str]:
        """Joueurs à qui écrire : une place sans joueur n'a personne pour lire."""
        return sorted((name for name, _ in self._source.observe(latest).roles if not self._source.member(name).startswith("absent-")), key=str.casefold)

    def _token(self, account: str, game: str) -> str:
        return digest(self._secret, dumps((account, game, "arbitre")).encode("ascii"), "sha256").hex()

    def _write(self, environ, base: str, account: str, game: str, latest: int):
        form = _body(environ, max_fields=4, limit=32768)
        to, players = form.keys() - {"jeton", "message"}, self._players(latest)
        if (form.keys() - to != {"jeton", "message"} or to not in ({"joueur"}, {"tous"})
                or "joueur" in form and form["joueur"] not in players or form.get("tous", "oui") != "oui"
                or not compare_digest(form["jeton"].encode("utf-8"), self._token(account, game).encode("ascii"))):
            raise PlayerAccessDenied()
        # Les comptes se lisent avant d'écrire : une panne ensuite ferait passer un nouvel essai pour un second clic, sans courriel.
        members = {name: self._source.member(name) for name in ([form["joueur"]] if "joueur" in form else players)}
        try:
            told = self._annexes.write_players(game, members, form["message"])
            code = "remis" if told else "deja"
        except ValueError:  # Vide, ou plus long que le champ ne le permet.
            told, code = (), "saisie"
        if told:
            try:
                queued = self._tell([members[name] for name in told], form["message"].replace("\r\n", "\n").strip())
                code = "remis" if queued else "sans_adresse"
            except AccessStorageError:  # Le message est gardé : le joueur le lira en ouvrant la partie.
                _LOG.warning("courriel de l’arbitre non envoyé", exc_info=True)
                code = "sans_courriel"
        where = {"joueur": form["joueur"]} if "joueur" in form else {"tous": "oui"}
        return "303 See Other", "", f"{base}/messages?{urlencode({**where, 'avis': code})}"

    def _messages(self, base: str, account: str, game: str, latest: int, everyone, chosen, code, reading: bool) -> str:
        players, letters = self._players(latest), self._annexes.referee_messages(game)
        if chosen is not None and chosen not in players:
            raise PlayerAccessDenied()
        if chosen is not None and reading:
            self._annexes.read_referee(game, chosen, by_player=False)
        fresh = {name: sum(m.player == name and m.from_player and not m.read for m in letters) for name in players if name != chosen}
        count = {name: sum(m.player == name for m in letters) for name in players}
        rows = (f'<li><a href="{base}/messages?tous=oui"{" aria-current=\"page\"" if everyone else ""}><strong>{_ALL}</strong>'
                f'<small>{plural(len(players), "joueur")}</small></a></li>') + "".join(
            f'<li><a href="{escape(f"{base}/messages?{urlencode({"joueur": name})}")}"{" aria-current=\"page\"" if name == chosen else ""}><strong>{escape(name)}</strong>'
            f'{unread(fresh.get(name, 0))}<small>{plural(count[name], "message") if count[name] else "aucun message"}</small></a></li>' for name in players)
        kind, text = _NOTES.get(code, ("", ""))
        said = text and f'<p class="avis {kind}" role="{"alert" if kind == "blocking" else "status"}">{text}</p>'
        detail = '<section><h2>Écrire à un joueur</h2><p>Choisissez un joueur dans la liste, ou tous à la fois.</p></section>'
        if everyone:
            sent = {}
            for letter in letters:
                if not letter.from_player:
                    sent.setdefault((letter.at, letter.text), []).append(letter)
            detail = self._writing(base, account, game, _ALL, ("tous", "oui"), said, [found[0] for found in sent.values() if len(found) > 1], "tous les joueurs", (
                "Chaque joueur le reçoit séparément, sur le site et par courriel, sans voir à qui d’autre vous écrivez. Les réponses arrivent dans la conversation de chacun."))
        elif chosen is not None:
            detail = self._writing(base, account, game, chosen, ("joueur", chosen), said, [m for m in letters if m.player == chosen], chosen, (
                "Ce joueur seul le lit, sur le site et par courriel, et il peut vous répondre."))
        return self._screen(base, game, "messages", "Messages aux joueurs", (
            f'<div class="diplomacy"><div class="deux{" choisi" if everyone or chosen is not None else ""}"><section class="liste"><h2>Joueurs</h2><ul class="liste-choix">{rows}</ul></section>'
            f'<div class="detail-joueur"><p class="vers-liste"><a href="{base}/messages">← Liste des joueurs</a></p>{detail}</div></div></div>'))

    def _writing(self, base: str, account: str, game: str, title: str, to: tuple[str, str], said: str, letters, name: str, told: str) -> str:
        return (f'<section class="conversation"><h2>{escape(title)}</h2>{said}{referee_thread(letters, name)}'
                f'<form method="post" action="{base}/messages">{_hidden("jeton", self._token(account, game))}{_hidden(*to)}'
                f'<label>Votre message à {escape(name)} <textarea name="message" rows="4" maxlength="{MAX_TEXT}" required></textarea></label>'
                f'<div class="fin-formulaire"><button class="principal">{icon("envoyer")}Envoyer à {escape(name)}</button></div></form><p class="muted">Signé « Arbitre », jamais de votre nom ni de votre adresse. {told}</p></section>')

    # -------------------------------------------------------------------------------------------------- cadre

    def _screen(self, base: str, game: str, active: str, title: str, body: str, **head) -> str:
        waiting = sum(m.from_player and not m.read for m in self._annexes.referee_messages(game))
        deadline = self._source.open_deadline()
        state = "Partie terminée" if deadline is None else (
            f'Tour {self._source.published() + 1} · <span class="jusque">jusqu’au </span><span class="echeance">{_time(deadline)}</span>')
        strip = (f'<div class="bandeau"><a class="retour" href="{self._home}/">{icon("retour")}<span>Mes parties</span></a><p class="partie">{escape(self._label)}</p>'
                 f'<p class="qui"><strong>Arbitre</strong></p><p class="etat">{icon("historique")}<span>{state}</span></p>{sign_out(self._home)}</div>')
        links = [(f"{base}/revoir", "La partie", "carte", active == "revoir"), (f"{base}/messages", "Messages" + unread(waiting), "messages", active == "messages"),
                 (self._manage, "Administrer", "bouclier", False)]
        bar = top_bar(f"{base}/revoir", links, strip=strip, alert=bool(waiting),
                      leave=f'<p class="qui replie"><strong>Arbitre</strong> · {escape(self._label)}</p>'
                            f'<a class="rentrer" href="{self._home}/">{icon("retour")}Mes parties</a>' + sign_out(self._home, " replie"))
        return page(title, f'<body class="page">{bar}<main>{heading(title, **head)}{body}</main></body>')
