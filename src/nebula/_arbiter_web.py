"""Écrans de l'arbitre d'une partie : la suivre tour par tour et écrire à un joueur (NBL-D499 et D500).

Le site vérifie avant chaque demande que ce compte arbitre la partie et n'y joue pas. Rien ici ne change la partie. L'arbitre
ne voit que les tours publiés : ni les ordres du tour ouvert, ni les brouillons, ni les notes, ni les messages entre joueurs.
"""

from hmac import compare_digest, digest
from html import escape
from json import dumps
from secrets import token_bytes
from urllib.parse import urlencode

from ._board_html import NOTICES, plural
from ._board_icons import icon
from ._board_style import POLICY, page
from ._deposit_html import _time
from ._diplomacy_html import referee_thread
from ._draft_html import _hidden
from ._draft_web import _body, _params
from ._page_frame import sign_out, top_bar, unread
from ._replay_web import replay_screen
from .annexes import MAX_TEXT, AnnexError, Annexes
from .durable import DurabilityError
from .publication import PlayerAccessDenied
from .web import _base, _response

_SENT = "Message remis. Le joueur le verra en ouvrant la partie."


class ArbiterPages:
    def __init__(self, source, annexes: Annexes, label: str, home: str, manage: str):
        """`manage` : la page d'administration de la partie."""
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
            title, body = replay_screen(self._source, self._source.observe, base, query, latest)
            return "200 OK", self._screen(base, game, "revoir", title, (
                "" if self._source.open_deadline() is None else
                f'<p class="condition">Partie en cours : ce que vous lisez ici est secret pour les joueurs. Les ordres du tour {latest + 1} '
                "se liront une fois ce tour joué.</p>") + body), None
        if path == "/messages":
            asked = _params(query, 1024)
            code = asked.pop("avis", None)
            if asked.keys() - {"joueur"}:
                raise PlayerAccessDenied()
            return "200 OK", self._messages(base, account, game, latest, asked.get("joueur"), code, method == "GET"), None
        raise PlayerAccessDenied()

    # ------------------------------------------------------------------------------------------------ messages

    def _players(self, latest: int) -> list[str]:
        """Joueurs à qui écrire : une place sans joueur n'a personne pour lire."""
        return sorted((name for name, _ in self._source.observe(latest).roles if not self._source.member(name).startswith("absent-")), key=str.casefold)

    def _token(self, account: str, game: str) -> str:
        return digest(self._secret, dumps((account, game, "arbitre")).encode("ascii"), "sha256").hex()

    def _write(self, environ, base: str, account: str, game: str, latest: int):
        form = _body(environ, max_fields=4, allow_blank=True, limit=32768)
        if (form.keys() != {"jeton", "joueur", "message"} or form["joueur"] not in self._players(latest)
                or not compare_digest(form["jeton"].encode("utf-8"), self._token(account, game).encode("ascii"))):
            raise PlayerAccessDenied()
        try:
            self._annexes.write_referee(game, form["joueur"], form["message"])
            code = "remis"
        except ValueError:  # Vide, ou plus long que le champ ne le permet.
            code = "saisie"
        return "303 See Other", "", f"{base}/messages?{urlencode({'joueur': form['joueur'], 'avis': code})}"

    def _messages(self, base: str, account: str, game: str, latest: int, chosen, code, reading: bool) -> str:
        players, letters = self._players(latest), self._annexes.referee_messages(game)
        if chosen is not None and chosen not in players:
            raise PlayerAccessDenied()
        if chosen is not None and reading:
            self._annexes.read_referee(game, chosen, by_player=False)
        fresh = {name: sum(m.player == name and m.from_player and not m.read for m in letters) for name in players if name != chosen}
        count = {name: sum(m.player == name for m in letters) for name in players}
        rows = "".join(
            f'<li><a href="{escape(f"{base}/messages?{urlencode({"joueur": name})}")}"{" aria-current=\"page\"" if name == chosen else ""}><strong>{escape(name)}</strong>'
            f'{unread(fresh.get(name, 0))}<small>{plural(count[name], "message") if count[name] else "aucun message"}</small></a></li>' for name in players)
        said = (f'<p class="avis ok" role="status">{_SENT}</p>' if code == "remis" else
                f'<p class="avis blocking" role="alert">{NOTICES["saisie"][1]}</p>' if code == "saisie" else "")
        detail = '<section><h2>Écrire à un joueur</h2><p>Choisissez un joueur dans la liste.</p></section>'
        if chosen is not None:
            detail = (f'<section><h2>{escape(chosen)}</h2>{said}{referee_thread([m for m in letters if m.player == chosen], chosen)}'
                      f'<form method="post" action="{base}/messages">{_hidden("jeton", self._token(account, game))}{_hidden("joueur", chosen)}'
                      f'<label>Votre message à {escape(chosen)} <textarea name="message" rows="4" maxlength="{MAX_TEXT}" required></textarea></label>'
                      '<button class="principal">Envoyer</button></form><p class="muted">Signé « Arbitre », jamais de votre nom ni de votre adresse. '
                      'Ce joueur seul le lit, et il peut vous répondre.</p></section>')
        return self._screen(base, game, "messages", "Messages aux joueurs", (
            f'<div class="diplomacy"><div class="deux{" choisi" if chosen is not None else ""}"><section class="liste"><h2>Joueurs</h2><ul class="liste-choix">{rows}</ul></section>'
            f'<div class="detail-joueur"><p class="vers-liste"><a href="{base}/messages">← Tous les joueurs</a></p>{detail}</div></div></div>'))

    # -------------------------------------------------------------------------------------------------- cadre

    def _screen(self, base: str, game: str, active: str, title: str, body: str) -> str:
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
        return page(title, f'<body class="page">{bar}<main><h1>{escape(title)}</h1>{body}</main></body>')
