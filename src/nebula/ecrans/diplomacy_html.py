"""Diplomatie du joueur, limitée aux conversations et correspondants autorisés."""

from html import escape
from typing import Optional
from urllib.parse import urlencode

from nebula.partie.diplomacy import Conversation
from .board_icons import icon
from .deposit_html import _time
from .draft_html import _hidden


def _label(room: Conversation, player: str) -> str:
    return ", ".join(escape(name) for name in room.participants if name != player)


def initial(name: str) -> str:
    """La première lettre d'un correspondant, pour repérer sa conversation."""
    return f'<span class="initiale" aria-hidden="true">{name[:1].upper()}</span>'


def _room_link(route: str, ident: str) -> str:
    return escape(f"{route}?{urlencode({'fil': ident})}")


def _start(route: str, peers: tuple[str, ...], ticket: str) -> str:
    if not peers:
        return "<p>Aucun correspondant rencontré.</p>"
    recipients = "".join(
        f'<label><input type="checkbox" name="destinataire" value="{escape(peer)}"> '
        f'{escape(peer)}</label>' for peer in peers
    )
    return (
        f'<form method="post" action="{route}">{_hidden("operation", "ouvrir")}{_hidden("jeton", ticket)}'
        '<fieldset><legend>Destinataires</legend><div class="diplomacy-contacts">'
        f'{recipients}</div></fieldset>'
        '<p class="muted">Pour un groupe, chaque paire doit s’être rencontrée.</p>'
        '<label>Nouveau message <textarea name="message" rows="4" required></textarea></label>'
        f'<button class="principal">{icon("envoyer")}Ouvrir une conversation</button></form>'
    )


def _conversation(room: Optional[Conversation], route: str, player: str, ticket: str, people: str = "") -> str:
    """`people` : l'écran des joueurs, pour ouvrir la fiche d'un correspondant."""
    if room is None:
        return '<section><h2>Conversation</h2><p>Sélectionnez une conversation ou ouvrez-en une.</p></section>'
    messages = "".join(
        f'<li{" class=\"mien\"" if message.author == player else ""}><article><header>'
        f'<strong>{escape(message.author)}</strong><span>{_time(message.at)}</span>'
        f'</header><p class="diplomacy-message">{escape(message.text)}</p></article></li>'
        for message in room.messages
    )
    others = [name for name in room.participants if name != player]
    card = f'<a class="lien" href="{escape(f"{people}?{urlencode(dict(joueur=others[0]))}")}">{icon("compte")}Voir sa fiche</a>' if people and len(others) == 1 else ""
    return (
        f'<section class="fil"><div class="suite"><h2><span class="cache">Conversation avec </span>{_label(room, player)}</h2>{card}</div>'
        f'<ol class="diplomacy-messages">{messages}</ol>'
        f'<form method="post" action="{route}">'
        f'{_hidden("operation", "repondre")}{_hidden("jeton", ticket)}{_hidden("fil", room.id)}'
        f'<label>Votre réponse à {_label(room, player)} <textarea name="message" rows="3" required></textarea></label>'
        f'<div class="suite"><small class="muted">Envoyée tout de suite à ce{"s participants" if len(others) > 1 else " joueur"}.</small><button class="principal">{icon("envoyer")}Envoyer le message</button></div></form></section>'
    )


def referee_thread(messages, player: Optional[str] = None) -> str:
    """Les messages entre l'arbitre et un joueur ; `player` : son nom, pour l'arbitre qui relit (NBL-D500)."""
    rows = "".join(
        f'<li{" class=\"mien\"" if m.from_player != bool(player) else ""}><article><header><strong>{escape(player or "Vous") if m.from_player else "Arbitre"}</strong><span>{_time(m.at)}</span></header>'
        f'<p class="diplomacy-message">{escape(m.text)}</p></article></li>' for m in messages)
    return f'<ol class="diplomacy-messages">{rows}</ol>' if rows else '<p class="muted">Aucun message pour l’instant.</p>'
