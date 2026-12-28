"""Tirs de flottes au poids 14, avec fuite limitée selon le profil."""

from collections import defaultdict
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Mapping, Optional

from .duel import (
    Attempt, Damage, Fire, NavalForce, resolve_concentrated, resolve_exchange, shot_loss, triggered_counterfires,
)
from .orders import Order
from .state import CombatPlayer, Fleet


# R02 IV.3.2–3, p.16–17. Les coefficients sont ceux des tableaux,
# pas une extrapolation ni un recalcul par arrondis successifs.
# NBL-D63 : au-delà du tableau, ATT 13 et 14 (Missionnaire en Jihad, § VI.4.1)
# suivent sa règle, « augmenté d'un dixième », arrondi de 50 × 1,1^(n − 1).
_ATTACK = (0, 50, 55, 61, 67, 73, 81, 89, 97, 107, 118, 130, 143, 157, 173)
JIHAD_ATTACK_BONUS = 4
_DEFENCE = (0, 100, 90, 81, 73, 66, 59, 53, 48, 43, 39, 35, 31)


def valid_combat_levels(player: "CombatPlayer") -> bool:
    maxima = {"empereur": (12, 10), "antiquaire": (10, 12), "marchand": (9, 8), "pirate": (10, 10),
              "explorateur": (9, 9), "missionnaire": (10, 10),
              # Lot R1 : R02 § IV.3.2–3 pp. 16–17, 10 pour « les autres personnages ».
              "robotron": (10, 10)}
    att_max, def_max = maxima[player.role]
    return (type(player.att) is int and 1 <= player.att <= att_max
            and type(player.defence) is int and 1 <= player.defence <= def_max)


def with_neutral(players):
    """NBL-D347 : le joueur neutre, clé `None`, au niveau 1 de chaque technologie (R02 § VII.2 p. 41 : « d'aucune
    classe spéciale »). Un calcul de combat qui le reçoit admet les cibles et les embuscades neutres."""
    return {**players, None: CombatPlayer("", "neutre", 1, 1, 1, 1)}


def jihad_bonus(jihads: Mapping[str, str], shooter: Optional[str], victim: Optional[str]) -> int:
    """NBL-D63 : +4 en ATT quand le tireur est un Missionnaire en Jihad contre le propriétaire visé."""
    return JIHAD_ATTACK_BONUS if victim is not None and jihads.get(shooter) == victim else 0


def _force(fleet: "Fleet", player: "CombatPlayer", bonus: int = 0, carried: int = 0) -> NavalForce:
    """`carried` : populations transportées en plus des MP (lot C2, NBL-D115) ; la cargaison est leur somme."""
    return NavalForce(fleet.vc, fleet.vt, fleet.cargo_mp + carried, _ATTACK[player.att + bonus],
                      _DEFENCE[player.defence], player.car)


def attack_power(fleet: "Fleet", player: "CombatPlayer", bonus: int = 0) -> int:
    """Puissance exacte d'un tir, en centièmes de vaisseau touché (R02 § VII.1.2 p. 37).

    VC × CAtt + VT × 30, avant l'arrondi de n : la grandeur que D11 additionne.
    `bonus` est le +4 du Jihad (NBL-D63) ; il ne change pas le CAtt des VT.
    """
    return fleet.vc * _ATTACK[player.att + bonus] + fleet.vt * 30


def split_grouped_loss(count: int, powers: tuple[tuple[str, int], ...]) -> dict[str, int]:
    """NBL-D60 : répartit une perte commune entre tireurs au prorata de leur puissance.

    Plus forts restes : chaque tireur reçoit la partie entière de sa part, puis
    les unités restantes vont aux plus grands restes, à égalité dans l'ordre des
    identifiants de flotte. La somme des parts vaut toujours `count`.
    """
    total = sum(power for _, power in powers)
    if count < 0 or total <= 0 or any(power < 0 for _, power in powers):
        raise ValueError("repartition_de_perte_invalide")
    shares = {ident: count * power // total for ident, power in powers}
    rest = count - sum(shares.values())
    for ident, _ in sorted(powers, key=lambda item: (-(count * item[1] % total), item[0]))[:rest]:
        shares[ident] += 1
    return shares


def number_order(ident: str) -> tuple:
    """Rang d'un numéro de flotte ou de monde (« 9 » avant « 10 », « 43-1 » avant « 43-2 »), comme le code d'origine."""
    return tuple((0, int(part), "") if part.isdigit() else (1, 0, part) for part in ident.split("-"))


def split_in_turn(count: int, hits: tuple[tuple[str, int], ...]) -> dict[str, int]:
    """NBL-D438 (`complet/1`, code d'origine) : les tirs sur une même cible se suivent. Chacun détruit ce qu'il aurait
    détruit seul, tant qu'il reste quelque chose ; `hits` : (tireur, pertes de son tir seul) dans l'ordre des tirs."""
    shares = {}
    for ident, hit in hits:
        shares[ident] = min(count, hit)
        count -= shares[ident]
    return shares


def shot_order(ident: str) -> tuple:
    """Ordre des tirs sur une flotte : les VP du monde, ses VI, puis les flottes par numéro."""
    battery = ident.split(" ")[0]
    return ("VP", "VI").index(battery) if battery in ("VP", "VI") else 2, number_order(ident)


def split_mixed_loss(lost: int, aboard: tuple[int, ...]) -> tuple[int, ...]:
    """NBL-D342 (PC13) : `lost` pris sur `aboard`, (non-convertis, convertis, robots), au prorata.

    Aux plus forts restes ; à égalité, les non-convertis, puis les convertis, puis les robots.
    """
    total = sum(aboard)
    shares = [divmod(lost * count, total) for count in aboard]
    order = sorted(range(len(aboard)), key=lambda i: (-shares[i][1], i))
    extra = order[:lost - sum(whole for whole, _ in shares)]
    return tuple(whole + (i in extra) for i, (whole, _) in enumerate(shares))


def half_down(numerator: int, denominator: int) -> int:
    """Arrondi au plus proche, la demi-unité vers le bas (NBL-D53)."""
    whole, rest = divmod(numerator, denominator)
    return whole + (2 * rest > denominator)


def split_cargo_loss(lost, nonconverted, converted) -> tuple[int, int]:
    """Lot C5 (NBL-D134) : populations perdues au combat, (non-convertis, convertis), au prorata de NBL-D53.

    § VI.4.2 p. 30 : les VP « peuvent tirer sélectivement sur les convertis ou les non-convertis, ce qu'une flotte
    ne peut pas faire » ; la perte d'une cargaison se répartit donc sans choix, au rapport N / C, la demi-unité
    aux non-convertis.
    """
    taken_c = half_down(lost * converted, nonconverted + converted) if lost else 0
    return lost - taken_c, taken_c


def people_kept(before: int, after: int, people: int) -> int:
    """NBL-D464 (`complet/1`, code d'origine) : populations et robots gardés quand la cargaison passe de `before` à
    `after`, pertes au prorata entre eux et les MP."""
    return people - split_mixed_loss(before - after, (before - people, people))[1] if before > after else people


@dataclass(frozen=True)
class Shot:
    order: "Order"
    damage: Optional[Damage]  # Tir isolé, sinon pas de perte attribuée à cet ordre.
    grouped: bool = False
    # Lot P8 (NBL-D164) : motif d'un tir sans effet (`IDLE_SHOOTER`, `IDLE_TARGET`), sinon `None`.
    idle: Optional[str] = None


# NBL-D164 : motifs d'un tir sans effet, la flotte tireuse ou la cible n'ayant aucun vaisseau au poids 14.
IDLE_SHOOTER = "flotte_vide"
IDLE_TARGET = "cible_vide"


@dataclass(frozen=True)
class GroupedLoss:
    target: str
    count: int
    damage: Damage
    # NBL-D438 (`complet/1`) : (flotte tireuse, vaisseaux détruits), chacune à son tour ; vide ailleurs (parts de NBL-D60).
    shares: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True)
class CombatResult:
    shots: tuple[Shot, ...]
    grouped_losses: tuple[GroupedLoss, ...]
    # Lot C2 (NBL-D115) : (flotte visée, populations perdues), quand elle en transportait et en perd.
    population_losses: tuple[tuple[str, int], ...] = ()


def firing_orders(orders: tuple["Order", ...], fleets: Mapping[str, "Fleet"],
                  aggressions: tuple[Attempt, ...] = (),
                  allies: Mapping[str, tuple[str, ...]] = MappingProxyType({})) -> frozenset[str]:
    """Ordres de tir qui partent au poids 14 : tirs directs et tirs conditionnels déclenchés.

    R02 § VII.1.3 p. 39 : un tir conditionnel ne part que si le propriétaire de sa cible commet une
    agression (tir direct ou attaque de robots). Le profil n'a aucune déclaration d'alliance ; nul tir
    conditionnel déclenché n'est réinjecté en tant qu'agression initiale.

    `allies` (lot « Alliances », NBL-D174, § VII.3.1 p. 42) : {auteur : joueurs qu'il a déclarés alliés} ; le tir
    conditionnel part aussi si le propriétaire de sa cible agresse l'un d'eux. Vide hors de `alliances/1`.
    `sited` (NBL-D439, `complet/1`) : l'agression ne compte que sur le monde du tir conditionnel.
    """
    attempts = tuple(Attempt(o.id, o.player, fleets[o.target].owner, Fire(o.action.value),
                             fleets[o.subject].world) for o in orders)
    # NBL-D353 : l'appelant ne transmet un largage (`Fire.BOMB`) que dans le profil où il est une agression.
    triggered = set(triggered_counterfires((*attempts, *aggressions), allies))
    return frozenset(o.id for o in orders if Fire(o.action.value) is Fire.DIRECT or o.id in triggered)


def resolve_combat_shots(
    orders: tuple["Order", ...], fleets: dict[str, "Fleet"],
    players: dict[str, "CombatPlayer"], movers: set[str], *, aggressions: tuple[Attempt, ...] = (),
    jihads: Mapping[str, str] = MappingProxyType({}),
    carried: Mapping[str, int] = MappingProxyType({}),
    allies: Mapping[str, tuple[str, ...]] = MappingProxyType({})) -> CombatResult:
    """Calcule les dommages sur l'état qui précède tous les tirs du poids 14.

    `carried` (lot C2) : populations transportées par flotte. Elles s'ajoutent aux MP dans la cargaison
    de la défense (R02 § VII.1.2 p. 37, « nombre de MP et de pop transportes ») ; la cargaison perdue est
    prise sur les MP d'abord, puis sur les populations (NBL-D115).

    - NBL-D163 : chaînes, cycles et tirs concentrés se résolvent ensemble ; une flotte peut être vidée ;
    - NBL-D164 : un tir dont la flotte tireuse ou la cible n'a aucun vaisseau au poids 14 est sans effet sur sa
      cible, motivé (`IDLE_SHOOTER`, `IDLE_TARGET`) ; celui d'une flotte armée sur une cible vide reste une
      agression (tirs conditionnels), celui d'une flotte vide n'en est pas une ;
    - NBL-D165 : toute flotte qui quitte son monde fuit sous le tir qu'elle y reçoit, trajet compris
      (§ VII.1.6), aussi sous plusieurs tirs (D11, défense de fuite) ou quand son tireur est visé.
    """
    idle = {}
    for order in orders:
        left, right = fleets[order.subject], fleets[order.target]
        if not (left.vc + left.vt) or not (right.vc + right.vt):
            idle[order.id] = IDLE_SHOOTER if not (left.vc + left.vt) else IDLE_TARGET
    every = orders
    # NBL-D164 : le tir d'une flotte armée sur une enveloppe vide (`IDLE_TARGET`) est une agression (§ VII.1.3 p. 39,
    # « tout tir ») et déclenche les tirs conditionnels comme un autre ; celui d'une flotte vide (`IDLE_SHOOTER`) ne
    # tire pas (comme NBL-D148). Ni l'un ni l'autre ne touche sa cible.
    fired = firing_orders(tuple(o for o in orders if idle.get(o.id) != IDLE_SHOOTER), fleets, aggressions, allies)
    orders = tuple(o for o in orders if o.id not in idle)
    active = {(o.subject, o.target) for o in orders if o.id in fired}
    incoming = defaultdict(list)
    for shooter, target in sorted(active):
        incoming[target].append(shooter)
    fleeing = {target for _, target in active} & movers
    damage = {}
    grouped_losses = {}
    remaining = {}
    population_losses = {}
    # Tous les tirs lisent le même instantané. Une cible groupée ne porte
    # qu'une perte commune, jamais un crédit attribué à un tireur.
    for shooter, target in sorted(active):
        if target in grouped_losses:
            continue
        second = fleets[target]
        target_force = _force(second, players[second.owner], carried=carried.get(target, 0))
        firing = incoming[target]
        if len(firing) > 1:
            forces = tuple(_force(fleets[ident], players[fleets[ident].owner],
                                  jihad_bonus(jihads, fleets[ident].owner, second.owner)) for ident in firing)
            # NBL-D383 : chaque tir est arrondi à part.
            survivor, loss = resolve_concentrated(forces, target_force, fleeing=target in fleeing)
            hits = sorted(((ident, shot_loss(force, target_force, fleeing=target in fleeing))
                           for ident, force in zip(firing, forces)), key=lambda hit: shot_order(hit[0]))
            shares = tuple(split_in_turn(loss.vc_lost + loss.vt_lost, tuple(hits)).items())
            grouped_losses[target] = GroupedLoss(target, len(firing), loss, shares)
        else:
            first = fleets[shooter]
            shot = resolve_exchange(_force(first, players[first.owner], jihad_bonus(jihads, first.owner, second.owner)),
                                    target_force,
                                    b_fires=False, b_flees=target in fleeing)
            survivor = shot.b
            damage[shooter, target] = shot.at_b
        people = carried.get(target, 0)
        if people:
            # NBL-D115 : la place restante garde d'abord les populations ; les MP perdent le surplus.
            # NBL-D464 (`complet/1`) : les MP et le reste perdent chacun leur part, au prorata.
            kept = people_kept(target_force.cargo, survivor.cargo, people)
            if kept < people:
                population_losses[target] = people - kept
            remaining[target] = replace(second, vc=survivor.vc, vt=survivor.vt, cargo_mp=survivor.cargo - kept)
        else:
            remaining[target] = replace(second, vc=survivor.vc, vt=survivor.vt, cargo_mp=survivor.cargo)
    fleets.update(remaining)
    shots = tuple(Shot(order, None, idle=idle[order.id]) if order.id in idle
                  else Shot(order, damage.get((order.subject, order.target)),
                            order.target in grouped_losses and (order.subject, order.target) in active)
                  for order in every)
    return CombatResult(shots, tuple(grouped_losses[ident] for ident in sorted(grouped_losses)),
                        tuple(sorted(population_losses.items())))
