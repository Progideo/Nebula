"""Contrôle d’un lot d’ordres face à l’état réel, avant de calculer le tour."""

from collections import Counter, defaultdict
from dataclasses import replace
from typing import Optional

from .errors import InvalidTurn, UnsupportedScenario
from .industry_turn import industry_cost
from .logistics_turn import repeated_logistics
from .order_shape import (
    _label, _natural, exclusive_conflicts, order_shape, plunder_conflicts, treasure_unload_conflicts,
    world_gift_conflicts,
)
from .orders import (
    ALL_RESEARCH_ACTIONS, BATTERY_FIRES, BATTERY_FLEET_FIRES, BUILD_ACTIONS, CARGO_ACTIONS, CATALOGUE,
    COMBAT_ACTIONS, DIRECTIONAL_DECLARATIONS, EMIGRATIONS, FLEET_BUILD_TYPES, INDUSTRY_ACTIONS,
    POPULATION_CARGO_ACTIONS, POSTURES, PROTECTION_FIRES, ROBOT_ACTIONS, ROBOT_TRANSFORMS, VESSEL_TRANSFERS,
    WORLD_FIRE_ACTIONS, WORLD_PROBES, Action, Order, action_supported,
)
from .population import plan_capacity
from .published_names import NamesFreeze
from .route_turn import connected_path
from .state import FrozenOrders, FrozenOrdersWithNames, MiningWorld, Snapshot, World
from .treasure_inventory import EngineTreasure, TreasureLocation, load_treasure_piece


def _ordered_batch(state, batch, players):
    if not isinstance(batch, FrozenOrders) or (batch.game, batch.turn, batch.revision) != (
        state.game, state.turn, state.revision
    ):
        raise InvalidTurn("lot_non_rattache_a_l_instantane")
    if not isinstance(batch, FrozenOrdersWithNames) or type(batch.name_binding) is not NamesFreeze:
        raise InvalidTurn("noms_geles_requis")
    batch.name_binding.verify(players.keys(), game=state.game, turn=state.turn)
    if not isinstance(batch.orders, tuple) or not all(map(order_shape, batch.orders)):
        raise InvalidTurn("ordre_mal_forme")
    orders = tuple(sorted(batch.orders, key=lambda o: o.id))
    if len({o.id for o in orders}) != len(orders):
        raise InvalidTurn("identifiant_ordre_duplique")
    conflicts = exclusive_conflicts(orders, by_author=True)
    if conflicts:
        raise InvalidTurn("ordres_exclusifs", conflicts)
    if any(not action_supported(state.profile, o.action) for o in orders):
        raise UnsupportedScenario("ordre_hors_tranche")
    if repeated_logistics(tuple(o for o in orders if o.action in CARGO_ACTIONS)):
        raise UnsupportedScenario("ordres_mp_multiples_hors_tranche")
    if repeated_population_orders(orders):
        # Lot C1 : un chargement et un déchargement de populations au plus par flotte et par tour.
        raise InvalidTurn("ordres_populations_multiples")
    if any(o.player not in players for o in orders):
        raise InvalidTurn("joueur_d_ordre_inconnu")
    return orders


def repeated_population_orders(orders) -> tuple[tuple[str, ...], ...]:
    """Lots C1 et C5 : ordres de populations d'une même flotte au même poids (un chargement, un déchargement).

    Lot C5 (NBL-D132) : « C x N », « C x C » et « C x P » d'une même flotte se cumulent dans un seul ordre
    « C x P » ; la flotte n'en donne qu'un par tour, de même au déchargement. Sans le lot C5, seuls
    « C x N » (poids 13) et « D x N » (poids 5) existent : même regroupement que par action.

    `pairs` (`complet/1`, NBL-D400) : une flotte peut donner « C x N » et « C x C », ou « D x N » et « D x C ».
    """
    groups = defaultdict(list)
    for o in orders:
        if o.action in POPULATION_CARGO_ACTIONS:
            groups[CATALOGUE[o.action].phase, o.subject].append(o)
    allowed = ({Action.LOAD_POPULATION, Action.LOAD_CONVERTS}, {Action.UNLOAD_POPULATION, Action.UNLOAD_CONVERTS})
    return tuple(sorted(tuple(sorted(o.id for o in group)) for group in groups.values()
                        if len(group) > 1 and not (len(group) == 2 and {o.action for o in group} in allowed)))


def _opening_treasure_unload(state: Snapshot, player: str, item_id: str) -> Optional[EngineTreasure]:
    if not _label(player) or not _label(item_id):
        return None
    item = next((piece for piece in state.treasures or () if piece.id == item_id), None)
    if item is None or item.location is not TreasureLocation.FLEET:
        return None
    fleet = next((f for f in state.fleets if f.id == item.holder and f.owner == player), None)
    if fleet is None or not any(w.id == fleet.world and w.kind == "ordinaire" for w in state.worlds):
        return None
    return replace(item, location=TreasureLocation.WORLD, holder=fleet.world)


def _plan_treasure_unloads(state, orders):
    conflicts = treasure_unload_conflicts(orders)
    if conflicts:
        raise InvalidTurn("dechargements_tresor_multiples", conflicts)
    planned = []
    for order in orders:
        if order.action is Action.UNLOAD_TREASURE:
            placed = _opening_treasure_unload(state, order.player, order.subject)
            if placed is None:
                raise InvalidTurn("tresor_a_decharger_indisponible")
            planned.append((order, placed))
    return tuple(planned)


def plan_treasure_loads(treasures, worlds, fleets, orders, roles=None,
                         positions=None) -> tuple[tuple[Order, Optional[EngineTreasure]], ...]:
    """Plan privé du poids 12, lu avant toute attribution de ce poids.

    `positions` (`complet/1`, NBL-D482) : rang de saisie de chaque ordre. Un même trésor peut être chargé plusieurs fois
    dans le tour ; les ordres s'exécutent l'un après l'autre et leur auteur garde la main sur le trésor jusqu'au bout.
    """
    loads = sorted((order for order in orders if order.action is Action.LOAD_TREASURE), key=lambda o: o.id)
    if positions is not None:
        pieces, movers, plan = {piece.id: piece for piece in treasures or ()}, {}, []
        for order in sorted(loads, key=lambda o: positions[o.id]):
            mover = movers.get(order.subject, order.player)
            piece = None if mover != order.player else load_treasure_piece(
                pieces.get(order.subject), order.player, order.target, worlds, fleets, roles, again=order.subject in movers)
            if piece is not None:
                pieces[order.subject], movers[order.subject] = piece, order.player
            plan.append((order, piece))
        return tuple(plan)
    by_actor_treasure = Counter((order.player, order.subject) for order in loads)
    pieces = {piece.id: piece for piece in treasures or ()}
    return tuple((
        order,
        load_treasure_piece(pieces.get(order.subject), order.player, order.target, worlds, fleets, roles)
        if by_actor_treasure[order.player, order.subject] == 1 else None,
    ) for order in loads)


def _check_orders(state, orders, players, worlds, fleets, *, blockades):
    """Contrôles du lot sur l'état du poids 1. Rend les émigrations de chaque monde."""
    conflicts = plunder_conflicts(orders)
    if conflicts:
        raise InvalidTurn("pillages_multiples_meme_monde", conflicts)
    conflicts = world_gift_conflicts(orders)
    if conflicts:
        raise InvalidTurn("cadeaux_monde_multiples", conflicts)
    emigration = Counter()
    emigration_targets = {(o.player, o.target) for o in orders
                          if o.action in EMIGRATIONS or o.action is Action.EMIGRATE_ROBOTS}
    probes = Counter()
    world_probes = Counter()
    graph = {w.id: w.links for w in worlds.values()}
    robotized = frozenset(state.robots)
    attackers = defaultdict(set)  # Lot R5 : joueurs qui lancent des robots sur chaque monde.
    # Lot R7 : flottes porteuses à l'ouverture, joueurs qui larguent une bombe sur chaque monde, constructeurs.
    carriers = frozenset(state.bombs.fleets)
    bomb_builders = set()
    # Lot R6 : joueurs qui émigrent des robots, ou des populations, vers chaque monde au poids 5.
    robot_senders, human_senders = defaultdict(set), defaultdict(set)
    for o in orders:
        if (o.action in POSTURES or o.action in DIRECTIONAL_DECLARATIONS
                or o.action in (Action.SUPPRESS_AMBUSH, Action.SUPPRESS_AMBUSHES,
                                Action.DECLARE_JIHAD)):  # Déclarations du poids 1.
            continue
        if o.action is Action.GIFT_FLEET:
            if not _label(o.target) or o.amount is not None:
                raise InvalidTurn("ordre_de_cadeau_invalide")
            continue  # La propriété qui fait foi est celle du poids 17.
        if o.action is Action.GIFT_WORLD:
            continue  # Le monde doit appartenir à l'auteur au poids 17.
        if o.action is Action.UNLOAD_TREASURE:
            continue  # Déjà contrôlé à l'ouverture par le plan privé du poids 10.
        if o.action is Action.LOAD_TREASURE:
            continue  # La détention et les flottes du poids 12 ne sont pas anticipées.
        if o.action is Action.NAME_WORLD:
            if o.subject not in worlds:
                raise InvalidTurn("monde_a_nommer_indisponible")
        elif o.action is Action.PLUNDER_WORLD:
            if o.subject not in worlds or worlds[o.subject].kind != "ordinaire":
                raise InvalidTurn("monde_a_piller_indisponible")
        elif o.action is Action.PROBE_VC:
            fleet = fleets.get(o.subject)
            if fleet is None or fleet.owner != o.player or o.target not in worlds[fleet.world].links:
                raise InvalidTurn("sondage_flotte_ou_liaison_invalide")
            probes[fleet.id] += 1
        elif o.action in WORLD_PROBES:
            world = worlds.get(o.subject)
            if world is None or world.owner != o.player or o.target not in world.links:
                raise InvalidTurn("sondage_monde_ou_liaison_invalide")
            world_probes[world.id, WORLD_PROBES[o.action]] += 1
        elif o.action in BUILD_ACTIONS:
            source = worlds.get(o.subject)
            if source is None or source.owner != o.player:
                raise InvalidTurn("construction_source_ou_flotte_invalide")
            if o.action in FLEET_BUILD_TYPES:
                fleet = fleets.get(o.target)
                # NBL-D384 : dans `complet/1`, toute flotte en orbite, celle d'un autre joueur ou du neutre comprise.
                if (fleet is None or fleet.world != source.id):
                    raise InvalidTurn("construction_source_ou_flotte_invalide")
        elif o.action in ALL_RESEARCH_ACTIONS:
            source = worlds.get(o.subject)
            if source is None or source.owner != o.player:
                raise InvalidTurn("recherche_monde_non_possede")
        elif o.action is Action.SPY:
            source = worlds.get(o.subject)
            if source is None or source.owner != o.player:
                raise InvalidTurn("espionnage_monde_non_possede")
        elif o.action is Action.RAISE_POPULATION_CAP:
            world = worlds.get(o.subject)
            if world is None or world.owner != o.player:
                raise InvalidTurn("agrandissement_monde_non_possede")
        elif o.action in INDUSTRY_ACTIONS:
            world = worlds.get(o.subject)
            if world is not None and world.owner is None and (o.player, world.id) in emigration_targets:
                raise UnsupportedScenario("capture_et_industrie_hors_tranche")
            if world is None or world.owner != o.player:
                raise InvalidTurn("industrie_monde_non_possede")
        elif o.action in ROBOT_ACTIONS:
            world = worlds.get(o.subject)
            if world is None or world.owner != o.player:
                raise InvalidTurn("robots_monde_non_possede")
            if players[o.player].role != "robotron":
                # R02 § III.1.5 p. 8 et § VI.5.1 p. 32 : seul le Robotron construit ou transforme des robots.
                raise InvalidTurn("robots_reserves_au_robotron")
            if world.id not in robotized and not (o.action is Action.BUILD_ROBOTS):
                # NBL-D389 : dans `complet/1`, des robots se construisent sur son monde humain, qu'ils attaquent.
                # NBL-D77 : robots et humains ne coexistent pas (§ III.1.5 p. 8) ; un monde humain
                # n'est robotisé qu'en détruisant d'abord sa population (attaque, lot R5).
                raise InvalidTurn("robots_monde_humain")
            if o.action is not Action.BUILD_ROBOTS:
                _, divisor = ROBOT_TRANSFORMS[o.action]
                if o.amount % divisor:
                    raise InvalidTurn("robots_quantite_non_multiple")  # NBL-D78.
                if o.action is Action.ROBOTS_TO_VC:
                    fleet = fleets.get(o.target)
                    if (fleet is None or fleet.world != world.id):  # NBL-D384
                        raise InvalidTurn("construction_source_ou_flotte_invalide")
        elif o.action is Action.EMIGRATE_ROBOTS:
            # Lot R6 (R02 § IV.2 p. 15, § VII.4 p. 44, § VIII.1 p. 46) : « M_m E x R M_n », 1 UP par robot
            # (NBL-D90) ; la population d'un monde robotisé n'est faite que de robots (§ III.1.5 p. 8).
            source = worlds.get(o.subject)
            if source is None or source.owner != o.player or o.target not in source.links:
                raise InvalidTurn("emigration_source_ou_liaison_invalide")
            if source.id not in robotized:
                raise InvalidTurn("emigration_robots_monde_humain")
            target = worlds[o.target]
            if target.kind == "trou_noir":
                raise UnsupportedScenario("emigration_trou_noir_hors_tranche")
            robot_senders[target.id].add(o.player)
            emigration[o.subject] += o.amount
        elif o.action in EMIGRATIONS:
            source = worlds.get(o.subject)
            if source is None or source.owner != o.player or o.target not in source.links:
                raise InvalidTurn("emigration_source_ou_liaison_invalide")
            if worlds[o.target].kind != "trou_noir":
                human_senders[o.target].add(o.player)
            emigration[o.subject] += o.amount
        elif o.action in VESSEL_TRANSFERS:
            rule = VESSEL_TRANSFERS[o.action]
            if rule.merchant_only and players[o.player].role != "marchand":
                raise InvalidTurn("transformation_vt_non_autorisee")
            _check_transfer_endpoints(o, rule, worlds, fleets)
        elif o.action is Action.MEVA:
            fleet = fleets.get(o.subject)
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("flotte_non_possedee")
            if players[o.player].role != "explorateur":
                raise InvalidTurn("meva_reservee_a_l_explorateur")
            if worlds[fleet.world].kind != "ordinaire":
                raise InvalidTurn("meva_monde_invalide")
        elif o.action is Action.ROBOT_ATTACK:
            # Lot R5 (R02 § VI.5.1 pp. 31–32) : « F_f T x R », la flotte transforme x/2 VC en x robots
            # lancés sur son monde d'orbite au poids 14 (NBL-D85).
            fleet = fleets.get(o.subject)
            if (type(o) is not Order or o.target is not None or not _natural(o.amount) or not o.amount):
                raise InvalidTurn("ordre_mal_forme")
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("attaque_robots_flotte_invalide")
            if players[o.player].role != "robotron":
                # § VI.5 p. 31 : l'attaque de robots est la propriété spéciale du Robotron.
                raise InvalidTurn("attaque_robots_reservee_au_robotron")
            if o.amount % 2:
                raise InvalidTurn("robots_quantite_non_multiple")  # NBL-D85, comme NBL-D78.
            world = worlds[fleet.world]
            # Lot I (NBL-D201) : plusieurs joueurs qui lancent des robots sur un même monde au même tour ne lèvent
            # plus `attaques_robots_concurrentes_hors_tranche` (NBL-D86) ; le conflit se résout au poids 14
            # (`_resolve_robot_attacks`).
            attackers[world.id].add(o.player)
        elif o.action in (Action.DROP_BOMB, Action.BUILD_BOMB):
            # Lot R7 (R02 § VII.1.4 p. 39) : « F_f L BOMBE » au poids 14, « F_f C BOMBE » au poids 15, sans
            # cible ni quantité, sur une flotte de l'auteur (NBL-D96, NBL-D97).
            fleet = fleets.get(o.subject)
            if type(o) is not Order or o.target is not None or o.amount is not None:
                raise InvalidTurn("ordre_mal_forme")
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("bombe_flotte_invalide")
            if o.action is Action.BUILD_BOMB:
                if o.subject in bomb_builders:
                    raise InvalidTurn("constructions_de_bombe_multiples")
                bomb_builders.add(o.subject)
            elif o.subject not in carriers:
                # Une bombe construite au poids 15 ne se largue qu'à un tour suivant (§ VIII.1 p. 47).
                raise InvalidTurn("bombe_absente")
        elif o.action in WORLD_FIRE_ACTIONS:
            # Lot R9 (R02 § VII.1.1 p. 36) : « F_f * P » et « F_f * I » sur le monde d'orbite de sa flotte. La
            # possession du monde se lit au poids 14 (NBL-D148) ; mines hors tranche (NBL-D151).
            fleet = fleets.get(o.subject)
            world = worlds[fleet.world] if fleet is not None else None
            if type(o) is not Order or o.target is not None or o.amount is not None:
                raise InvalidTurn("ordre_mal_forme")
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("tir_monde_ou_orbite_invalide")
            if world.kind != "ordinaire":  # NBL-D348
                raise UnsupportedScenario("tir_monde_mine_hors_tranche")
        elif o.action in BATTERY_FIRES:
            # NBL-D359 : la possession du monde et le nombre de VI ou de VP se lisent au poids 14.
            world, target = worlds.get(o.subject), fleets.get(o.target)
            if world is None or world.kind != "ordinaire" or o.action in BATTERY_FLEET_FIRES and (
                    target is None or target.world != world.id or target.owner == o.player):
                raise InvalidTurn("tir_protections_du_monde_invalide")
        elif o.action in PROTECTION_FIRES:
            fleet = fleets.get(o.subject)
            world = worlds[fleet.world] if fleet is not None else None
            if (fleet is None or fleet.owner != o.player or world.kind != "ordinaire"):
                raise InvalidTurn("tir_protections_ou_orbite_invalide")
        elif o.action in COMBAT_ACTIONS:
            if not _label(o.target) or o.amount is not None:
                raise InvalidTurn("ordre_mal_forme")
            attacker, target = fleets.get(o.subject), fleets.get(o.target)
            if (attacker is None or attacker.owner != o.player or target is None  # NBL-D347
                    or target.owner == attacker.owner or target.world != attacker.world):
                raise InvalidTurn("tir_flottes_ou_orbite_invalide")
        elif o.action in CARGO_ACTIONS or o.action in POPULATION_CARGO_ACTIONS:
            fleet = fleets.get(o.subject)
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("logistique_flotte_non_possedee")
        elif o.action is Action.ROUTE:
            fleet = fleets.get(o.subject)
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("flotte_non_possedee")
            if not connected_path(fleet.world, o.path, graph):
                raise InvalidTurn("trajet_liaison_invalide")
        else:
            fleet = fleets.get(o.subject)
            if fleet is None or fleet.owner != o.player:
                raise InvalidTurn("flotte_non_possedee")
            if o.target not in worlds[fleet.world].links:
                raise UnsupportedScenario("deplacement_hors_saut_direct")
            if players[o.player].dep < 1:
                raise InvalidTurn("dep_insuffisant")
    for ident, required in probes.items():
        fleet = fleets[ident]
        if required > fleet.vc:
            raise InvalidTurn("vc_de_sondage_insuffisants")
    for (ident, ship), required in world_probes.items():
        if required > getattr(worlds[ident], ship):
            raise InvalidTurn(f"{ship}_de_sondage_insuffisants")
    # Lot H (NBL-D199) : un tir sur les protections et un tir sur les populations ou les industries d'un même monde
    # ne lèvent plus `tir_monde_et_protections_hors_tranche` (NBL-D151). Les protections sont détruites d'abord
    # (R02 § VIII.1 p. 47, « phase 1 ») ; le tir sur le monde est calculé ensuite sur les VP ou VI restants.
    for o in orders:
        if o.action is Action.BUILD_BOMB and o.subject in carriers:
            # NBL-D96 : une flotte transporte une bombe au plus ; celle qu'elle largue au poids 14 est partie.
            if not any(d.action is Action.DROP_BOMB and d.subject == o.subject for d in orders):
                raise InvalidTurn("bombe_deja_transportee")
    for ident, senders in sorted(robot_senders.items()):
        # NBL-D93 : au poids 5, des robots ne rencontrent ni des populations émigrées au même tour ni les robots
        # d'un autre joueur. Lot J (NBL-D203, NBL-D204) : sur un monde neutre, les robots de plusieurs joueurs
        # s'affrontent d'abord (A4), puis attaquent toute la population, celle émigrée au même tour comprise. Lot Q,
        # bloc C (Q14, NBL-D234) : de même sur un monde possédé ou robotisé (populations d'abord, NBL-D236 pour un monde
        # robotisé). Reste levé : un joueur qui y envoie à la fois des robots et des populations (refusé au dépôt).
        if senders & human_senders[ident]:
            raise UnsupportedScenario("emigrations_robots_concurrentes_hors_tranche"
                                      if len(senders | human_senders[ident]) > 1
                                      else "emigration_robots_et_populations_hors_tranche")
    robot_balance(orders, worlds)
    # NBL-D443 a déjà ramené chaque ordre au budget du poids 1 : un dépassement serait un défaut du moteur.
    ready = {w.id: w for w in state.worlds}  # NBL-D478
    for subject, items in production_claims(orders, worlds, players).items():
        if sum(cost for _, cost in items) > weight_one_budget(ready[subject], blockades.budgets.get(subject)):
            raise InvalidTurn("budget_de_production_insuffisant")
    return emigration


def production_claims(orders, worlds, players) -> dict[str, list]:
    """NBL-D160 (lot P7) : `{monde: [(ordre, coût en UP), …]}` des ordres qui dépensent le budget d'un monde.

    Mêmes coûts que le contrôle du lot (`_check_orders`) : constructions, recherche et robots au poids 3, plafond de
    population au poids 4, émigrations au poids 5, industries au poids 6. `worlds` : état du poids 1.
    """
    claims = defaultdict(list)
    for o in orders:
        if (o.action in BUILD_ACTIONS or o.action in ALL_RESEARCH_ACTIONS or o.action in EMIGRATIONS
                or o.action in (Action.BUILD_ROBOTS, Action.EMIGRATE_ROBOTS, Action.SPY)):
            cost = o.amount
        elif o.action is Action.RAISE_POPULATION_CAP:
            cost = plan_capacity(worlds[o.subject].cap, o.amount).production_units
        elif o.action is Action.BUILD_INDUSTRY:
            cost = industry_cost(players[o.player].role, o.amount, conversion=False)
        else:
            continue
        claims[o.subject].append((o, cost))
    return claims


def weight_one_budget(world: World, blocked=None) -> int:
    """Budget des UP d'un monde : le relevé du blocage s'il y en a un, sinon `min(industries, population, MP)`."""
    budget = blocked.available if blocked is not None else min(world.industries, world.population, world.mp)
    if isinstance(world, MiningWorld) and world.active is not None:
        # Le décompte de la mise au point précédente limite le budget d'ouverture.
        budget = min(budget, world.active)
    return budget


def robot_balance(orders, worlds) -> dict[str, tuple[int, int, int]]:
    """Lot R4 : robots transformés au poids 3, construits (arrivés au poids 5) et transformés au poids 6.

    R02 § VIII.1 pp. 46–47 : constructions et transformations en VC, VI, VP au poids 3, robots
    construits « comptés comme étant émigrés » au poids 5, industries au poids 6. Les transformations
    du poids 3 puisent dans les robots de l'ouverture, celles du poids 6 dans ceux du poids 5
    (construits compris) ; le monde garde au moins un robot à chaque poids (NBL-D80). Rend
    `{monde: (poids 3, construits, poids 6)}`.

    Lot R6 (NBL-D91) : les robots émigrés « E x R » partent au poids 5 des robots restés après le poids 3,
    avant toute arrivée ; le monde de départ en garde au moins un. Les robots émigrés vers un monde propre
    y sont disponibles au poids 6, comme les robots construits.
    """
    balance, departed, arrived = {}, Counter(), Counter()
    for o in orders:
        if o.action is Action.EMIGRATE_ROBOTS:
            departed[o.subject] += o.amount
            arrived[o.target] += o.amount
            balance.setdefault(o.subject, (0, 0, 0))
            continue
        if o.action not in ROBOT_ACTIONS:
            continue
        early, built, late = balance.get(o.subject, (0, 0, 0))
        if o.action is Action.BUILD_ROBOTS:
            built += o.amount
        elif o.action is Action.ROBOTS_TO_INDUSTRY:
            late += o.amount
        else:
            early += o.amount
        balance[o.subject] = (early, built, late)
    for ident, (early, built, late) in sorted(balance.items()):
        population = worlds[ident].population
        gone = early + departed[ident]
        if gone > population:  # NBL-D443 au poids 6.
            raise InvalidTurn("robots_insuffisants")
        continue  # NBL-D351 (`complet/1`) : le monde vidé par les ordres de son propriétaire devient neutre.
    return balance


def _check_transfer_endpoints(order, rule, worlds, fleets) -> None:
    """`anyone` (`complet/1`, NBL-D449) : toute flotte en orbite reçoit des vaisseaux, quel que soit leur type."""
    if rule.source_world:
        source = worlds.get(order.subject)
        if source is None or source.kind != "ordinaire":
            raise InvalidTurn("transfert_vaisseaux_ou_orbite_invalide")
        orbit = source.id
    else:
        source = fleets.get(order.subject)
        if source is None or source.owner != order.player:
            raise InvalidTurn("transfert_vaisseaux_ou_orbite_invalide")
        orbit = source.world
    if not rule.destination_world and not rule.same_fleet:
        receiver = fleets.get(order.target)
        if (receiver is None or receiver.world != orbit or not rule.source_world and receiver.id == source.id):
            raise InvalidTurn("transfert_vaisseaux_ou_orbite_invalide")
