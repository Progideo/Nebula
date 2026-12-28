"""Cargaisons des flottes : MP, trésors, transferts de vaisseaux, populations et robots (poids 5, 8 et 10 à 13)."""

from dataclasses import replace

from ..combat_turn import split_mixed_loss
from ..logistics_turn import ownership_cargo_overflow, plan_mp
from ..order_checks import plan_treasure_loads
from ..orders import VESSEL_TRANSFERS, Action
from ..population import MAX_ARRIVAL_EXCESS
from ..vessel_transfers import plan_vessel_transfers
from .faith import faiths_present, store_faiths


def unload_mp(turn) -> None:
    """Poids 8. Les mondes d'après la livraison servent aux points du Marchand."""
    orders = tuple(order for order in turn.orders if order.action is Action.UNLOAD_MP)
    for entry in plan_mp(orders, turn.worlds, turn.fleets, turn.players, loading=False):
        turn.outcome(entry.order, entry.refusal)
        if entry.refusal is None:
            move_mp(turn, "8", "dechargement_mp", entry, -entry.amount)
    turn.trade_markets = turn.worlds.copy()


def load_mp(turn) -> None:
    """Poids 13. Quand les MP manquent, un tirage par MP les répartit entre les flottes."""
    orders = tuple(order for order in turn.orders if order.action is Action.LOAD_MP)
    planned = plan_mp(
        orders, turn.worlds, turn.fleets, turn.players, loading=True, loading_grants=frozenset(turn.mp_loaders),
        occupied=turn.people_aboard(),
        one_by_one=lambda world, rank, bound: turn.draw(turn.key("13", "chargement_mp", world, rank), bound))
    for entry in planned:
        turn.outcome(entry.order, entry.refusal, loaded_mp=entry.amount)
        if entry.refusal is None:
            move_mp(turn, "13", "chargement_mp", entry, entry.amount)


def move_mp(turn, phase, kind, entry, loaded) -> None:
    fleet, world = turn.fleets[entry.order.subject], turn.worlds[entry.world]
    turn.fleets[fleet.id] = replace(fleet, cargo_mp=fleet.cargo_mp + loaded)
    turn.worlds[world.id] = replace(world, mp=world.mp - loaded)
    turn.event(phase, kind, fleet.id, entry.order.player, world.id, entry.amount)


def unload_treasures(turn) -> None:
    """Poids 10."""
    place_treasures(turn, turn.treasure_unloads)
    for order, piece in turn.treasure_unloads:
        turn.outcome(order)
        turn.event("10", "dechargement_tresor", piece.id, order.player, piece.holder)


def load_treasures(turn) -> None:
    """Poids 12. Certains transferts ne sont permis qu'aux Antiquaires (NBL-D358)."""
    roles = {player.id: player.role for player in turn.players.values()}
    loads = plan_treasure_loads(turn.treasures, turn.worlds, turn.fleets, turn.orders, roles, turn.positions)
    # Le même plan sans les classes dit quels refus ne tiennent qu'à la classe de l'auteur.
    possible = {order.id for order, piece in plan_treasure_loads(turn.treasures, turn.worlds, turn.fleets, turn.orders)
                if piece is not None}
    place_treasures(turn, [(order, piece) for order, piece in loads if piece is not None])
    for order, piece in loads:
        if piece is None:
            turn.outcome(order, "transfert_reserve_aux_antiquaires" if order.id in possible
                         else "tresor_a_charger_indisponible")
        else:
            turn.outcome(order)
            turn.event("12", "chargement_tresor", piece.id, order.player, piece.holder)


def place_treasures(turn, moves) -> None:
    if moves:
        moved = {piece.id: piece for _, piece in moves}
        turn.treasures = tuple(moved.get(piece.id, piece) for piece in turn.treasures)


def transfer_ships(turn) -> None:
    """Poids 11 : transferts de vaisseaux, tous simultanés. Un vaisseau reçu ne peut pas repartir ce tour."""
    turn.worlds, turn.fleets, attempts = plan_vessel_transfers(turn.orders, VESSEL_TRANSFERS, turn.worlds, turn.fleets)
    # C'est aussi ici que se perd l'excédent d'une flotte qui a sondé : elle a pu décharger avant (NBL-D488).
    causes = {order.subject: "sondage" for order in turn.orders if order.action is Action.PROBE_VC}
    for attempt in attempts:
        order, rule = attempt.order, VESSEL_TRANSFERS[attempt.order.action]
        turn.outcome(order, attempt.reason)
        if attempt.reason is None:
            target = None if rule.source_world and rule.destination_world else attempt.destination
            turn.event("11", rule.event, order.subject, order.player, target, attempt.amount)
            if not rule.source_world:
                causes[order.subject] = "transfert"
    for ident, cause in sorted(causes.items()):
        trim_cargo(turn, "11", ident, cause)


def trim_cargo(turn, phase, ident, cause="transformation") -> None:
    """Perd au prorata ce qui ne tient plus dans une flotte dont des vaisseaux sont partis (NBL-D350, NBL-D464)."""
    fleet, car = turn.fleets[ident], turn.players[turn.fleets[ident].owner].car
    aboard = sum(cargo.get(fleet.id, 0) for cargo in turn.living)
    lost = ownership_cargo_overflow(fleet, car, aboard, shared=True)
    room = fleet.vc + fleet.vt * car - (fleet.cargo_mp - lost)
    for kind, amount in zip(("n", "c", "r"), shed_people(turn, fleet, room)):
        if amount:
            turn.event(phase, f"perte_{kind}_{cause}", fleet.id, fleet.owner, amount=amount)
    if lost:
        turn.fleets[fleet.id] = replace(fleet, cargo_mp=fleet.cargo_mp - lost)
        turn.event(phase, f"perte_mp_{cause}", fleet.id, fleet.owner, amount=lost)


def shed_people(turn, fleet, room) -> tuple[int, int, int]:
    """Retire au prorata les passagers au-delà de `room` places. Rend les (non-convertis, convertis, robots) perdus."""
    held = tuple(cargo.get(fleet.id, 0) for cargo in turn.living)
    excess = sum(held) - room
    if excess <= 0:
        return 0, 0, 0
    lost = split_mixed_loss(excess, held)
    for cargo, amount in zip(turn.living, lost):
        if amount:
            cargo[fleet.id] -= amount
    return lost


def unloading_refusal(turn, world, player):
    """Motif qui interdit de décharger des êtres vivants sur ce monde, ou `None` (R02 § V.3 p. 24).

    Un monde sans aucune population accepte tout le monde : il sera pris par qui le peuple (NBL-D126).
    """
    if world.owner is None:
        return "dechargement_sur_monde_neutre_peuple" if world.population else None
    if world.owner == player or (world.owner, player) in turn.population_unloaders:
        return None
    return "autorisation_dechargement_populations_requise"


def unload_people(turn, arrivals) -> None:
    """Poids 5 : les êtres déchargés arrivent avec les émigrés (R02 § VIII.1 p. 46).

    Convertis d'abord, puis non-convertis, puis robots : les places d'un monde vont aux premiers servis.
    """
    for order in turn.orders:
        if order.action in (Action.UNLOAD_CONVERTS, Action.UNLOAD_POPULATIONS):
            unload_humans(turn, arrivals, order)
    for order in turn.orders:
        if order.action is Action.UNLOAD_POPULATION:
            unload_humans(turn, arrivals, order)
    for order in turn.orders:
        if order.action is Action.UNLOAD_ROBOTS:
            unload_robots(turn, arrivals, order)


def unload_humans(turn, arrivals, order) -> None:
    """« F_f D (x) N », « C » ou « P » : ce dernier garde la proportion de convertis à bord (NBL-D132)."""
    fleet = turn.fleets[order.subject]
    world = turn.worlds[fleet.world]
    denied = unloading_refusal(turn, world, order.player)
    if denied is not None:
        turn.outcome(order, denied)
        return
    nonconverted, converted = turn.population_cargo.get(fleet.id, 0), turn.convert_cargo.get(fleet.id, 0)
    offered = (0 if order.action is Action.UNLOAD_CONVERTS else nonconverted,
               0 if order.action is Action.UNLOAD_POPULATION else converted)
    amount = sum(offered) if order.amount is None else min(order.amount, sum(offered))
    if not amount:
        turn.outcome(order, "aucun_converti_a_decharger" if order.action is Action.UNLOAD_CONVERTS
                     else "aucune_population_a_decharger")
        return
    amount = min(amount, landing_room(turn, arrivals, world))
    if not amount:
        turn.outcome(order, "monde_surpeuple")
        return
    out_c = amount * offered[1] // sum(offered)
    out_n = amount - out_c
    turn.population_cargo[fleet.id] = nonconverted - out_n
    turn.convert_cargo[fleet.id] = converted - out_c
    arrivals.humans[world.id][order.player] += amount
    turn.outcome(order)
    if out_n:
        turn.event("5", "dechargement_populations", fleet.id, order.player, world.id, out_n)
    if out_c:
        arrivals.converts[world.id][order.player] += out_c
        turn.event("5", "dechargement_convertis", fleet.id, order.player, world.id, out_c)


def landing_room(turn, arrivals, world) -> int:
    """Places pour des humains déchargés : jusqu'au plafond + 10 (NBL-D446). Les robots n'en prennent pas."""
    present = 0 if world.id in turn.robotized else world.population
    return max(0, world.cap + MAX_ARRIVAL_EXCESS - present - sum(arrivals.humans.get(world.id, {}).values()))


def unload_robots(turn, arrivals, order) -> None:
    """« F_f D (x) R » : sur un monde humain, ils attaqueront ses habitants (NBL-D138)."""
    fleet = turn.fleets[order.subject]
    world = turn.worlds[fleet.world]
    denied = unloading_refusal(turn, world, order.player)
    if denied is not None:
        turn.outcome(order, denied)
        return
    aboard = turn.robot_cargo.get(fleet.id, 0)
    amount = aboard if order.amount is None else min(order.amount, aboard)
    if not amount:
        turn.outcome(order, "aucun_robot_a_decharger")
        return
    turn.robot_cargo[fleet.id] = aboard - amount
    arrivals.add_robots(world.id, order.player, amount)
    arrivals.robot_landings.add(world.id)
    turn.outcome(order)
    turn.event("5", "dechargement_robots", fleet.id, order.player, world.id, amount)


def load_people(turn) -> None:
    """Poids 13 : humains puis robots, un ordre après l'autre dans l'ordre de saisie.

    Le premier prend ce qu'il demande, sans partage ; une demande de MP saisie avant garde sa place (NBL-D480).
    """
    orders = sorted(turn.orders, key=lambda order: turn.positions[order.id])
    mp_orders = {order.subject: order for order in orders if order.action is Action.LOAD_MP}
    for order in orders:
        if order.action in (Action.LOAD_POPULATION, Action.LOAD_CONVERTS, Action.LOAD_POPULATIONS):
            load_humans(turn, order, mp_orders.get(order.subject))
    for order in orders:
        if order.action is Action.LOAD_ROBOTS:
            load_robots(turn, order, mp_orders.get(order.subject))


def loading_refusal(turn, world, player):
    """Motif qui interdit de charger les habitants d'un monde, ou `None`."""
    if world.owner == player or (world.owner is not None and (world.owner, player) in turn.population_loaders):
        return None
    return "possession_au_poids_13_requise" if world.owner is None else "autorisation_chargement_populations_requise"


def load_humans(turn, order, mp_order) -> None:
    """« F_f C (x) N », « C » ou « P ». Seul un Missionnaire charge des convertis, et de sa seule Foi (NBL-D132)."""
    fleet = turn.fleets[order.subject]
    world = turn.worlds[fleet.world]
    missionary = turn.players[order.player].role == "missionnaire"
    denied = loading_refusal(turn, world, order.player)
    if denied is None and order.action is Action.LOAD_CONVERTS and not missionary:
        denied = "convertis_reserves_au_missionnaire"
    if denied is None and world.id in turn.robotized:
        denied = "aucun_non_converti_sur_monde_robotise"
    if denied is not None:
        turn.outcome(order, denied)
        return
    present = faiths_present(world.id, turn.converts)
    nonconverted = 0 if order.action is Action.LOAD_CONVERTS else world.population - sum(present.values())
    converted = present[order.player] if missionary and order.action is not Action.LOAD_POPULATION else 0
    request = loadable(turn, order, mp_order, nonconverted + converted)
    if request <= 0:
        turn.outcome(order, "aucun_converti_chargeable" if order.action is Action.LOAD_CONVERTS
                     else "aucune_population_chargeable")
        return
    taken_c = request * converted // (nonconverted + converted)
    taken_n = request - taken_c
    turn.population_cargo[fleet.id] = turn.population_cargo.get(fleet.id, 0) + taken_n
    turn.convert_cargo[fleet.id] = turn.convert_cargo.get(fleet.id, 0) + taken_c
    board(turn, order, fleet, request)
    if taken_n:
        turn.event("13", "chargement_populations", fleet.id, order.player, world.id, taken_n)
    if taken_c:
        present[order.player] -= taken_c
        store_faiths(world.id, present, turn.converts)
        turn.event("13", "chargement_convertis", fleet.id, order.player, world.id, taken_c)


def load_robots(turn, order, mp_order) -> None:
    fleet = turn.fleets[order.subject]
    world = turn.worlds[fleet.world]
    denied = loading_refusal(turn, world, order.player)
    if denied is None and world.id not in turn.robotized:
        denied = "aucun_robot_sur_monde_humain"
    request = 0 if denied else loadable(turn, order, mp_order, world.population)
    if request <= 0:
        turn.outcome(order, denied or "aucun_robot_chargeable")
        return
    turn.robot_cargo[fleet.id] = turn.robot_cargo.get(fleet.id, 0) + request
    board(turn, order, fleet, request)
    turn.event("13", "chargement_robots", fleet.id, order.player, world.id, request)


def loadable(turn, order, mp_order, available) -> int:
    """Êtres que la flotte peut embarquer : ceux du monde, dans la place libre, `order.amount` au plus."""
    fleet = turn.fleets[order.subject]
    world = turn.worlds[fleet.world]
    room = (fleet.vc + fleet.vt * turn.players[order.player].car - fleet.cargo_mp
            - sum(cargo.get(fleet.id, 0) for cargo in turn.living))
    if (mp_order is not None and turn.positions[mp_order.id] < turn.positions[order.id]
            and (world.owner == mp_order.player or (world.owner, mp_order.player) in turn.mp_loaders)):
        room -= max(0, min(room, world.mp, room if mp_order.amount is None else mp_order.amount))
    request = min(room, available)
    return request if order.amount is None else min(request, order.amount)


def board(turn, order, fleet, count) -> None:
    """Un chargement peut vider le monde (NBL-D447) ; il devient alors neutre à la fin du poids 14."""
    world = turn.worlds[fleet.world]
    turn.cargo_owners[fleet.id] = fleet.owner
    turn.worlds[world.id] = replace(world, population=world.population - count)
    turn.outcome(order)
