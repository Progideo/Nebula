"""Tirs directs simultanés sur flottes, sans intégration aux ordres de tour."""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, replace

from .duel import NavalForce, _attack_strength, _validate, resolve_exchange


VOLLEY_VERSION = "tirs-directs-convergents/1"


@dataclass(frozen=True)
class DirectShot:
    shooter: str
    target: str


@dataclass(frozen=True)
class FleetLoss:
    target: str
    vc: int
    vt: int
    cargo: int


@dataclass(frozen=True)
class FleetVolley:
    remaining: tuple[tuple[str, NavalForce], ...]
    losses: tuple[FleetLoss, ...]


class VolleyOutsideSlice(ValueError):
    """Requiert une convention de combat hors du domaine convergent."""


def _label(value):
    return type(value) is str and bool(value.strip())


def resolve_fleet_volley(forces: Mapping[str, NavalForce], shots: tuple[DirectShot, ...]) -> FleetVolley:
    """Prend des tirs déjà admissibles. Aucun contrôle d'orbite, ordre ou rôle ici."""
    if not isinstance(forces, Mapping) or type(shots) is not tuple:
        raise ValueError("entrees_de_combat_invalides")
    initial = dict(forces)
    for ident, force in initial.items():
        if not _label(ident) or type(force) is not NavalForce:
            raise ValueError("flotte_de_combat_invalide")
        _validate(force)

    shooters = set()
    incoming = defaultdict(list)
    for shot in shots:
        if (type(shot) is not DirectShot or not _label(shot.shooter) or not _label(shot.target)
                or shot.shooter == shot.target or shot.shooter not in initial or shot.target not in initial):
            raise ValueError("tir_direct_invalide")
        if shot.shooter in shooters:
            raise ValueError("tirs_exclusifs")
        if any(not (initial[ident].vc + initial[ident].vt) for ident in (shot.shooter, shot.target)):
            raise VolleyOutsideSlice("tir_sur_flotte_ou_depuis_flotte_vide")
        shooters.add(shot.shooter)
        incoming[shot.target].append(shot.shooter)

    # Aucune écriture dans l'instantané. Les forces touchées peuvent avoir tiré.
    after = initial.copy()
    losses = []
    for ident, firing in sorted(incoming.items()):
        target = initial[ident]
        if len(firing) == 1:
            exchange = resolve_exchange(initial[firing[0]], target, a_fires=True, b_fires=False)
            loss = exchange.at_b
            after[ident] = exchange.b
            losses.append(FleetLoss(ident, loss.vc_lost, loss.vt_lost, loss.cargo_lost))
        else:
            power = tuple(_attack_strength(initial[shooter]) for shooter in firing)
            if target.vt or target.cargo or target.vc_defence != 100 or any(s.denominator != 1 for s in power):
                raise VolleyOutsideSlice("concentration_hors_domaine_convergent")
            # Avec CD=100 et des puissances entières, aucun des deux arrondis
            # ne sépare le calcul par tir du calcul sur le total.
            lost = min(target.vc, sum(s.numerator for s in power))
            after[ident] = replace(target, vc=target.vc - lost)
            losses.append(FleetLoss(ident, lost, 0, 0))
    return FleetVolley(tuple(sorted(after.items())), tuple(losses))
