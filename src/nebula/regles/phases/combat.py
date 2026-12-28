"""Poids 14, première partie : tous les tirs, calculés sur les forces d'avant les déplacements."""

from dataclasses import dataclass, field, replace
from typing import Any

from ..battery_turn import plan_fires, population_shot_events, population_shot_loss
from ..combat_turn import (
    attack_power, jihad_bonus, resolve_combat_shots, split_cargo_loss, split_grouped_loss, split_mixed_loss,
    with_neutral,
)
from ..destruction_scores import Destruction
from ..errors import UnsupportedScenario
from ..jihad_turn import corruption_index
from ..orders import COMBAT_ACTIONS, MOVEMENTS, Action
from ..protection_turn import ProtectionOutsideSlice, plan_protection_shots
from ..world_fire_turn import POPULATIONS, emptied_worlds, plan_world_fire, world_fire_events
from .faith import faiths_present, split_faith_loss, store_faiths


@dataclass
class Battle:
    """L'état au moment des tirs, et ce qu'ils décident pour la suite du poids 14."""

    combatants: Any  # Les joueurs, et le neutre, qui se défend aussi (NBL-D347).
    fires: Any  # Tirs des protections (VI, VP) et tirs conditionnels sur les mondes.
    worlds: dict[str, Any]
    owners: dict[str, Any]
    captured: frozenset[str]  # Mondes pris avant les tirs.
    corruption: Any  # Compteurs d'ouverture : la corruption se lit avant les tirs (NBL-D65).
    robot_attacks: tuple = ()
    fleets: dict[str, Any] = field(default_factory=dict)  # Flottes juste avant les tirs de flotte.
    destructions: list[Destruction] = field(default_factory=list)  # Pour les points, par auteur et par moyen.

    def destroyed(self, order, means, nature, count, target):
        """Note des destructions par l'auteur d'un ordre ; `target` : (victime, monde)."""
        if count:
            self.destructions.append(Destruction(order.player, means, nature, count, *target))


def allies_by_declarant(grants) -> dict:
    """`{déclarant: joueurs qu'il a déclarés alliés}`."""
    allies = {}
    for declarant, ally in sorted(grants or ()):
        allies[declarant] = (*allies.get(declarant, ()), ally)
    return allies


def open_battle(turn) -> Battle:
    fires = plan_fires(turn.orders, turn.worlds, turn.fleets,
                       {ident: (faith,) for ident, (faith, _) in turn.converts.items()},
                       allies_by_declarant(turn.alliances))
    for order, reason in fires.refused:
        turn.outcome(order, reason)
    # Un ordre trop grand transforme tous les VC de la flotte (NBL-D489).
    attacks = tuple(replace(order, amount=min(order.amount, 2 * turn.fleets[order.subject].vc))
                    for order in turn.orders if order.action is Action.ROBOT_ATTACK)
    return Battle(with_neutral(turn.players), fires, dict(turn.worlds), turn.owners(), frozenset(turn.captured),
                  corruption_index(turn.jihads), attacks)


def shoot(turn) -> Battle:
    """Les tirs du tour, dans l'ordre de R02 § VIII.1 p. 47 : protections, mondes, populations, puis flottes."""
    battle = open_battle(turn)
    fire_at_protections(turn, battle)
    fire_at_worlds(turn, battle)
    for shot in battle.fires.population_shots:
        protections_fire_at_people(turn, battle, shot)
    fire_at_fleets(turn, battle)
    return battle


def fire_at_protections(turn, battle) -> None:
    try:
        shots = plan_protection_shots(battle.fires.protections, turn.worlds, turn.fleets, battle.combatants,
                                      jihads=turn.aims)
    except ProtectionOutsideSlice as error:
        raise UnsupportedScenario(str(error)) from error
    for shot in shots:
        order, world = shot.order, turn.worlds[shot.world]
        if shot.idle is not None:
            turn.outcome(order, shot.idle)  # Sans effet, mais l'agression demeure (NBL-D248).
            continue
        turn.worlds[world.id] = replace(world, vi=world.vi - shot.vi_lost, vp=world.vp - shot.vp_lost)
        turn.outcome(order)
        turn.event("14", "tir_protections", order.subject, order.player, world.id)
        battle.destroyed(order, "tir_protections", "vaisseaux", shot.vi_lost + shot.vp_lost, (world.owner, world.id))
        for kind, amount in (("vi", shot.vi_lost), ("vp", shot.vp_lost)):
            if amount:
                turn.event("14", f"perte_{kind}_combat", world.id, world.owner, order.subject, amount)


def fire_at_worlds(turn, battle) -> None:
    """Tirs de flottes sur les habitants ou les industries. Ils traversent d'abord les VP ou les VI (NBL-D146)."""
    orders = battle.fires.world_fires
    if not orders:
        return
    targets = {turn.fleets[order.subject].world for order in orders if order.action is Action.FIRE_POPULATIONS}
    faiths = {ident: turn.converts[ident] for ident in targets if ident in turn.converts}
    shots, skipped = plan_world_fire(orders, turn.worlds, turn.fleets, battle.combatants, jihads=turn.aims,
                                     converted={ident: held for ident, (_, held) in faiths.items()})
    for order, reason in skipped:
        turn.outcome(order, reason)
    # Un tir refusé, sur un monde devenu neutre ou à son auteur, ne touche pas les convertis.
    faiths = {shot.world: faiths[shot.world] for shot in shots if shot.kind == POPULATIONS and shot.world in faiths}
    emptied = emptied_worlds(shots, turn.worlds)
    for kind, subject, player, target, amount in world_fire_events(shots, turn.robotized, emptied, faiths, turn.aims):
        record_people_shot(turn, kind, subject, player, target, amount)
    by_id = {order.id: order for order in orders}
    for shot in shots:
        for share in shot.shares:
            turn.outcome(by_id[share.order.id])
            credit_world_shot(turn, battle, shot, share)
        apply_world_shot(turn, shot, emptied, faiths)
    turn.robotized -= emptied


def record_people_shot(turn, kind, *details) -> None:
    subject, player, target, amount = details
    turn.event("14", kind, subject, player, target, amount)
    if kind == "martyrs_tir_populations":
        turn.martyrs[player] += amount


def credit_world_shot(turn, battle, shot, share) -> None:
    target = shot.defender, shot.world
    battle.destroyed(share.order, "tir_monde", "vaisseaux", share.shield_lost, target)
    if shot.kind != POPULATIONS:
        nature = "industries"
    else:
        nature = "vaisseaux" if shot.world in turn.robotized else "populations"  # Un robot vaut un vaisseau (NBL-D441).
    battle.destroyed(share.order, "tir_monde", nature, share.main_lost, target)


def apply_world_shot(turn, shot, emptied, faiths) -> None:
    ident = shot.world
    world = turn.worlds[ident]
    if shot.kind != POPULATIONS:
        turn.worlds[ident] = replace(world, vi=world.vi - shot.shield_lost,
                                     industries=world.industries - shot.main_lost)
        return
    turn.worlds[ident] = replace(world, vp=world.vp - shot.shield_lost, population=world.population - shot.main_lost,
                                 owner=None if ident in emptied else world.owner)
    if ident in faiths:
        faith, held = faiths[ident]
        turn.converts.pop(ident, None)
        if held - shot.converts_lost:
            turn.converts[ident] = (faith, held - shot.converts_lost)


def protections_fire_at_people(turn, battle, shot) -> None:
    """Un joueur fait tirer les VP d'un de ses mondes sur ses habitants : convertis, ou non-convertis (NBL-D361)."""
    order, world = shot.order, turn.worlds[shot.order.subject]
    if shot.idle is not None:
        turn.outcome(order, shot.idle)
        return
    present = faiths_present(world.id, turn.converts)
    held = sum(present.values())
    exposed = held if shot.converts else 0 if world.id in turn.robotized else world.population - held
    if not exposed or world.owner != order.player:
        turn.outcome(order, "cible_vide")
        return
    zeal = max((jihad_bonus(turn.aims, order.player, faith) for faith in present if shot.converts), default=0)
    lost = population_shot_loss(shot, exposed, turn.players[order.player], zeal)
    emptied = lost == world.population
    turn.worlds[world.id] = replace(world, population=world.population - lost, owner=None if emptied else world.owner)
    taken = {}
    if shot.converts:
        taken = split_faith_loss(lost, present)
        present.subtract(taken)
        store_faiths(world.id, present, turn.converts)
    turn.outcome(order)
    for kind, subject, player, target, amount in population_shot_events(shot, lost, taken, emptied, turn.aims):
        record_people_shot(turn, kind, subject, player, target, amount)
    # Un converti compte comme une population de son Missionnaire, pas du monde (NBL-D456).
    for victim, count in (taken if shot.converts else {order.player: lost}).items():
        battle.destroyed(order, "tir_monde", "populations", count, (victim, world.id))


def fire_at_fleets(turn, battle) -> None:
    """Tirs sur des flottes, simultanés : chacun se calcule sur les forces d'avant tous les autres."""
    selected = tuple(order for order in turn.orders if order.action in COMBAT_ACTIONS) + battle.fires.fleet_shots
    movers = {order.subject for order in turn.orders if order.action in MOVEMENTS}
    battle.fleets = {**turn.fleets, **battle.fires.batteries}
    after = dict(battle.fleets)
    combat = resolve_combat_shots(selected, after, battle.combatants, movers, aggressions=battle.fires.aggressions,
                                  jihads=turn.aims, carried=turn.people_aboard(),
                                  allies=allies_by_declarant(turn.alliances))
    turn.fleets.update((ident, after[ident]) for ident in turn.fleets)
    people = {ident: (lost, people_lost_aboard(turn, ident, lost)) for ident, lost in combat.population_losses}
    for shot in combat.shots:
        record_shot(turn, battle, shot, people)
    for group in combat.grouped_losses:
        shooters = sorted((shot.order for shot in combat.shots if shot.grouped and shot.order.target == group.target),
                          key=lambda order: order.subject)
        record_grouped_shots(turn, battle, group, shooters, people)
    for ident, (_, lost) in people.items():
        for cargo, count in zip(turn.living, lost):
            if count:
                cargo[ident] -= count


def people_lost_aboard(turn, ident, lost) -> tuple[int, int, int]:
    """(Non-convertis, convertis, robots) parmi les passagers perdus par une flotte, au prorata."""
    people, converts, robots = (cargo.get(ident, 0) for cargo in turn.living)
    if converts and robots:
        return split_mixed_loss(lost, (people, converts, robots))
    if robots:
        lost_people, lost_robots = split_cargo_loss(lost, people, robots)
        return lost_people, 0, lost_robots
    return (*split_cargo_loss(lost, people, converts), 0)


def record_shot(turn, battle, shot, people) -> None:
    order, damage = shot.order, shot.damage
    if shot.idle is not None:
        turn.outcome(order, shot.idle)
        return
    if damage is None and not shot.grouped:
        turn.outcome(order, "condition_non_remplie")
        return
    turn.outcome(order)
    turn.event("14", "tir_flotte", order.subject, order.player, order.target)
    if damage is None:
        return
    target = battle.fleets[order.target]
    battle.destroyed(order, "tir", "vaisseaux", damage.vc_lost + damage.vt_lost, (target.owner, target.world))
    record_fleet_losses(turn, target.id, damage, people, order.subject)
    killed = sum(people.get(target.id, (0, (0, 0, 0)))[1][:2])  # Un robot détruit n'est pas une population.
    credit_people_aboard(turn, battle, order, killed, target)


def record_grouped_shots(turn, battle, group, shooters, people) -> None:
    """Plusieurs flottes sur une même cible : les pertes se partagent selon leur puissance (NBL-D60)."""
    target, damage = battle.fleets[group.target], group.damage
    turn.event("14", "tir_concentre", target.id, turn.fleets[target.id].owner, amount=group.count)
    powers = tuple((order.subject, attack_power(battle.fleets[order.subject], turn.players[order.player],
                                                jihad_bonus(turn.aims, order.player, target.owner)))
                   for order in shooters)
    ships = dict(group.shares) or split_grouped_loss(damage.vc_lost + damage.vt_lost, powers)
    for order in shooters:
        battle.destroyed(order, "tir", "vaisseaux", ships[order.subject], (target.owner, target.world))
    record_fleet_losses(turn, target.id, damage, people)
    lost, (nonconverted, converted, _) = people.get(target.id, (0, (0, 0, 0)))
    if lost:
        # Non-convertis et convertis se partagent séparément entre les tireurs.
        shares = split_grouped_loss(nonconverted, powers), split_grouped_loss(converted, powers)
        for order in shooters:
            credit_people_aboard(turn, battle, order, sum(share[order.subject] for share in shares), target)


def record_fleet_losses(turn, ident, damage, people, shooter=None) -> None:
    lost, (nonconverted, converted, robots) = people.get(ident, (0, (0, 0, 0)))
    for kind, amount in (("vc", damage.vc_lost), ("vt", damage.vt_lost), ("mp", damage.cargo_lost - lost),
                         ("n", nonconverted), ("c", converted), ("r", robots)):
        if amount:
            turn.event("14", f"perte_{kind}_combat", ident, turn.fleets[ident].owner, shooter, amount)


def credit_people_aboard(turn, battle, order, count, target) -> None:
    if count:
        battle.destroyed(order, "cargaison", "populations", count, (target.owner, target.world))
        turn.event("14", "populations_detruites_en_cargaison", order.subject, order.player, target.id, count)
