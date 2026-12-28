"""Sondages, constructions, recherche et industries (poids 2 à 7), puis mises en valeur (poids 12)."""

from collections import Counter, defaultdict
from dataclasses import replace

from ..errors import InvalidTurn, UnsupportedScenario
from ..industry_turn import industry_cost
from ..meva import MevaSacrifice, settle_meva_from_exploration_count
from ..orders import (
    ALL_RESEARCH_ACTIONS, BUILD_ACTIONS, FLEET_BUILD_TYPES, HIDDEN_BUDGET_REFUSAL, ROBOT_TRANSFORMS, WORLD_BUILD_TYPES,
    WORLD_PROBES, Action,
)
from ..population import plan_capacity
from ..research import ResearchOutsideSlice
from ..research_turn import advance_research
from .cargo import trim_cargo
from .mines import follow_mines

MAX_MEVA_PER_WORLD = 8


def probes(turn) -> None:
    """Poids 2 : un sondage coûte un vaisseau, avant les constructions."""
    for order in turn.orders:
        if order.action is Action.PROBE_VC:
            stock, field = turn.fleets, "vc"
        elif order.action in WORLD_PROBES:
            stock, field = turn.worlds, WORLD_PROBES[order.action]
        else:
            continue
        holder = stock[order.subject]
        stock[holder.id] = replace(holder, **{field: getattr(holder, field) - 1})
        turn.outcome(order)
        turn.event("2", f"sondage_{field}", holder.id, order.player, order.target, 1)


def constructions(turn) -> None:
    """Poids 3 : chaque unité construite, cherchée ou espionnée coûte 1 MP et occupe un habitant."""
    try:
        turn.players.update(advance_research(
            turn.players, ((order.player, ALL_RESEARCH_ACTIONS[order.action], order.amount)
                           for order in turn.orders if order.action in ALL_RESEARCH_ACTIONS)))
    except ResearchOutsideSlice as error:
        raise UnsupportedScenario(str(error)) from error
    if any(order.action is Action.ROUTE and len(order.path) > turn.players[order.player].dep for order in turn.orders):
        raise InvalidTurn("dep_insuffisant")
    for order in turn.orders:
        if order.action in BUILD_ACTIONS or order.action in ALL_RESEARCH_ACTIONS or order.action is Action.SPY:
            build(turn, order)
    for order in turn.orders:
        if order.action is Action.BUILD_ROBOTS:
            build_robots(turn, order)
        elif order.action in ROBOT_TRANSFORMS and order.action is not Action.ROBOTS_TO_INDUSTRY:
            transform_robots(turn, order)
    neutralize_transformed_worlds(turn)


def build(turn, order) -> None:
    pay(turn, order.subject, order.amount)
    if order.action in FLEET_BUILD_TYPES:
        field = FLEET_BUILD_TYPES[order.action]
        fleet = turn.fleets[order.target]
        turn.fleets[fleet.id] = replace(fleet, **{field: getattr(fleet, field) + order.amount})
        kind = f"construction_{field}"
    elif order.action in ALL_RESEARCH_ACTIONS:
        kind = f"recherche_{ALL_RESEARCH_ACTIONS[order.action].value.lower()}"
    elif order.action is Action.SPY:
        kind = "espionnage"
    else:
        field = WORLD_BUILD_TYPES[order.action]
        world = turn.worlds[order.subject]
        turn.worlds[world.id] = replace(world, **{field: getattr(world, field) + order.amount})
        kind = f"construction_{field}"
    turn.outcome(order)
    turn.event("3", kind, order.subject, order.player, order.target, order.amount)


def pay(turn, ident, amount) -> None:
    """Dépense des MP d'un monde ; autant d'habitants y ont travaillé et n'extrairont pas ce tour."""
    world = turn.worlds[ident]
    turn.worlds[ident] = replace(world, mp=world.mp - amount)
    turn.construction_workers[ident] += amount


def build_robots(turn, order) -> None:
    """Les robots construits n'arrivent sur leur monde qu'au poids 5, comme des émigrés (R02 § VIII.1 p. 46)."""
    pay(turn, order.subject, order.amount)
    turn.built_robots[order.subject] += order.amount
    turn.robot_builders[order.subject] = order.player
    turn.outcome(order)
    turn.event("3", order.action.value, order.subject, order.player, order.target, order.amount)


def transform_robots(turn, order) -> None:
    """Deux robots donnent un VC, un VI ou un VP (R02 § VI.5.1 p. 32)."""
    field, divisor = ROBOT_TRANSFORMS[order.action]
    made = order.amount // divisor
    world = turn.worlds[order.subject]
    world = replace(world, population=world.population - order.amount)
    if order.action is Action.ROBOTS_TO_VC:
        fleet = turn.fleets[order.target]
        turn.fleets[fleet.id] = replace(fleet, vc=fleet.vc + made)
    else:
        world = replace(world, **{field: getattr(world, field) + made})
    turn.worlds[world.id] = world
    turn.transformed[world.id] += order.amount
    turn.outcome(order)
    turn.event("3", order.action.value, order.subject, order.player, order.target, order.amount)


def neutralize_transformed_worlds(turn) -> None:
    """Un monde dont tous les robots se transforment est neutre aussitôt : qui le repeuple le prend (NBL-D486)."""
    for ident in sorted(turn.robotized):
        world = turn.worlds[ident]
        if not world.population and not turn.built_robots[ident]:
            turn.event("3", "monde_vide_apres_transformation", ident, world.owner)
            turn.worlds[ident] = replace(world, owner=None)
            turn.robotized.discard(ident)


def raise_caps(turn) -> None:
    """Poids 4 : augmentation de la limite de population."""
    for order in turn.orders:
        if order.action is not Action.RAISE_POPULATION_CAP:
            continue
        plan = plan_capacity(turn.worlds[order.subject].cap, order.amount)
        pay(turn, order.subject, plan.production_units)
        turn.worlds[order.subject] = replace(turn.worlds[order.subject], cap=plan.new_cap)
        turn.outcome(order)
        turn.event("4", order.action.value, order.subject, order.player, amount=order.amount)


def build_industries(turn) -> None:
    """Poids 6 : industries construites avec des MP, puis avec des robots."""
    for order, cost in payable_industries(turn, Action.BUILD_INDUSTRY):
        pay(turn, order.subject, cost)
        add_industries(turn, order, order.amount)
    owners = turn.owners()
    for order in turn.orders:
        if order.action is Action.ROBOTS_TO_INDUSTRY:
            robots_to_industry(turn, order)
    follow_mines(turn, owners)


def convert_ships_to_industries(turn) -> None:
    """Poids 7 : des VI deviennent des industries."""
    costs = payable_industries(turn, Action.CONVERT_VI_TO_INDUSTRY)
    required = Counter()
    for order, cost in costs:
        required[order.subject] += cost
    if any(turn.worlds[ident].vi < total for ident, total in required.items()):
        raise InvalidTurn("vi_de_conversion_insuffisants")
    for order, cost in costs:
        world = turn.worlds[order.subject]
        turn.worlds[world.id] = replace(world, vi=world.vi - cost)
        add_industries(turn, order, order.amount)


def payable_industries(turn, action) -> list:
    """Ordres et leur coût. Un monde pris ou vidé au poids 5 n'est plus à l'auteur (NBL-D351)."""
    payable, left = [], {}
    for order in turn.orders:
        if order.action is not action:
            continue
        if turn.worlds[order.subject].owner != order.player:
            turn.outcome(order, "possession_requise")
            continue
        unit = industry_cost(turn.players[order.player].role, 1, conversion=action is Action.CONVERT_VI_TO_INDUSTRY)
        if order.id in turn.late_industries:
            stock = left.setdefault(order.subject, stock_of_taken_world(turn, order.subject, action))
            order = replace(order, amount=min(order.amount, stock // unit))
            left[order.subject] -= order.amount * unit
            if not order.amount:
                converting = action is Action.CONVERT_VI_TO_INDUSTRY
                turn.outcome(order, "vi_insuffisants" if converting else HIDDEN_BUDGET_REFUSAL)
                continue
        payable.append((order, order.amount * unit))
    return payable


def stock_of_taken_world(turn, ident, action) -> int:
    """VI, ou UP que personne n'a dépensées, d'un monde que l'auteur vient de prendre (NBL-D507)."""
    if action is Action.CONVERT_VI_TO_INDUSTRY:
        return turn.worlds[ident].vi
    return max(0, turn.budgets[ident] - turn.construction_workers[ident] - turn.expenses.get(ident, 0))


def add_industries(turn, order, count) -> None:
    world = turn.worlds[order.subject]
    turn.worlds[world.id] = replace(world, industries=world.industries + count)
    turn.outcome(order)
    turn.event("7" if order.action is Action.CONVERT_VI_TO_INDUSTRY else "6", order.action.value, world.id,
               order.player, amount=order.amount)


def robots_to_industry(turn, order) -> None:
    """Douze robots donnent une industrie. Des combats du poids 5 ont pu en détruire ou donner le monde à un autre.

    L'ordre transforme alors les robots qui restent, par douzaines entières (NBL-D443).
    """
    world = turn.worlds[order.subject]
    if world.id not in turn.robotized:
        turn.outcome(order, "robots_insuffisants_au_poids_6")
        return
    order = replace(order, amount=min(order.amount, world.population // 12 * 12))
    if not order.amount:
        turn.outcome(order, "robots_insuffisants_au_poids_6")
        return
    if world.owner != order.player:
        turn.outcome(order, "possession_requise")
        return
    turn.worlds[world.id] = replace(world, population=world.population - order.amount)
    add_industries(turn, order, order.amount // 12)
    if not turn.worlds[world.id].population:
        turn.worlds[world.id] = replace(turn.worlds[world.id], owner=None)
        turn.robotized.discard(world.id)
        turn.event("6", "monde_vide_apres_transformation", world.id, order.player)


def develop_worlds(turn) -> None:
    """Poids 12 : mises en valeur (MEVA). Des VC sacrifiés améliorent pour toujours le monde d'orbite.

    R02 § VI.6.2 : chaque VC tire au sort entre la population (plafond +5, croissance +2,5 %) et la mine (trois tours
    d'avance). Le registre passe à `settle_explorers` en fin de tour, avec les points de chaque Explorateur.
    """
    by_fleet = defaultdict(list)
    for order in turn.orders:
        if order.action is Action.MEVA:
            by_fleet[order.subject].append(order)
    refusals, sacrifices = {}, defaultdict(list)
    for ident in sorted(by_fleet):
        sacrifice_ships(turn, ident, by_fleet[ident], refusals, sacrifices)
    for order in turn.orders:
        if order.action is Action.MEVA:
            turn.outcome(order, refusals.get(order.id))
    ledger = turn.exploration
    mining = {ident: (owner, advance) for ident, owner, advance in ledger.mining}
    counts, growth = dict(ledger.counts), dict(ledger.growth)
    for ident in sorted(sacrifices):
        counted = settle_meva_from_exploration_count(
            turn.state.game, turn.state.turn, ident, counts[ident], tuple(sacrifices[ident]), turn.draw)
        award = counted.award
        counts[ident] = counted.count_after_meva
        turn.meva_points.update(dict(award.points))
        world = turn.worlds[ident]
        if award.mining:
            # L'avance vaut quel que soit le propriétaire, même neutre ; la mise au point la règle (NBL-D390).
            _, advance = mining.get(ident, (world.owner, 0))
            mining[ident] = (world.owner, advance + 3 * award.mining)
        if award.population:
            turn.worlds[ident] = replace(world, cap=world.cap + 5 * award.population)
            growth[ident] = growth.get(ident, 0) + award.population
        turn.event("12", "mise_en_valeur", ident, amount=award.population + award.mining)
    turn.exploration = replace(
        ledger, counts=tuple(sorted(counts.items())), growth=tuple(sorted(growth.items())),
        mining=tuple((ident, owner, advance) for ident, (owner, advance) in sorted(mining.items())))


def sacrifice_ships(turn, ident, orders, refusals, sacrifices) -> None:
    """VC sacrifiés par une flotte, dans l'ordre de saisie de ses MEVA (NBL-D40).

    Un ordre trop grand prend les VC et les places qui restent (NBL-D451). Remplit `refusals` et `sacrifices`.
    """
    fleet = turn.fleets[ident]
    places = max(0, MAX_MEVA_PER_WORLD - dict(turn.state.exploration.counts)[fleet.world])
    spent = 0
    for order in sorted(orders, key=lambda order: turn.positions[order.id]):
        amount = min(order.amount, places, fleet.vc - spent)
        if amount:
            spent += amount
            sacrifices[fleet.world].append(MevaSacrifice(order.player, ident, order.target, amount))
        else:
            refusals[order.id] = "vc_meva_insuffisants_au_poids_12" if places else "monde_deja_mis_en_valeur"
    if spent:
        turn.fleets[ident] = replace(fleet, vc=fleet.vc - spent)
        turn.event("12", "sacrifice_meva", ident, fleet.owner, fleet.world, amount=spent)
        trim_cargo(turn, "12", ident, "meva")
