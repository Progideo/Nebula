"""Lot R9 : tirs d'une flotte sur les populations (« F_f * P ») et les industries (« F_f * I ») d'un monde.

R02 § VII.1.1 p. 36 : une flotte tire sur « Les populations (sans distinction de convertis et de non-convertis)
Les VP seront détruits avant les populations. Une population est équivalente à un vaisseau au niveau des
dommages » et sur « Les industries du monde. Les VI seront détruits avant les industries. Une industrie est
équivalente à un vaisseau au niveau des dommages ». Le calcul est celui du tir sur les protections
(`_protection_turn`, § VII.1.2 p. 37, III.5.1) : la cible est une force de VC du propriétaire du monde, sans
cargaison, dont l'effectif est VP + populations (ou VI + industries), et les pertes se prennent d'abord sur les
VP (ou les VI) (NBL-D146). Plusieurs flottes sur la même cible d'un monde additionnent leur puissance exacte et
subissent un seul arrondi (D11) ; chaque part suit NBL-D60 (NBL-D147).

Le module ne fait que planifier, sur l'état qui précède les tirs du poids 14 ; la résolution (`resolve_turn`) et
le point de reprise (`_checkpoint`) appliquent ou recalculent le même plan.
"""

from collections import defaultdict
from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING

from ._combat_turn import _DEFENCE, _force, attack_power, jihad_bonus, split_grouped_loss
from .duel import NavalForce, resolve_concentrated, resolve_exchange

if TYPE_CHECKING:
    from .coloniser import Order


POPULATIONS, INDUSTRIES = "populations", "industries"
# Refus motivés, sans levée (NBL-D148) : l'ordre n'est pas appliqué et n'est pas une agression.
EMPTY_FLEET = "flotte_vide"
NOT_ADMISSIBLE = "monde_non_admissible_au_poids_14"


@dataclass(frozen=True)
class WorldFireShare:
    order: "Order"
    shield_lost: int  # VP (populations) ou VI (industries) détruits, part de ce tireur.
    main_lost: int  # Populations (humains ou robots) ou industries détruites, part de ce tireur.
    # Lot « Martyrs » (`missionnaire-tirs/1`, NBL-D179) : convertis compris dans `main_lost`.
    converts_lost: int = 0


@dataclass(frozen=True)
class WorldFire:
    world: str
    kind: str  # POPULATIONS ou INDUSTRIES.
    defender: str
    shield_lost: int
    main_lost: int
    shares: tuple[WorldFireShare, ...]
    converts_lost: int = 0  # Lot « Martyrs » (NBL-D179) : convertis compris dans `main_lost`.


def world_fire_kind(action) -> str:
    from .coloniser import Action
    return POPULATIONS if action is Action.FIRE_POPULATIONS else INDUSTRIES


def plan_world_fire(orders, worlds, fleets, players, *, jihads=MappingProxyType({}), converted=None):
    """(tirs, refus) : `tirs` par monde et par cible, `refus` les (ordre, motif) non appliqués.

    `converted` (lot « Martyrs », `missionnaire-tirs/1` seulement) : convertis de chaque monde avant les tirs. La
    perte de populations se partage alors au prorata N / C (`_split_cargo_loss`, NBL-D53, NBL-D179), et chaque
    catégorie entre les tireurs au prorata de leur puissance exacte (NBL-D60, comme NBL-D134).

    Lit `worlds`, `fleets` et `players` sans les modifier. Un ordre n'est appliqué que si sa flotte a au moins un
    vaisseau au poids 14 (sinon `flotte_vide`) et si le monde d'orbite appartient alors à un autre joueur (sinon
    `monde_non_admissible_au_poids_14` : monde devenu neutre ou à l'auteur avant le poids 14) ; dans les deux cas,
    il est sans effet et n'est pas une agression (NBL-D148).
    """
    groups, refused = defaultdict(list), []
    for o in sorted(orders, key=lambda o: o.id):
        fleet = fleets[o.subject]
        world = worlds[fleet.world]
        if not (fleet.vc + fleet.vt):
            refused.append((o, EMPTY_FLEET))
        elif world.owner in (None, o.player):
            refused.append((o, NOT_ADMISSIBLE))
        else:
            groups[world.id, world_fire_kind(o.action)].append(o)
    planned = []
    for (ident, kind), group in sorted(groups.items()):
        world = worlds[ident]
        shield, main = (world.vp, world.population) if kind == POPULATIONS else (world.vi, world.industries)
        total = shield + main
        # III.5.1 et § VII.1.1 : VP, VI, populations et industries ont les caractéristiques d'un VC du propriétaire.
        target = NavalForce(total, 0, 0, 0, _DEFENCE[players[world.owner].defence], 1)
        forces = tuple(_force(fleets[o.subject], players[o.player], jihad_bonus(jihads, o.player, world.owner))
                       for o in group)
        if len(forces) == 1:
            loss = resolve_exchange(forces[0], target, a_fires=True, b_fires=False).at_b.vc_lost
        else:
            loss = resolve_concentrated(forces, target)[1].vc_lost
        shield_lost = min(loss, shield)
        main_lost = loss - shield_lost
        held = converted.get(ident, 0) if converted is not None and kind == POPULATIONS else 0
        if held:
            from .coloniser import _split_cargo_loss  # Le moteur importe ce module.
            lost_n, lost_c = _split_cargo_loss(main_lost, main - held, held)
            if len(group) == 1:
                shares = (WorldFireShare(group[0], shield_lost, main_lost, lost_c),)
            else:
                powers = tuple((o.subject, attack_power(fleets[o.subject], players[o.player],
                                                        jihad_bonus(jihads, o.player, world.owner))) for o in group)
                by_shield = split_grouped_loss(shield_lost, powers)
                by_n, by_c = split_grouped_loss(lost_n, powers), split_grouped_loss(lost_c, powers)
                shares = tuple(WorldFireShare(o, by_shield[o.subject], by_n[o.subject] + by_c[o.subject],
                                              by_c[o.subject]) for o in group)
            planned.append(WorldFire(ident, kind, world.owner, shield_lost, main_lost, shares, lost_c))
            continue
        if len(group) == 1:
            shares = (WorldFireShare(group[0], shield_lost, main_lost),)
        else:
            # NBL-D60 et NBL-D68 : part de chaque tireur au prorata de sa puissance exacte (D11), VP (ou VI) et
            # populations (ou industries) partagés séparément, comme les non-convertis et les convertis (NBL-D134).
            powers = tuple((o.subject, attack_power(fleets[o.subject], players[o.player],
                                                    jihad_bonus(jihads, o.player, world.owner))) for o in group)
            by_shield, by_main = split_grouped_loss(shield_lost, powers), split_grouped_loss(main_lost, powers)
            shares = tuple(WorldFireShare(o, by_shield[o.subject], by_main[o.subject]) for o in group)
        planned.append(WorldFire(ident, kind, world.owner, shield_lost, main_lost, shares))
    return tuple(planned), tuple(refused)


def world_fire_events(planned, robotized, emptied, faiths=None, jihads=MappingProxyType({})):
    """Évènements du poids 14 d'un plan, dans l'ordre de la résolution : (type, sujet, joueur, cible, nombre).

    `robotized` : mondes robotisés avant les tirs ; `emptied` : mondes dont le tir sur les populations tue toute la
    population. Partagé par la résolution et le point de reprise, qui recalcule le plan (NBL-D153).
    `faiths` (lot « Martyrs », `missionnaire-tirs/1` seulement) : {monde: (Foi, convertis avant les tirs)} ; ajoute
    `convertis_avant_tir`, `convertis_tues_par_tir` et `martyrs_tir_populations` (NBL-D179, NBL-D180).
    """
    found = []
    for shot in planned:
        populations = shot.kind == POPULATIONS
        faith = None
        if faiths is not None and populations and shot.world in faiths:
            faith, held = faiths[shot.world]
            found.append(("convertis_avant_tir", shot.world, faith, None, held))
        for share in shot.shares:
            o = share.order
            found.append((o.action.value, o.subject, o.player, shot.world, None))
            if share.shield_lost:
                found.append(("perte_vp_combat" if populations else "perte_vi_combat", shot.world, shot.defender,
                              o.subject, share.shield_lost))
            if share.main_lost:
                kind = ("industries_detruites_par_tir" if not populations
                        else "robots_detruits_par_tir" if shot.world in robotized else "populations_tuees_par_tir")
                found.append((kind, shot.world, o.player, shot.defender, share.main_lost))
            if faith is not None and share.converts_lost:
                found.append(("convertis_tues_par_tir", shot.world, o.player, faith, share.converts_lost))
                if is_martyrdom(faith, o.player, jihads):
                    found.append(("martyrs_tir_populations", shot.world, faith, o.player, share.converts_lost))
        if populations and shot.world in emptied:
            found.append(("monde_vide_apres_tir", shot.world, None, shot.defender, None))
    return found


def emptied_worlds(planned, worlds) -> frozenset:
    """Mondes dont toute la population est tuée par le tir sur les populations (NBL-D149)."""
    return frozenset(shot.world for shot in planned
                     if shot.kind == POPULATIONS and shot.main_lost == worlds[shot.world].population)


def is_martyrdom(faith, shooter, jihads) -> bool:
    """R02 § VI.4 p. 29 : « Un martyr est une population convertie tuée par un autre joueur », « Sauf si la personne
    tuant le converti est celle à qui le missionnaire a déclaré le Jihad » (NBL-D180, comme NBL-D134)."""
    return shooter != faith and jihads.get(faith) != shooter
