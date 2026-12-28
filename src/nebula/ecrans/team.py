"""Carte d'équipe : les rapports du tour de plusieurs joueurs réunis sur une carte en lecture seule (NBL-D427).

Chaque joueur décide à qui il montre sa carte, et l'arrête quand il veut. La carte réunie ne sert ni aux ordres, ni aux conseils,
ni à la simulation : ceux-ci ne lisent que le rapport du joueur.
"""

from dataclasses import dataclass, replace
from html import escape
from typing import Optional

from nebula.partie.knowledge import Knowledge
from nebula.partie.known_fleets import BombDetailedFleet, DetailedFleet, carries_bomb
from nebula.partie.known_worlds import BlackHoleIntel, NamedWorldIntel
from nebula.partie.publication import PublishedReport
from .board_header import header
from .board_icons import icon
from .board_map import Scene
from .board_paths import dangers, world_order
from .map_frame import SHEET, map_section, map_tools
from .notices import notice
from .page_frame import action_link, chip, hidden, plural
from .page_shell import page
from .player_map import world_status
from .report_html import foreign_fleet_text, own_fleet_text, world_facts


@dataclass(frozen=True)
class TeamMap:
    view: Knowledge
    foreign_fleets: tuple
    seen: dict[str, tuple[tuple[str, Optional[int]], ...]]  # Pour chaque monde : qui l'a vu, et à quel tour.
    fleets_by: dict[str, str]  # Flotte connue seulement par un autre : par qui.


def _shown(world):
    """Un monde tel qu'un autre peut le lire : la classe de son propriétaire n'en sort pas."""
    return replace(world, details=replace(world.details, own_role="")) if hasattr(world.details, "own_role") else world


def merge(mine: PublishedReport, others: tuple[PublishedReport, ...]) -> TeamMap:
    """Réunit des rapports du même tour. Pour un monde, l'observation la plus récente l'emporte ; à égalité, celle du joueur."""
    view = mine.knowledge
    reports, found, seen = (mine, *others), {}, {}
    for report in reports:
        for world in report.knowledge.worlds:
            found.setdefault(world.id, []).append(world if report is mine else _shown(world))
            seen.setdefault(world.id, []).append((report.knowledge.player, world.seen_turn))
    worlds = []
    for sights in found.values():
        # Un trou noir identifié l'est pour toujours, même si un autre rapport ne fait que le signaler.
        best = max(sights, key=lambda w: (isinstance(w, BlackHoleIntel), -1 if w.seen_turn is None else w.seen_turn))
        links = best.links if isinstance(best, BlackHoleIntel) else tuple(sorted({link for w in sights for link in w.links}, key=world_order))
        spot = best.coordinates or next((w.coordinates for w in sights if w.coordinates is not None), None)
        worlds.append(replace(best, links=links, coordinates=spot))
    own = {f.id for f in view.own_fleets}
    fleets, by = {f.id: f for f in mine.foreign_fleets}, {}
    for report in others:
        for fleet in report.foreign_fleets:
            if fleet.id not in own and (fleet.id not in fleets or isinstance(fleet, DetailedFleet) and not isinstance(fleets[fleet.id], DetailedFleet)):
                fleets[fleet.id], by[fleet.id] = fleet, report.knowledge.player
    for report in others:  # Ce qu'un joueur dit de ses propres flottes l'emporte. La cargaison ne se partage pas.
        for fleet in report.knowledge.own_fleets:
            kind = BombDetailedFleet if carries_bomb(fleet) else DetailedFleet
            fleets[fleet.id], by[fleet.id] = kind(fleet.id, report.knowledge.player, fleet.world, fleet.vc, fleet.vt), report.knowledge.player
    return TeamMap(replace(view, worlds=tuple(worlds)), tuple(fleets.values()), {w: tuple(rows) for w, rows in seen.items()}, by)


def share_form(desk, name: str, back: str) -> str:
    """Montrer sa carte à un joueur, ou arrêter. Rien pour qui n'est pas rencontré, sauf l'arrêt."""
    shared = name in desk.shared_with
    if not shared and (name not in desk.view.encounters or desk.archive is not None or not desk.diplomacy):
        return ""
    text = f"Ne plus montrer ma carte à {escape(name)}" if shared else f"Montrer ma carte à {escape(name)}"
    return (f'<form method="post" action="{desk.base}/equipe/partager">{hidden("jeton", desk.ticket("equipe"))}{hidden("joueur", name)}'
            f'{hidden("operation", "arreter" if shared else "montrer")}{hidden("retour", back)}<button class="action">{icon("carte")}{text}</button></form>')


def _choices(desk, mates: tuple[str, ...]) -> str:
    names = sorted({*desk.view.encounters, *desk.shared_with})
    rows = "".join(f'<li><strong>{escape(name)}</strong> {"vous montre sa carte" if name in mates else "ne vous montre pas sa carte"}, '
                   f'{"et voit la vôtre" if name in desk.shared_with else "et ne voit pas la vôtre"}. {share_form(desk, name, "equipe")}</li>'
                   for name in names)
    return ('<h3>Qui voit quoi ?</h3>'
            + (f'<ul class="equipiers">{rows}</ul>' if rows else "<p>Vous n’avez encore rencontré personne. Une carte se montre à un joueur rencontré.</p>")
            + '<p class="muted">Montrer sa carte donne à ce joueur, à chaque tour et jusqu’à ce que vous arrêtiez, ce que votre rapport dit des '
              'mondes et des flottes, les vôtres compris, et votre monde de départ. Vos ordres, vos notes, vos trésors, vos cargaisons, vos points et votre classe ne sont '
              'pas montrés. Ce qu’il a déjà lu ne se reprend pas.</p>')


def team_page(desk, others: tuple[PublishedReport, ...], selected: Optional[str], code: Optional[str],
              homes: frozenset[str] = frozenset()) -> str:
    """`homes` : mondes de départ de ceux qui montrent leur carte (NBL-D493)."""
    team, view = merge(desk.report, others), desk.view
    mates = tuple(sorted(report.knowledge.player for report in others))
    link = lambda world: escape(f"{desk.base}/equipe?monde={world}")
    worlds, known = {w.id: w for w in team.view.worlds}, {w.id for w in view.worlds}
    world = worlds.get(selected)
    scene = Scene(team.view, team.foreign_fleets, desk.player_notes, desk.world_notes, desk.homes | homes,
                  risks=dangers(team.view, team.foreign_fleets, desk.player_notes), selected=None if world is None else selected)
    detail = "<p>Choisissez un monde sur la carte.</p>"
    if world is not None:
        name = f" « {escape(world.name)} »" if isinstance(world, NamedWorldIntel) else ""
        facts = "".join(f"<dt>{escape(a)}</dt><dd>{escape(b)}</dd>" for a, b in world_facts(team.view, world))
        sources = "".join(
            f"<li><span>{'Vous' if player == view.player else escape(player)}</span> "
            f"<strong>{'Signalé, jamais observé' if turn is None else f'Tour {turn:02d}'}</strong></li>" for player, turn in team.seen[selected])
        fleets = "".join(f"<li>Flotte {escape(f.id)} · la vôtre · {escape(own_fleet_text(f))}</li>" for f in view.own_fleets if f.world == selected)
        fleets += "".join(f"<li>Flotte {escape(f.id)} · {escape(foreign_fleet_text(f))}"
                          f"{f' <small>d’après {escape(team.fleets_by[f.id])}</small>' if f.id in team.fleets_by else ''}</li>"
                          for f in sorted(team.foreign_fleets, key=lambda f: world_order(f.id)) if f.world == selected)
        around = " ".join(f'<a href="{link(n)}">{escape(n)}</a>' if n in worlds else escape(n) for n in sorted(world.links, key=world_order))
        orders = (f'<div class="gros-boutons">{action_link(desk.link(monde=selected), "Ouvrir ce monde sur ma carte", "carte", "bouton principal")}</div>' if selected in known else
                  '<p class="condition">Votre propre rapport ne connaît pas ce monde : vous ne pouvez pas encore le viser.</p>')
        detail = (f'<h2>Monde {escape(selected)}{name}</h2><p class="muted">{escape(world_status(world, view.turn)[1])}</p><dl>{facts}</dl>'
                  f'<h3>Qui l’a vu ?</h3><ul class="vu-par">{sources}</ul>{f"<h3>Flottes</h3><ul>{fleets}</ul>" if fleets else ""}'
                  f'{f"<p class=\"voisins\">Voisins : {around}</p>" if around else ""}{orders}')
    more = len(worlds) - len(known)
    head = (f'<p class="surtitre recus">Avec {escape(", ".join(mates))}</p><p class="muted">{plural(more, "monde")} de plus que sur votre carte.</p>' if mates else
            "<p>Personne ne vous montre sa carte pour l’instant : vous ne voyez ici que la vôtre.</p>")
    top = (f'<div class="titre-carte"><h1>{icon("carte")}Carte d’équipe / T{view.turn:02d}</h1>{chip("Lecture seule", "cruel", "cadenas")}'
           f'{action_link(desk.link(), "Ma carte", "retour", "bouton")}</div>')
    return page("Carte d’équipe", (
        f'<body class="jeu">{header(desk, "equipe")}<main class="plateau">{map_section(scene, link, top + map_tools(past=False, rings=False))}{SHEET}'
        f'<aside id="panneau" class="simple" aria-label="Détails">{notice(code)}{head}'
        f'{detail}<div class="partage">{_choices(desk, mates)}</div></aside></main></body>'))
