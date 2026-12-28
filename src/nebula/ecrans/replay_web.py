"""« Revoir » : l'univers d'un tour, la fiche d'un monde, le compte rendu d'un joueur (NBL-D498).

Partagé par les joueurs d'une partie terminée et par l'arbitre d'une partie en cours (NBL-D499) : l'appelant a déjà vérifié
le droit de tout lire. Ni messages, ni notes, ni brouillons, ni ordres du tour ouvert ne passent par ici.
"""

from html import escape
from typing import Callable
from urllib.parse import parse_qs

from nebula.partie.publication import PlayerAccessDenied
from .account_html import account_sections
from .desk import Desk
from .draft_web import _number
from .page_frame import action_link, banner
from .replay import band, moment, nearby, replay_body, replay_link


class ReadDesk(Desk):
    """Le compte rendu d'un joueur relu par un autre : ses liens restent dans « Revoir »."""

    def link(self, **values) -> str:
        world = values.get("monde")
        return replay_link(self.base, self.view.turn, monde=world) + ("" if world is None else "#ici")


def read_desk(source, base: str, member: str, turn: int, last: int) -> ReadDesk:
    """Seulement ce que le jeu a publié au joueur `member`, et ce que ses ordres sont devenus."""
    return ReadDesk(base, member, source.report(member, turn), False, None, False, None, None, 0, {}, {}, frozenset(), "jamais", False,
                    _read=lambda number: source.report(member, number), _peek=lambda before: None,
                    _account=lambda number: source.turn_account(member, number), latest=last,
                    _interim=lambda number: source.interim_standing(member, number) if source.is_cruel(member) else None)


def replay_screen(source, observe: Callable, base: str, query: str, start: int) -> tuple[str, dict, str]:
    """(titre, reste du haut d'écran, corps) de l'écran demandé. `observe` rend l'univers d'un tour ; `start` : le tour montré sans choix."""
    asked = parse_qs(query[:1024], keep_blank_values=True, max_num_fields=4)
    if asked.keys() - {"tour", "monde", "joueur"} or {"monde", "joueur"} <= asked.keys() or any(len(values) != 1 for values in asked.values()):
        raise PlayerAccessDenied()
    frame = observe(_number(asked["tour"][0]) if "tour" in asked else start)
    if "joueur" not in asked:
        world = asked.get("monde", [None])[0]
        kept = {"monde": world} if any(w.id == world for w in frame.worlds) else {}
        return moment(frame), {"actions": nearby(base, frame, **kept)}, replay_body(base, frame, world)
    player = asked["joueur"][0]
    if player not in dict(frame.roles):
        raise PlayerAccessDenied()
    desk = read_desk(source, base, source.member(player), frame.turn, frame.last)
    others = " ".join(f'<strong aria-current="true">{escape(name)}</strong>' if name == player else
                      f'<a href="{replay_link(base, frame.turn, joueur=name)}">{escape(name)}</a>' for name, _ in frame.roles)
    return f"Compte rendu de {player}", {
        "back": action_link(replay_link(base, frame.turn), "L’univers", "retour"), "actions": nearby(base, frame, joueur=player), "lead": moment(frame)}, (
        f'{band(base, frame, joueur=player)}<nav class="bande-tours noms" aria-label="Joueurs">{others}</nav>'
        + banner("archive", f"Le compte rendu tel que {escape(player)} l’a reçu", f"« Vous » désigne {escape(player)}.") + account_sections(desk))
