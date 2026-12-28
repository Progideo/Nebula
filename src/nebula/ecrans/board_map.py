"""Carte de l'écran de jeu : modes, trajets, distances et notes, sans accès à l'instantané de la partie (NBL-D370)."""

from collections import Counter
from dataclasses import dataclass, field, replace
from html import escape
from typing import Callable, Mapping, Optional

from nebula.partie.annexes import MAX_CELL, PlayerNote, WorldNote
from nebula.partie.knowledge import Knowledge
from nebula.partie.known_worlds import BlackHoleIntel, MevaWorldDetails, NamedWorldIntel
from nebula.partie.order_review.exposure import published_budget
from .board_paths import Danger, ships, world_order
from .board_place import arrange, faults, gap
from .player_map import connections, world_status

TILE, PITCH, MARGIN = 72, 108, 60
_HALF = TILE // 2
_FRAME = 7  # Écart entre un monde de départ et son second cadre.
RINGS = 8
MODES = {"general": "Général", "eco": "Économique", "mil": "Militaire", "explo": "Exploration", "tresors": "Trésors"}
OWNERS = {"moi": ("●", "À moi"), "allie": ("◆", "Confiance"), "autre": ("■", "Autre joueur"),
          "neutre": ("○", "Neutre"), "inconnu": ("?", "Inconnu"), "trou": ("✕", "Trou noir")}


@dataclass(frozen=True)
class Scene:
    """Tout ce que la carte affiche, déjà limité au rapport du joueur ou au fichier importé."""

    view: Knowledge
    foreign_fleets: tuple = ()
    players: Mapping[str, PlayerNote] = field(default_factory=dict)
    notes: Mapping[str, WorldNote] = field(default_factory=dict)
    homes: frozenset[str] = frozenset()  # Mondes de départ sûrs : le mien, et ceux qu'un joueur m'a révélés (NBL-D493).
    risks: Mapping[str, Danger] = field(default_factory=dict)
    selected: Optional[str] = None
    rings: Mapping[str, int] = field(default_factory=dict)
    treasures: Mapping[str, int] = field(default_factory=dict)
    museums: tuple[str, ...] = ()
    past: tuple[tuple[str, bool, tuple[str, ...]], ...] = ()  # Flotte, à moi, mondes reliés au tour précédent.
    planned: tuple[tuple[str, tuple[str, ...]], ...] = ()
    route: tuple[str, ...] = ()
    reachable: Optional[frozenset[str]] = None  # Mondes cliquables pendant le tracé d'un déplacement.
    prepared: Mapping[str, int] = field(default_factory=dict)
    size: Optional[tuple[int, int]] = None
    placing: Optional[str] = None  # Mode « Déplacer les mondes » : le monde choisi, ou "" tant qu'aucun ne l'est.
    proposed: Optional[Mapping[tuple[str, str], str]] = None  # Placement automatique montré : ses liaisons imparfaites.
    received: Mapping[str, str] = field(default_factory=dict)  # Mondes connus par une fiche reçue : par qui, à quel tour.


def owner_kind(scene: Scene, world) -> str:
    if isinstance(world, BlackHoleIntel):
        return "trou"
    if world.details is None:
        return "inconnu"
    owner = world.details.owner
    if owner is None:
        return "neutre"
    if owner == scene.view.player:
        return "moi"
    return "allie" if scene.players.get(owner, PlayerNote()).trust == "allie" else "autre"


def cells(worlds, edges, notes: Mapping[str, WorldNote], sizes=(0, 0)) -> dict[str, tuple[int, int]]:
    """Case de chaque monde : coordonnées publiées, sinon choix du joueur, sinon près d'un voisin connu.

    `sizes` est la taille connue du tore, ou 0 : deux cases à un tour l'une de l'autre sont la même.
    """
    if all(sizes) and sizes[0] * sizes[1] < len(worlds):
        sizes = (0, 0)
    placed: dict[str, tuple[int, int]] = {}
    taken: set[tuple[int, int]] = set()

    def key(cell):
        return tuple(n % size if size else n for n, size in zip(cell, sizes))

    def put(ident, cell):
        placed[ident] = cell
        taken.add(key(cell))

    ordered = sorted(worlds, key=lambda w: world_order(w.id))
    for world in ordered:
        if world.coordinates is not None and key(world.coordinates) not in taken:
            put(world.id, world.coordinates)
    for world in ordered:
        note = notes.get(world.id)
        if world.id not in placed and note is not None and note.x is not None and key((note.x, note.y)) not in taken:
            put(world.id, (note.x, note.y))
    beside: dict[str, set[str]] = {world.id: set() for world in worlds}
    for one, other in edges:
        beside[one].add(other)
        beside[other].add(one)
    waiting = [world.id for world in ordered if world.id not in placed]

    def nearest(anchors):
        """Case libre qui garde les voisins à portée de liaison, au plus près d'eux."""
        cx, cy = (round(sum(axis) / len(anchors)) for axis in zip(*anchors))
        radius = 1
        while True:
            # L'intérieur du carré est déjà plein : seul son bord est nouveau, sauf au premier essai.
            free = [(x, y) for x in range(cx - radius, cx + radius + 1)
                    for y in range(cy - radius, cy + radius + 1, 1 if radius == 1 or abs(x - cx) == radius else 2 * radius)
                    if key((x, y)) not in taken]
            if free:
                return min(free, key=lambda c: (
                    sum(max(0, max(abs(c[0] - x), abs(c[1] - y)) - 1) for x, y in anchors),
                    sum((c[0] - x) ** 2 + (c[1] - y) ** 2 for x, y in anchors),
                    sum(key((c[0] + dx, c[1] + dy)) in taken for dx in (-1, 0, 1) for dy in (-1, 0, 1)), c))
            radius += 1

    known = {ident: len(beside[ident] & placed.keys()) for ident in waiting}  # Voisins déjà placés.
    while waiting:
        best = max(waiting, key=known.__getitem__) if placed else None
        anchors = [placed[w] for w in sorted(beside[best] & placed.keys())] if best is not None else []
        if anchors:
            put(best, nearest(anchors))
        else:  # Groupe sans lien connu avec le reste : à part, à droite.
            best = waiting[0]
            used = placed.values()
            cell = (max(x for x, _ in used) + 3, min(y for _, y in used)) if used else (0, 0)
            put(best, nearest([cell]) if key(cell) in taken else cell)
        waiting.remove(best)
        for ident in beside[best]:
            if ident in known:
                known[ident] += 1
    return placed


def aligned(worlds, notes: Mapping[str, WorldNote], cut) -> Mapping[str, WorldNote]:
    """Places notées, dans le repère de la carte dessinée.

    Le joueur garde sa carte entière : chaque place suit donc le monde publié le plus proche d'elle sur cette carte, même si
    le rapport vient de publier ses coordonnées ou si la coupe du tore a changé.
    """
    fixed = [((notes[w.id].x, notes[w.id].y), w.coordinates) for w in sorted(worlds, key=lambda w: world_order(w.id))
             if w.coordinates is not None and w.id in notes and notes[w.id].x is not None]

    def drawn(x, y):
        if not fixed:
            return tuple((n - start) % size if size else n for n, (start, size) in zip((x, y), cut))
        (ax, ay), (bx, by) = min(fixed, key=lambda pair: max(abs(pair[0][0] - x), abs(pair[0][1] - y)))
        return x + bx - ax, y + by - ay
    return {key: note if note.x is None else _moved(note, drawn(note.x, note.y)) for key, note in notes.items()}


def _moved(note: WorldNote, cell) -> WorldNote:
    x, y = cell
    return replace(note, x=x, y=y) if max(abs(x), abs(y)) <= MAX_CELL else replace(note, x=None, y=None)


@dataclass(frozen=True)
class Layout:
    """La carte telle qu'elle est dessinée, et le retour d'une case dessinée à la place notée."""

    worlds: tuple
    grid: Mapping[str, tuple[int, int]]
    cut: tuple[tuple[int, int], tuple[int, int]] = ((0, 0), (0, 0))

    def noted(self, cell) -> tuple[int, int]:
        return tuple(n + start for n, (start, _) in zip(cell, self.cut))

    def drawn(self, spot) -> tuple[int, int]:
        return tuple(n - start for n, (start, _) in zip(spot, self.cut))

    def named(self, cell) -> tuple[int, int]:
        """Colonne et ligne que le joueur lit : celles du rapport, même si la carte est coupée ailleurs."""
        return tuple(n % size if size else n for n, (_, size) in zip(self.noted(cell), self.cut))

    def free(self, ident: str) -> list[tuple[int, int]]:
        """Cases où poser un monde : le plan connu et son bord, sans les cases prises par d'autres."""
        others = [cell for world, cell in self.grid.items() if world != ident]
        taken = {self.named(cell) for cell in others}
        columns, rows = (range(min(used) - 1, max(used) + 2) for used in zip(*self.grid.values()))
        if len(columns) * len(rows) <= 1500:
            spots = [(x, y) for y in rows for x in columns]
        else:  # Un monde posé très loin : seules les cases proches d'un monde se montrent.
            spots = sorted({(x + dx, y + dy) for x, y in self.grid.values() for dx in range(-2, 3) for dy in range(-2, 3)})
        return [cell for cell in spots if self.named(cell) not in taken and max(map(abs, self.noted(cell))) <= MAX_CELL]

    def find(self, ident: str, spot: tuple[int, int]) -> Optional[tuple[int, int]]:
        """Case dessinée pour une place notée ou lue sur la carte ; `None` si un autre monde y est."""
        drawn = tuple((n - start) % size if size else n - start for n, (start, size) in zip(spot, self.cut))
        same = [cell for cell in self.free(ident) if self.named(cell) == self.named(drawn)]
        exact = next((cell for cell in same if self.noted(cell) == spot), None)
        if exact is not None or same:
            return exact or same[0]
        taken = {self.named(cell) for world, cell in self.grid.items() if world != ident}
        return None if self.named(drawn) in taken else drawn


def layout(worlds, notes: Mapping[str, WorldNote], size=None) -> Layout:
    edges = connections(worlds)
    if size is not None:  # Un plan importé donne sa taille et garde son orientation d'origine.
        return Layout(worlds, cells(worlds, edges, notes))
    moved, cut = unrolled(worlds, edges)
    return Layout(moved, cells(moved, edges, aligned(moved, notes, cut), tuple(size for _, size in cut)), cut)


@dataclass(frozen=True)
class Proposal:
    """Placement automatique : une proposition que le joueur garde ou non."""

    places: Mapping[str, tuple[int, int]]  # Place notée de chaque monde sans coordonnées publiées.
    faults: Mapping[tuple[str, str], str]
    links: int
    moved: int
    sized: bool  # Taille du tore connue dans les deux sens.


def propose(worlds, notes: Mapping[str, WorldNote]) -> Proposal:
    plan, edges = layout(worlds, notes), connections(worlds)
    sizes = tuple(size for _, size in plan.cut)
    fixed = {w.id: plan.grid[w.id] for w in worlds if w.coordinates is not None}
    start = {ident: cell for ident, cell in plan.grid.items() if ident not in fixed}
    found = arrange(fixed, start, edges, sizes)
    links = [edge for edge in edges if not fixed.keys() >= set(edge)]  # Entre deux mondes publiés, rien ne se choisit.
    places = {ident: plan.noted(cell) for ident, cell in found.items() if max(map(abs, plan.noted(cell))) <= MAX_CELL}
    return Proposal(places, faults({**fixed, **found}, links, sizes),
                    len(links), sum(cell != start[ident] for ident, cell in found.items()), all(sizes))


def unrolled(worlds, edges):
    """Coupe le tore dans sa plus grande zone vide, pour que les mondes connus restent d'un seul tenant.

    La taille du plan n'est pas publiée. Une liaison entre deux bords la donne : les mondes reliés se touchent, donc un
    écart de 11 colonnes veut dire 12 colonnes. Sans une telle liaison, rien ne bouge.
    """
    spots = {w.id: w.coordinates for w in worlds if w.coordinates is not None}
    moves = []
    for axis in (0, 1):
        spans = {abs(spots[a][axis] - spots[b][axis]) + 1 for a, b in edges if a in spots and b in spots}
        size, used = max(spans, default=0), sorted({cell[axis] for cell in spots.values()})
        if size <= 2 or used[-1] >= size:
            moves.append((0, 0))
            continue
        gaps = [((used[(i + 1) % len(used)] - one - 1) % size, used[(i + 1) % len(used)]) for i, one in enumerate(used)]
        moves.append((max(gaps, key=lambda gap: (gap[0], -gap[1]))[1], size))

    def turn(cell):
        return tuple((n - start) % size if size else n for n, (start, size) in zip(cell, moves))
    return tuple(w if w.coordinates is None else replace(w, coordinates=turn(w.coordinates)) for w in worlds), tuple(moves)


def _wraps(a, b, both_exact: bool, size, sizes) -> bool:
    """La carte est un tore : une liaison qui passe par le bord n'est pas tracée en travers."""
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    if size is not None:
        return dx > size[0] // 2 or dy > size[1] // 2
    return both_exact and max(dx, dy) > 1 or any(n and d > n // 2 for d, n in zip((dx, dy), sizes))


def _ends(one: str, other: str = "") -> str:
    """Mondes aux deux bouts d'un trait : il les suit quand le joueur en fait glisser un. Une amorce de bord n'en a qu'un."""
    return f' data-a="{escape(one)}"' + (f' data-b="{escape(other)}"' if other else "")


def _polyline(points, style, extra=""):
    path = " ".join(f"{x},{y}" for x, y in points)
    return f'<polyline class="{style}" points="{path}" marker-end="url(#pointe)"{extra}/>'


def _short(text: str, size: int = 9) -> str:
    return text if len(text) <= size else text[:size - 1] + "…"


def _lines(scene: Scene, world, own: Counter, others: Counter) -> dict[str, tuple[str, str]]:
    """Deux lignes de texte par mode. Le texte double toujours la couleur."""
    view, details, hole = scene.view, world.details, isinstance(world, BlackHoleIntel)
    fleets = " ".join(filter(None, (f"▲{own[world.id]}" if own[world.id] else "",
                                    f"▼{others[world.id]}" if others[world.id] else "")))
    age = "trou noir" if hole else "jamais vu" if world.seen_turn is None else f"vu T{world.seen_turn:02d}"
    if hole:
        blank = ("trou noir", "")
        return {"general": blank, "eco": blank, "mil": blank, "explo": (age, f"T{world.seen_turn:02d}"), "tresors": blank}
    name = "" if details is None else "neutre" if details.owner is None else details.owner
    pieces = scene.treasures.get(world.id, 0)
    mine = sum(f.vc + f.vt for f in view.own_fleets if f.world == world.id)
    theirs = sum(ships(f) for f in scene.foreign_fleets if f.world == world.id)
    force = " ".join(filter(None, (f"▲{mine}v" if mine else "", f"▼{theirs}v" if theirs else "")))
    old = "" if world.seen_turn is None or world.seen_turn == view.turn else f"T{world.seen_turn:02d}"
    return {
        "general": ("Signalé", fleets or "–") if world.seen_turn is None else (_short(name).capitalize() if name == "neutre" else _short(name), fleets or old),
        "eco": ("", "") if details is None else (f"P{details.population}/{details.cap}", f"I{details.industries} MP{details.mp}"),
        "mil": ("" if details is None else f"VI{details.vi} VP{details.vp}", force),
        "explo": (age, f"E {details.meva_count}/8" if isinstance(details, MevaWorldDetails) else ""),
        "tresors": (f"◈ {pieces}" if pieces else "", "musée" if world.id in scene.museums else ""),
    }


def _classes(scene: Scene, world) -> str:
    view, details = scene.view, world.details
    found = [f"o-{owner_kind(scene, world)}", world_status(world, view.turn)[0]]
    risk = scene.risks.get(world.id)
    if risk is not None:
        found.append(f"r{risk.level}")
    if details is not None:
        budget = published_budget(details)
        found.append(f"e{0 if not budget else 1 if budget < 10 else 2 if budget < 30 else 3}")
    found.append("x0" if world.seen_turn is None and not isinstance(world, BlackHoleIntel)
                 else "x2" if world.seen_turn == view.turn else "x1")
    if scene.treasures.get(world.id):
        found.append("t1")
    if world.id in scene.received:
        found.append("recu")
    if world.id in scene.rings:
        found.append(f"d{scene.rings[world.id]}")
    if world.id in scene.route:
        found.append("etape")
    if scene.reachable is not None and world.id not in scene.reachable and world.id not in scene.route:
        found.append("hors")
    return " ".join(found)


def starts(scene: Scene, ident: str) -> str:
    """« sur » pour un monde de départ connu, « suppose » s'il ne l'est que d'après une note du joueur, sinon rien."""
    note = scene.notes.get(ident)
    return "sur" if ident in scene.homes else "suppose" if note is not None and note.home else ""


def _description(scene: Scene, world, own: Counter, others: Counter) -> str:
    details = world.details
    parts = [f"Monde {world.id}", world_status(world, scene.view.turn)[1]]
    if isinstance(world, NamedWorldIntel):
        parts.insert(1, f"« {world.name} »")
    if details is not None:
        parts += ["neutre" if details.owner is None else f"à {details.owner}",
                  f"population {details.population} sur {details.cap}", f"{details.industries} industries",
                  f"{details.mp} MP", f"{details.vi} VI", f"{details.vp} VP"]
    if world.id in scene.received:
        parts.insert(1, scene.received[world.id])
    if starts(scene, world.id):
        parts.insert(1, "monde de départ" if starts(scene, world.id) == "sur" else "monde de départ, d’après ma note")
    if own[world.id]:
        parts.append(f"{own[world.id]} de mes flottes")
    if others[world.id]:
        parts.append(f"{others[world.id]} autres flottes")
    risk = scene.risks.get(world.id)
    if risk is not None and risk.level:
        parts.append(risk.text)
    note = scene.notes.get(world.id)
    if note is not None and note.text:
        parts.append(f"note : {note.text}")
    return " · ".join(parts)


def render_map(scene: Scene, href: Callable[[str], str], spot: Optional[Callable[[int, int], Optional[str]]] = None) -> str:
    """SVG de la carte. `href` et `spot` rendent des adresses déjà échappées."""
    view = scene.view
    if not view.worlds:
        return '<p>Aucun monde n’est signalé dans ce rapport.</p>'
    edges = connections(view.worlds)
    plan = layout(view.worlds, scene.notes, scene.size)
    worlds, grid = plan.worlds, plan.grid
    free = plan.free(scene.placing) if scene.placing is not None and spot is not None else []
    movable = {w.id for w in view.worlds if w.coordinates is None} if scene.placing is not None and scene.proposed is None else ()
    sizes = scene.size or tuple(size for _, size in plan.cut)
    left, top = min(x for x, _ in (*grid.values(), *free)), min(y for _, y in (*grid.values(), *free))
    places = {w: ((x - left) * PITCH + MARGIN, (y - top) * PITCH + MARGIN) for w, (x, y) in grid.items()}
    width = (max(x for x, _ in (*grid.values(), *free)) - left) * PITCH + 2 * MARGIN
    height = (max(y for _, y in (*grid.values(), *free)) - top) * PITCH + 2 * MARGIN
    exact = {w.id for w in worlds if w.coordinates is not None and grid[w.id] == w.coordinates}
    drawn = [f'<svg xmlns="http://www.w3.org/2000/svg" role="group" aria-label="Carte des mondes connus" '
             f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
             '<defs><marker id="pointe" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" '
             'orient="auto-start-reverse"><path d="M0 0L8 4L0 8z" fill="context-stroke"/></marker></defs><g class="liens">']
    # Le mode « Déplacer les mondes » ne montre que les liaisons entre les mondes, aucun trajet de flotte.
    past, planned, route = (scene.past, scene.planned, scene.route) if scene.placing is None else ((), (), ())
    wrapped = set()
    for one, other in edges:
        a, b = places[one], places[other]
        flaw = ' class="defaut"' if scene.proposed and (one, other) in scene.proposed else ""
        if not _wraps(grid[one], grid[other], one in exact and other in exact, scene.size, sizes):
            drawn.append(f'<line{flaw} x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}"{_ends(one, other)}/>')
            continue
        wrapped |= {(one, other), (other, one)}
        for start, end in ((one, other), (other, one)):
            x, y = places[start]
            # Sans la taille du tore, deux mondes publiés reliés de loin se touchent par le bord : l'amorce part à l'opposé.
            short = [d if size or abs(d) < 2 or not {one, other} <= exact else -d
                     for d, size in zip(gap(grid[start], grid[end], sizes), sizes)]
            step = [(d > 0) - (d < 0) for d in short]
            ex, ey = x + step[0] * PITCH * .47, y + step[1] * PITCH * .47
            drawn.append(f'<line class="bord{" defaut" if flaw else ""}" x1="{x}" y1="{y}" x2="{ex:.0f}" y2="{ey:.0f}"{_ends(start)}/>'
                         f'<text class="renvoi" x="{x + step[0] * PITCH * .52:.0f}" y="{y + step[1] * PITCH * .52:.0f}"{_ends(start)}>'
                         f'{escape(end)}</text>')
    drawn.append('</g><g class="trajets passes">')
    for fleet, mine, worlds in past:
        for one, other in zip(worlds, worlds[1:]):
            if one in places and other in places and one != other and (one, other) not in wrapped:
                drawn.append(_polyline(_shifted(places, one, other), "passe mien" if mine else "passe"))
    drawn.append('</g><g class="trajets prevus">')
    for fleet, worlds in planned:
        for one, other in zip(worlds, worlds[1:]):
            if one in places and other in places and (one, other) not in wrapped:
                drawn.append(_polyline(_shifted(places, one, other, 9), "prevu"))
    drawn.append("</g>")
    if len(route) > 1:
        drawn.append('<g class="trajets">' + "".join(
            _polyline(_shifted(places, one, other, 0), "choisi") for one, other in zip(route, route[1:])
            if (one, other) not in wrapped) + "</g>")

    for cell in free:
        if cell != grid.get(scene.placing):
            x, y = (cell[0] - left) * PITCH + MARGIN, (cell[1] - top) * PITCH + MARGIN
            noted = plan.noted(cell)
            target = spot(*noted)
            tag, go = ("g", "") if target is None else (
                "a", f' href="{target}" aria-label="Case libre, colonne {plan.named(cell)[0]}, ligne {plan.named(cell)[1]}"')
            drawn.append(f'<{tag} class="case" data-x="{noted[0]}" data-y="{noted[1]}"{go}>'
                         f'<rect x="{x - _HALF}" y="{y - _HALF}" width="{TILE}" height="{TILE}" rx="8"/>{_place(plan, cell, x, y)}</{tag}>')
    own = Counter(f.world for f in view.own_fleets)
    others = Counter(f.world for f in scene.foreign_fleets)
    for world in sorted(view.worlds, key=lambda w: world_order(w.id)):
        x, y = places[world.id]
        label, text = escape(world.id), escape(_description(scene, world, own, others))
        current = ' aria-current="true"' if world.id == scene.selected else ""
        mark = OWNERS[owner_kind(scene, world)][0]
        lines = _place(plan, grid[world.id], x, y) if scene.placing is not None else "".join(
            f'<g class="mode m-{mode}">' + "".join(
                f'<text class="info{style}" x="{x}" y="{y + dy}">{escape(line)}</text>'
                for dy, line, style in ((7, one, " nom"), (24, two, "")) if line) + "</g>"
            for mode, (one, two) in _lines(scene, world, own, others).items() if one or two)
        home = starts(scene, world.id)
        frame = f'<rect class="cadre {home}" x="{x - _HALF - _FRAME}" y="{y - _HALF - _FRAME}" width="{TILE + 2 * _FRAME}" height="{TILE + 2 * _FRAME}" rx="13"/>' if home else ""
        if home and current:  # Le choix se lit autour des deux cadres, qui restent visibles.
            frame = f'<rect class="choix" x="{x - _HALF - _FRAME - 6}" y="{y - _HALF - _FRAME - 6}" width="{TILE + 2 * _FRAME + 12}" height="{TILE + 2 * _FRAME + 12}" rx="18"/>' + frame
        badges = f'<text class="lettre" x="{x + 26}" y="{y - 16}">✉\ufe0e</text>' if world.id in scene.received else ""
        if scene.prepared.get(world.id):
            badges += (f'<circle class="pastille" cx="{x + _HALF - 2}" cy="{y - _HALF + 2}" r="10"/>'
                       f'<text class="compte" x="{x + _HALF - 2}" y="{y - _HALF + 2}">{scene.prepared[world.id]}</text>')
        inside = (f'<title>{text}</title>{frame}<rect x="{x - _HALF}" y="{y - _HALF}" width="{TILE}" height="{TILE}" rx="8"/>'
                  f'<text class="signe" x="{x - 25}" y="{y - 16}">{mark}</text>'
                  f'<text class="numero" x="{x + 2}" y="{y - 15}">{label}</text>{badges}{lines}')
        style = _classes(scene, world) + (" depart" if home else "") + (" mobile" if world.id in movable else "")
        if scene.placing is not None and world.id not in movable or scene.reachable is not None and world.id not in scene.reachable:
            drawn.append(f'<g class="monde {style}" data-monde="{label}">{inside}</g>')
        else:
            drawn.append(f'<a class="monde {style}" data-monde="{label}" href="{href(world.id)}" '
                         f'aria-label="{text}"{current}>{inside}</a>')
    drawn.append("</svg>")
    return "".join(drawn)


def _place(plan: Layout, cell, x: int, y: int) -> str:
    column, row = plan.named(cell)
    return f'<text class="place" x="{x}" y="{y + 14}">{column} ; {row}</text>'


def _shifted(places, one, other, gap: int = 6):
    """Segment raccourci au bord des cases et décalé : l'aller et le retour restent distincts."""
    (x1, y1), (x2, y2) = places[one], places[other]
    dx, dy = x2 - x1, y2 - y1
    length = max(1.0, (dx * dx + dy * dy) ** .5)
    cut = (_HALF + 3) / max(abs(dx), abs(dy))
    ox, oy = -dy / length * gap, dx / length * gap
    return ((round(x1 + dx * cut * .6 + ox), round(y1 + dy * cut * .6 + oy)),
            (round(x2 - dx * cut + ox), round(y2 - dy * cut + oy)))


def legend(view: Knowledge, *, received: bool = False, homes: bool = False, supposed: bool = False) -> str:
    """Une légende par mode : forme et mots, jamais la couleur seule."""
    def sample(style, more=""):
        """Une case d'exemple, dessinée comme sur la carte."""
        return (f'<svg viewBox="0 0 100 100" aria-hidden="true">{more}<rect x="14" y="14" width="72" height="72" rx="8"/><text class="signe" x="25" y="34">●</text>'
                '<text class="numero" x="52" y="35">42</text><text class="info nom" x="50" y="57">À moi</text><text class="info" x="50" y="74">▲1</text></svg>', style)

    double = '<rect class="cadre sur" x="7" y="7" width="86" height="86" rx="13"/>'
    samples = "".join(f'<li class="{style}">{drawing}<strong>{title}</strong><small>{text}</small></li>' for (drawing, style), title, text in (
        (sample("simple"), "Monde ordinaire", "Contour simple"), (sample("choisi"), "Monde choisi", "Contour blanc épais"),
        (sample("depart", double), "Monde de départ", "Deux traits fins"),
        (sample("depart choisi", '<rect class="choix" x="2" y="2" width="96" height="96" rx="17"/>' + double), "Départ choisi", "Blanc épais, filet conservé")))
    guide = ('<details class="menu-carte legende-guide"><summary>Légende</summary><div><strong>Reconnaître un monde de départ</strong>'
             f'<ul class="exemples map">{samples}</ul><p><strong>▲</strong> mes flottes, <strong>▼</strong> les autres. La pastille orange compte les ordres préparés. '
             'Le départ d’un autre joueur ne se montre que s’il vous l’a révélé.</p></div></details>')
    dates = (f'<li class="muted">Vu T{view.turn:02d} sauf mention contraire</li><li class="muted">Signalé · jamais vu</li>')

    def group(mode, rows):
        return f'<ul class="legend mode m-{mode}">' + "".join(
            f'<li><span class="mark {style}" aria-hidden="true">{sign}</span>{escape(text)}</li>' for style, sign, text in rows) + (dates if mode == "general" else "") + "</ul>"
    kinds = [(f"signe o-{kind}", sign, text) for kind, (sign, text) in OWNERS.items() if kind != "trou" or any(isinstance(w, BlackHoleIntel) for w in view.worlds)]
    return "".join((
        group("general", kinds
              + ([("cadre", "", "Départ connu")] if homes else []) + [("cadre choisi", "", "Sélection")] + ([("cadre suppose", "", "Départ supposé, d’après ma note")] if supposed else []) + ([("vide", "✉\ufe0e", "Reçu d’un joueur")] if received else [])),
        group("eco", [("e0", "", "Aucune production"), ("e1", "", "Moins de 10 UP"), ("e2", "", "10 à 29 UP"),
                      ("e3", "", "30 UP et plus"), ("vide", "P", "Population / plafond"), ("vide", "I", "Industries")]),
        group("mil", [("r0", "", "Sûr"), ("r1", "", "À surveiller"), ("r2", "", "Risqué"), ("r3", "", "Dangereux"),
                      ("vide", "▲", "Mes vaisseaux"), ("vide", "▼", "Vaisseaux d’autrui")]),
        group("explo", [("x2", "", f"Vu au tour {view.turn:02d}"), ("x1", "", "Observation ancienne"),
                        ("x0", "", "Signalé, jamais vu"), ("vide", "E", "Mises en valeur")]),
        group("tresors", [("t1", "◈", "Mes trésors sur ce monde ou à bord"), ("vide", "", "Musée actif en toutes lettres")]),
        guide,
    ))
