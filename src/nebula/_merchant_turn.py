"""Éligibilité des livraisons de MP effectives au poids 8."""

from collections import Counter, defaultdict

PC_POINTS, EFFECTIVE_PC_POINTS = 1, 15  # R02 § VI.7 p. 35.


def trade_points(game, turn, events, markets, players, draw) -> Counter:
    """Points des livraisons de MP du Marchand. Seul compte que le monde ne lui appartienne pas au poids 8 : il peut être
    neutre, ou changer de propriétaire avant ou après la livraison (NBL-D357). Ce que le Marchand recharge lui-même se
    retire de ses livraisons ; les chargements des autres ne comptent pas (NBL-D399)."""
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
    for ident, eligibility in deliveries.items():
        eligibility.pop(markets[ident].owner, None)
    for event in events:
        if event.kind == "chargement_mp" and event.player in deliveries.get(event.target, ()):
            deliveries[event.target][event.player] -= event.amount
    points = Counter()
    for ident, eligibility in sorted(deliveries.items()):
        eligibility = +eligibility
        if not eligibility:
            continue
        ctx = SplitContext(game, turn, "score", "livraisons_mp", ident)
        split = merchant_points(ctx, markets[ident].industries, eligibility, draw)
        points.update(dict(split.points))
    return points


def pc_points(events, players) -> Counter:
    """NBL-D357 (R02 § VI.7 p. 35) : au Marchand, 15 points par PC qui déconvertit une population, 1 point par autre PC
    déchargé, sur tout monde."""
    points = Counter()
    for event in events:
        if event.kind in ("dechargement_pc", "pc_efficaces") and players[event.player].role == "marchand":
            points[event.player] += event.amount * (PC_POINTS if event.kind == "dechargement_pc"
                                                    else EFFECTIVE_PC_POINTS - PC_POINTS)
    return points
