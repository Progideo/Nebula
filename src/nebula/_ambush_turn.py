"""Embuscade d'une seule flotte en orbite pendant une traversée ordinaire."""

from collections import defaultdict
from dataclasses import dataclass, replace
from typing import Mapping, Optional, TYPE_CHECKING

from ._combat_turn import _force
from .duel import Damage, resolve_ambush_attack

if TYPE_CHECKING:
    from .coloniser import Fleet


class AmbushOutsideSlice(ValueError):
    """Interaction d'itinéraire pour laquelle aucun résultat n'est produit."""


@dataclass(frozen=True)
class Ambush:
    step: int
    world: str
    defender: str
    survivor: "Fleet"
    damage: Damage


def plan_fleet_ambushes(moves, fleets, worlds, players, exclusive, *,
                        suppressed: Optional[Mapping[str, str]] = None, fallback: bool = False,
                        alliances: frozenset = frozenset()):
    """Examine l'état après les tirs avant de déplacer la moindre flotte.

    `fallback` (lot P8, NBL-D167) : une flotte vidée par l'embuscade est immobilisée sur le monde de l'embuscade
    (§ VII.1.5 p. 40) ; le reste de son trajet n'est pas examiné. Sans lui, le cas est refusé.

    `alliances` (lot « Alliances », NBL-D173, § VII.3.1 p. 42) : paires (déclarant, allié) ; les flottes d'un joueur
    qui a déclaré la victime alliée ne lui font pas d'embuscade (« Il pourra donc se déplacer librement chez vous »).
    """
    occupants = defaultdict(list)
    planned = defaultdict(set)
    moving = {o.subject for o, _ in moves}
    for fleet in fleets.values():
        if fleet.vc + fleet.vt:
            occupants[fleet.world].append(fleet)
    for order, path in moves:
        for step in path:
            planned[step].add(order.player)
    attacks = {}
    for order, path in moves:
        victim = fleets[order.subject]
        for step, ident in enumerate(path[:-1]):
            if victim.id in attacks and not (attacks[victim.id].survivor.vc + attacks[victim.id].survivor.vt):
                break  # NBL-D167 : immobilisée au monde de l'embuscade, elle ne traverse plus rien.
            site = worlds[ident]
            declarer = suppressed.get(ident) if suppressed else None
            if (planned[ident] - {victim.owner}
                    or declarer is None and site.owner != victim.owner and (site.vi or site.vp)):
                raise AmbushOutsideSlice("interaction_en_trajet_hors_tranche")
            foreign = tuple(f for f in occupants[ident] if f.owner != victim.owner)
            if any(f.id in moving for f in foreign):
                raise AmbushOutsideSlice("interaction_en_trajet_hors_tranche")
            if declarer is not None:
                if site.owner != declarer:
                    raise AmbushOutsideSlice("annulation_embuscade_possession_changee_hors_tranche")
                if any(f.owner != declarer and not f.peaceful and f.id not in exclusive
                       and (f.owner, victim.owner) not in alliances for f in occupants[ident]):
                    raise AmbushOutsideSlice("annulation_embuscade_forces_tierces_hors_tranche")
                # Z m désactive les tirs automatiques du lieu, pas ses forces ni ses protections.
                continue
            shooters = tuple(f for f in foreign if not f.peaceful and f.id not in exclusive
                             and (f.owner, victim.owner) not in alliances)
            if not shooters:
                continue
            if ident in (victim.world, path[-1]):
                raise AmbushOutsideSlice("embuscade_revisite_extremite_hors_tranche")
            if len(shooters) != 1 or victim.id in attacks or shooters[0].owner is None:
                raise AmbushOutsideSlice("embuscade_multiple_ou_neutre_hors_tranche")
            defender = shooters[0]
            hulls, damage = resolve_ambush_attack(_force(defender, players[defender.owner]),
                                                  _force(victim, players[victim.owner]))
            if not (hulls.vc + hulls.vt) and not fallback:
                raise AmbushOutsideSlice("embuscade_flotte_detruite_hors_tranche")
            survivor = replace(victim, vc=hulls.vc, vt=hulls.vt, cargo_mp=hulls.cargo)
            attacks[victim.id] = Ambush(step, ident, defender.id, survivor, damage)
    return attacks
