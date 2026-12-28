"""Poids 17 : transfert de mondes ordinaires, indépendant des flottes."""

from dataclasses import replace

from .orders import Action
from .published_names import bind_published_names
from .result import Event
from .state import MiningWorld


def apply_world_gifts(batch, worlds, players, events, outcome):
    # Vérifier sur l'état après capture, nommage et pillage, avant toute cession.
    orders = sorted((o for o in batch.orders if o.action is Action.GIFT_WORLD), key=lambda o: o.id)
    if not orders:
        return frozenset()
    names = bind_published_names(batch.name_binding.reports, players.keys(), game=batch.game, turn=batch.turn)
    planned = []
    for order in orders:
        world = worlds.get(order.subject)
        if not names[order.player].permits_reference(order.target, game=batch.game, turn=batch.turn,
                                                    player=order.player):
            reason = "destinataire_non_autorise"
        elif world is None or world.kind != "ordinaire" or world.owner != order.player:
            reason = "monde_non_possede"
        else:
            reason = None
        planned.append((order, world, reason))

    gifted = set()
    # Un unique propriétaire par monde et un ordre par auteur ont été vérifiés. NBL-D21 : le nouveau propriétaire
    # n'entre pas dans le plan de ce poids.
    for order, world, reason in planned:
        if reason is None:
            fields = {"possession_turns": 0} if isinstance(world, MiningWorld) else {}
            worlds[world.id] = replace(world, owner=order.target, **fields)
            gifted.add(world.id)
            events.append(Event("17", "cadeau_monde", world.id, order.player, order.target))
        outcome(order, reason)
    return frozenset(gifted)
