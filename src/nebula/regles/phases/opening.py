"""Début du tour : contrôle du lot, surpopulation (initialisation), déclarations et postures (poids 1)."""

from dataclasses import replace

from ..blockade_turn import BlockadeWindow
from ..capture_turn import posture_conflicts
from ..declarations import (
    DeclarationAction, DeclarationBatch, DeclarationOrder, DeclarationState, Permission,
    resolve_declarations_among_players, resolve_declarations_v1,
)
from ..errors import InvalidTurn
from ..jihad_turn import declaration_refusal, declare, jihad_conflicts
from ..order_checks import _ordered_batch, _plan_treasure_unloads
from ..orders import (
    ALLIANCE_DECLARATIONS, MP_LOADING_DECLARATIONS, OPENING_WORLD_ORDERS, PLUNDER_DECLARATIONS,
    POPULATION_DECLARATIONS, POSTURES, Action,
)
from ..people_checks import ANY_OWNED, check_converts, check_robots
from ..population import shared_opening_losses
from ..state_checks import _check_snapshot
from .mines import follow_mines
from .turn import Turn

# Ordre qui retire et ordre qui accorde chaque permission.
PERMISSION_ORDERS = {
    Permission.PLUNDER: (Action.REVOKE_PLUNDERER, Action.DECLARE_PLUNDERER),
    Permission.LOAD_MP: (Action.REVOKE_LOAD_MP, Action.GRANT_LOAD_MP),
    Permission.LOAD_POPULATION: (Action.REVOKE_LOAD_POPULATION, Action.GRANT_LOAD_POPULATION),
    Permission.UNLOAD_POPULATION: (Action.REVOKE_UNLOAD_POPULATION, Action.GRANT_UNLOAD_POPULATION),
    Permission.ALLIANCE: (Action.DECLARE_ENEMY, Action.DECLARE_ALLY),
}


def open_turn(state, batch, source) -> Turn:
    """Contrôle l'état et le lot d'ordres, et prépare le tour. Lève si l'un des deux est invalide."""
    players, worlds, fleets = _check_snapshot(state)
    orders = _ordered_batch(state, batch, players)
    converts = check_converts(state.converts, players, worlds, released=ANY_OWNED)
    robotized = check_robots(state.robots, worlds)
    turn = Turn(
        state, batch, source, players, worlds, fleets, orders,
        positions={order.id: rank for rank, order in enumerate(batch.orders)},
        converts=converts, robotized=set(robotized), opening_robots=frozenset(robotized),
        population_cargo={entry.fleet: entry.count for entry in state.population_cargo},
        convert_cargo={entry.fleet: entry.count for entry in state.convert_cargo},
        robot_cargo={entry.fleet: entry.count for entry in state.robot_cargo},
        alliances=state.alliance_grants, jihads=state.jihad, treasures=state.treasures, exploration=state.exploration,
        bomb_carriers=set(state.bombs.fleets), bombed_worlds=set(state.bombs.worlds),
    )
    turn.cargo_owners = {ident: fleets[ident].owner for cargo in turn.living for ident in cargo}
    check_jihad_orders(turn)
    turn.treasure_unloads = _plan_treasure_unloads(state, orders)
    return turn


def check_jihad_orders(turn) -> None:
    conflicts = jihad_conflicts(turn.orders, Action.DECLARE_JIHAD)
    if conflicts:
        raise InvalidTurn("declarations_de_jihad_multiples", conflicts)
    roles = {player.id: player.role for player in turn.players.values()}
    for order in turn.orders:
        if order.action is Action.DECLARE_JIHAD:
            refusal = declaration_refusal(turn.jihads, roles, turn.state.turn, order.player, order.target)
            if refusal is not None:
                raise InvalidTurn(refusal)


def overpopulation(turn) -> None:
    """Les habitants au-delà du plafond ont une chance sur deux de mourir (R02 § IV.6 p. 21), robots exceptés."""
    owners = turn.owners()
    for ident, world in turn.worlds.items():
        if world.population > world.cap and ident not in turn.robotized:
            overpopulated_world(turn, ident, world)
    follow_mines(turn, owners)
    cancel_orders_of_emptied_worlds(turn)


def overpopulated_world(turn, ident, world) -> None:
    faith, converted = turn.converts.get(ident, (None, 0))

    def mortality(kind, index, bound):
        # Sur un monde à convertis, un premier tirage dit si l'habitant en excès est converti.
        label = "surpopulation" if kind == "survie" else "surpopulation_categorie"
        return turn.draw(turn.key("initialisation", label, ident, index), bound)

    loss = shared_opening_losses(world.population, converted, world.cap, mortality)
    lost = loss.nonconverted + loss.converted
    if not lost:
        return
    survivors = world.population - lost
    # Un monde sans population est neutre, même s'il garde ses protections (R02 § VII.4 p. 44).
    turn.worlds[ident] = replace(world, population=survivors, owner=world.owner if survivors else None)
    turn.event("initialisation", "mortalite_surpopulation", ident, world.owner, amount=lost)
    if loss.converted:
        if converted - loss.converted:
            turn.converts[ident] = (faith, converted - loss.converted)
        else:
            del turn.converts[ident]
        turn.event("initialisation", "mortalite_convertis", ident, faith, amount=loss.converted)


def cancel_orders_of_emptied_worlds(turn) -> None:
    """Les ordres d'un monde que sa surpopulation vient de vider sont sans effet (NBL-D369)."""
    emptied = {world.id for world in turn.state.worlds
               if world.owner is not None and turn.worlds[world.id].owner is None}
    # « Z m » reste permis : il vaut sur tout monde, même neutre (NBL-D437).
    void = {order.id for order in turn.orders
            if order.subject in emptied and order.action in OPENING_WORLD_ORDERS
            and order.action is not Action.SUPPRESS_AMBUSH}
    for order in turn.orders:
        if order.id in void:
            turn.outcome(order, "possession_requise")
    turn.orders = tuple(order for order in turn.orders if order.id not in void)


def declarations(turn) -> None:
    """Poids 1 : les droits, postures et Jihads déclarés valent dès ce tour (R02 § VIII.1 p. 46)."""
    settle_pacts(turn)
    settle_population_rights(turn)
    conflicts = posture_conflicts(turn.orders, POSTURES)
    if conflicts:
        raise InvalidTurn("postures_incompatibles", conflicts)
    for order in turn.orders:
        settle_posture(turn, order)
    for order in turn.orders:
        if order.action is Action.DECLARE_JIHAD:
            turn.jihads = declare(turn.jihads, order.player, order.target, turn.state.turn)
            turn.outcome(order)
            turn.event("1", "declaration_jihad", order.player, order.player, order.target)
    open_blockades(turn)


def settle_pacts(turn) -> None:
    """Pilleurs, chargeurs de MP et alliés."""
    state = turn.state
    prior = DeclarationState(state.game, state.turn - 1, frozenset(turn.players), frozenset(
        (declarant, recipient, permission)
        for permission, pairs in ((Permission.PLUNDER, state.plunder_grants),
                                  (Permission.LOAD_MP, state.mp_loading_grants),
                                  (Permission.ALLIANCE, state.alliance_grants))
        for declarant, recipient in (pairs or ())))
    declared = declaration_batch(turn, PLUNDER_DECLARATIONS | MP_LOADING_DECLARATIONS | ALLIANCE_DECLARATIONS)
    result = resolve_declarations_v1(prior, declared, turn.batch.name_binding.reports)
    record_declarations(turn, result)
    turn.plunderers = granted(result, Permission.PLUNDER)
    turn.mp_loaders = granted(result, Permission.LOAD_MP)
    turn.alliances = granted(result, Permission.ALLIANCE)


def settle_population_rights(turn) -> None:
    """Chargeurs et déchargeurs de populations (R02 § VII.3.3 p. 42).

    Contrairement aux autres droits, il ne faut pas avoir rencontré le bénéficiaire (NBL-D120).
    """
    state = turn.state
    prior = DeclarationState(state.game, state.turn - 1, frozenset(turn.players), frozenset(
        (declarant, recipient, permission)
        for permission, pairs in ((Permission.LOAD_POPULATION, state.population_loading_grants),
                                  (Permission.UNLOAD_POPULATION, state.population_unloading_grants))
        for declarant, recipient in pairs))
    result = resolve_declarations_among_players(prior, declaration_batch(turn, POPULATION_DECLARATIONS))
    record_declarations(turn, result)
    turn.population_loaders = granted(result, Permission.LOAD_POPULATION)
    turn.population_unloaders = granted(result, Permission.UNLOAD_POPULATION)


def declaration_batch(turn, actions) -> DeclarationBatch:
    return DeclarationBatch(turn.state.game, turn.state.turn, tuple(
        DeclarationOrder(order.id, order.player, DeclarationAction(order.action.value), order.target)
        for order in turn.orders if order.action in actions))


def record_declarations(turn, result) -> None:
    turn.outcomes.extend(result.outcomes)
    for change in result.changes:
        turn.event("1", PERMISSION_ORDERS[change.permission][change.enabled].value, change.target, change.declarant)


def granted(result, permission) -> tuple:
    return tuple(sorted(result.state.pairs(permission)))


def settle_posture(turn, order) -> None:
    """Embuscades annulées (« Z m », « Z ») et flottes en paix ou en guerre."""
    if order.action is Action.SUPPRESS_AMBUSH:
        if order.subject not in turn.worlds:
            raise InvalidTurn("annulation_embuscade_monde_non_possede")
        # Seuls les vaisseaux de l'auteur sont retenus, sur n'importe quel monde (NBL-D437).
        turn.ambush_bans[order.subject] = turn.ambush_bans.get(order.subject, frozenset()) | {order.player}
        turn.outcome(order)
        turn.event("1", "annulation_embuscade", order.subject, order.player)
    elif order.action is Action.SUPPRESS_AMBUSHES:
        turn.truces.add(order.player)
        turn.outcome(order)
        turn.event("1", "annulation_embuscades", order.player, order.player)
    elif order.action in POSTURES:
        fleet = turn.fleets.get(order.subject)
        if fleet is None or fleet.owner != order.player:
            raise InvalidTurn("posture_flotte_non_possedee")
        turn.fleets[fleet.id] = replace(fleet, peaceful=POSTURES[order.action])
        turn.outcome(order)
        turn.event("1", order.action.value, fleet.id, order.player)


def open_blockades(turn) -> None:
    """Le blocage des industries se lit à l'ouverture, avant les déclarations du tour.

    Le programme d'origine fixe les industries libres à la fin du tour précédent : ce sont celles que montre le compte
    rendu (NBL-D478).
    """
    state = turn.state
    turn.blockades = BlockadeWindow({world.id: world for world in state.worlds},
                                    {fleet.id: fleet for fleet in state.fleets}, state.alliance_grants or ())
    for ident, capacity in turn.blockades.budgets.items():
        if capacity.blocked and turn.worlds[ident].owner is not None:
            turn.event("1", "blocage_industriel", ident, turn.worlds[ident].owner, amount=capacity.blocked)
