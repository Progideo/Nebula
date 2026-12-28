"""Aide des essais de trésors : aucun trésor créé, perdu ni changé en route."""

from dataclasses import replace


def same_treasure_catalogue(initial, final) -> bool:
    """Compare deux inventaires sans regarder où ni chez qui se trouvent les pièces."""
    return len(initial) == len(final) and all(
        replace(before, location=after.location, holder=after.holder) == after for before, after in zip(initial, final))
