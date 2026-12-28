"""Revoir une partie tour par tour : l'univers entier, chaque monde, les ordres et les combats de tous (NBL-D421,
NBL-D426 et NBL-D498).

Lit l'état complet de la partie : pour un joueur, cet écran n'existe qu'une fois le dernier tour publié. L'arbitre l'ouvre aussi
pendant la partie (NBL-D499).
"""

from html import escape
from typing import Optional
from urllib.parse import urlencode

from nebula.partie.known_treasures import treasure_label
from nebula.partie.order_families import world_of
from nebula.partie.turn_account import LOSSES
from nebula.regles.treasure_inventory import TreasureLocation
from .account_html import _losses, order_text, sentence
from .board_icons import icon
from .board_paths import world_order
from .page_frame import action_link

PITCH, TILE = 64, 52
_HALF = TILE // 2
# Huit teintes distinctes sur fond sombre ; au-delà de huit joueurs, la lettre de la case les départage.
_COLOURS = ("#4ea8de", "#f4a261", "#8bd17c", "#e76f6f", "#c39bd3", "#f2d06b", "#5fd0c5", "#f29ac2")
_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def _marks(roles) -> dict[str, tuple[str, str]]:
    """Lettre et couleur de chaque joueur, dans l'ordre du classement final."""
    return {player: (_LETTERS[rank % len(_LETTERS)], _COLOURS[rank % len(_COLOURS)]) for rank, (player, _) in enumerate(roles)}


def _badge(mark: Optional[tuple[str, str]]) -> str:
    if mark is None:
        return ""
    letter, colour = mark
    return (f'<svg class="pastille" viewBox="0 0 20 20" width="20" height="20" role="img" aria-label="{letter}"><rect width="20" height="20" rx="4" '
            f'fill="{colour}"/><text x="10" y="14.5">{letter}</text></svg>')


def _plural(count: int, word: str) -> str:
    return f"{count} {word}{'s' if count > 1 else ''}"


def replay_link(base: str, turn: int, **where) -> str:
    """Adresse échappée d'un tour ; `monde` ou `joueur` y ouvre un détail."""
    return escape(f"{base}/revoir?{urlencode({'tour': turn, **{key: value for key, value in where.items() if value is not None}})}")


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


def universe_svg(frame, events=(), base: str = "", selected: Optional[str] = None) -> str:
    """Carte de tous les mondes : couleur et lettre du propriétaire, vaisseaux présents, liaisons, trajets et combats du tour.

    Chaque monde mène à sa fiche. `ici`, un peu avant le monde choisi, est la cible des liens : le navigateur y fait défiler la carte."""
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
        alarm = ""
        around = (f'<rect class="combat" x="{x - _HALF - 3}" y="{y - _HALF - 3}" width="{TILE + 6}" height="{TILE + 6}" rx="8"/>'
                  if world.id in events else "")
        if around:
            facts.append("des événements ce tour")
            alarm = (f'<g class="alarme"><circle cx="{x + _HALF - 1}" cy="{y - _HALF + 1}" r="8"/>'
                       f'<text x="{x + _HALF - 1}" y="{y - _HALF + 5.5}">!</text></g>')
        chosen = world.id == selected
        if chosen:
            around += (f'<rect id="ici" class="repere" x="{max(0, x - 3 * PITCH)}" y="{max(0, y - 2 * PITCH)}" width="1" height="1"/>'
                       f'<rect class="choix" x="{x - _HALF - 5}" y="{y - _HALF - 5}" width="{TILE + 10}" height="{TILE + 10}" rx="9"/>')
        tiles.append(
            f'<a href="{replay_link(base, frame.turn, monde=world.id)}#ici"{" aria-current=\"true\"" if chosen else ""}><g class="monde{" trou" if hole else ""}"><title>{escape(" · ".join(facts))}</title>{around}'
            f'<rect class="fond" x="{x - _HALF}" y="{y - _HALF}" width="{TILE}" height="{TILE}" rx="6"/>'
            f'<rect class="case" x="{x - _HALF}" y="{y - _HALF}" width="{TILE}" height="{TILE}" rx="6" fill="{colour}" stroke="{colour if letter else "#7d97ab"}"/>'
            f'<text class="numero" x="{x}" y="{y - 4}">{"✕" if hole else escape(world.id)}</text>'
            f'<text class="garnison" x="{x}" y="{y + 12}"{f" fill=\"{colour}\"" if letter else ""}>{escape(" · ".join(part for part in (letter, f"{ships} V" if ships else "") if part))}</text>{dots}{alarm}</g></a>')
    return (f'<div class="univers"><svg viewBox="0 0 {width * PITCH} {height * PITCH}" width="{width * PITCH}" height="{height * PITCH}" '
            f'role="img" aria-label="Carte de l’univers à la fin du tour {frame.turn}"><g class="liens">{"".join(lines)}</g>{_moves(frame, spot, marks, width, height)}{"".join(tiles)}</svg></div>')


def players_table(frame, base: str = "") -> str:
    """Pour chaque joueur à ce tour : mondes, flottes, vaisseaux, populations, industries et points."""
    marks, totals = _marks(frame.roles), dict(frame.totals)
    rows = []
    for player, role in sorted(frame.roles, key=lambda item: (-totals.get(item[0], 0), item[0])):
        worlds = [w for w in frame.worlds if w.owner == player]
        fleets = [f for f in frame.fleets if f.owner == player]
        rows.append(
            f'<tr><td>{_badge(marks[player])}</td><th scope="row"><a href="{replay_link(base, frame.turn, joueur=player)}">{escape(player)}</a></th>'
            f'<td>{escape(role.capitalize())}</td>' + "".join(f'<td class="nombre">{value}</td>' for value in (
                len(worlds), len(fleets), sum(w.vi + w.vp for w in worlds) + sum(f.vc for f in fleets),
                sum(w.population for w in worlds), sum(w.industries for w in worlds), totals.get(player, 0))) + "</tr>")
    head = "".join(f'<th scope="col">{name}</th>' for name in ("Repère", "Joueur", "Classe")) + "".join(
        f'<th scope="col" class="nombre">{name}</th>' for name in ("Mondes", "Flottes", "Vaisseaux", "Populations", "Industries", "Points"))
    return f'<div class="referee-table"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def worlds_table(frame, base: str = "") -> str:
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
        rows.append(f'<tr><th scope="row"><a href="{replay_link(base, frame.turn, monde=world.id)}#fiche">{escape(world.id)}</a></th><td>{escape(owner)}</td>' + "".join(
            f'<td class="nombre">{value}</td>' for value in (world.population, world.industries, world.vi, world.vp, len(fleets),
                                                              sum(f.vc for f in fleets))) + f'<td>{escape(", ".join(guests))}</td></tr>')
    head = '<th scope="col">Monde</th><th scope="col">Propriétaire</th>' + "".join(
        f'<th scope="col" class="nombre">{name}</th>' for name in ("Populations", "Industries", "VI", "VP", "Flottes", "VC")
    ) + '<th scope="col">Flottes d’autres joueurs</th>'
    return (f'<details class="deplier"><summary>{icon("chevron", "chevron")}Consulter les mondes en tableau</summary><div class="referee-table"><table><thead><tr>'
            f'{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></details>')


_SHOWN = 4  # Au-delà, les mondes suivants se déplient : les ordres du tour restent sous les yeux.


def events_part(events: dict[str, list[str]], base: str, turn: int) -> str:
    blocks = [f'<li><a class="etiquette arret" href="{replay_link(base, turn, monde=world)}#ici">{icon("alerte")}Monde {escape(world)}</a>'
              f'<ul>{"".join(f"<li>{escape(row)}</li>" for row in rows)}</ul></li>' for world, rows in events.items()]
    more = _fold(f"{_plural(len(blocks) - _SHOWN, 'autre monde').replace('autre mondes', 'autres mondes')}", f'<ul class="evenements">{"".join(blocks[_SHOWN:])}</ul>') if len(blocks) > _SHOWN else ""
    return "<h2>Événements et combats</h2>" + (
        f'<ul class="evenements">{"".join(blocks[:_SHOWN])}</ul>{more}' if blocks else '<p class="muted">Aucun combat, aucune capture et aucun cadeau.</p>')


def _fold(title: str, body: str) -> str:
    return f'<details class="deplier"><summary>{icon("chevron", "chevron")}{title}</summary>{body}</details>'


def _fleet_facts(frame, fleet) -> str:
    """Tout ce qu'une flotte porte, et d'où elle vient."""
    state, origins = frame.state, {ident: world for ident, world, _ in frame.origins}
    aboard = [_plural(fleet.cargo_mp, "MP").replace("MPs", "MP")] if fleet.cargo_mp else []
    aboard += [f"{c.count} {names[c.count > 1]}" for cargo, names in (
        (state.population_cargo, ("non-converti", "non-convertis")), (state.convert_cargo, ("converti", "convertis")),
        (state.robot_cargo, ("robot", "robots"))) for c in cargo or () if c.fleet == fleet.id]
    if state.bombs is not None and fleet.id in state.bombs.fleets:
        aboard.append("une bombe")
    facts = [f"{fleet.vc} VC", f"{fleet.vt} VT", "à bord : " + ", ".join(aboard) if aboard else "", "en paix" if fleet.peaceful else "en guerre"]
    if origins.get(fleet.id, fleet.world) != fleet.world:
        facts.append(f"venue de {origins[fleet.id]}")
    return " · ".join(filter(None, facts))


def _evolution(frame, ident: str, base: str) -> str:
    """Le même monde à la fin de chaque tour, du plus récent au plus ancien."""
    rows, last = [], None
    for turn, worlds, fleets in frame.past:
        world = next((w for w in worlds if w.id == ident), None)
        if world is None:
            continue
        ships = world.vi + world.vp + sum(f.vc for f in fleets if f.world == ident)
        owner = "Trou noir" if world.kind == "trou_noir" else escape(world.owner or "Neutre")
        changed, last = last is not None and last != owner, owner
        owner = f"<strong>{owner}</strong>" if changed else owner
        rows.append(f'<tr><th scope="row"><a href="{replay_link(base, turn, monde=ident)}#ici">{turn}</a></th><td>{owner}</td>'
                    + "".join(f'<td class="nombre">{value}</td>' for value in (world.population, world.industries, world.mp, ships)) + "</tr>")
    head = '<th scope="col">Tour</th><th scope="col">Propriétaire</th>' + "".join(
        f'<th scope="col" class="nombre">{name}</th>' for name in ("Pop.", "Ind.", "MP", "Vaisseaux"))
    return (f'<details><summary>Évolution depuis le départ</summary><div class="referee-table"><table><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(reversed(rows))}</tbody></table></div></details>')


def world_sheet(frame, world, events, base: str) -> str:
    """Tout ce qu'un monde contient à la fin de ce tour, ce qui s'y est passé et les ordres qui l'ont concerné (NBL-D498)."""
    state, marks, hole = frame.state, _marks(frame.roles), world.kind == "trou_noir"
    name = getattr(world, "name", "")
    owner = "Trou noir" if hole else "Neutre" if world.owner is None else f"À {world.owner}"
    known = {w.id for w in frame.worlds}
    around = " ".join(f'<a href="{replay_link(base, frame.turn, monde=other)}#ici">{escape(other)}</a>'
                      for other in sorted(world.links, key=world_order) if other in known)
    faithful = [f"{c.count} {'converti' if c.count == 1 else 'convertis'} à la Foi de {c.faith}" for c in state.converts or () if c.world == world.id and c.count]
    robots = world.id in (state.robots or ())
    facts = [] if hole else [
        ("Robots" if robots else "Populations", f"{world.population} sur {world.cap}" + (f", dont {' et '.join(faithful)}" if faithful else "")),
        ("Industries", str(world.industries) + (f", dont {world.active} actives" if world.active is not None and world.industries else "")),
        ("MP en stock", str(world.mp)), ("Capacité minière", str(world.mining_capacity)), ("Défenses", f"{world.vi} VI, {world.vp} VP")]
    if getattr(world, "plunder_count", 0):
        facts.append(("Pillages", str(world.plunder_count)))
    if state.bombs is not None and world.id in state.bombs.worlds:
        facts.append(("Bombe", "Ce monde a été détruit par une bombe."))
    fleets = sorted((f for f in frame.fleets if f.world == world.id), key=lambda f: (f.owner is None, f.owner != world.owner, f.owner or "", world_order(f.id)))
    rows = "".join(f'<li>{_badge(marks.get(f.owner))}<span><strong>Flotte {escape(f.id)}</strong> · {escape(f.owner or "neutre")}<br><small>'
                   f'{escape(_fleet_facts(frame, f))}</small></span></li>' for f in fleets)
    here = {f.id for f in fleets}
    pieces = "".join(
        f"<li>{escape(treasure_label(piece))} <small>{'au sol' if piece.location is TreasureLocation.WORLD else f'à bord de la flotte {escape(piece.holder)}'}</small></li>"
        for piece in state.treasures or ()
        if (piece.holder == world.id if piece.location is TreasureLocation.WORLD else piece.holder in here))
    told = "".join(f"<li>{escape(row)}</li>" for row in events.get(world.id, ()))
    given = "".join(
        f'<h4>{escape(player)}</h4><ul class="ordres-joues">{items}</ul>' for player, account, before in frame.orders
        if (items := "".join(order_text(item, before, third=True) for item in account.orders if world.id == world_of(
            before.knowledge, item.order, getattr(before, "own_treasures", ()), before.foreign_fleets))))
    part = lambda title, body: f"<h3>{title}</h3>{body}" if body else ""
    return (f'<div class="titre-fiche">{_badge(marks.get(world.owner))}<h2>Monde {escape(world.id)}{f" « {escape(name)} »" if name else ""}</h2>'
            f'<a class="fermer" href="{replay_link(base, frame.turn)}" title="Fermer la fiche">{icon("fermer")}<span class="cache">Fermer la fiche</span></a></div>'
            f'<p class="muted">{escape(owner)}, {"au départ" if frame.turn == 0 else f"à la fin du tour {frame.turn}"}</p>'
            f'<dl>{"".join(f"<dt>{title}</dt><dd>{escape(value)}</dd>" for title, value in facts)}</dl>'
            f'<p class="voisins">Voisins : {around or "aucun"}</p>{part(f"Flottes ({len(fleets)})", f"<ul class=\"flottes-vues\">{rows}</ul>" if rows else "")}'
            f'{part("Trésors", f"<ul>{pieces}</ul>" if pieces else "")}{part("Ce tour", f"<ul>{told}</ul>" if told else "")}'
            f'{part("Ordres donnés ici", given)}{_evolution(frame, world.id, base)}')


def orders_part(frame, base: str = "") -> str:
    """Les ordres de chaque joueur, repliés, avec leur résultat : ceux qui ont échoué d'abord."""
    sent, rows = {player: (account, before) for player, account, before in frame.orders}, []
    for player, role in frame.roles:
        if player in sent:
            account, before = sent[player]
            failed = sum(not item.applied for item in account.orders)
            items = "".join(order_text(item, before, third=True) for item in sorted(account.orders, key=lambda item: item.applied))
            count = _plural(len(account.orders), "ordre") + (f", dont {failed} sans effet" if failed else "") if items else "Zéro ordre envoyé"
            body = f'<ul class="ordres-joues">{items}</ul>' if items else ""
        else:
            count, body = "Aucun envoi", ""
        rows.append(f'<details><summary><strong>{escape(player)}</strong><span class="muted">{count}</span>{icon("chevron", "chevron")}</summary>'
                    f'{body}<p>{escape(role.capitalize())} · {_report_link(base, frame, player)}</p></details>')
    return f'<h2>Ordres du tour</h2><div class="par-joueur">{"".join(rows)}</div>'


def _report_link(base: str, frame, player: str) -> str:
    return f'<a href="{replay_link(base, frame.turn, joueur=player)}">Compte rendu de {escape(player)}</a>'


def moment(frame) -> str:
    return "Départ de la partie" if frame.turn == 0 else f"Fin du tour {frame.turn:02d}"


def nearby(base: str, frame, **where) -> str:
    """Tour précédent et tour suivant, en gardant le monde ou le joueur ouvert."""
    mark = "#ici" if "monde" in where else ""
    step = lambda turn, text, picture: action_link(replay_link(base, turn, **where) + mark, text, picture, "bouton")
    return (step(frame.turn - 1, "Tour précédent", "retour") if frame.turn > 0 else "") + (
        step(frame.turn + 1, "Tour suivant", "aller") if frame.turn < frame.last else "")


def band(base: str, frame, **where) -> str:
    """Tous les tours, celui qui est montré en évidence."""
    mark = "#ici" if "monde" in where else ""
    return '<nav class="bande-tours" aria-label="Tours">' + "".join(
        f'<strong aria-current="true">{turn:02d}</strong>' if turn == frame.turn else
        f'<a href="{replay_link(base, turn, **where)}{mark}">{turn:02d}</a>' for turn in range(0, frame.last + 1)) + "</nav>"


def replay_body(base: str, frame, selected: Optional[str] = None) -> str:
    """Corps de l'écran : choix du tour, carte de l'univers, puis à côté la fiche du monde choisi ou ce qui s'est passé."""
    events, world = turn_events(frame), next((w for w in frame.worlds if w.id == selected), None)
    choice = {} if world is None else {"monde": world.id}
    told = f"{events_part(events, base, frame.turn)}{orders_part(frame, base)}" if frame.turn > 0 else ""
    players = players_table(frame, base)
    reading = _fold("Lire cette carte", "<p>Chaque case est un monde : son numéro, la lettre de son propriétaire et les vaisseaux présents (VI, VP et VC des flottes). "
                    "Les points de couleur signalent les flottes d’autres joueurs. Un monde sombre est neutre."
                    + (" Une flèche montre le trajet des flottes d’un joueur pendant le tour. Un cadre rouge et un point d’exclamation signalent un combat ou un événement."
                       if frame.turn > 0 else "") + "</p>")
    universe = (f'<section><p class="surtitre">Univers / {_plural(len(frame.worlds), "monde")}</p>{universe_svg(frame, events, base, selected)}'
                f'<p class="muted">Choisissez un monde pour lire sa fiche.</p>{worlds_table(frame, base)}{reading}</section>')
    if world is None:
        side = f'<section>{told}{_fold("Les joueurs à ce moment", players)}</section>' if told else f"<section><h2>Les joueurs au départ</h2>{players}</section>"
        return f'{band(base, frame)}<div class="deux large relecture">{universe}{side}</div>'
    return (f'{band(base, frame, **choice)}<div class="deux large relecture ouverte">{universe}'
            f'<aside id="fiche" aria-label="Fiche du monde {escape(world.id)}">{world_sheet(frame, world, events, base)}</aside></div>'
            f'<div class="deux large"><section><h2>Les joueurs à ce moment</h2>{players}</section>{f"<section>{told}</section>" if told else ""}</div>')
