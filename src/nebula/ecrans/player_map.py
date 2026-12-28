"""Carte du graphe publié, sans accès à l'instantané de la partie."""

from nebula.partie.known_worlds import BlackHoleIntel, WorldIntel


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
    """Les liaisons entre mondes connus. Toutes se parcourent dans les deux sens."""
    ids = {world.id for world in worlds}
    return tuple(sorted({
        tuple(sorted((world.id, neighbour)))
        for world in worlds for neighbour in world.links
        if neighbour in ids and neighbour != world.id
    }))
