"""Embuscades pendant une traversée : une ou plusieurs flottes en orbite, et protections (lot Q, bloc D)."""

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction
from types import MappingProxyType
from typing import Mapping, Optional, TYPE_CHECKING

from ._combat_turn import (
    _ATTACK, _DEFENCE, _force, jihad_bonus, number_order, people_kept, split_mixed_loss,
)
from .duel import Damage, NavalForce, resolve_ambush_attack

if TYPE_CHECKING:
    from .coloniser import Fleet


@dataclass(frozen=True)
class AmbushLeg:
    """Lot Q, bloc D (NBL-D243) : embuscade subie sur un monde traversé, par une ou plusieurs auteures.

    `authors` : flottes (identifiant de flotte) et protections (identifiant du monde, Q22) qui tirent ensemble ;
    `losses` : pertes publiées, `(genre, auteure, montant, protections)` dans l'ordre de publication (VC, VT, MP, puis
    non-convertis, convertis et robots à bord, NBL-D356 ; auteures dans l'ordre de leurs identifiants), parts de NBL-D60
    au prorata de la puissance exacte. `protections` dit si l'auteure est un monde : une flotte et un monde peuvent porter
    le même numéro (NBL-D416), la flotte vient alors d'abord. `damage.cargo_lost` ne compte que les MP.
    `shield` : les protections du monde sont parmi les auteures."""
    step: int
    world: str
    authors: tuple
    damage: Damage
    losses: tuple
    shield: bool = False


@dataclass(frozen=True)
class Ambush:
    step: int
    world: str
    defender: str
    survivor: "Fleet"
    damage: Damage
    # Lot Q, bloc D (NBL-D243, NBL-D244) : vide pour l'embuscade ordinaire d'une seule flotte sur un seul monde (format
    # et calcul inchangés) ; sinon toutes les embuscades du trajet, dans l'ordre des mondes. `step`, `world`,
    # `defender` et `damage` décrivent alors la dernière, `survivor` la flotte laissée par toutes.
    legs: tuple = ()


def ambush_legs(ambush: Optional[Ambush]) -> tuple:
    """Embuscades d'un trajet, sous la forme de `AmbushLeg`, y compris l'embuscade ordinaire (`legs` vide)."""
    if ambush is None:
        return ()
    if ambush.legs:
        return ambush.legs
    damage = ambush.damage
    losses = tuple((kind, ambush.defender, amount, False)
                   for kind, amount in (("vc", damage.vc_lost), ("vt", damage.vt_lost), ("mp", damage.cargo_lost))
                   if amount)
    return (AmbushLeg(ambush.step, ambush.world, (ambush.defender,), damage, losses),)


def route_trail(subject: str, player: str, path: tuple, ambush: Optional[Ambush], event) -> list:
    """Évènements du poids 14 d'un trajet : sauts, embuscades et pertes, dans l'ordre du moteur.

    Une flotte vidée par une embuscade s'arrête au monde de cette embuscade (NBL-D167)."""
    legs = {leg.step: leg for leg in ambush_legs(ambush)}
    stopped = ambush is not None and not (ambush.survivor.vc + ambush.survivor.vt)
    out = []
    for index, step in enumerate(path[:ambush.step + 1] if stopped else path):
        out.append(event("14", "saut_trajet", subject, player, step))
        leg = legs.get(index)
        if leg is not None:
            out.append(event("14", "embuscade", subject, player, step))
            out.extend(event("14", f"perte_{kind}_embuscade", subject, player, author, amount)
                       for kind, author, amount, _ in leg.losses)
    return out


def _shield_force(world, player, bonus=0) -> NavalForce:
    """Q22 : les VI et VP ont les caractéristiques d'un VC (R02 § III.5.1 p. 10 : « Il n'existe aucune différence
    (mise à part leur dénomination) entre les VI, VP et VC »), sans cargaison, au niveau ATT du propriétaire
    (+4 en Jihad, `bonus`, NBL-D356)."""
    return NavalForce(world.vi + world.vp, 0, 0, _ATTACK[player.att + bonus], _DEFENCE[player.defence], 1)


def _strike_in_turn(step, ident, shooters, shield, victim, players, jihads, aboard):
    """NBL-D436 (`complet/1`, code d'origine) : les tirs d'une embuscade se suivent. Les VP d'abord, puis les VI, puis les
    flottes dans l'ordre de leurs numéros ; chaque tir vise ce que le précédent a laissé, cargaison comprise, et ses
    dégâts reviennent à son auteure seule. Rend la flotte restante, l'embuscade et ce qui reste à bord."""
    def bonus(owner):
        return jihad_bonus(jihads, owner, victim.owner)

    shots = [(shield.id, True, replace(_shield_force(shield, players[shield.owner], bonus(shield.owner)), vc=count))
             for count in ((shield.vp, shield.vi) if shield is not None else ()) if count]
    shots += [(f.id, False, _force(f, players[f.owner], bonus(f.owner)))
              for f in sorted(shooters, key=lambda f: number_order(f.id))]
    left, losses, hit, defence = victim, Counter(), 0, Fraction(0)
    for author, site, force in shots:
        if not (left.vc + left.vt):
            break
        people = sum(aboard)
        hulls, damage = resolve_ambush_attack(force, _force(left, players[victim.owner], carried=people))
        kept = people_kept(left.cargo_mp + people, hulls.cargo, people)  # NBL-D464.
        dead = split_mixed_loss(people - kept, aboard) if kept < people else (0, 0, 0)
        for kind, amount in (("vc", damage.vc_lost), ("vt", damage.vt_lost),
                             ("mp", damage.cargo_lost - (people - kept)), *zip(("n", "c", "r"), dead)):
            if amount:
                losses[kind, author, site] += amount
        aboard = tuple(count - lost for count, lost in zip(aboard, dead))
        left = replace(left, vc=hulls.vc, vt=hulls.vt, cargo_mp=hulls.cargo - kept)
        hit, defence = hit + damage.hit, damage.defence
    kinds = ("vc", "vt", "mp", "n", "c", "r")
    total = {kind: sum(n for (k, _, _), n in losses.items() if k == kind) for kind in kinds}
    published = tuple((kind, author, amount, site) for (kind, author, site), amount in
                      sorted(losses.items(), key=lambda item: (kinds.index(item[0][0]), item[0][1:])))
    authors = tuple(dict.fromkeys(author for author, _, _ in sorted(shots, key=lambda shot: shot[:2])))
    leg = AmbushLeg(step, ident, authors, Damage(hit, defence, total["vc"], total["vt"], total["mp"]), published,
                    shield is not None)
    return left, leg, aboard


def plan_fleet_ambushes(moves, fleets, worlds, players, exclusive, *,
                        suppressed: Mapping[str, frozenset] = MappingProxyType({}), alliances: frozenset = frozenset(),
                        jihads: Mapping[str, str] = MappingProxyType({}),
                        aboard: Mapping[str, tuple] = MappingProxyType({})) -> dict[str, Ambush]:
    """Embuscades que subissent les flottes en trajet, calculées avant de déplacer la moindre flotte (§ VII.1.5 p. 40).

    `moves` : paires (ordre, mondes traversés puis monde d'arrivée). Sur chaque monde traversé, les flottes immobiles
    et en guerre des autres joueurs tirent, ainsi que les VI et VP du monde. N'embusquent pas : une flotte de
    `exclusive` (elle a reçu un autre ordre), un joueur qui a déclaré la victime alliée (`alliances` : paires
    déclarant, allié), un joueur de `suppressed[monde]` (il a donné « Z m », NBL-D437). Deux flottes qui se croisent en
    route ne se tirent pas dessus (NBL-D366).

    Les embuscades de plusieurs mondes se suivent dans l'ordre du trajet, chacune sur la flotte que la précédente a
    laissée. Une flotte vidée reste sur le monde de l'embuscade (NBL-D167). `jihads` et `aboard` : voir
    `_strike_in_turn`."""
    moving = {order.subject for order, _ in moves}
    waiting = defaultdict(list)  # Monde → flottes armées qui peuvent y embusquer.
    for fleet in fleets.values():
        if fleet.vc + fleet.vt and not fleet.peaceful and fleet.id not in moving and fleet.id not in exclusive:
            waiting[fleet.world].append(fleet)
    ambushes = {}
    for order, path in moves:
        victim = current = fleets[order.subject]
        legs, people = [], aboard.get(victim.id, (0, 0, 0))

        def hostile(owner):
            return (owner != victim.owner and (owner, victim.owner) not in alliances
                    and owner not in suppressed.get(ident, ()))

        for step, ident in enumerate(path[:-1]):
            if not (current.vc + current.vt) and legs:
                break
            site = worlds[ident]
            shield = site if (site.vi or site.vp) and hostile(site.owner) else None
            shooters = tuple(f for f in waiting[ident] if hostile(f.owner))
            if shooters or shield is not None:
                current, leg, people = _strike_in_turn(step, ident, shooters, shield, current, players, jihads, people)
                legs.append(leg)
        if legs:
            ambushes[victim.id] = _ambush(legs, current)
    return ambushes


def _ambush(legs, survivor) -> Ambush:
    """Une seule flotte sur un seul monde : l'`Ambush` ordinaire, sans `legs` (format inchangé)."""
    last = legs[-1]
    if (len(legs) == 1 and len(last.authors) == 1 and not last.shield
            and not any(kind in ("n", "c", "r") for kind, _, _, _ in last.losses)):
        return Ambush(last.step, last.world, last.authors[0], survivor, last.damage)
    return Ambush(last.step, last.world, last.authors[0], survivor, last.damage, tuple(legs))
