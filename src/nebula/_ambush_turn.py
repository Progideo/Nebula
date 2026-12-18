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
                        alliances: frozenset = frozenset(), crossings: bool = False):
    """Examine l'état après les tirs avant de déplacer la moindre flotte.

    `fallback` (lot P8, NBL-D167) : une flotte vidée par l'embuscade est immobilisée sur le monde de l'embuscade
    (§ VII.1.5 p. 40) ; le reste de son trajet n'est pas examiné. Sans lui, le cas est refusé.

    `alliances` (lot « Alliances », NBL-D173, § VII.3.1 p. 42) : paires (déclarant, allié) ; les flottes d'un joueur
    qui a déclaré la victime alliée ne lui font pas d'embuscade (« Il pourra donc se déplacer librement chez vous »).

    `crossings` (lot L, NBL-D208) : sur un monde traversé, le mouvement d'une flotte d'un autre joueur (arrivée,
    traversée, ou départ d'une flotte qui s'y trouvait) n'est pas une interaction : une flotte qui se déplace a reçu un
    ordre exclusif et ne fait pas d'embuscade (R02 § VII.1.5 p. 40). La règle ne joue que là où le tour levait, et
    seulement si la victime n'a, sur aucun monde traversé, ni flotte d'un autre camp immobile, ni annulation
    d'embuscade, si elle ne subit aucune embuscade et si aucun des mouvements qui la croisent n'en subit : sinon le
    tour lève toujours `interaction_en_trajet_hors_tranche`. Sans lui, ces mouvements lèvent. Lot M (`_tolerated`) :
    une flotte immobile en paix ou alliée de la victime (NBL-D211), ou l'auteure de l'embuscade ordinaire qu'elle subit
    (NBL-D213), ne fait plus lever ; une flotte en guerre avec un ordre exclusif, si (NBL-D212). Lot O (NBL-D214) : un mouvement croisant pris en
    embuscade ne fait plus lever si son trajet remplit la même condition (`_clear`).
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
    crossed = {}  # Lot L : victime -> (son trajet, flottes des mouvements qui la croisent)
    try:
        attacks = _plan(moves, fleets, worlds, players, exclusive, suppressed, fallback, alliances, crossings,
                        occupants, planned, moving, attacks, crossed)
    except AmbushOutsideSlice:
        if crossed:
            # Une levée rencontrée après une règle de L : le tour levait déjà au monde croisé.
            raise AmbushOutsideSlice("interaction_en_trajet_hors_tranche")
        raise
    for victim_id, (order, path, movers) in crossed.items():
        # Lot M (NBL-D211) : une flotte d'un autre camp qui reste sur un monde traversé en paix, ou alliée de la
        # victime, ne fait pas d'embuscade et n'interagit pas avec le trajet (§ VII.1.5 p. 40, § VII.3.1 p. 42,
        # § VII.3.4 p. 43). Les autres font toujours lever, y compris en guerre avec un ordre exclusif (NBL-D212).
        # Lot M (NBL-D213) : la victime peut subir une embuscade ordinaire ; sa seule auteure est alors la seule flotte
        # immobile d'un autre camp, non passive, des mondes traversés. Les mouvements qui la croisent ne font que
        # passer (NBL-D208) : ils n'entrent pas dans le calcul de l'embuscade.
        # Lot O (NBL-D214) : un mouvement croisant peut subir lui-même une embuscade ordinaire, calculée sans le
        # trajet croisé (il ne fait que le croiser, NBL-D208 ; « chacune se prendra les dégâts », § VII.1.5 p. 40), si
        # son propre trajet remplit la condition de NBL-D213 : seule son auteure y reste en guerre, sans `Z m`.
        if not _clear(order, path, attacks, suppressed, occupants, moving, alliances) or any(
                not _crossing_clear(o, p, attacks, suppressed, occupants, moving, alliances)
                for o, p in moves if o.subject in movers & set(attacks)):
            raise AmbushOutsideSlice("interaction_en_trajet_hors_tranche")
    return attacks


def _crossing_clear(order, path, attacks, suppressed, occupants, moving, alliances) -> bool:
    """Lot O (NBL-D214) : mouvement croisant pris en embuscade, admis aux conditions de `_clear` sur son trajet."""
    return _clear(order, path, attacks, suppressed, occupants, moving, alliances)


def _clear(order, path, attacks, suppressed, occupants, moving, alliances) -> bool:
    """Lots M et O : aucun monde traversé du trajet n'a d'annulation `Z m` ni de flotte immobile d'un autre camp
    autre que tolérée (`_tolerated`)."""
    defender = attacks[order.subject].defender if order.subject in attacks else None
    return not any(suppressed and suppressed.get(ident) is not None
                   or any(f.owner != order.player and f.id not in moving
                          and not _tolerated(f, defender, order.player, alliances) for f in occupants[ident])
                   for ident in path[:-1])


def _tolerated(fleet, defender, victim_owner, alliances) -> bool:
    """Lot M : flotte immobile d'un autre camp admise sur un monde d'un trajet croisé. En paix, ou d'un joueur qui a
    déclaré la victime alliée, elle ne fait pas d'embuscade (NBL-D211) ; ou bien elle est l'auteure de l'embuscade
    ordinaire que subit la victime (NBL-D213). Toute autre fait lever."""
    return fleet.peaceful or (fleet.owner, victim_owner) in alliances or fleet.id == defender


def _plan(moves, fleets, worlds, players, exclusive, suppressed, fallback, alliances, crossings,
          occupants, planned, moving, attacks, crossed):
    for order, path in moves:
        victim = fleets[order.subject]
        for step, ident in enumerate(path[:-1]):
            if victim.id in attacks and not (attacks[victim.id].survivor.vc + attacks[victim.id].survivor.vt):
                break  # NBL-D167 : immobilisée au monde de l'embuscade, elle ne traverse plus rien.
            site = worlds[ident]
            declarer = suppressed.get(ident) if suppressed else None
            if declarer is None and site.owner != victim.owner and (site.vi or site.vp):
                raise AmbushOutsideSlice("interaction_en_trajet_hors_tranche")
            foreign = tuple(f for f in occupants[ident] if f.owner != victim.owner)
            if planned[ident] - {victim.owner} or any(f.id in moving for f in foreign):
                if not crossings:
                    raise AmbushOutsideSlice("interaction_en_trajet_hors_tranche")
                # Lot L (NBL-D208) : mouvements d'autres joueurs, contrôlés après l'examen de toutes les victimes.
                crossed.setdefault(victim.id, (order, path, set()))
                foreign = tuple(f for f in foreign if f.id not in moving)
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
    for victim_id, (order, path, movers) in crossed.items():
        crossing = set(path[:-1])
        movers.update(o.subject for o, p in moves if o.player != order.player and crossing & set(p))
        movers.update(f.id for ident in crossing for f in occupants[ident]
                      if f.owner != order.player and f.id in moving)
    return attacks
