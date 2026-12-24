"""Tirs de `complet/1` au poids 14 : vaisseaux de protection d'un monde et conditionnels sur un monde.

R02 § VII.1.1 p. 36 : les VP tirent sur une flotte, sur les convertis ou sur les non-convertis de leur monde ; les VI
tirent sur une flotte. § VII.1.3 pp. 38–39 : tout tir s'écrit aussi avec « ? » ; il part si le propriétaire de sa cible
agresse l'auteur ou un de ses alliés.

Un groupe de VI ou de VP qui tire sur une flotte devient une flotte de VC de même effectif, immobile sur son monde
(§ III.5.1 p. 10 : aucune différence entre VI, VP et VC) : il suit alors les règles des tirs de flotte, tirs
concentrés compris (NBL-D359). Un tir conditionnel déclenché devient le tir direct associé, sans être une agression
(NBL-D360). Ce module planifie sur l'état qui précède les tirs ; la résolution applique.
"""

from collections import defaultdict
from dataclasses import dataclass, replace
from types import MappingProxyType

from ._combat_turn import _ATTACK, _DEFENCE, IDLE_SHOOTER, IDLE_TARGET
from ._world_fire_turn import NOT_ADMISSIBLE, is_martyrdom
from .duel import Attempt, Fire, NavalForce, resolve_exchange

NOT_TRIGGERED = "condition_non_remplie"


@dataclass(frozen=True)
class PopulationShot:
    """Tir des VP d'un monde sur sa propre population."""
    order: object
    converts: bool  # Vise les convertis, sinon les non-convertis.
    power: int  # VP qui tirent, comptés avant tout tir du tour.
    idle: str = None


@dataclass(frozen=True)
class FirePlan:
    protections: tuple  # « F_f * M », et « F_f ? M » déclenchés, devenus directs.
    world_fires: tuple  # De même pour les populations et les industries.
    fleet_shots: tuple  # Tirs des VI et des VP sur une flotte, écrits comme des tirs de flotte.
    batteries: dict  # Flottes fictives de ces tirs, par identifiant.
    population_shots: tuple
    refused: tuple  # (ordre, motif) des ordres sans effet.
    aggressions: tuple  # Agressions initiales, hors tirs sur une flotte.


def battery_id(world: str, kind: str) -> str:
    return f"{kind.upper()} {world}"


def plan_fires(orders, worlds, fleets, faiths, allies) -> FirePlan:
    """`faiths` : la Foi des convertis de chaque monde ; `allies` : alliés déclarés par chaque joueur."""
    from .coloniser import (
        BATTERY_FLEET_FIRES, BATTERY_POPULATION_FIRES, CONDITIONAL_WORLD_FIRES, PROTECTION_FIRES, WORLD_FIRE_ACTIONS,
        Action, Fleet,
    )
    batteries, fleet_shots, population_shots, refused = {}, [], [], []
    direct, conditional = [], []  # (ordre, joueur visé)
    for o in orders:
        if o.action in BATTERY_FLEET_FIRES:
            world, kind = worlds[o.subject], BATTERY_FLEET_FIRES[o.action]
            if world.owner != o.player:
                refused.append((o, NOT_ADMISSIBLE))
                continue
            ident = battery_id(world.id, kind)
            batteries[ident] = Fleet(ident, o.player, world.id, getattr(world, kind), 0, 0)
            answering = o.action in (Action.CONDITIONAL_VI, Action.CONDITIONAL_VP)
            fleet_shots.append(replace(o, subject=ident,
                                       action=Action.CONDITIONAL_FIRE if answering else Action.FIRE))
            if not answering and getattr(world, kind):
                direct.append((o, fleets[o.target].owner, True))
        elif o.action in BATTERY_POPULATION_FIRES:
            world = worlds[o.subject]
            if world.owner != o.player:
                refused.append((o, NOT_ADMISSIBLE))
                continue
            converts = o.action is not Action.FIRE_VP_NONCONVERTS
            idle = None if world.vp else IDLE_SHOOTER
            if converts and idle is None and world.id not in faiths:
                idle = IDLE_TARGET
            victim = faiths.get(world.id) if converts else None
            shot = PopulationShot(o, converts, world.vp, idle)
            if o.action is Action.CONDITIONAL_VP_CONVERTS:
                conditional.append((o, victim, shot))
                continue
            population_shots.append(shot)
            if idle is None and victim not in (None, o.player):
                direct.append((o, victim, False))
        elif o.subject in fleets and o.action in (PROTECTION_FIRES | WORLD_FIRE_ACTIONS
                                                 | {Action.FIRE, Action.ROBOT_ATTACK, Action.DROP_BOMB}):
            fleet = fleets[o.subject]
            victim = fleets[o.target].owner if o.action is Action.FIRE else worlds[fleet.world].owner
            if o.action in CONDITIONAL_WORLD_FIRES:
                conditional.append((o, victim, None))
            elif victim not in (None, o.player) and (
                    fleet.vc + fleet.vt or o.action in (Action.ROBOT_ATTACK, Action.DROP_BOMB)):
                direct.append((o, victim, o.action is Action.FIRE))
    attacked = {(o.player, victim) for o, victim, _ in direct}
    answers = {}
    for o, victim, shot in conditional:
        if victim is None or victim == o.player or not any(
                (victim, protected) in attacked for protected in (o.player, *allies.get(o.player, ()))):
            refused.append((o, NOT_TRIGGERED))
        elif shot is not None:
            population_shots.append(shot)
        else:
            answers[o.id] = replace(o, action=CONDITIONAL_WORLD_FIRES[o.action])

    def fired(kinds):
        return tuple(answers.get(o.id, o) for o in orders
                     if o.action in kinds and (o.action not in CONDITIONAL_WORLD_FIRES or o.id in answers))
    kinds = {Action.ROBOT_ATTACK: Fire.ROBOTS, Action.DROP_BOMB: Fire.BOMB}
    return FirePlan(
        fired(PROTECTION_FIRES), fired(WORLD_FIRE_ACTIONS), tuple(fleet_shots), batteries,
        tuple(sorted(population_shots, key=lambda s: s.order.id)), tuple(refused),
        tuple(Attempt(o.id, o.player, victim, kinds.get(o.action, Fire.DIRECT))
              for o, victim, on_fleet in direct if not on_fleet))


def population_shot_loss(shot: PopulationShot, present: int, owner) -> int:
    """Pertes d'un tir des VP sur `present` populations : une population vaut un VC du propriétaire (NBL-D146), sans
    VP pour la couvrir, puisque ce sont eux qui tirent."""
    shooter = NavalForce(shot.power, 0, 0, _ATTACK[owner.att], _DEFENCE[owner.defence], 1)
    target = NavalForce(present, 0, 0, 0, _DEFENCE[owner.defence], 1)
    return resolve_exchange(shooter, target, a_fires=True, b_fires=False).at_b.vc_lost


def population_shot_events(shot, lost, faith, emptied, jihads=MappingProxyType({})):
    """(type, sujet, joueur, cible, nombre), avec les mêmes types que le tir d'une flotte sur les populations."""
    o = shot.order
    found = [(o.action.value, o.subject, o.player, o.subject, None)]
    if lost:
        found.append(("populations_tuees_par_tir", o.subject, o.player, o.player, lost))
        if shot.converts:
            found.append(("convertis_tues_par_tir", o.subject, o.player, faith, lost))
            if is_martyrdom(faith, o.player, jihads):
                found.append(("martyrs_tir_populations", o.subject, faith, o.player, lost))
    if emptied:
        found.append(("monde_vide_apres_tir", o.subject, None, o.player, None))
    return found


def ambush_worlds(orders, worlds, truces):
    """Mondes vus par les embuscades : sans les VI ou les VP qui ont reçu un ordre de tir, même resté sans effet
    (§ VII.1.5 p. 40), ni les protections d'un joueur qui a annulé toutes ses embuscades (NBL-D362)."""
    from .coloniser import BATTERY_FIRES, BATTERY_FLEET_FIRES
    busy = defaultdict(set)
    for o in orders:
        if o.action in BATTERY_FIRES:
            busy[o.subject].add(BATTERY_FLEET_FIRES.get(o.action, "vp"))
    if not busy and not truces:
        return worlds
    return {ident: replace(w, vi=0 if w.owner in truces or "vi" in busy.get(ident, ()) else w.vi,
                           vp=0 if w.owner in truces or "vp" in busy.get(ident, ()) else w.vp)
            for ident, w in worlds.items()}
