"""Compteur de possession des mines : il suit le propriétaire du monde.

Un monde à capacité minière est une mine tant qu'il a un propriétaire. Le stock, la capacité et le nom appartiennent au
monde ; seul le compteur, qui fait grandir la capacité tous les sept tours, repart à 0 avec un nouveau propriétaire
(NBL-D386).
"""

from nebula.regles.state import MiningWorld, retyped_world


def start_mine_possession(world):
    return retyped_world(world, mining=True, possession_turns=0)


def remove_mine_possession(world):
    return retyped_world(world, mining=False)


def with_owner(world, owner):
    """Le monde sous son nouveau propriétaire, ou neutre avec `None`."""
    return world if not world.mining_capacity else (
        remove_mine_possession(world) if owner is None else start_mine_possession(world))


def follow_mines(turn, owners, taken=frozenset()) -> None:
    """Met les compteurs à jour après une phase qui change des propriétaires (NBL-D348).

    `owners` : propriétaires d'avant la phase ; `taken` : mondes pris pendant la phase, même par leur ancien
    propriétaire.
    """
    for ident, world in turn.worlds.items():
        if not world.mining_capacity:
            continue
        if world.owner is None:
            if isinstance(world, MiningWorld):
                turn.worlds[ident] = remove_mine_possession(world)
        elif not isinstance(world, MiningWorld) or ident in taken or world.owner != owners[ident]:
            turn.worlds[ident] = start_mine_possession(world)
