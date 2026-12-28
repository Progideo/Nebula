"""Contrôle des ordres au poids 1 : l'auteur possède-t-il ce qu'il emploie, la cible est-elle à portée ?

Le dépôt a déjà refusé ces ordres. Ce contrôle protège le moteur ; un ordre qui échoue ici est rendu sans effet par
`fallback`. `CHECKS` donne le contrôle de chaque action ; les actions absentes de la table se décident plus tard dans le
tour, à leur propre poids.
"""

from collections import Counter, defaultdict

from ..errors import InvalidTurn, UnsupportedScenario
from ..order_checks import production_claims, weight_one_budget
from ..order_fit import fit_orders
from ..order_shape import _label, _natural, plunder_conflicts, world_gift_conflicts
from ..orders import (
    ALL_RESEARCH_ACTIONS, BATTERY_FIRES, BATTERY_FLEET_FIRES, BUILD_ACTIONS, CARGO_ACTIONS, COMBAT_ACTIONS,
    EMIGRATIONS, FLEET_BUILD_TYPES, INDUSTRY_ACTIONS, POPULATION_CARGO_ACTIONS, PROTECTION_FIRES, ROBOT_ACTIONS,
    ROBOT_TRANSFORMS, VESSEL_TRANSFERS, WORLD_FIRE_ACTIONS, WORLD_PROBES, Action, Order,
)
from ..route_turn import connected_path


def control_orders(turn) -> None:
    """Réduit ou annule les ordres qui dépassent les moyens (NBL-D443), puis contrôle ceux qui restent."""
    # Les morts de la surpopulation ne réduisent pas les industries libres du tour (NBL-D478).
    budgets = {world.id: weight_one_budget(world, turn.blockades.budgets.get(world.id)) for world in turn.state.worlds}
    turn.orders, unfit = fit_orders(turn.orders, turn.worlds, turn.fleets, turn.players, turn.converts,
                                    turn.robotized, budgets, turn.positions)
    for order in turn.batch.orders:
        if order.id in unfit:
            turn.outcome(order, unfit[order.id])
    for conflicts, code in ((plunder_conflicts(turn.orders), "pillages_multiples_meme_monde"),
                            (world_gift_conflicts(turn.orders), "cadeaux_monde_multiples")):
        if conflicts:
            raise InvalidTurn(code, conflicts)
    turn.budgets = budgets
    for order in turn.orders:
        if order.action in CHECKS:
            CHECKS[order.action](turn, order)
    check_probes(turn)
    check_bomb_builders(turn)
    check_robot_senders(turn)
    check_robots_used(turn)
    check_budgets(turn, budgets)
    for order in turn.orders:
        if order.action in EMIGRATIONS or order.action is Action.EMIGRATE_ROBOTS:
            turn.expenses[order.subject] = turn.expenses.get(order.subject, 0) + order.amount


def owned_world(turn, order, code):
    world = turn.worlds.get(order.subject)
    if world is None or world.owner != order.player:
        raise InvalidTurn(code)
    return world


def owned_fleet(turn, order, code):
    fleet = turn.fleets.get(order.subject)
    if fleet is None or fleet.owner != order.player:
        raise InvalidTurn(code)
    return fleet


def require_class(turn, order, role, code) -> None:
    if turn.players[order.player].role != role:
        raise InvalidTurn(code)


def bare(order) -> None:
    """Refuse une cible ou une quantité sur un ordre qui n'en prend pas."""
    if type(order) is not Order or order.target is not None or order.amount is not None:
        raise InvalidTurn("ordre_mal_forme")


def check_gift_of_fleet(turn, order) -> None:
    if not _label(order.target) or order.amount is not None:
        raise InvalidTurn("ordre_de_cadeau_invalide")


def check_name(turn, order) -> None:
    if order.subject not in turn.worlds:
        raise InvalidTurn("monde_a_nommer_indisponible")


def check_plunder(turn, order) -> None:
    if order.subject not in turn.worlds or turn.worlds[order.subject].kind != "ordinaire":
        raise InvalidTurn("monde_a_piller_indisponible")


def check_fleet_probe(turn, order) -> None:
    fleet = owned_fleet(turn, order, "sondage_flotte_ou_liaison_invalide")
    if order.target not in turn.worlds[fleet.world].links:
        raise InvalidTurn("sondage_flotte_ou_liaison_invalide")


def check_world_probe(turn, order) -> None:
    if order.target not in owned_world(turn, order, "sondage_monde_ou_liaison_invalide").links:
        raise InvalidTurn("sondage_monde_ou_liaison_invalide")


def check_fleet_in_orbit(turn, order) -> None:
    """Un monde construit pour toute flotte en orbite, même celle d'un autre joueur ou du neutre (NBL-D384)."""
    fleet = turn.fleets.get(order.target)
    if fleet is None or fleet.world != order.subject:
        raise InvalidTurn("construction_source_ou_flotte_invalide")


def check_construction(turn, order) -> None:
    owned_world(turn, order, "construction_source_ou_flotte_invalide")
    if order.action in FLEET_BUILD_TYPES:
        check_fleet_in_orbit(turn, order)


def check_research(turn, order) -> None:
    owned_world(turn, order, "recherche_monde_non_possede")


def check_spying(turn, order) -> None:
    owned_world(turn, order, "espionnage_monde_non_possede")


def check_population_cap(turn, order) -> None:
    owned_world(turn, order, "agrandissement_monde_non_possede")


def check_industry(turn, order) -> None:
    """La possession se lit aux poids 6 et 7 : l'auteur a pu prendre le monde au poids 5 (NBL-D507)."""
    if order.subject not in turn.worlds:
        raise InvalidTurn("industrie_monde_indisponible")
    if turn.worlds[order.subject].owner != order.player:
        turn.late_industries.add(order.id)


def check_robots_at_home(turn, order) -> None:
    """Construire des robots est permis sur un monde humain, qu'ils attaqueront (NBL-D389) ; les transformer, non."""
    world = owned_world(turn, order, "robots_monde_non_possede")
    require_class(turn, order, "robotron", "robots_reserves_au_robotron")
    if order.action is Action.BUILD_ROBOTS:
        return
    if world.id not in turn.opening_robots:
        raise InvalidTurn("robots_monde_humain")
    if order.amount % ROBOT_TRANSFORMS[order.action][1]:
        raise InvalidTurn("robots_quantite_non_multiple")
    if order.action is Action.ROBOTS_TO_VC:
        check_fleet_in_orbit(turn, order)


def check_emigration(turn, order) -> None:
    if order.target not in owned_world(turn, order, "emigration_source_ou_liaison_invalide").links:
        raise InvalidTurn("emigration_source_ou_liaison_invalide")


def check_human_emigration(turn, order) -> None:
    """Un monde robotisé n'a que des robots, qui émigrent par leur propre ordre (NBL-D90)."""
    check_emigration(turn, order)
    if order.subject in turn.robotized:
        raise InvalidTurn("emigration_non_convertis_monde_robotise")


def check_robot_emigration(turn, order) -> None:
    check_emigration(turn, order)
    if order.subject not in turn.opening_robots:
        raise InvalidTurn("emigration_robots_monde_humain")
    if turn.worlds[order.target].kind == "trou_noir":
        raise UnsupportedScenario("emigration_trou_noir_hors_tranche")


def check_transfer(turn, order) -> None:
    """Toute flotte en orbite peut recevoir des vaisseaux, quel que soit leur type (NBL-D449)."""
    rule, code = VESSEL_TRANSFERS[order.action], "transfert_vaisseaux_ou_orbite_invalide"
    if rule.merchant_only:
        require_class(turn, order, "marchand", "transformation_vt_non_autorisee")
    if rule.source_world:
        source = turn.worlds.get(order.subject)
        if source is None or source.kind != "ordinaire":
            raise InvalidTurn(code)
        orbit = source.id
    else:
        orbit = owned_fleet(turn, order, code).world
    if not rule.destination_world and not rule.same_fleet:
        receiver = turn.fleets.get(order.target)
        if (receiver is None or receiver.world != orbit
                or not rule.source_world and receiver.id == order.subject):
            raise InvalidTurn(code)


def check_meva(turn, order) -> None:
    fleet = owned_fleet(turn, order, "flotte_non_possedee")
    require_class(turn, order, "explorateur", "meva_reservee_a_l_explorateur")
    if turn.worlds[fleet.world].kind != "ordinaire":
        raise InvalidTurn("meva_monde_invalide")


def check_robot_attack(turn, order) -> None:
    """Un VC se transforme en deux robots : la quantité demandée est paire (NBL-D85)."""
    if type(order) is not Order or order.target is not None or not _natural(order.amount) or not order.amount:
        raise InvalidTurn("ordre_mal_forme")
    owned_fleet(turn, order, "attaque_robots_flotte_invalide")
    require_class(turn, order, "robotron", "attaque_robots_reservee_au_robotron")
    if order.amount % 2:
        raise InvalidTurn("robots_quantite_non_multiple")


def check_bomb(turn, order) -> None:
    """Une bombe construite au poids 15 ne se largue qu'à un tour suivant (R02 § VIII.1 p. 47)."""
    bare(order)
    fleet = owned_fleet(turn, order, "bombe_flotte_invalide")
    if order.action is Action.DROP_BOMB and fleet.id not in turn.bomb_carriers:
        raise InvalidTurn("bombe_absente")


def check_world_fire(turn, order) -> None:
    """La possession du monde visé se lit au poids 14 (NBL-D148)."""
    bare(order)
    fleet = owned_fleet(turn, order, "tir_monde_ou_orbite_invalide")
    if turn.worlds[fleet.world].kind != "ordinaire":
        raise UnsupportedScenario("tir_monde_mine_hors_tranche")


def check_battery_fire(turn, order) -> None:
    """La possession du monde et le nombre de VI ou de VP se lisent au poids 14 (NBL-D359)."""
    world, target = turn.worlds.get(order.subject), turn.fleets.get(order.target)
    if world is None or world.kind != "ordinaire" or order.action in BATTERY_FLEET_FIRES and (
            target is None or target.world != world.id or target.owner == order.player):
        raise InvalidTurn("tir_protections_du_monde_invalide")


def check_protection_fire(turn, order) -> None:
    fleet = owned_fleet(turn, order, "tir_protections_ou_orbite_invalide")
    if turn.worlds[fleet.world].kind != "ordinaire":
        raise InvalidTurn("tir_protections_ou_orbite_invalide")


def check_fleet_fire(turn, order) -> None:
    if not _label(order.target) or order.amount is not None:
        raise InvalidTurn("ordre_mal_forme")
    attacker, target = owned_fleet(turn, order, "tir_flottes_ou_orbite_invalide"), turn.fleets.get(order.target)
    if target is None or target.owner == attacker.owner or target.world != attacker.world:
        raise InvalidTurn("tir_flottes_ou_orbite_invalide")


def check_cargo(turn, order) -> None:
    owned_fleet(turn, order, "logistique_flotte_non_possedee")


def check_route(turn, order) -> None:
    fleet = owned_fleet(turn, order, "flotte_non_possedee")
    if not connected_path(fleet.world, order.path, {world.id: world.links for world in turn.worlds.values()}):
        raise InvalidTurn("trajet_liaison_invalide")


def check_move(turn, order) -> None:
    fleet = owned_fleet(turn, order, "flotte_non_possedee")
    if order.target not in turn.worlds[fleet.world].links:
        raise UnsupportedScenario("deplacement_hors_saut_direct")
    if turn.players[order.player].dep < 1:
        raise InvalidTurn("dep_insuffisant")


CHECKS = {
    Action.GIFT_FLEET: check_gift_of_fleet,
    Action.NAME_WORLD: check_name,
    Action.PLUNDER_WORLD: check_plunder,
    Action.PROBE_VC: check_fleet_probe,
    Action.SPY: check_spying,
    Action.RAISE_POPULATION_CAP: check_population_cap,
    Action.EMIGRATE_ROBOTS: check_robot_emigration,
    Action.MEVA: check_meva,
    Action.ROBOT_ATTACK: check_robot_attack,
    Action.DROP_BOMB: check_bomb,
    Action.BUILD_BOMB: check_bomb,
    Action.ROUTE: check_route,
    Action.MOVE: check_move,
    **dict.fromkeys(WORLD_PROBES, check_world_probe),
    **dict.fromkeys(BUILD_ACTIONS, check_construction),
    **dict.fromkeys(ALL_RESEARCH_ACTIONS, check_research),
    **dict.fromkeys(INDUSTRY_ACTIONS, check_industry),
    **dict.fromkeys(ROBOT_ACTIONS, check_robots_at_home),
    **dict.fromkeys(EMIGRATIONS, check_human_emigration),
    **dict.fromkeys(VESSEL_TRANSFERS, check_transfer),
    **dict.fromkeys(WORLD_FIRE_ACTIONS, check_world_fire),
    **dict.fromkeys(BATTERY_FIRES, check_battery_fire),
    **dict.fromkeys(PROTECTION_FIRES, check_protection_fire),
    **dict.fromkeys(COMBAT_ACTIONS, check_fleet_fire),
    **dict.fromkeys(CARGO_ACTIONS | POPULATION_CARGO_ACTIONS, check_cargo),
}


def check_probes(turn) -> None:
    """Chaque sondage consomme un vaisseau."""
    probes = Counter()
    for order in turn.orders:
        if order.action is Action.PROBE_VC:
            probes[order.subject, "vc"] += 1
        elif order.action in WORLD_PROBES:
            probes[order.subject, WORLD_PROBES[order.action]] += 1
    for (ident, ship), required in probes.items():
        if required > getattr((turn.fleets if ship == "vc" else turn.worlds)[ident], ship):
            raise InvalidTurn(f"{ship}_de_sondage_insuffisants")


def check_bomb_builders(turn) -> None:
    """Une flotte porte une bombe au plus : elle peut en construire une autre si elle largue la sienne (NBL-D96)."""
    builders = Counter(order.subject for order in turn.orders if order.action is Action.BUILD_BOMB)
    droppers = {order.subject for order in turn.orders if order.action is Action.DROP_BOMB}
    if any(count > 1 for count in builders.values()):
        raise InvalidTurn("constructions_de_bombe_multiples")
    if set(builders) & turn.bomb_carriers - droppers:
        raise InvalidTurn("bombe_deja_transportee")


def check_robot_senders(turn) -> None:
    """Un joueur n'envoie pas à la fois des robots et des humains sur le même monde (NBL-D204)."""
    robots, humans = defaultdict(set), defaultdict(set)
    for order in turn.orders:
        if order.action is Action.EMIGRATE_ROBOTS:
            robots[order.target].add(order.player)
        elif order.action in EMIGRATIONS:
            humans[order.target].add(order.player)
    for ident, senders in sorted(robots.items()):
        if senders & humans[ident]:
            raise UnsupportedScenario("emigrations_robots_concurrentes_hors_tranche"
                                      if len(senders | humans[ident]) > 1
                                      else "emigration_robots_et_populations_hors_tranche")


def check_robots_used(turn) -> None:
    """Les robots transformés au poids 3 et ceux qui émigrent doivent tous être présents à l'ouverture.

    Ceux construits ce tour n'arrivent qu'au poids 5 : un lot qui compte sur eux lève ici.
    """
    used = Counter()
    for order in turn.orders:
        if order.action is Action.EMIGRATE_ROBOTS or (order.action in ROBOT_TRANSFORMS
                                                      and order.action is not Action.ROBOTS_TO_INDUSTRY):
            used[order.subject] += order.amount
    if any(count > turn.worlds[ident].population for ident, count in used.items()):
        raise InvalidTurn("robots_insuffisants")


def check_budgets(turn, budgets) -> None:
    """Garde interne : `fit_orders` a déjà ramené chaque ordre au budget de son monde."""
    present = [order for order in turn.orders if order.id not in turn.late_industries]
    for ident, claims in production_claims(present, turn.worlds, turn.players).items():
        if sum(cost for _, cost in claims) > budgets[ident]:
            raise InvalidTurn("budget_de_production_insuffisant")
