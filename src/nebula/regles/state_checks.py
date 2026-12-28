"""Cohérence d’un état : un état impossible est refusé avant de calculer un tour."""

from weakref import WeakValueDictionary

from .combat_turn import valid_combat_levels
from .errors import InvalidTurn, UnsupportedScenario
from .exploration import check_ledger
from .jihad_turn import JihadLedgerError, check_jihad_ledger
from .order_shape import _index, _label, _natural, valid_grants
from .orders import profile_supported
from .people_checks import (
    ANY_OWNED, check_convert_cargo, check_converts, check_population_cargo, check_robot_cargo, check_robots,
)
from .research import CLASSES
from .research_turn import validate_research
from .state import (
    BombLedger, Fleet, MiningWorld, NamedWorld, ObservationResearchPlayer, Player, PlunderedWorld, Snapshot, World,
)
from .treasure_inventory import TreasureLocation, collection_outside_slice, valid_inventory
from .world_phase import PLUNDER_RECOVERY, valid_world_name

_checked_snapshots = WeakValueDictionary()  # id → état admis ; l'entrée disparaît avec lui, l'id ne ressert donc pas.


def _check_snapshot(state):
    """Contrôle un état et rend ses joueurs, mondes et flottes par identifiant.

    Un même objet, immuable, n'est contrôlé qu'une fois : rouvrir une partie les présente tous de nouveau.
    """
    if _checked_snapshots.get(id(state)) is state and state is not None:
        return _index(state.players, Player), _index(state.worlds, World), _index(state.fleets, Fleet)
    indexes = _control_snapshot(state)
    _checked_snapshots[id(state)] = state
    return indexes


def _control_snapshot(state):
    check_identity(state)
    players = _index(state.players, Player)
    worlds = _index(state.worlds, World)
    fleets = _index(state.fleets, Fleet)
    if not players or not worlds:
        raise InvalidTurn("instantane_vide")
    check_grants(state, players)
    for player in players.values():
        check_player(player)
    for world in worlds.values():
        check_world(world, players)
        check_position(world, worlds)
    if any(world.id not in worlds[link].links for world in worlds.values() for link in world.links):
        raise InvalidTurn("liaison_non_reciproque")
    for fleet in fleets.values():
        check_fleet(fleet, players, worlds)
    if not valid_inventory(state.treasures):
        raise InvalidTurn("inventaire_de_tresors_invalide")
    check_exploration(state, players, worlds)
    check_people(state, players, worlds, fleets)
    check_treasures(state, players, worlds, fleets)
    return players, worlds, fleets


def check_identity(state) -> None:
    if not isinstance(state, Snapshot):
        raise InvalidTurn("instantane_invalide")
    if not profile_supported(state.profile):
        raise UnsupportedScenario("profil_ou_variante_hors_tranche")
    if state.other_mechanics:
        raise UnsupportedScenario("mecanismes_hors_tranche:" + ",".join(state.other_mechanics))
    if not all(_label(value) for value in (state.game, state.revision)):
        raise InvalidTurn("identite_instantane_invalide")
    if not all(_natural(value) and value > 0 for value in (state.turn, state.final_turn)):
        raise InvalidTurn("numero_de_tour_invalide")
    if state.turn > state.final_turn:
        raise UnsupportedScenario("fin_de_partie")


def check_grants(state, players) -> None:
    """Les droits accordés sont des paires triées de joueurs de la partie."""
    for grants, code in ((state.plunder_grants, "declarations_pilleurs_invalides"),
                         (state.mp_loading_grants, "declarations_chargeurs_mp_invalides"),
                         (state.alliance_grants, "declarations_allies_invalides"),
                         (state.population_loading_grants, "declarations_chargeurs_populations_invalides"),
                         (state.population_unloading_grants, "declarations_chargeurs_populations_invalides")):
        if not valid_grants(players, grants):
            raise InvalidTurn(code)


def check_player(player) -> None:
    if player.role not in CLASSES:
        raise UnsupportedScenario("classe_hors_tranche")
    if player.rad not in (0, 1, 2, 3):
        raise UnsupportedScenario("niveau_rad_ou_ali_hors_tranche")
    if not all(_natural(level) for level in (player.rad, player.ali, player.dep, player.car)):
        raise InvalidTurn("technologie_invalide")
    if player.car < 1 or type(player.score) is not int:
        raise InvalidTurn("joueur_invalide")
    if type(player) is not ObservationResearchPlayer or not valid_combat_levels(player):
        raise InvalidTurn("technologie_de_combat_invalide")
    try:
        validate_research(player)
    except ValueError as error:
        raise InvalidTurn("technologie_de_recherche_invalide") from error


def check_world(world, players) -> None:
    """Un trou noir est vide ; un monde possédé a des habitants."""
    if world.kind not in ("ordinaire", "trou_noir"):
        raise UnsupportedScenario("monde_special")
    if world.owner is not None and world.owner not in players:
        raise InvalidTurn("proprietaire_de_monde_inconnu")
    quantities = (world.population, world.cap, world.industries, world.mp, world.mining_capacity, world.vp, world.vi)
    if not all(_natural(quantity) for quantity in quantities):
        raise InvalidTurn("quantite_de_monde_invalide")
    if world.kind == "trou_noir" and (world.owner is not None or any(quantities)):
        raise InvalidTurn("trou_noir_non_vide")
    check_world_history(world)
    if world.owner is not None and world.population == 0:
        raise InvalidTurn("monde_possede_sans_population")
    check_mine(world)


def check_world_history(world) -> None:
    """Pillages subis et nom donné : des mondes ordinaires seulement."""
    if isinstance(world, PlunderedWorld):
        if world.kind != "ordinaire":
            raise UnsupportedScenario("historique_de_pillage_hors_tranche")
        if (not _natural(world.plunder_count) or not world.plunder_count
                or not _natural(world.plunder_countdown) or world.plunder_countdown > PLUNDER_RECOVERY):
            raise InvalidTurn("historique_de_pillage_invalide")
    if isinstance(world, NamedWorld):
        if world.kind != "ordinaire":
            raise UnsupportedScenario("nommage_monde_hors_tranche")
        if not valid_world_name(world.name):
            raise InvalidTurn("nom_de_monde_invalide")


def check_mine(world) -> None:
    """Un monde possédé à capacité minière porte un compteur de possession, et lui seul."""
    if world.mining_capacity > 10:
        raise InvalidTurn("capacite_miniere_invalide")
    if not isinstance(world, MiningWorld):
        if world.owner is not None and world.mining_capacity:
            raise InvalidTurn("compteur_mine_requis")
        return
    if world.owner is None or not world.mining_capacity or not _natural(world.possession_turns):
        raise InvalidTurn("compteur_mine_invalide")
    if world.active is not None and (not _natural(world.active)
                                     or world.active > min(world.industries, world.population, world.mp)):
        raise InvalidTurn("industrie_active_miniere_invalide")


def check_position(world, worlds) -> None:
    if (not isinstance(world.coordinates, tuple) or len(world.coordinates) != 2
            or not all(_natural(value) for value in world.coordinates)):
        raise InvalidTurn("coordonnees_invalides")
    if (not isinstance(world.links, tuple) or not 1 <= len(world.links) <= 8
            or any(not _label(link) or link == world.id or link not in worlds for link in world.links)
            or len(set(world.links)) != len(world.links)):
        raise InvalidTurn("liaison_invalide")


def check_fleet(fleet, players, worlds) -> None:
    if fleet.world not in worlds:
        raise InvalidTurn("position_de_flotte_inconnue")
    if worlds[fleet.world].kind == "trou_noir":
        raise UnsupportedScenario("flotte_sur_trou_noir_hors_tranche")
    counted = all(_natural(quantity) for quantity in (fleet.vc, fleet.vt, fleet.cargo_mp))
    if fleet.owner is None:
        if fleet.peaceful is not False or not counted or fleet.cargo_mp:
            raise UnsupportedScenario("flotte_neutre_non_vide_ou_en_paix")
        return
    if fleet.owner not in players or type(fleet.peaceful) is not bool:
        raise UnsupportedScenario("flotte_neutre_ou_en_guerre")
    if not counted:
        raise InvalidTurn("quantite_de_flotte_invalide")
    if fleet.cargo_mp > fleet.vc + fleet.vt * players[fleet.owner].car:
        raise InvalidTurn("cargaison_hors_capacite")


def check_exploration(state, players, worlds) -> None:
    try:
        check_ledger(state.exploration,
                     explorers={player.id for player in players.values() if player.role == "explorateur"},
                     ordinary_worlds={world.id for world in worlds.values() if world.kind == "ordinaire"},
                     players=players.keys(), worlds=worlds.keys(),
                     owners={world.id: world.owner for world in worlds.values()})
    except ValueError as error:
        raise InvalidTurn(str(error)) from error
    if any(not worlds[ident].mining_capacity and advance >= 7 for ident, _, advance in state.exploration.mining):
        raise InvalidTurn("avance_miniere_meva_invalide")  # Sept tours d'avance auraient déjà donné la capacité 1.


def check_people(state, players, worlds, fleets) -> None:
    """Convertis, robots, passagers, bombes et Jihads."""
    check_converts(state.converts, players, worlds, released=ANY_OWNED)
    check_robots(state.robots, worlds)
    if {entry.world for entry in state.converts} & set(state.robots):
        raise InvalidTurn("convertis_sur_monde_robotise")
    check_bombs(state.bombs, worlds, fleets)
    population = check_population_cargo(state.population_cargo, players, fleets)
    check_convert_cargo(state.convert_cargo, players, fleets, population)
    check_robot_cargo(state.robot_cargo, players, fleets, population)
    try:
        check_jihad_ledger(state.jihad, {player.id: player.role for player in players.values()}, worlds,
                           last_turn=state.turn - 1)
    except JihadLedgerError as error:
        raise InvalidTurn(str(error)) from error


def check_bombs(ledger, worlds, fleets) -> None:
    """Flottes qui portent une bombe et mondes déjà bombés, triés et connus."""
    if (type(ledger) is not BombLedger or type(ledger.fleets) is not tuple or type(ledger.worlds) is not tuple
            or any(type(ident) is not str for ident in ledger.fleets + ledger.worlds)):
        raise InvalidTurn("bombes_invalides")
    if any(list(idents) != sorted(set(idents)) for idents in (ledger.fleets, ledger.worlds)):
        raise InvalidTurn("bombes_non_triees_ou_plusieurs_fois")
    if any(ident not in fleets for ident in ledger.fleets):
        raise InvalidTurn("bombe_flotte_inconnue")
    if any(ident not in worlds or worlds[ident].kind != "ordinaire" for ident in ledger.worlds):
        raise InvalidTurn("monde_bombe_invalide")


def check_treasures(state, players, worlds, fleets) -> None:
    for item in state.treasures or ():
        on_world = item.location is TreasureLocation.WORLD
        holder = (worlds if on_world else fleets).get(item.holder)
        if holder is None:
            raise InvalidTurn("contenant_de_tresor_inconnu")
        if on_world and holder.kind != "ordinaire":
            raise UnsupportedScenario("contenant_de_tresor_hors_tranche")
    if state.treasures and collection_outside_slice(state.treasures, players, worlds):
        raise UnsupportedScenario("famille_de_tresors_hors_tranche")
