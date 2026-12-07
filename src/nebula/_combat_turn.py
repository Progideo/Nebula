"""Tirs de flottes au poids 14, avec fuite limitée selon le profil."""

from collections import Counter
from dataclasses import dataclass, replace
from typing import AbstractSet, Optional, TYPE_CHECKING

from .duel import Attempt, Damage, Fire, NavalForce, resolve_exchange, triggered_counterfires

if TYPE_CHECKING:
    from .coloniser import CombatPlayer, Fleet, Order


# R02 IV.3.2–3, p.16–17. Les coefficients sont ceux des tableaux,
# pas une extrapolation ni un recalcul par arrondis successifs.
_ATTACK = (0, 50, 55, 61, 67, 73, 81, 89, 97, 107, 118, 130, 143)
_DEFENCE = (0, 100, 90, 81, 73, 66, 59, 53, 48, 43, 39, 35, 31)


def valid_combat_levels(player: "CombatPlayer") -> bool:
    maxima = {"empereur": (12, 10), "antiquaire": (10, 12)}
    att_max, def_max = maxima[player.role]
    return (type(player.att) is int and 1 <= player.att <= att_max
            and type(player.defence) is int and 1 <= player.defence <= def_max)


def _force(fleet: "Fleet", player: "CombatPlayer") -> NavalForce:
    return NavalForce(fleet.vc, fleet.vt, fleet.cargo_mp, _ATTACK[player.att],
                      _DEFENCE[player.defence], player.car)


class CombatOutsideSlice(ValueError):
    """Un résultat dépendrait d'une règle que cette tranche n'active pas."""


@dataclass(frozen=True)
class Shot:
    order: "Order"
    damage: Optional[Damage]  # None : condition non remplie.


def resolve_combat_shots(
    orders: tuple["Order", ...], fleets: dict[str, "Fleet"],
    players: dict[str, "CombatPlayer"], movers: set[str], *, chains: bool = False,
    direct_flees: AbstractSet[str] = frozenset(), aggressions: tuple[Attempt, ...] = (),
) -> tuple[Shot, ...]:
    """Calcule les dommages sur l'état qui précède tous les tirs du poids 14."""
    attempts = []
    for order in orders:
        left, right = fleets[order.subject], fleets[order.target]
        if not (left.vc + left.vt) or not (right.vc + right.vt):
            raise CombatOutsideSlice("combat_flotte_vide_hors_tranche")
        attempts.append(Attempt(order.id, order.player, right.owner, Fire(order.action.value)))

    # Le profil n'a aucune déclaration d'alliance. Nul tir conditionnel
    # déclenché n'est réinjecté en tant qu'agression initiale.
    triggered = set(triggered_counterfires((*attempts, *aggressions), {}))
    active = {(o.subject, o.target) for o in orders
              if Fire(o.action.value) is Fire.DIRECT or o.id in triggered}
    if chains:
        if len({target for _, target in active}) != len(active):
            raise CombatOutsideSlice("tirs_concentres_hors_tranche")
    else:
        pairs = {tuple(sorted(direction)) for direction in active}
        if len({ident for pair in pairs for ident in pair}) != 2 * len(pairs):
            raise CombatOutsideSlice("combat_multilateral_hors_tranche")
    fleeing = {target for _, target in active} & movers
    if fleeing - direct_flees:
        raise CombatOutsideSlice("fuite_combat_hors_tranche")
    if fleeing:
        involved = Counter(fleet for pair in active for fleet in pair)
        if any(target in fleeing and (involved[shooter] != 1 or involved[target] != 1)
               for shooter, target in active):
            raise CombatOutsideSlice("fuite_combat_non_isole_hors_tranche")

    damage = {}
    remaining = {}
    # Exactement un tir par cible au plus. Construire tous les effets
    # avant de modifier la moindre flotte, y compris dans une chaîne.
    for shooter, target in sorted(active):
        first, second = fleets[shooter], fleets[target]
        shot = resolve_exchange(_force(first, players[first.owner]), _force(second, players[second.owner]),
                                a_fires=True, b_fires=False, b_flees=target in fleeing)
        if not (shot.b.vc + shot.b.vt):
            reason = ("fuite_flotte_detruite_hors_tranche" if target in fleeing
                      else "combat_flotte_detruite_hors_tranche")
            raise CombatOutsideSlice(reason)
        remaining[target] = replace(second, vc=shot.b.vc, vt=shot.b.vt, cargo_mp=shot.b.cargo)
        damage[shooter, target] = shot.at_b
    fleets.update(remaining)
    return tuple(Shot(order, damage.get((order.subject, order.target))) for order in orders)
