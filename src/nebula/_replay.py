"""Revoir une partie terminée tour par tour : l'univers entier, les ordres et les combats de tous (NBL-D421 et NBL-D426).

Lit l'état complet de la partie : cet écran n'existe qu'une fois le dernier tour publié.
"""

from html import escape

from ._account_html import _losses, order_text, sentence
from ._board_paths import world_order
from .turn_account import LOSSES

PITCH, TILE = 64, 52
_HALF = TILE // 2
# Huit teintes distinctes sur fond sombre ; au-delà de huit joueurs, la lettre de la case les départage.
_COLOURS = ("#4ea8de", "#f4a261", "#8bd17c", "#e76f6f", "#c39bd3", "#f2d06b", "#5fd0c5", "#f29ac2")
_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def _marks(roles) -> dict[str, tuple[str, str]]:
    """Lettre et couleur de chaque joueur, dans l'ordre du classement final."""
    return {player: (_LETTERS[rank % len(_LETTERS)], _COLOURS[rank % len(_COLOURS)]) for rank, (player, _) in enumerate(roles)}


def _plural(count: int, word: str) -> str:
    return f"{count} {word}{'s' if count > 1 else ''}"


def turn_events(frame) -> dict[str, list[str]]:
    """Ce qui s'est passé sur chaque monde pendant le tour, en phrases sans échappement."""
    worlds = {}
    for fact in frame.facts:
        if fact.world is not None and (fact.kind in LOSSES or sentence(fact, "")):
            worlds.setdefault(fact.world, []).append(fact)
    return {world: [sentence(f, "") for f in worlds[world] if f.kind not in LOSSES]
            + _losses([f for f in worlds[world] if f.kind in LOSSES], "") for world in sorted(worlds, key=world_order)}


def _moves(frame, spot, marks, width: int, height: int) -> str:
    """Les trajets du tour, étape par étape : une flèche par joueur entre deux mondes, quel que soit le nombre de flottes."""
    # Prise ou neutralisée pendant le tour, une flotte garde ici la couleur de celui qui l'a envoyée.
    origins, owners, steps = {f: world for f, world, _ in frame.origins}, {f: owner for f, _, owner in frame.origins}, {}
    for fleet, path in frame.paths:
        for start, end in zip((origins.get(fleet), *path), path):
            if start in spot and end in spot and start != end:
                steps.setdefault((start, end, owners.get(fleet)), []).append(fleet)
    drawn = []
    for (start, end, owner), fleets in steps.items():
        colour = marks[owner][1] if owner in marks else "#9fb3c4"
        (x1, y1), (x2, y2) = spot[start], spot[end]
        ox = -width * PITCH if x2 - x1 > width * PITCH / 2 else width * PITCH if x2 - x1 < -width * PITCH / 2 else 0
        oy = -height * PITCH if y2 - y1 > height * PITCH / 2 else height * PITCH if y2 - y1 < -height * PITCH / 2 else 0
        # Par le bord, le trajet se dessine deux fois : il sort d'un côté et rentre de l'autre.
        for ax, ay, bx, by in ({(x1, y1, x2 + ox, y2 + oy), (x1 - ox, y1 - oy, x2, y2)}):
            dx, dy = bx - ax, by - ay
            reach = (_HALF + 1) / max(abs(dx), abs(dy))  # La pointe touche le bord de la case d'arrivée.
            tip_x, tip_y, length = bx - dx * reach, by - dy * reach, (dx * dx + dy * dy) ** .5
            ux, uy = dx / length, dy / length
            points = " ".join(f"{x:.1f},{y:.1f}" for x, y in (
                (tip_x, tip_y), (tip_x - 9 * ux - 5 * uy, tip_y - 9 * uy + 5 * ux), (tip_x - 9 * ux + 5 * uy, tip_y - 9 * uy - 5 * ux)))
            text = f"{owner or 'Neutre'} : {_plural(len(fleets), 'flotte')} de {start} vers {end} ({', '.join(sorted(fleets, key=world_order))})"
            drawn.append(f'<g class="trajet"><title>{escape(text)}</title><line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="{colour}"/>'
                         f'<polygon points="{points}" fill="{colour}"/></g>')
    return "".join(drawn)


def universe_svg(frame, events=()) -> str:
    """Carte de tous les mondes : couleur et lettre du propriétaire, vaisseaux présents, liaisons, trajets et combats du tour."""
    marks = _marks(frame.roles)
    width, height = (1 + max(w.coordinates[axis] for w in frame.worlds) for axis in (0, 1))
    spot = {w.id: (w.coordinates[0] * PITCH + PITCH // 2, w.coordinates[1] * PITCH + PITCH // 2) for w in frame.worlds}
    here = {}
    for fleet in frame.fleets:
        here.setdefault(fleet.world, []).append(fleet)
    lines = []
    for world in frame.worlds:
        for other in world.links:
            if other not in spot or other < world.id and world.id in next(w for w in frame.worlds if w.id == other).links:
                continue  # Une liaison à double sens n'est tracée qu'une fois.
            (x1, y1), (x2, y2) = spot[world.id], spot[other]
            dx, dy = x2 - x1, y2 - y1
            # L'univers se referme sur lui-même : une liaison qui passe par le bord sort d'un côté et rentre de l'autre.
            wrap_x = -1 if dx > width * PITCH / 2 else 1 if dx < -width * PITCH / 2 else 0
            wrap_y = -1 if dy > height * PITCH / 2 else 1 if dy < -height * PITCH / 2 else 0
            if wrap_x or wrap_y:
                ox, oy = wrap_x * width * PITCH, wrap_y * height * PITCH
                lines.append(f'<line class="bord" x1="{x1}" y1="{y1}" x2="{x2 + ox}" y2="{y2 + oy}"/>')
                lines.append(f'<line class="bord" x1="{x1 - ox}" y1="{y1 - oy}" x2="{x2}" y2="{y2}"/>')
            else:
                lines.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')
    tiles = []
    for world in sorted(frame.worlds, key=lambda w: (w.coordinates[1], w.coordinates[0])):
        x, y = spot[world.id]
        fleets = here.get(world.id, ())
        ships = world.vi + world.vp + sum(f.vc for f in fleets)
        hole = world.kind == "trou_noir"
        letter, colour = marks.get(world.owner, ("", "#1b2c3d"))
        owner = "trou noir" if hole else "neutre" if world.owner is None else world.owner
        guests = sorted({f.owner for f in fleets if f.owner is not None and f.owner != world.owner})
        facts = [f"Monde {world.id}", owner]
        if not hole:
            facts += [f"population {world.population} sur {world.cap}", _plural(world.industries, "industrie"),
                      f"VI {world.vi}, VP {world.vp}", _plural(len(fleets), "flotte") + f", {sum(f.vc for f in fleets)} VC"]
        if guests:
            facts.append("flottes de " + ", ".join(guests))
        dots = "".join(f'<circle cx="{x - _HALF + 7 + 9 * i}" cy="{y + _HALF - 7}" r="3.5" fill="{marks[g][1]}"><title>{escape(g)}</title></circle>'
                       for i, g in enumerate(guests[:5]) if g in marks)
        around = (f'<rect class="combat" x="{x - _HALF - 3}" y="{y - _HALF - 3}" width="{TILE + 6}" height="{TILE + 6}" rx="8"/>'
                  if world.id in events else "")
        if around:
            facts.append("des événements ce tour, à lire sous la carte")
        tiles.append(
            f'{f"<a href=\"#monde-{escape(world.id)}\">" if around else ""}<g class="monde{" trou" if hole else ""}"><title>{escape(" · ".join(facts))}</title>{around}'
            f'<rect x="{x - _HALF}" y="{y - _HALF}" width="{TILE}" height="{TILE}" rx="6" fill="{colour}"/>'
            f'<text class="numero" x="{x}" y="{y - 6}">{"✕" if hole else escape(world.id)}</text>'
            f'<text class="garnison" x="{x}" y="{y + 10}">{escape(" · ".join(part for part in (letter, f"{ships} V" if ships else "") if part))}</text>{dots}</g>{"</a>" if around else ""}')
    return (f'<div class="univers"><svg viewBox="0 0 {width * PITCH} {height * PITCH}" width="{width * PITCH}" height="{height * PITCH}" '
            f'role="img" aria-label="Carte de l’univers à la fin du tour {frame.turn}"><g class="liens">{"".join(lines)}</g>{_moves(frame, spot, marks, width, height)}{"".join(tiles)}</svg></div>')


def players_table(frame) -> str:
    """Pour chaque joueur à ce tour : mondes, flottes, vaisseaux, populations, industries et points."""
    marks, totals = _marks(frame.roles), dict(frame.totals)
    rows = []
    for player, role in sorted(frame.roles, key=lambda item: (-totals.get(item[0], 0), item[0])):
        worlds = [w for w in frame.worlds if w.owner == player]
        fleets = [f for f in frame.fleets if f.owner == player]
        letter, colour = marks[player]
        rows.append(
            f'<tr><td><svg class="pastille" viewBox="0 0 20 20" width="20" height="20" role="img" aria-label="{letter}"><rect width="20" height="20" rx="4" '
            f'fill="{colour}"/><text x="10" y="15">{letter}</text></svg></td><th scope="row">{escape(player)}</th>'
            f'<td>{escape(role.capitalize())}</td>' + "".join(f'<td class="nombre">{value}</td>' for value in (
                len(worlds), len(fleets), sum(w.vi + w.vp for w in worlds) + sum(f.vc for f in fleets),
                sum(w.population for w in worlds), sum(w.industries for w in worlds), totals.get(player, 0))) + "</tr>")
    head = "".join(f'<th scope="col">{name}</th>' for name in ("Repère", "Joueur", "Classe")) + "".join(
        f'<th scope="col" class="nombre">{name}</th>' for name in ("Mondes", "Flottes", "Vaisseaux", "Populations", "Industries", "Points"))
    return f'<div class="referee-table"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def worlds_table(frame) -> str:
    """Les mêmes mondes en tableau : pour qui ne peut pas survoler la carte."""
    marks, here = _marks(frame.roles), {}
    for fleet in frame.fleets:
        here.setdefault(fleet.world, []).append(fleet)
    rows = []
    for world in sorted(frame.worlds, key=lambda w: (len(w.id), w.id)):
        fleets = here.get(world.id, ())
        hole = world.kind == "trou_noir"
        owner = "Trou noir" if hole else "Neutre" if world.owner is None else f"{marks.get(world.owner, ('', ''))[0]} · {world.owner}"
        guests = sorted({f.owner for f in fleets if f.owner is not None and f.owner != world.owner})
        rows.append(f'<tr><th scope="row">{escape(world.id)}</th><td>{escape(owner)}</td>' + "".join(
            f'<td class="nombre">{value}</td>' for value in (world.population, world.industries, world.vi, world.vp, len(fleets),
                                                              sum(f.vc for f in fleets))) + f'<td>{escape(", ".join(guests))}</td></tr>')
    head = '<th scope="col">Monde</th><th scope="col">Propriétaire</th>' + "".join(
        f'<th scope="col" class="nombre">{name}</th>' for name in ("Populations", "Industries", "VI", "VP", "Flottes", "VC")
    ) + '<th scope="col">Flottes d’autres joueurs</th>'
    return ('<details><summary>Tous les mondes en tableau</summary><div class="referee-table"><table><thead><tr>'
            f'{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></details>')


def events_part(events: dict[str, list[str]]) -> str:
    blocks = "".join(f'<div class="evenement" id="monde-{escape(world)}"><h3>Monde {escape(world)}</h3>'
                     f'<ul>{"".join(f"<li>{escape(row)}</li>" for row in rows)}</ul></div>' for world, rows in events.items())
    return "<h2>Combats et événements du tour</h2>" + (
        f'<div class="evenements">{blocks}</div>' if blocks else '<p class="muted">Aucun combat, aucune capture et aucun cadeau.</p>')


def orders_part(frame) -> str:
    """Les ordres de chaque joueur, repliés, avec leur résultat : ceux qui ont échoué d'abord."""
    sent, rows = {player: (account, before) for player, account, before in frame.orders}, []
    for player, role in frame.roles:
        if player not in sent:
            rows.append(f"<p>{escape(player)} n’a envoyé aucun ordre.</p>")
            continue
        account, before = sent[player]
        failed = sum(not item.applied for item in account.orders)
        items = "".join(order_text(item, before, third=True) for item in sorted(account.orders, key=lambda item: item.applied))
        rows.append(f'<details><summary>{escape(player)}, {escape(role.capitalize())} · {_plural(len(account.orders), "ordre")}'
                    f'{f", dont {failed} sans effet" if failed else ""}</summary>'
                    f'{f"<ul class=\"ordres-joues\">{items}</ul>" if items else "<p>Zéro ordre envoyé.</p>"}</details>')
    return f'<h2>Les ordres du tour</h2>{"".join(rows)}'


def replay_body(base: str, frame) -> str:
    """Corps de l'écran : choix du tour, carte de l'univers, tableau des joueurs."""
    def link(turn, text):
        return f'<a class="bouton" href="{base}/revoir?tour={turn}">{text}</a>'

    events = turn_events(frame)
    steps = " ".join(f'<strong aria-current="true">{turn}</strong>' if turn == frame.turn else f'<a href="{base}/revoir?tour={turn}">{turn}</a>'
                     for turn in range(0, frame.last + 1))
    moves = told = ""
    if frame.turn > 0:
        moves = (" Une flèche montre le trajet des flottes d’un joueur pendant le tour. Un cadre rouge signale un combat ou un événement : "
                 "cliquez pour le lire.")
        told = f"<section>{events_part(events)}</section><section>{orders_part(frame)}</section>"
    moment = "Départ de la partie" if frame.turn == 0 else f"Fin du tour {frame.turn}" + (" : fin de la partie" if frame.turn == frame.last else "")
    return (f'<section><h2>{moment}</h2><p class="tours">{link(frame.turn - 1, "← Tour précédent") if frame.turn > 0 else ""} '
            f'{link(frame.turn + 1, "Tour suivant →") if frame.turn < frame.last else ""}</p>'
            f'<nav class="tours" aria-label="Tours">Tour : {steps}</nav>'
            f'{universe_svg(frame, events)}<p class="muted">Chaque case est un monde : son numéro, la lettre de son propriétaire et les vaisseaux '
            'présents (VI, VP et VC des flottes). Les points de couleur signalent les flottes d’autres joueurs. Un monde sombre est neutre. '
            f'Survolez une case pour le détail, ou ouvrez le tableau.{moves}</p>{worlds_table(frame)}</section>{told}'
            f'<section><h2>Les joueurs à ce moment</h2>{players_table(frame)}</section>')
