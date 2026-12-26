"""Revoir une partie terminée tour par tour : l'univers entier, tous joueurs confondus (NBL-D421).

Lit l'état complet de la partie : cet écran n'existe qu'une fois le dernier tour publié.
"""

from html import escape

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


def universe_svg(frame) -> str:
    """Carte de tous les mondes : couleur et lettre du propriétaire, vaisseaux présents, liaisons."""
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
        tiles.append(
            f'<g class="monde{" trou" if hole else ""}"><title>{escape(" · ".join(facts))}</title>'
            f'<rect x="{x - _HALF}" y="{y - _HALF}" width="{TILE}" height="{TILE}" rx="6" fill="{colour}"/>'
            f'<text class="numero" x="{x}" y="{y - 6}">{"✕" if hole else escape(world.id)}</text>'
            f'<text class="garnison" x="{x}" y="{y + 10}">{escape(" · ".join(part for part in (letter, f"{ships} V" if ships else "") if part))}</text>{dots}</g>')
    return (f'<div class="univers"><svg viewBox="0 0 {width * PITCH} {height * PITCH}" width="{width * PITCH}" height="{height * PITCH}" '
            f'role="img" aria-label="Carte de l’univers à la fin du tour {frame.turn}"><g class="liens">{"".join(lines)}</g>{"".join(tiles)}</svg></div>')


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


def replay_body(base: str, frame) -> str:
    """Corps de l'écran : choix du tour, carte de l'univers, tableau des joueurs."""
    def link(turn, text):
        return f'<a class="bouton" href="{base}/revoir?tour={turn}">{text}</a>'

    steps = " ".join(f'<strong aria-current="true">{turn}</strong>' if turn == frame.turn else f'<a href="{base}/revoir?tour={turn}">{turn}</a>'
                     for turn in range(0, frame.last + 1))
    moment = "Départ de la partie" if frame.turn == 0 else f"Fin du tour {frame.turn}" + (" : fin de la partie" if frame.turn == frame.last else "")
    return (f'<section><h2>{moment}</h2><p class="tours">{link(frame.turn - 1, "← Tour précédent") if frame.turn > 0 else ""} '
            f'{link(frame.turn + 1, "Tour suivant →") if frame.turn < frame.last else ""}</p>'
            f'<nav class="tours" aria-label="Tours">Tour : {steps}</nav>'
            f'{universe_svg(frame)}<p class="muted">Chaque case est un monde : son numéro, la lettre de son propriétaire et les vaisseaux '
            'présents (VI, VP et VC des flottes). Les points de couleur signalent les flottes d’autres joueurs. Un monde sombre est neutre. '
            f'Survolez une case pour le détail, ou ouvrez le tableau.</p>{worlds_table(frame)}</section>'
            f'<section><h2>Les joueurs à ce moment</h2>{players_table(frame)}</section>')
