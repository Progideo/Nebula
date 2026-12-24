"""Éligibilité des livraisons de MP effectives au poids 8."""

from collections import Counter, defaultdict

PC_POINTS, EFFECTIVE_PC_POINTS = 1, 15  # R02 § VI.7 p. 35.


class TradeOutsideSlice(ValueError):
    """L'attribution des points reposerait sur un rechargement ou un marché ambigu."""


def trade_points(game, turn, events, opening_owners, markets, phases, players, draw, *,
                 stocks_before_deliveries=None, any_market=False, own_reloads=False) -> Counter:
    """Points des livraisons de MP. `any_market` (`complet/1`, NBL-D357) : seul compte que le monde n'appartienne pas au
    Marchand au poids 8 ; il peut être neutre, ou changer de propriétaire avant ou après la livraison.
    `own_reloads` (`complet/1`, NBL-D399) : ce que le Marchand recharge lui-même se retire en entier de ses livraisons,
    sans priorité au stock ancien ; les chargements des autres ne comptent pas."""
    # Le calcul partagé annote ses tirages avec les DTO du moteur.
    from .score_split import SplitContext, split_points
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
    if not any_market and (
            any(markets[ident].owner is None for ident in deliveries)
            or any(w.id in deliveries and w.owner != opening_owners[w.id] for phase in phases for w in phase.worlds)):
        raise TradeOutsideSlice("propriete_du_marche_hors_tranche")
    for ident, eligibility in deliveries.items():
        eligibility.pop(markets[ident].owner, None)
    reloaded = Counter()
    for event in events:
        if event.kind == "chargement_mp" and own_reloads:
            if event.player in deliveries.get(event.target, ()):
                deliveries[event.target][event.player] -= event.amount
        elif event.kind == "chargement_mp" and deliveries.get(event.target):
            reloaded[event.target] += event.amount
    if reloaded and stocks_before_deliveries is None:
        raise TradeOutsideSlice("rechargement_mp_commercial_hors_tranche")
    current_deliveries = defaultdict(Counter)
    if reloaded:
        for event in events:
            if event.kind == "dechargement_mp" and event.target in reloaded:
                current_deliveries[event.target][event.player] += event.amount
    points = Counter()
    for ident, eligibility in sorted(deliveries.items()):
        eligibility = +eligibility
        if not eligibility:
            continue
        if ident in reloaded:
            delivered = current_deliveries[ident]
            total_delivered = sum(delivered.values())
            old_stock = stocks_before_deliveries[ident]
            recalled = min(total_delivered, max(0, reloaded[ident] - old_stock))
            if recalled:
                ctx = SplitContext(game, turn, "score", "reprises_livraisons_mp", ident)
                for player, amount in split_points(ctx, recalled, delivered, draw).points:
                    if player in eligibility:
                        eligibility[player] -= amount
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
