"""Calcul de duel de flottes R02 VII.1, sans arbitrage de tour."""

from dataclasses import dataclass, replace
from enum import Enum
from fractions import Fraction
from math import ceil
from typing import Mapping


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


def _shot(shooter: NavalForce, target: NavalForce) -> Damage:
    count = target.vc + target.vt
    if not count:
        return Damage(0, Fraction(0), 0, 0, 0)
    hit = ceil(Fraction(shooter.vc * shooter.vc_attack + shooter.vt * 30, 100))
    defence = (Fraction(target.vc * target.vc_defence + target.vt * 70, count * 100)
               * (1 + Fraction(target.cargo, target.capacity)))
    losses = min(count, ceil(hit * defence))
    vc = min(losses, target.vc)
    vt = losses - vc
    saved = target.capacity - vc - vt * target.car
    return Damage(hit, defence, vc, vt, max(0, target.cargo - saved))


def _remaining(original: NavalForce, damage: Damage) -> NavalForce:
    return replace(original, vc=original.vc - damage.vc_lost, vt=original.vt - damage.vt_lost,
                   cargo=original.cargo - damage.cargo_lost)


def resolve_duel(a: NavalForce, b: NavalForce) -> Duel:
    """Deux tirs simultanés, toujours calculés sur les flottes initiales."""
    _validate(a)
    _validate(b)
    at_a, at_b = _shot(b, a), _shot(a, b)
    return Duel(_remaining(a, at_a), _remaining(b, at_b), at_a, at_b)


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


def triggered_counterfires(
    valid_orders: tuple[Attempt, ...], allies: Mapping[str, tuple[str, ...]],
) -> tuple[str, ...]:
    """Ne considère que les agressions initiales validées par l'appelant."""
    aggressive = {(o.actor, o.target) for o in valid_orders if o.kind in (Fire.DIRECT, Fire.ROBOTS)}
    ready = []
    for reply in valid_orders:
        if reply.kind is not Fire.CONDITIONAL:
            continue
        protected = {reply.actor, *allies.get(reply.actor, ())}
        if any((reply.target, player) in aggressive for player in protected):
            ready.append(reply.id)
    return tuple(sorted(ready))
