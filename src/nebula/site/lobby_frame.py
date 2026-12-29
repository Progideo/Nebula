"""Le cadre des écrans du hall : en-tête, formulaires signés et petits morceaux communs."""

from hmac import digest
from html import escape
from secrets import token_bytes
from typing import Optional

from nebula.creation.launch import MAX_PLAYERS, MIN_PLAYERS
from nebula.ecrans.page_frame import action_link, banner, chip, heading, sign_out, top_bar
from nebula.ecrans.page_shell import page
from nebula.partie.publication import PlayerAccessDenied
from .lobby import Lobby
from .lobby_records import Game
from .lobby_texts import DELETION, ERRORS, NOTICES


def kind(game: Game) -> str:
    if game.cruel:
        return "CRUEL privée" if game.private else "CRUEL"
    return "privée" if game.private else "publique"


def pace(days: int) -> str:
    return "un tour par jour" if days == 1 else f"un tour tous les {days} jours"


def openings(games: list[Game]) -> str:
    """Prochaines parties, pour la page de connexion : aucun nom, de simples nombres."""
    if not games:
        return ""
    paces = {pace(game.turn_days) for game in games}
    rows = "".join(f'<li><strong>{escape(game.label)}</strong><span class="muted">{"CRUEL, " if game.cruel else ""}'
                   f'{game.count} / {game.maximum} inscrits{"" if len(paces) == 1 else f", {pace(game.turn_days)}"}'
                   f'</span></li>' for game in games)
    single = paces.pop() if len(paces) == 1 else ""
    return (f'<section class="ouvertes"><h2 class="surtitre muted">Inscriptions ouvertes</h2><ul>{rows}</ul>'
            f'<p class="muted">{single[:1].upper() + single[1:] + ". " if single else ""}Il suffit de créer un compte '
            f'pour s’inscrire.</p></section>')


def kind_chip(game: Game) -> str:
    if game.cruel:
        return chip("CRUEL", "cruel") + (" " + chip("Sur invitation") if game.private else "")
    return chip("Sur invitation") if game.private else chip("Publique", "ok")


def number_field(name: str, label: str, value, low: int, high: int) -> str:
    return (f'<label><span>{label}</span> <input type="number" name="{name}" value="{escape(str(value), quote=True)}" '
            f'min="{low}" max="{high}" required></label>')


def sizes_fields(values) -> str:
    return (number_field("minimum", f"Joueurs au minimum · {MIN_PLAYERS} à {MAX_PLAYERS}", values.get("minimum", ""),
                         MIN_PLAYERS, MAX_PLAYERS)
            + number_field("maximum", f"Joueurs au maximum · {MIN_PLAYERS} à {MAX_PLAYERS}", values.get("maximum", ""),
                           MIN_PLAYERS, MAX_PLAYERS))


def start_field(value: str) -> str:
    """Date et heure de départ, à la minute, en UTC. Le script de la page les montre et les lit à l'heure locale."""
    return ('<label><span>Départ prévu, facultatif · <span class="fuseau">heure UTC</span></span> '
            '<input type="datetime-local" name="debut" autocomplete="off" '
            f'value="{escape(value, quote=True)}"></label>')


def hidden_fields(**values) -> str:
    return "".join(f'<input type="hidden" name="{name}" value="{escape(str(value), quote=True)}">'
                   for name, value in values.items())


class LobbyFrame:
    def __init__(self, lobby: Lobby, home: str, *, submissions=None, forget=lambda number: None,
                 letters=lambda number: 0):
        """`submissions` : (tour ouvert, accusé par compte) d'une partie en cours, pour qui en force la clôture.

        `forget` : libère la mémoire d'une partie archivée ou supprimée.

        `letters` : messages que l'arbitre d'une partie n'a pas lus."""
        self._forget, self._letters = forget, letters
        self._lobby, self._home, self._secret, self._submissions = lobby, home, token_bytes(32), submissions

    def _token(self, account: str) -> str:
        return digest(self._secret, f"nebula/accueil/1/{account}".encode("utf-8"), "sha256").hex()

    def _form(self, account: str, action: str, body: str, button: str, *, style: str = "principal",
              after: str = "") -> str:
        return (f'<form method="post" class="order-form" action="{self._home}{action}">'
                f'{hidden_fields(jeton=self._token(account))}{body}<button class="{style}">{button}</button>'
                f'{after}</form>')

    def _administrator(self, account: str) -> None:
        if not self._lobby.is_administrator(account):
            raise PlayerAccessDenied()

    def _screen(self, account: str, title: str, body: str, code: Optional[str] = None, active: str = "", **head) -> str:
        """`head` : le reste du haut d'écran, voir `heading`."""
        links = [("/", "Mes parties", "outils"), ("/historique", "Historique", "historique"), ("/aide", "Aide", "aide"),
                 ("/tutoriel", "Tutoriel", "vaisseau"), ("/compte", "Mon compte", "compte")]
        if self._lobby.is_administrator(account):
            links += [("/admin", "Administration", "bouclier"), ("/admin/utilisateurs", "Utilisateurs", "population")]
        bar = top_bar(f"{self._home}/", [(self._home + path, text, picture, path == active) for path, text,
                                         picture in links],
                      right=sign_out(self._home))
        wrong = ERRORS.get(code) or DELETION.get(code)
        said = banner("ok", NOTICES[code],
                      role="status") if code in NOTICES else banner("blocking", wrong, role="alert") if wrong else ""
        return page(title, f'<body class="page">{bar}<main>{heading(title, **head)}{said}{body}</main></body>')

    def _back(self, path: str, text: str) -> str:
        return action_link(f"{self._home}{path}", text, "retour")
