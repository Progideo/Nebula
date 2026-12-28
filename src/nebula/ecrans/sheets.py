"""Fiche d'un monde envoyée à un joueur rencontré, puis posée ou non sur sa carte (NBL-D476).

Le carnet ne garde que l'expéditeur, le monde et le tour. La fiche se relit dans le compte rendu de l'expéditeur : personne ne
peut l'écrire ni la retoucher. Elle ne sert ni aux ordres, ni aux conseils, ni à la simulation.
"""

from dataclasses import dataclass, replace
from datetime import datetime
from html import escape

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_worlds import BlackHoleIntel, NamedWorldIntel
from nebula.partie.publication import PublishedReport
from .board_html import plural
from .board_paths import world_order
from .deposit_html import _time
from .draft_html import _hidden
from .player_map import world_status
from .report_html import bombed_mark, foreign_fleet_text, world_facts
from .team import _shown


@dataclass(frozen=True)
class Sheet:
    id: int
    sender: str
    turn: int  # Tour du compte rendu dont elle est tirée.
    at: datetime
    world: object
    fleets: tuple
    kept: bool
    home: bool = False  # Monde de départ de l'expéditeur, que sa fiche révèle (NBL-D493).


def sendable(world) -> bool:
    """Un monde seulement signalé n'a rien à dire."""
    return world.seen_turn is not None


def sheet_of(row, report: PublishedReport, start=None):
    """La fiche telle que le compte rendu de l'expéditeur la donne, sans sa classe ni ses propres flottes."""
    world = next((w for w in report.knowledge.worlds if w.id == row.world and sendable(w)), None)
    if world is None:
        return None
    return Sheet(row.id, report.knowledge.player, row.turn, row.at, _shown(world),
                 tuple(f for f in report.foreign_fleets if f.world == row.world), row.kept, row.world == start)


def _age(world) -> tuple[bool, int]:
    return isinstance(world, BlackHoleIntel), -1 if world.seen_turn is None else world.seen_turn


def on_map(view: Knowledge, sheets) -> dict[str, Sheet]:
    """Par monde, la fiche gardée qui en dit plus que le compte rendu du joueur. À date égale, le sien l'emporte."""
    known, found = {w.id: _age(w) for w in view.worlds}, {}
    for sheet in sheets:
        ident, age = sheet.world.id, _age(sheet.world)
        best = found.get(ident)
        if sheet.kept and age > known.get(ident, (False, -2)) and (best is None or (age, sheet.turn) > (_age(best.world), best.turn)):
            found[ident] = sheet
    return found


def merged(view: Knowledge, received: dict[str, Sheet]) -> Knowledge:
    """La carte affichée : le compte rendu du joueur, et ces mondes à la place ou en plus."""
    own = {w.id: w for w in view.worlds}
    worlds = dict(own)
    for ident, sheet in received.items():
        mine, world = own.get(ident), sheet.world
        if mine is not None:
            links = () if isinstance(world, BlackHoleIntel) else tuple(sorted({*mine.links, *world.links}, key=world_order))
            world = replace(world, links=links, coordinates=mine.coordinates or world.coordinates)
        worlds[ident] = world
    return replace(view, worlds=tuple(worlds.values()))


def origin(sheet: Sheet) -> str:
    return f"reçu de {sheet.sender}, tour {sheet.turn:02d}"


def _content(desk, sheet: Sheet) -> str:
    world, known = sheet.world, {w.id for w in desk.view.worlds}
    facts = "".join(f"<dt>{escape(a)}</dt><dd>{escape(b)}</dd>" for a, b in world_facts(desk.view, world))
    fleets = "".join(f"<li>Flotte {escape(f.id)} · {escape(foreign_fleet_text(f) or 'contenu inconnu')}</li>"
                     for f in sorted(sheet.fleets, key=lambda f: world_order(f.id)))
    around = " ".join(f'<a href="{desk.link(monde=n)}">{escape(n)}</a>' if n in known else escape(n) for n in sorted(world.links, key=world_order))
    start = f"<p>Monde de départ de {escape(sheet.sender)}.</p>" if sheet.home else ""
    return (f'<p class="muted">{escape(world_status(world, sheet.turn)[1])}</p>{start}{bombed_mark(world)}<dl>{facts}</dl>'
            f'{f"<h4>Flottes vues au tour {sheet.turn:02d}</h4><ul>{fleets}</ul>" if fleets else ""}'
            f'{f"<p class=\"voisins\">Voisins : {around}</p>" if around else ""}')


def _title(world) -> str:
    return f"Monde {escape(world.id)}" + (f" « {escape(world.name)} »" if isinstance(world, NamedWorldIntel) else "")


def _keep_form(desk, sheet: Sheet) -> str:
    return (f'<form method="post" action="{desk.base}/messages/fiche">{_hidden("jeton", desk.ticket("fiche"))}{_hidden("fiche", sheet.id)}'
            f'{_hidden("operation", "retirer" if sheet.kept else "ajouter")}'
            f'<button>{"Retirer de ma carte" if sheet.kept else "Ajouter à ma carte"}</button></form>')


def received_list(desk) -> str:
    """Section de l'écran des messages."""
    shown, rows = on_map(desk.view, desk.sheets), ""
    for sheet in desk.sheets:
        note = ""
        if sheet.kept:
            note = (f'<p>Sur votre carte. <a href="{desk.link(monde=sheet.world.id)}">Voir ce monde</a></p>' if shown.get(sheet.world.id) == sheet else
                    '<p class="muted">Vous avez mieux ou plus récent sur ce monde : votre carte garde l’autre observation.</p>')
        rows += (f'<li><details><summary>{_title(sheet.world)}, envoyé par <strong>{escape(sheet.sender)}</strong> au tour {sheet.turn:02d}</summary>'
                 f'<p class="muted">Reçu le {_time(sheet.at)}</p>{_content(desk, sheet)}</details>{note}{_keep_form(desk, sheet)}</li>')
    return ('<section id="fiches"><h2>Fiches de mondes reçues</h2>'
            + (f'<ul class="fiches-recues">{rows}</ul>' if rows else "<p>Aucune fiche reçue.</p>")
            + '<p class="muted">Une fiche est copiée par le site depuis le compte rendu de l’expéditeur, qui ne peut pas la modifier. Pour en envoyer une, '
              'ouvrez un monde sur votre carte.</p></section>')


def panel(desk, sheet: Sheet, *, alone: bool) -> str:
    """Ce que dit la fiche reçue, à côté de la carte ; `alone` quand le joueur ne connaît pas ce monde lui-même."""
    title = f"<h2>{_title(sheet.world)}</h2>" if alone else ""
    warning = ('<p class="condition">Votre propre rapport ne connaît pas ce monde : vous ne pouvez pas encore le viser.</p>' if alone else
               '<p class="condition">Plus récent que votre dernière observation. Les ordres et la simulation ne s’en servent pas.</p>')
    return (f'<section class="bloc fiche-recue">{title}<h3>{escape("R" + origin(sheet)[1:])}</h3>{warning}{_content(desk, sheet)}'
            f'{_keep_form(desk, sheet)}</section>')


def send_form(desk, world) -> str:
    """Envoyer la fiche de ce monde. Rien pour qui n'a rencontré personne, en CRUEL ou après la partie."""
    if not (desk.may_talk and desk.current and desk.view.encounters and sendable(world)):
        return ""
    options = "".join(f'<option value="{escape(name)}">{escape(name)}</option>' for name in sorted(desk.view.encounters))
    fleets = sum(f.world == world.id for f in desk.report.foreign_fleets)
    more = f", avec {plural(fleets, 'flotte')} d’autres joueurs ou neutres vue{'s' if fleets > 1 else ''} ici" if fleets else ""
    start = "La fiche lui dira aussi que c’est votre monde de départ. " if world.id == desk.start else ""
    return (f'<form method="post" class="note" action="{desk.base}/carte/envoyer">{_hidden("jeton", desk.ticket("fiche"))}{_hidden("monde", world.id)}'
            f'<label>À qui ? <select name="joueur">{options}</select></label><button>Envoyer cette fiche</button></form>'
            f'<p class="muted">Ce joueur recevra dans ses messages ce que votre rapport du tour {desk.view.turn:02d} dit de ce monde{more}, avec votre nom. '
            f'{start}Vos propres flottes et votre classe n’y figurent pas. Un envoi ne se reprend pas.</p>')
