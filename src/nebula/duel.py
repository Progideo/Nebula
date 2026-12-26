"""Calcul de duel de flottes R02 VII.1, sans arbitrage de tour."""

from dataclasses import dataclass, replace
from enum import Enum
from fractions import Fraction
from math import ceil
from typing import Mapping, Optional


@dataclass(frozen=True)
class NavalForce:
    vc: int
    vt: int
    cargo: int  # Cas de cargaison homogène du duel de recette.
    vc_attack: int
    vc_defence: int
    car: int

    @property
    def capacity(self) -> int:
        return self.vc + self.vt * self.car


@dataclass(frozen=True)
class Damage:
    hit: int
    defence: Fraction
    vc_lost: int
    vt_lost: int
    cargo_lost: int


@dataclass(frozen=True)
class Duel:
    a: NavalForce
    b: NavalForce
    at_a: Damage
    at_b: Damage


def _validate(force: NavalForce):
    numbers = (force.vc, force.vt, force.cargo, force.vc_attack, force.vc_defence, force.car)
    if (any(type(i) is not int or i < 0 for i in numbers)
            or force.car < 1 or force.cargo > force.capacity):
        raise ValueError("flotte_de_duel_invalide")


def _attack_strength(force: NavalForce) -> Fraction:
    return Fraction(force.vc * force.vc_attack + force.vt * 30, 100)


def _damage_for_strength(strength: Fraction, target: NavalForce, *, fleeing: bool = False,
                         shots: tuple[Fraction, ...] = ()) -> Damage:
    """`shots` (NBL-D383, `complet/1`) : puissance de chaque tir ; chacun est arrondi au supérieur, puis les pertes
    s'ajoutent. Sans lui, `strength` est la puissance commune, arrondie une fois (NBL-D11)."""
    count = target.vc + target.vt
    if not count:
        return Damage(0, Fraction(0), 0, 0, 0)
    hits = tuple(ceil(shot) for shot in shots or (strength,))
    defence = (Fraction(target.vc * target.vc_defence + target.vt * 70, count * 100)
               * (1 + Fraction(target.cargo, target.capacity)))
    if fleeing:
        # VII.1.6 : diviser le coefficient effectif, après la cargaison.
        defence /= 2
    losses = min(count, sum(ceil(hit * defence) for hit in hits))
    vc = min(losses, target.vc)
    vt = losses - vc
    saved = target.capacity - vc - vt * target.car
    return Damage(sum(hits), defence, vc, vt, max(0, target.cargo - saved))


def _shot(shooter: NavalForce, target: NavalForce, *, fleeing: bool = False) -> Damage:
    return _damage_for_strength(_attack_strength(shooter), target, fleeing=fleeing)


def shot_loss(shooter: NavalForce, target: NavalForce, *, fleeing: bool = False) -> int:
    """Vaisseaux que ce tir détruirait seul."""
    damage = _shot(shooter, target, fleeing=fleeing)
    return damage.vc_lost + damage.vt_lost


def _remaining(original: NavalForce, damage: Damage) -> NavalForce:
    return replace(original, vc=original.vc - damage.vc_lost, vt=original.vt - damage.vt_lost,
                   cargo=original.cargo - damage.cargo_lost)


def resolve_exchange(a: NavalForce, b: NavalForce, *, a_fires: bool, b_fires: bool,
                     a_flees: bool = False, b_flees: bool = False) -> Duel:
    """Un ou deux tirs, calculés sans jamais modifier les forces de départ."""
    _validate(a)
    _validate(b)
    no_damage = Damage(0, Fraction(0), 0, 0, 0)
    at_a = _shot(b, a, fleeing=a_flees) if b_fires else no_damage
    at_b = _shot(a, b, fleeing=b_flees) if a_fires else no_damage
    return Duel(_remaining(a, at_a), _remaining(b, at_b), at_a, at_b)


def resolve_ambush_attack(attacker: NavalForce, target: NavalForce) -> tuple[NavalForce, Damage]:
    """R02 VII.1.5 : attaque doublée, sans le malus défensif d'une fuite."""
    _validate(attacker)
    _validate(target)
    damage = _damage_for_strength(2 * _attack_strength(attacker), target)
    return _remaining(target, damage), damage


def resolve_concentrated_ambush(shooters: tuple[NavalForce, ...], target: NavalForce, *,
                                each: bool = False) -> tuple[NavalForce, Damage]:
    """Lot Q, bloc D (Q21, NBL-D243) : plusieurs auteures d'une embuscade sur un même monde (flottes, VI et VP).

    Tir concentré (NBL-D11 : puissances exactes additionnées, un seul arrondi, une seule défense), CAtt doublé de
    l'embuscade (R02 § VII.1.5 p. 40). Avec une seule auteure, le résultat est celui de `resolve_ambush_attack`.
    `each` (NBL-D383, `complet/1`) : chaque auteure est arrondie à part.
    """
    if type(shooters) is not tuple or not shooters:
        raise ValueError("tirs_concentres_invalides")
    _validate(target)
    for shooter in shooters:
        _validate(shooter)
    shots = tuple(2 * _attack_strength(shooter) for shooter in shooters)
    damage = _damage_for_strength(sum(shots, Fraction(0)), target, shots=shots if each else ())
    return _remaining(target, damage), damage


def resolve_concentrated(shooters: tuple[NavalForce, ...], target: NavalForce, *,
                         fleeing: bool = False, each: bool = False) -> tuple[NavalForce, Damage]:
    """NBL-D11 : la somme exacte subit un seul arrondi et une seule défense.

    `fleeing` (lot P8, NBL-D165) : la cible fuit, son coefficient effectif est divisé par deux (§ VII.1.6).
    `each` (NBL-D383, `complet/1`) : chaque tir est arrondi au supérieur, puis les pertes s'ajoutent, comme l'original.
    """
    if type(shooters) is not tuple or len(shooters) < 2:
        raise ValueError("tirs_concentres_invalides")
    _validate(target)
    for shooter in shooters:
        _validate(shooter)
    shots = tuple(_attack_strength(shooter) for shooter in shooters)
    damage = _damage_for_strength(sum(shots, Fraction(0)), target, fleeing=fleeing, shots=shots if each else ())
    return _remaining(target, damage), damage


def resolve_duel(a: NavalForce, b: NavalForce) -> Duel:
    """Deux tirs simultanés, toujours calculés sur les flottes initiales."""
    return resolve_exchange(a, b, a_fires=True, b_fires=True)


class Fire(str, Enum):
    DIRECT = "tir_direct"
    CONDITIONAL = "tir_conditionnel"
    ROBOTS = "attaque_robots"
    BOMB = "largage"


@dataclass(frozen=True)
class Attempt:
    id: str
    actor: str  # Joueur auteur, indépendamment de l'unité.
    target: str  # Joueur propriétaire de la cible.
    kind: Fire
    site: Optional[str] = None  # Monde où l'ordre s'exécute (NBL-D439), ou `None` où il ne compte pas.


def triggered_counterfires(
    valid_orders: tuple[Attempt, ...], allies: Mapping[str, tuple[str, ...]], *, bombs: bool = False,
) -> tuple[str, ...]:
    """Ne considère que les agressions initiales validées par l'appelant.

    `bombs` (NBL-D353) : le largage d'une bombe en est une aussi (FAQ I05 et J02)."""
    kinds = (Fire.DIRECT, Fire.ROBOTS, Fire.BOMB) if bombs else (Fire.DIRECT, Fire.ROBOTS)
    aggressive = {(o.actor, o.target, o.site) for o in valid_orders if o.kind in kinds}
    ready = []
    for reply in valid_orders:
        if reply.kind is not Fire.CONDITIONAL:
            continue
        protected = {reply.actor, *allies.get(reply.actor, ())}
        if any((reply.target, player, reply.site) in aggressive for player in protected):
            ready.append(reply.id)
    return tuple(sorted(ready))
