"""Les places des mondes choisies par le joueur sur sa carte."""

from dataclasses import replace
from re import fullmatch

from nebula.partie.annexes import MAX_CELL, WorldNote
from .board_map import Scene, layout


def read_cell(values) -> tuple[int, int]:
    cell = tuple(values.get(axis, "") for axis in "xy")
    if not all(fullmatch(r"-?[0-9]{1,2}", n) for n in cell):
        raise ValueError("case_invalide")
    return int(cell[0]), int(cell[1])


def placed(scene: Scene, world: str, cell: tuple[int, int]) -> dict[str, WorldNote]:
    """Toutes les places de la carte affichée, avec ce monde sur une case libre."""
    plan = layout(scene.view.worlds, scene.notes)
    spot = plan.find(world, cell)
    if spot is None:
        raise ValueError("case_prise")
    return noted(scene, plan, {**plan.grid, world: spot})


def arranged(scene: Scene, places: dict[str, tuple[int, int]]) -> dict[str, WorldNote]:
    """Toutes les places de la carte, avec celles d'une proposition, qui doit concerner les mondes de ce rapport."""
    plan = layout(scene.view.worlds, scene.notes)
    grid = {**plan.grid, **{ident: plan.drawn(cell) for ident, cell in places.items()}}
    if (not places.keys() <= {w.id for w in scene.view.worlds if w.coordinates is None}
            or len({plan.named(cell) for cell in grid.values()}) != len(grid)):
        raise ValueError("perime")
    return noted(scene, plan, grid)


def noted(scene: Scene, plan, grid) -> dict[str, WorldNote]:
    notes = {key: replace(note, x=None, y=None) for key, note in scene.notes.items()}
    for ident, drawn in grid.items():
        x, y = plan.noted(drawn)
        if max(abs(x), abs(y)) <= MAX_CELL:
            notes[ident] = replace(notes.get(ident, WorldNote()), x=x, y=y)
    return notes
