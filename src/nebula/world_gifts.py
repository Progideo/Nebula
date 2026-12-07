"""Poids 17 : transfert de mondes ordinaires, indépendant des flottes."""

from collections import defaultdict
from dataclasses import replace

from .coloniser import Action, Event, MiningWorld, UnsupportedScenario
from .published_names import bind_published_names


def apply_world_gifts(batch, worlds, players, events, outcome):
    # Vérifier sur l'état après capture, nommage et pillage, avant toute cession.
    orders = sorted((o for o in batch.orders if o.action is Action.GIFT_WORLD), key=lambda o: o.id)
    if not orders:
        return frozenset()
    names = bind_published_names(batch.name_binding.reports, players.keys(), game=batch.game, turn=batch.turn)
    reasons = {}
    candidates = defaultdict(list)
    for order in orders:
        if not names[order.player].permits_reference(order.target, game=batch.game, turn=batch.turn,
                                                    player=order.player):
            reasons[order.id] = "destinataire_non_autorise"
            continue
        candidates[order.subject].append(order)
        world = worlds.get(order.subject)
        if world is None or world.kind != "ordinaire" or world.owner != order.player:
            reasons[order.id] = "monde_non_possede"
    for group in candidates.values():
        eligible = [order for order in group if order.id not in reasons]
        if len(eligible) > 1 or (eligible and any(order.player == eligible[0].target for order in group)):
            # Ne pas décider si une réception peut alimenter un autre cadeau du même poids.
            raise UnsupportedScenario("cadeaux_concurrents_monde_hors_tranche")

    gifted = set()
    for order in orders:
        reason = reasons.get(order.id)
        if reason is None:
            world = worlds[order.subject]
            fields = {"possession_turns": 0} if isinstance(world, MiningWorld) else {}
            worlds[world.id] = replace(world, owner=order.target, **fields)
            gifted.add(world.id)
            events.append(Event("17", "cadeau_monde", world.id, order.player, order.target))
        outcome(order, reason)
    return frozenset(gifted)
