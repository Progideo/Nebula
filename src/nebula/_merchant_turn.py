"""Éligibilité des livraisons de MP effectives au poids 8."""

from collections import Counter, defaultdict


class TradeOutsideSlice(ValueError):
    """L'attribution des points reposerait sur un rechargement ou un marché ambigu."""


def trade_points(game, turn, events, opening_owners, markets, phases, players, draw) -> Counter:
    # Le calcul partagé annote ses tirages avec les DTO du moteur.
    from .score_split import SplitContext
    from .shared_scores import merchant_points

    deliveries = defaultdict(Counter)
    for event in events:
        if event.kind != "dechargement_mp" or players[event.player].role != "marchand":
            continue
        world = markets[event.target]
        if not world.industries:
            continue
        deliveries[event.target][event.player] += event.amount
    if not deliveries:
        return Counter()
    # Une perte de population suivie d'une reprise par le même propriétaire
    # est aussi un changement de propriétaire, même si début et fin coïncident.
    if (any(markets[ident].owner is None for ident in deliveries)
            or any(w.id in deliveries and w.owner != opening_owners[w.id] for phase in phases for w in phase.worlds)):
        raise TradeOutsideSlice("propriete_du_marche_hors_tranche")
    for ident, eligibility in deliveries.items():
        eligibility.pop(markets[ident].owner, None)
    if any(e.kind == "chargement_mp" and deliveries.get(e.target) for e in events):
        raise TradeOutsideSlice("rechargement_mp_commercial_hors_tranche")
    points = Counter()
    for ident, eligibility in sorted(deliveries.items()):
        if not eligibility:
            continue
        ctx = SplitContext(game, turn, "score", "livraisons_mp", ident)
        split = merchant_points(ctx, markets[ident].industries, eligibility, draw)
        points.update(dict(split.points))
    return points
