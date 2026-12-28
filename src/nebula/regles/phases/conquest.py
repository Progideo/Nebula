"""La Chose et les captures (poids 15), puis noms et pillages (16), piraterie et cadeaux (17)."""

from collections import defaultdict
from dataclasses import replace

from .. import thing_turn
from ..capture_turn import plan_ordinary_capture
from ..combat_turn import split_cargo_loss
from ..errors import UnsupportedScenario
from ..fleet_gifts import resolve_fleet_gifts
from ..logistics_turn import ownership_cargo_overflow
from ..orders import Action, is_cruel
from ..ordinary_capture import WorldCaptureReason
from ..piracy_turn import plan_piracy
from ..state import MiningWorld, retyped_world
from ..treasure_inventory import TreasureLocation
from ..world_gifts import apply_world_gifts
from ..world_phase import PLUNDER_RECOVERY, WorldAtWeight16, ordinary_plunder_loss, pirate_plunder_points
from .cargo import trim_cargo
from .mines import follow_mines, remove_mine_possession, with_owner


def thing_acts(turn) -> None:
    """La Chose change des mondes et des joueurs au hasard ; les cargaisons et les mines suivent (NBL-D467)."""
    piece = thing_turn.find(turn.treasures)
    if piece is None:
        return
    before = dict(turn.worlds)
    cars = {ident: player.car for ident, player in turn.players.items()}
    holder = (turn.fleets if piece.location is TreasureLocation.FLEET else turn.worlds)[piece.holder].owner
    turn.treasures, points = thing_turn.act(
        turn.treasures, turn.worlds, turn.fleets, turn.players, turn.robotized,
        lambda step, bound: turn.draw(turn.key("15", thing_turn.DRAW, step), bound),
        lambda *details: turn.event("15", *details))
    turn.thing_points = {holder: points}
    for ident, world in turn.worlds.items():
        if world != before[ident]:
            turn.worlds[ident] = coherent_world(turn, world)
    follow_mines(turn, {ident: world.owner for ident, world in before.items()})
    for ident in sorted(turn.fleets):
        owner = turn.fleets[ident].owner
        if owner is not None and turn.players[owner].car < cars[owner]:
            trim_cargo(turn, "15", ident, "la_chose")


def coherent_world(turn, world):
    """Remet d'accord population, convertis, propriétaire et capacité minière d'un monde changé par la Chose."""
    # Une mine avancée de sept tours par une MEVA a déjà gagné son premier point de capacité : elle le garde.
    advanced = any(ident == world.id and advance >= 7 for ident, _, advance in turn.state.exploration.mining)
    world = replace(world, mining_capacity=min(10, max(world.mining_capacity, int(advanced))))
    faith, count = turn.converts.get(world.id, (None, 0))
    if world.population < count:
        turn.converts.pop(world.id)
        if world.population:
            turn.converts[world.id] = (faith, world.population)
    if not world.population:
        world = replace(world, owner=None)
    if not world.mining_capacity and isinstance(world, MiningWorld):
        world = remove_mine_possession(world)
    return world


def captures(turn) -> None:
    """Un monde entièrement converti passe à sa Foi, quels que soient les vaisseaux présents (NBL-D48).

    Les autres mondes humains suivent la capture ordinaire (R02 § VII.4 p. 44).
    """
    converted = {ident for ident, (_, count) in turn.converts.items() if count == turn.worlds[ident].population}
    for ident in sorted(converted):
        world, faith = turn.worlds[ident], turn.converts[ident][0]
        if world.owner != faith:
            turn.worlds[ident] = with_owner(replace(world, owner=faith), faith)
            turn.captured.add(ident)
            turn.event("capture", "capture_conversion", ident, faith, world.owner)
    protected = converted | turn.robotized
    for world, decision in plan_ordinary_capture(turn.worlds, turn.fleets, alliances=frozenset(turn.alliances)):
        if world.id not in protected and decision.world_owner != world.owner:
            capture_world(turn, world, decision)
        for envelope in decision.empty_fleets:
            capture_empty_fleet(turn, turn.fleets[envelope.id], envelope.owner, world.id)


def capture_world(turn, world, decision) -> None:
    owner = decision.world_owner
    turn.captured.add(world.id)
    turn.worlds[world.id] = with_owner(replace(world, owner=owner), owner)
    if decision.world_reason is WorldCaptureReason.CAPTURE:
        turn.event("capture", "capture_ordinaire", world.id, owner, world.owner)
    else:
        turn.event("capture", "neutralisation_monde_dispute", world.id, world.owner)


def capture_empty_fleet(turn, fleet, owner, ident) -> None:
    """Une flotte sans vaisseau suit son monde. Le nouveau propriétaire ne reprend pas la paix de l'ancien."""
    if fleet.owner == owner:
        return
    turn.fleets[fleet.id] = replace(fleet, owner=owner, peaceful=False)
    if owner is None:
        turn.event("capture", "neutralisation_flotte_vide", fleet.id, fleet.owner, ident)
    else:
        turn.event("capture", "capture_flotte_vide", fleet.id, owner, ident)


def name_worlds(turn) -> None:
    """Le propriétaire nomme son monde ; son dernier ordre saisi l'emporte (R02 § III.1.1)."""
    # Le lot garde l'ordre de saisie, que `turn.orders`, trié, a perdu.
    declared = tuple(order for order in turn.batch.orders if order.action is Action.NAME_WORLD)
    opening = {world.id: world.owner for world in turn.state.worlds}
    winners = {}
    for order in declared:
        world = turn.worlds[order.subject]
        if WorldAtWeight16(opening[world.id], world.owner).may_name(order.player):
            if world.kind != "ordinaire":
                raise UnsupportedScenario("nommage_monde_hors_tranche")
            winners[world.id] = order.id
    for order in sorted(declared, key=lambda order: order.id):
        world = turn.worlds[order.subject]
        if world.owner != order.player:
            turn.outcome(order, "nommage_monde_non_possede")
        elif winners[world.id] != order.id:
            turn.outcome(order, "nommage_remplace")
        else:
            turn.worlds[world.id] = retyped_world(world, named=True, name=order.name)
            turn.outcome(order)
            turn.event("16", "nommage_monde", world.id, order.player)


def plunder_worlds(turn) -> None:
    """Pillages (R02 § V.2 pp. 22–23) : au plus un par monde, tiré au sort entre plusieurs prétendants."""
    orders = tuple(order for order in turn.orders if order.action is Action.PLUNDER_WORLD)
    refusals, eligible = {}, defaultdict(list)
    for order in orders:
        refusal = plunder_refusal(turn, order)
        if refusal is None:
            eligible[order.subject].append(order)
        else:
            refusals[order.id] = refusal
    for ident, group in sorted(eligible.items()):
        if len(group) > 1:
            contenders = sorted(group, key=lambda order: order.player)
            winner = contenders[turn.draw(turn.key("16", "priorite_pillage", ident), len(contenders))]
            refusals.update((order.id, "pillage_non_prioritaire") for order in contenders if order is not winner)
    for order in orders:
        if order.id in refusals:
            turn.outcome(order, refusals[order.id])
        else:
            plunder(turn, order)


def plunder_refusal(turn, order):
    world = turn.worlds[order.subject]
    opening = {before.id: before.owner for before in turn.state.worlds}
    facts = WorldAtWeight16(opening[world.id], world.owner)
    # L'ancien propriétaire peut piller s'il est déclaré pilleur, quelle que soit sa classe (NBL-D453).
    allowed = {"effective_pi": frozenset(turn.plunderers)}
    if not facts.may_plunder(order.player, **allowed):
        return "pillage_monde_non_possede"
    countdown = getattr(world, "plunder_countdown", 0)
    if not replace(facts, prior_plunder_countdown=countdown).may_plunder(order.player, **allowed):
        return "pillage_monde_en_recuperation"
    return None


def plunder(turn, order) -> None:
    """Le monde perd une part de ses habitants, convertis au prorata ; les robots sont épargnés (NBL-D320)."""
    world = turn.worlds[order.subject]
    lost = 0 if world.id in turn.robotized else ordinary_plunder_loss(world.population)
    if world.id in turn.converts and lost:
        faith, converted = turn.converts.pop(world.id)
        converted -= split_cargo_loss(lost, world.population - converted, converted)[1]
        if converted > 0:
            turn.converts[world.id] = (faith, converted)
    count = getattr(world, "plunder_count", 0) + 1
    turn.worlds[world.id] = retyped_world(world, plundered=True, population=world.population - lost,
                                          plunder_countdown=PLUNDER_RECOVERY, plunder_count=count)
    turn.plundered.add(world.id)
    # Les autres classes perdent la moitié de ce que gagne un Pirate (NBL-D459).
    points = pirate_plunder_points(count)
    turn.plunder_points[order.player] += points if turn.players[order.player].role == "pirate" else -(points // 2)
    turn.outcome(order)
    turn.event("16", "pillage_monde", world.id, order.player, amount=lost)


def piracy(turn) -> None:
    """Les Pirates prennent les flottes qu'ils dominent, sauf celles de leurs alliés (NBL-D176). En CRUEL, tout joueur
    pirate à vingt contre un (NBL-D509)."""
    people = turn.people_aboard()
    taken = plan_piracy(turn.worlds, turn.fleets, turn.players, alliances=frozenset(turn.alliances),
                        open_to_all=is_cruel(turn.state.profile))
    for ident, pirate in taken:
        fleet = turn.fleets[ident]
        lost = ownership_cargo_overflow(fleet, turn.players[pirate].car, people.get(ident, 0), shared=bool(people))
        turn.fleets[ident] = replace(fleet, owner=pirate, peaceful=False, cargo_mp=fleet.cargo_mp - lost)
        turn.event("piratage", "piratage_flotte", ident, pirate, fleet.owner)
        if lost:
            turn.event("piratage", "perte_mp_changement_proprietaire", ident, pirate, amount=lost)
    turn.hand_over_people("piratage")


def gifts(turn) -> None:
    """Poids 17 : mondes puis flottes offerts."""
    turn.gifted = apply_world_gifts(turn.batch, turn.worlds, turn.players, turn.events, turn.outcome)
    given = resolve_fleet_gifts(turn.batch, tuple(turn.fleets.values()), tuple(turn.players.values()),
                                turn.batch.name_binding.reports, people=turn.people_aboard())
    turn.fleets.update((fleet.id, fleet) for fleet in given.fleets)
    turn.events.extend(given.events)
    turn.outcomes.extend(given.outcomes)
    turn.hand_over_people("17")


