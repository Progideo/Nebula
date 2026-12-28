"""Un rapport publié correspond-il à l’état réel ? Contrôlé à la reprise d’une partie."""

from .known_fleets import carried_converts, carried_population, carried_robots, carries_bomb
from .known_worlds import CONVERTED_DETAILS, BlackHoleIntel, BombedWorldIntel, robotized


def robots_report_matches(view, robots) -> bool:
    """Lot R3 : les détails frais d'un rapport publient exactement les mondes robotisés de l'instantané.

    Garantit la parité entre l'aperçu, la garde du dépôt (NBL-D76) et la résolution.
    """
    expected = frozenset(robots or ())
    return all(robotized(w.details) == (w.id in expected) for w in view.worlds
               if w.seen_turn == view.turn and w.details is not None)


def bombs_report_matches(report, bombs) -> bool:
    """Lot R7 : les flottes propres publiées portent exactement les bombes de l'instantané (NBL-D100).

    Garantit la parité entre l'aperçu, la garde du dépôt (NBL-D102) et la résolution ; les mondes frais
    publiés marqués bombés le sont dans l'instantané.
    """
    carriers = frozenset(bombs.fleets)
    worlds = frozenset(bombs.worlds)
    view = report.knowledge
    return (all(carries_bomb(f) == (f.id in carriers) for f in view.own_fleets)
            and all(carries_bomb(f) == (f.id in carriers) for f in report.foreign_fleets)
            and all(isinstance(w, BombedWorldIntel) == (w.id in worlds) for w in view.worlds
                    if w.seen_turn == view.turn and w.details is not None and not isinstance(w, BlackHoleIntel)))


def convert_cargo_report_matches(view, cargo) -> bool:
    """Lot C5 : les flottes propres publiées portent exactement les convertis de l'instantané (NBL-D130)."""
    expected = {entry.fleet: entry.count for entry in cargo or ()}
    return all(carried_converts(f) == expected.get(f.id, 0) for f in view.own_fleets)


def robot_cargo_report_matches(view, cargo) -> bool:
    """Lot R8 : les flottes propres publiées portent exactement les robots de l'instantané (NBL-D136)."""
    expected = {entry.fleet: entry.count for entry in cargo or ()}
    return all(carried_robots(f) == expected.get(f.id, 0) for f in view.own_fleets)


def population_cargo_report_matches(view, cargo) -> bool:
    """Lot C1 : les flottes propres publiées portent exactement les non-convertis de l'instantané (NBL-D112).

    Garantit la parité entre l'aperçu, la garde du dépôt (NBL-D113) et la résolution.
    """
    expected = {entry.fleet: entry.count for entry in cargo or ()}
    return all(carried_population(f) == expected.get(f.id, 0) for f in view.own_fleets)


def converts_report_matches(view, converts) -> bool:
    """Les détails frais d'un rapport publient exactement les convertis de l'instantané.

    Garantit la parité entre le refus au dépôt (NBL-D46) et la résolution.
    """
    expected = {entry.world: (entry.faith, entry.count) for entry in converts or ()}
    for world in view.worlds:
        details = world.details
        if world.seen_turn != view.turn or details is None:
            continue
        published = ((details.faith, details.converts) if isinstance(details, CONVERTED_DETAILS) else None)
        if published != expected.get(world.id):
            return False
    return True
