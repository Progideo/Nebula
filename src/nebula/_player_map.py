"""Carte du graphe publié, sans accès à l'instantané de la partie."""

from html import escape
from itertools import count
from typing import Callable, Optional

from .knowledge import BlackHoleIntel, Knowledge, WorldIntel


_TILE = 52
_HALF = _TILE // 2
_PITCH = 88
_MARGIN = 20


def world_status(world: WorldIntel, report_turn: int) -> tuple[str, str]:
    if isinstance(world, BlackHoleIntel):
        style = "courant" if world.seen_turn == report_turn else "ancien"
        return style, f"Trou noir identifié au tour {world.seen_turn:02d}"
    if world.seen_turn is None:
        return "signale", "Signalé · non observé"
    if world.seen_turn == report_turn:
        return "courant", f"Vu au tour {world.seen_turn:02d}"
    return "ancien", f"Dernière observation au tour {world.seen_turn:02d}"


def connections(worlds: tuple[WorldIntel, ...]) -> tuple[tuple[str, str], ...]:
    """Ne trace que des arêtes attestées, dans le profil classique réciproque."""
    ids = {world.id for world in worlds}
    return tuple(sorted({
        tuple(sorted((world.id, neighbour)))
        for world in worlds for neighbour in world.links
        if neighbour in ids and neighbour != world.id
    }))


def _free_near(position: tuple[int, int], occupied: set[tuple[int, int]]) -> tuple[int, int]:
    x, y = position
    if position not in occupied:
        return position
    for radius in count(1):
        offsets = [(0, radius), (0, -radius), (radius, 0), (-radius, 0)]
        offsets.extend((dx, dy) for dx in range(-radius, radius + 1)
                       for dy in range(-radius, radius + 1)
                       if max(abs(dx), abs(dy)) == radius and dx and dy)
        for dx, dy in offsets:
            if (x + dx, y + dy) not in occupied:
                return x + dx, y + dy


def _layout(worlds: tuple[WorldIntel, ...], edges: tuple[tuple[str, str], ...]):
    placed: dict[str, tuple[int, int]] = {}
    occupied: set[tuple[int, int]] = set()
    deferred = []
    adjacent: dict[str, list[str]] = {world.id: [] for world in worlds}
    for left, right in edges:
        adjacent[left].append(right)
        adjacent[right].append(left)

    for world in sorted(worlds, key=lambda value: value.id):
        if world.coordinates is None or world.coordinates in occupied:
            deferred.append(world.id)
        else:
            placed[world.id] = world.coordinates
            occupied.add(world.coordinates)

    # Les ancrages schématiques ne dépendent que de la projection publiée.
    for world in deferred:
        known_neighbour = next((placed[name] for name in adjacent[world] if name in placed), None)
        fallback = placed[min(placed)] if placed else (0, 0)
        cell = _free_near(known_neighbour if known_neighbour is not None else fallback, occupied)
        placed[world] = cell
        occupied.add(cell)

    min_x = min(x for x, _ in placed.values())
    min_y = min(y for _, y in placed.values())
    origin = _HALF + _MARGIN
    return {key: ((x - min_x) * _PITCH + origin, (y - min_y) * _PITCH + origin)
            for key, (x, y) in placed.items()}


def _border(start: tuple[int, int], towards: tuple[int, int]) -> tuple[float, float]:
    dx, dy = towards[0] - start[0], towards[1] - start[1]
    factor = _HALF / max(abs(dx), abs(dy))
    return start[0] + dx * factor, start[1] + dy * factor


def render_map(
    view: Knowledge, edges: tuple[tuple[str, str], ...],
    selected: Optional[str], href: Callable[[str], str],
) -> str:
    if not view.worlds:
        return "<p>Aucun monde n’est signalé dans ce rapport.</p>"

    positions = _layout(view.worlds, edges)
    width = max(x for x, _ in positions.values()) + _HALF + _MARGIN
    height = max(y for _, y in positions.values()) + _HALF + _MARGIN
    elements = [
        '<svg xmlns="http://www.w3.org/2000/svg" role="group" aria-label="Carte des mondes connus" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
    ]
    for left, right in edges:
        a, b = positions[left], positions[right]
        x1, y1 = _border(a, b)
        x2, y2 = _border(b, a)
        elements.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/>')

    for world in sorted(view.worlds, key=lambda value: value.id):
        x, y = positions[world.id]
        style, status = world_status(world, view.turn)
        current = ' aria-current="true"' if world.id == selected else ""
        label = escape(world.id)
        # Un identifiant long reste entièrement dans le carré.
        scale = min(16, int(60 / max(1, len(world.id)))) if len(world.id) >= 4 else 16
        length = ' textLength="42" lengthAdjust="spacingAndGlyphs"' if len(world.id) >= 4 else ""
        elements.append(
            f'<a href="{href(world.id)}" aria-label="Monde {label}, {status}"{current}>'
            f'<rect class="{style}" x="{x - _HALF}" y="{y - _HALF}" '
            f'width="{_TILE}" height="{_TILE}" rx="5"/>'
            f'<text x="{x}" y="{y}" font-size="{max(8, scale)}"{length}>{label}</text></a>'
        )
    elements.append("</svg>")
    return "".join(elements)
