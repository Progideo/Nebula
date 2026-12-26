"""Embuscades pendant une traversée : une ou plusieurs flottes en orbite, et protections (lot Q, bloc D)."""

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction
from types import MappingProxyType
from typing import Mapping, Optional, TYPE_CHECKING

from ._combat_turn import (
    _ATTACK, _DEFENCE, _force, attack_power, jihad_bonus, number_order, people_kept, split_grouped_loss, split_mixed_loss,
)
from .duel import Damage, NavalForce, resolve_ambush_attack, resolve_concentrated_ambush

if TYPE_CHECKING:
    from .coloniser import Fleet


class AmbushOutsideSlice(ValueError):
    """Interaction d'itinéraire pour laquelle aucun résultat n'est produit."""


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


def ambush_authors(ambush: Optional[Ambush]) -> frozenset:
    return frozenset(author for leg in ambush_legs(ambush) for author in leg.authors)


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


def _strike(step, ident, shooters, shield, victim, players, jihads=MappingProxyType({}), aboard=(0, 0, 0)):
    """Q21 et Q22 (NBL-D243, NBL-D244) : une embuscade sur un monde. Une seule flotte : `resolve_ambush_attack`,
    inchangé ; sinon tir concentré à CAtt doublé (`resolve_concentrated_ambush`), parts de NBL-D60.

    `jihads` et `aboard` (`complet/1`, NBL-D356) : cible du Jihad de chaque Missionnaire, et (non-convertis, convertis,
    robots) à bord de la victime, qui comptent dans sa défense et se perdent après les MP, comme sous un tir (NBL-D115).
    Rend la flotte restante (`cargo` : MP seules), l'embuscade et la cargaison vivante restante."""
    def bonus(owner):
        return jihad_bonus(jihads, owner, victim.owner)

    # NBL-D416 : une auteure est une flotte ou les protections du monde, jamais un simple numéro, qu'elles peuvent partager.
    authors = sorted([(f.id, False, _force(f, players[f.owner], bonus(f.owner)),
                       attack_power(f, players[f.owner], bonus(f.owner))) for f in shooters]
                     + ([(shield.id, True, _shield_force(shield, players[shield.owner], bonus(shield.owner)),
                          (shield.vi + shield.vp) * _ATTACK[players[shield.owner].att + bonus(shield.owner)])]
                        if shield is not None else []), key=lambda item: item[:2])
    people = sum(aboard)
    target = _force(victim, players[victim.owner], carried=people)
    if None in players:
        # NBL-D383 (`complet/1`) : chaque tir est arrondi à part ; les VI et les VP d'un monde en font chacun un.
        parts = tuple(part for _, site, force, _ in authors
                      for part in ([replace(force, vc=count) for count in (shield.vi, shield.vp) if count]
                                   if site else (force,)))
        hulls, damage = resolve_concentrated_ambush(parts, target, each=True)
    elif len(authors) == 1:
        hulls, damage = resolve_ambush_attack(authors[0][2], target)
    else:
        hulls, damage = resolve_concentrated_ambush(tuple(force for _, _, force, _ in authors), target)
    # Parts par rang : le rang suit l'ordre des identifiants, donc les restes se départagent comme avant.
    powers = tuple((rank, power) for rank, (_, _, _, power) in enumerate(authors))
    dead = (0, 0, 0)
    if people:
        kept = min(people, hulls.cargo)
        if kept < people:
            dead = split_mixed_loss(people - kept, aboard)
        hulls = replace(hulls, cargo=hulls.cargo - kept)
        damage = replace(damage, cargo_lost=damage.cargo_lost - (people - kept))
    losses = []
    for kind, amount in (("vc", damage.vc_lost), ("vt", damage.vt_lost), ("mp", damage.cargo_lost),
                         *zip(("n", "c", "r"), dead)):
        if not amount:
            continue
        shares = (split_grouped_loss(amount, powers) if sum(p for _, p in powers) > 0
                  else {0: amount})
        losses.extend((kind, *authors[rank][:1], shares[rank], authors[rank][1]) for rank, _ in powers if shares.get(rank))
    leg = AmbushLeg(step, ident, tuple(a for a, _, _, _ in authors), damage, tuple(losses), shield is not None)
    return hulls, leg, tuple(count - lost for count, lost in zip(aboard, dead))


def _strike_in_turn(step, ident, shooters, shield, victim, players, jihads, aboard):
    """NBL-D436 (`complet/1`, code d'origine) : les tirs d'une embuscade se suivent. Les VP d'abord, puis les VI, puis les
    flottes dans l'ordre de leurs numéros ; chaque tir vise ce que le précédent a laissé, cargaison comprise, et ses
    dégâts reviennent à son auteure seule. Rend les mêmes valeurs que `_strike`."""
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
                        suppressed: Optional[Mapping[str, str]] = None, fallback: bool = False,
                        alliances: frozenset = frozenset(), crossings: bool = False, extended: bool = False,
                        jihads: Mapping[str, str] = MappingProxyType({}),
                        aboard: Mapping[str, tuple] = MappingProxyType({})):
    """Examine l'état après les tirs avant de déplacer la moindre flotte.

    `jihads`, `aboard` (`complet/1`, NBL-D356, avec `extended`) : voir `_strike`.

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

    `extended` (lot Q, bloc D) : Q21 (NBL-D243), plusieurs flottes sur un même monde traversé tirent ensemble comme un
    tir concentré (CAtt doublé), et les embuscades de plusieurs mondes se suivent dans l'ordre du trajet, chacune sur la
    flotte laissée par la précédente ; Q22 (NBL-D244), les VI et VP d'un autre camp (non neutre, non allié, sans
    `Z m` de leur propriétaire) embusquent avec elles ; Q20 (NBL-D242), une flotte en guerre dont l'ordre exclusif est
    resté au lot après le poids 1 ne fait plus lever sur un trajet croisé ; Q24 (NBL-D245), un monde d'un trajet croisé
    dont l'embuscade est annulée (`Z m`) ne fait plus lever : il se traite comme hors croisement. Sans lui, ces cas
    lèvent comme avant.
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
                        occupants, planned, moving, attacks, crossed, extended, jihads, aboard)
    except AmbushOutsideSlice:
        if crossed:
            # Une levée rencontrée après une règle de L : le tour levait déjà au monde croisé.
            raise AmbushOutsideSlice("interaction_en_trajet_hors_tranche")
        raise
    tolerated = exclusive if extended else None
    for victim_id, (order, path, movers) in crossed.items():
        # Lot M (NBL-D211) : une flotte d'un autre camp qui reste sur un monde traversé en paix, ou alliée de la
        # victime, ne fait pas d'embuscade et n'interagit pas avec le trajet (§ VII.1.5 p. 40, § VII.3.1 p. 42,
        # § VII.3.4 p. 43). Les autres font toujours lever, y compris en guerre avec un ordre exclusif (NBL-D212),
        # sauf avec `extended` (Q20, NBL-D242).
        # Lot M (NBL-D213) : la victime peut subir une embuscade ordinaire ; sa seule auteure est alors la seule flotte
        # immobile d'un autre camp, non passive, des mondes traversés. Les mouvements qui la croisent ne font que
        # passer (NBL-D208) : ils n'entrent pas dans le calcul de l'embuscade. Lot Q (NBL-D243) : toutes ses auteures.
        # Lot O (NBL-D214) : un mouvement croisant peut subir lui-même une embuscade ordinaire, calculée sans le
        # trajet croisé (il ne fait que le croiser, NBL-D208 ; « chacune se prendra les dégâts », § VII.1.5 p. 40), si
        # son propre trajet remplit la condition de NBL-D213 : seule son auteure y reste en guerre, sans `Z m`.
        if None in players:
            continue  # NBL-D366 (`complet/1`) : toute flotte qui croise se déplace, donc n'embusque pas.
        if not _clear(order, path, attacks, suppressed, occupants, moving, alliances, tolerated, None in players) or any(
                not _crossing_clear(o, p, attacks, suppressed, occupants, moving, alliances, tolerated, None in players)
                for o, p in moves if o.subject in movers & set(attacks)):
            raise AmbushOutsideSlice("interaction_en_trajet_hors_tranche")
    return attacks


def _crossing_clear(order, path, attacks, suppressed, occupants, moving, alliances, exclusive=None, waived=False) -> bool:
    """Lot O (NBL-D214) : mouvement croisant pris en embuscade, admis aux conditions de `_clear` sur son trajet."""
    return _clear(order, path, attacks, suppressed, occupants, moving, alliances, exclusive, waived)


def _clear(order, path, attacks, suppressed, occupants, moving, alliances, exclusive=None, waived=False) -> bool:
    """Lots M et O : aucun monde traversé du trajet n'a d'annulation `Z m` ni de flotte immobile d'un autre camp
    autre que tolérée (`_tolerated`).

    `exclusive` (lot Q, bloc D, donné avec `extended`) : une flotte dont un ordre exclusif est resté au lot est tolérée
    (Q20, NBL-D242) ; un monde dont l'embuscade est annulée (`Z m`) l'est aussi, avec les flottes du déclarant, que
    `_plan` a déjà examiné comme hors croisement (Q24, NBL-D245). `waived` (NBL-D352) : `Z m` y retient toutes les flottes."""
    ambush = attacks.get(order.subject)
    if exclusive is None:
        defender = ambush.defender if ambush is not None else None
    else:
        defender = ambush_authors(ambush)
    crossed = path[:-1]
    if exclusive is not None and ambush is not None and not (ambush.survivor.vc + ambush.survivor.vt):
        crossed = path[:ambush.step + 1]  # NBL-D167 : vidée, elle s'arrête là et ne traverse plus rien.
    for ident in crossed:
        declarer = suppressed.get(ident) if suppressed else None
        if declarer is not None and exclusive is None:
            return False
        if declarer is not None and waived:
            continue
        for f in occupants[ident]:
            if f.owner == order.player or f.id in moving or _tolerated(f, defender, order.player, alliances):
                continue
            if exclusive is not None and (f.id in exclusive or declarer is not None and f.owner == declarer):
                continue
            return False
    return True


def _tolerated(fleet, defender, victim_owner, alliances) -> bool:
    """Lot M : flotte immobile d'un autre camp admise sur un monde d'un trajet croisé. En paix, ou d'un joueur qui a
    déclaré la victime alliée, elle ne fait pas d'embuscade (NBL-D211) ; ou bien elle est l'auteure de l'embuscade
    ordinaire que subit la victime (NBL-D213 ; lot Q, NBL-D243 : une de ses auteures, `defender` est alors un
    ensemble). Toute autre fait lever."""
    authored = fleet.id in defender if isinstance(defender, frozenset) else fleet.id == defender
    return fleet.peaceful or (fleet.owner, victim_owner) in alliances or authored


def _plan(moves, fleets, worlds, players, exclusive, suppressed, fallback, alliances, crossings,
          occupants, planned, moving, attacks, crossed, extended=False, jihads=MappingProxyType({}),
          aboard=MappingProxyType({})):
    for order, path in moves:
        victim = fleets[order.subject]
        current, legs = victim, []
        people = aboard.get(victim.id, (0, 0, 0))
        for step, ident in enumerate(path[:-1]):
            if victim.id in attacks and not (attacks[victim.id].survivor.vc + attacks[victim.id].survivor.vt):
                break  # NBL-D167 : immobilisée au monde de l'embuscade, elle ne traverse plus rien.
            if legs and not (current.vc + current.vt):
                break  # Lot Q (NBL-D243) : de même après une embuscade d'un trajet à plusieurs embuscades.
            site = worlds[ident]
            declarer = suppressed.get(ident) if suppressed else None
            waived = frozenset()
            if None in players:
                # NBL-D437 (`complet/1`) : « Z m » ne retient que les vaisseaux de celui qui le donne.
                waived, declarer = declarer or waived, None
            shield = None
            if declarer is None and site.owner != victim.owner and (site.vi or site.vp):
                if not extended or site.owner not in players:
                    raise AmbushOutsideSlice("interaction_en_trajet_hors_tranche")
                # Lot Q (Q22, NBL-D244) : les VI et VP d'un autre joueur embusquent, sauf alliance déclarée par lui.
                if (site.owner, victim.owner) not in alliances and site.owner not in waived:
                    shield = site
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
                             and (f.owner, victim.owner) not in alliances and f.owner not in waived)
            if not shooters and shield is None:
                continue
            if None not in players and ident in (victim.world, path[-1]):
                raise AmbushOutsideSlice("embuscade_revisite_extremite_hors_tranche")
            if not extended:
                if len(shooters) != 1 or victim.id in attacks or shooters[0].owner is None:
                    raise AmbushOutsideSlice("embuscade_multiple_ou_neutre_hors_tranche")
                defender = shooters[0]
                hulls, damage = resolve_ambush_attack(_force(defender, players[defender.owner]),
                                                      _force(victim, players[victim.owner]))
                if not (hulls.vc + hulls.vt) and not fallback:
                    raise AmbushOutsideSlice("embuscade_flotte_detruite_hors_tranche")
                survivor = replace(victim, vc=hulls.vc, vt=hulls.vt, cargo_mp=hulls.cargo)
                attacks[victim.id] = Ambush(step, ident, defender.id, survivor, damage)
                continue
            if any(f.owner not in players for f in shooters):
                # Le joueur neutre embusque (§ VII.2 p. 41) avec `with_neutral` seulement (NBL-D347).
                raise AmbushOutsideSlice("embuscade_multiple_ou_neutre_hors_tranche")
            strike = _strike_in_turn if None in players else _strike
            hulls, leg, people = strike(step, ident, shooters, shield, current, players, jihads, people)
            if not (hulls.vc + hulls.vt) and not fallback:
                raise AmbushOutsideSlice("embuscade_flotte_detruite_hors_tranche")
            current = hulls if None in players else replace(current, vc=hulls.vc, vt=hulls.vt, cargo_mp=hulls.cargo)
            legs.append(leg)
        if legs:
            attacks[victim.id] = _ambush(legs, current)
    for victim_id, (order, path, movers) in crossed.items():
        crossing = set(path[:-1])
        movers.update(o.subject for o, p in moves if o.player != order.player and crossing & set(p))
        movers.update(f.id for ident in crossing for f in occupants[ident]
                      if f.owner != order.player and f.id in moving)
    return attacks


def _ambush(legs, survivor) -> Ambush:
    """Une seule flotte sur un seul monde : l'`Ambush` ordinaire, sans `legs` (format inchangé)."""
    last = legs[-1]
    if (len(legs) == 1 and len(last.authors) == 1 and not last.shield
            and not any(kind in ("n", "c", "r") for kind, _, _, _ in last.losses)):
        return Ambush(last.step, last.world, last.authors[0], survivor, last.damage)
    return Ambush(last.step, last.world, last.authors[0], survivor, last.damage, tuple(legs))


def plan_shield_ambushes(moves, fleets, worlds, players, *, suppressed: Optional[Mapping[str, str]] = None,
                         fallback: bool = False, alliances: frozenset = frozenset()):
    """Lot Q, bloc D (Q22, NBL-D244) : embuscade des VI et VP dans les profils sans embuscade de flotte.

    Profils de `crossed_routes_supported` sans `fleet_ambush_supported` : `transit_outside_slice` (avec `exclusive`)
    laisse passer les protections d'un autre joueur, non neutre ; elles embusquent ici le trajet qui traverse leur
    monde (R02 § VII.1.5 p. 40 : « Les VI du monde 463 ont fait une embuscade »), sauf `Z m` de leur propriétaire ou
    alliance déclarée par lui. Les embuscades se suivent dans l'ordre du trajet (Q21) ; une flotte vidée s'arrête au
    monde de l'embuscade si `fallback` (NBL-D167), sinon `embuscade_flotte_detruite_hors_tranche`."""
    attacks = {}
    for order, path in moves:
        if len(path) < 2:
            continue
        victim = fleets[order.subject]
        current, legs = victim, []
        for step, ident in enumerate(path[:-1]):
            if legs and not (current.vc + current.vt):
                break
            site = worlds[ident]
            if site.owner in (None, victim.owner) or not (site.vi or site.vp):
                continue
            declarer = suppressed.get(ident) if suppressed else None
            if declarer is not None:
                if None in players:
                    continue  # NBL-D352 (`complet/1`) : tous les vaisseaux présents laissent passer, pour ce tour.
                if site.owner != declarer:
                    raise AmbushOutsideSlice("annulation_embuscade_possession_changee_hors_tranche")
                continue
            if (site.owner, victim.owner) in alliances:
                continue
            if ident in (victim.world, path[-1]):
                raise AmbushOutsideSlice("embuscade_revisite_extremite_hors_tranche")
            hulls, leg, _ = _strike(step, ident, (), site, current, players)
            if not (hulls.vc + hulls.vt) and not fallback:
                raise AmbushOutsideSlice("embuscade_flotte_detruite_hors_tranche")
            current = replace(current, vc=hulls.vc, vt=hulls.vt, cargo_mp=hulls.cargo)
            legs.append(leg)
        if legs:
            attacks[victim.id] = _ambush(legs, current)
    return attacks
