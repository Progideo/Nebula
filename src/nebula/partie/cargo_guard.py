"""Cargaisons trop lourdes : prévenir au dépôt qu’un ordre du lot fera perdre une part de ce que porte une flotte."""

from nebula.regles.combat_turn import split_mixed_loss
from nebula.regles.orders import FLEET_BUILD_TYPES, VESSEL_TRANSFERS, Action

CARGO_LOSS = "cargaison_excedentaire_perdue"
# Déchargement : cargaisons prises, par rang dans (MP, non-convertis, convertis, robots).
UNLOADS = {Action.UNLOAD_POPULATION: (1,), Action.UNLOAD_CONVERTS: (2,), Action.UNLOAD_POPULATIONS: (1, 2),
           Action.UNLOAD_ROBOTS: (3,), Action.UNLOAD_MP: (0,), Action.UNLOAD_PC: (0,)}


def _trimmed(cargo, room):
    """(cargaison gardée, vrai si une part est perdue) : tout au prorata, comme `cargo.trim_cargo` (NBL-D464)."""
    excess = sum(cargo) - room
    if excess <= 0:
        return list(cargo), False
    return [n - lost for n, lost in zip(cargo, split_mixed_loss(excess, tuple(cargo)))], True


def cargo_loss_diagnostics(fleets, orders, car, cargo_of):
    """NBL-D376 : sondages (poids 2), cessions (11) et MEVA (12) d'une flotte dont la cargaison ne tiendrait plus.

    La résolution perd l'excédent ; le dépôt accepte et prévient le joueur par une condition sur ces ordres.
    Suit les poids : déchargements (5 à 9), puis place après les sondages et les transferts simultanés avec les apports du
    lot (constructions comprises), MEVA. Place à la CAR de la fiche (1 si elle est inconnue). `cargo_of` : (MP,
    non-convertis, convertis, robots) à l'ouverture.
    """
    def size(order):
        return order.amount if type(order.amount) is int and order.amount > 0 else 0

    found = []
    for ident, fleet in sorted(fleets.items()):
        cargo = list(cargo_of(fleet))
        ships = {"vc": fleet.vc, "vt": fleet.vt}
        mine = [o for o in orders if o.subject == ident]

        def settle(ids, cargo):
            kept, lost = _trimmed(cargo, max(0, ships["vc"]) + max(0, ships["vt"]) * (car or 1))
            if ids and lost:
                found.append(("condition", CARGO_LOSS, tuple(sorted(ids))))
            return kept if ids else cargo

        given = [o.id for o in mine if o.action is Action.PROBE_VC]  # NBL-D488 : perte au poids 11 seulement.
        ships["vc"] -= len(given)
        for action, kinds in UNLOADS.items():
            for o in mine:
                if o.action is action:
                    left = sum(cargo[k] for k in kinds) if o.amount is None else size(o)
                    for k in kinds:
                        taken = min(cargo[k], left)
                        cargo[k], left = cargo[k] - taken, left - taken
        for o in orders:
            if o.action in FLEET_BUILD_TYPES and o.target == ident:
                ships[FLEET_BUILD_TYPES[o.action]] += size(o)
            rule = VESSEL_TRANSFERS.get(o.action)
            if rule is None:
                continue
            if not rule.source_world and o.subject == ident:
                ships[rule.source_ship] -= size(o)
                given.append(o.id)
            if not rule.destination_world and (o.subject if rule.same_fleet else o.target) == ident:
                ships[rule.destination_ship] += size(o)
        cargo = settle(given, cargo)
        meva = [o for o in mine if o.action is Action.MEVA]
        ships["vc"] -= sum(size(o) for o in meva)
        settle([o.id for o in meva], cargo)
    return found
