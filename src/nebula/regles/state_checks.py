"""Cohérence d’un état : un état impossible est refusé avant de calculer un tour."""

from types import MappingProxyType
from weakref import WeakValueDictionary

from .combat_turn import valid_combat_levels
from .errors import InvalidTurn, UnsupportedScenario
from .exploration import check_ledger
from .jihad_turn import JihadLedgerError, check_jihad_ledger
from .order_shape import _index, _label, _natural, valid_grants
from .orders import profile_supported
from .research import CLASSES
from .research_turn import validate_research
from .state import (
    BombLedger, ConvertCargo, Converts, Fleet, MiningWorld, NamedWorld, ObservationResearchPlayer, Player,
    PlunderedWorld, PopulationCargo, RobotCargo, Snapshot, World,
)
from .treasure_inventory import TreasureLocation, collection_outside_slice, valid_inventory
from .world_phase import valid_world_name


ANY_OWNED = "tout_monde_possede"


def check_converts(converts, players, worlds, *, released=None) -> dict[str, tuple[str, int]]:
    """Invariants des convertis du profil M2 ; rend {monde: (Foi, convertis)}.

    R02 § VI.4.2 p. 30 : une seule Foi reste sur un monde, et un monde
    entièrement converti passe au Missionnaire de cette Foi. Un instantané qui
    montre un tel monde à un autre propriétaire est donc incohérent.

    `plunder_exception` (facultatif, `complet/1`, NBL-D320) : R02 § VI.2.1 p. 27, « il est donc possible qu'un monde
    pillé devienne entièrement converti […]. A la fin du tour, ce monde, bien qu'entièrement converti,
    n'appartiendra pas au missionnaire ». Seul un monde pillé au tour même (délai `Pi` de 4) est admis ainsi ;
    l'étape de capture du tour suivant le donne à sa Foi.

    `released` (`complet/1`, NBL-D377) : mondes offerts au poids 17 du tour résolu, admis de même ; l'instantané ne
    dit pas quel monde a été offert, et y admet donc tout monde possédé (`ANY_OWNED`).
    """
    if type(converts) is not tuple or any(type(entry) is not Converts for entry in converts):
        raise InvalidTurn("convertis_invalides")
    idents = [entry.world for entry in converts]
    if any(type(ident) is not str for ident in idents) or idents != sorted(set(idents)):
        # Trié par monde, une seule entrée (donc une seule Foi) par monde.
        raise InvalidTurn("convertis_non_tries_ou_plusieurs_fois")
    index = {}
    for entry in converts:
        world = worlds.get(entry.world)
        if world is None or world.kind != "ordinaire":
            raise InvalidTurn("convertis_monde_invalide")
        faith = players.get(entry.faith) if type(entry.faith) is str else None
        if faith is None or faith.role != "missionnaire":
            raise InvalidTurn("convertis_foi_invalide")
        if type(entry.count) is not int or not 0 < entry.count <= world.population:
            raise InvalidTurn("convertis_nombre_invalide")
        if entry.count == world.population and world.owner != entry.faith and not (
                getattr(world, "plunder_countdown", 0) == 4) and not (
                world.owner is not None and released is not None and (released is ANY_OWNED or entry.world in released)):
            raise InvalidTurn("monde_entierement_converti_non_capture")
        index[entry.world] = (entry.faith, entry.count)
    return index


def check_robots(robots, worlds) -> frozenset[str]:
    """Invariants des mondes robotisés du lot R3 ; rend leur ensemble.

    R02 § III.1.5 pp. 7–8 : robots et populations humaines ne coexistent pas ;
    la population d'un monde robotisé est donc entièrement faite de robots
    (`[P=25R(167)]`), au moins un. § VII.4 p. 44 : un monde sans population est
    neutre ; un monde robotisé neutre n'apparaît qu'avec les conflits de robots
    (lots R5 et R6) et reste hors tranche ici.
    """
    if type(robots) is not tuple or any(type(ident) is not str for ident in robots):
        raise InvalidTurn("robots_invalides")
    if list(robots) != sorted(set(robots)):
        raise InvalidTurn("robots_non_tries_ou_plusieurs_fois")
    for ident in robots:
        world = worlds.get(ident)
        if world is None or world.kind != "ordinaire":
            raise InvalidTurn("robots_monde_invalide")
        if not _natural(world.population) or not world.population:
            raise InvalidTurn("robots_monde_sans_population")
        if world.owner is None:
            raise UnsupportedScenario("monde_robotise_neutre_hors_tranche")
    return frozenset(robots)


def check_bombs(ledger, worlds, fleets) -> BombLedger:
    """Invariants du registre des bombes du lot R7 ; le rend.

    R02 § VII.1.4 p. 39 : « La flotte transporte alors la bombe » (une au plus, NBL-D96) ; notations p. 49 :
    `F#102` (la flotte transporte la bombe), `M#28` (monde détruit par la bombe « au moins une fois »).
    Une flotte porteuse existe, quel que soit son propriétaire ; un monde bombé est un monde ordinaire.
    """
    if (type(ledger) is not BombLedger or type(ledger.fleets) is not tuple or type(ledger.worlds) is not tuple
            or any(type(ident) is not str for ident in ledger.fleets + ledger.worlds)):
        raise InvalidTurn("bombes_invalides")
    for idents in (ledger.fleets, ledger.worlds):
        if list(idents) != sorted(set(idents)):
            raise InvalidTurn("bombes_non_triees_ou_plusieurs_fois")
    if any(ident not in fleets for ident in ledger.fleets):
        raise InvalidTurn("bombe_flotte_inconnue")
    if any(ident not in worlds or worlds[ident].kind != "ordinaire" for ident in ledger.worlds):
        raise InvalidTurn("monde_bombe_invalide")
    return ledger


def check_population_cargo(cargo, players, fleets, carriers=frozenset()) -> dict[str, int]:
    """Invariants de la cargaison de populations du lot C1 ; rend {flotte: non-convertis}.

    R02 § IV.3.5 p. 18 et § V.3 p. 23 : MP et populations partagent la place de la flotte (1 par VC, CAR
    par VT, CAR de son propriétaire). Une flotte chargée a un propriétaire ; elle ne porte pas de bombe dans
    ce lot (NBL-D113).
    """
    if type(cargo) is not tuple or any(type(entry) is not PopulationCargo or type(entry.fleet) is not str
                                       or type(entry.count) is not int for entry in cargo):
        raise InvalidTurn("cargaison_populations_invalide")
    idents = [entry.fleet for entry in cargo]
    if idents != sorted(set(idents)):
        raise InvalidTurn("cargaison_populations_non_triee_ou_plusieurs_fois")
    for entry in cargo:
        fleet = fleets.get(entry.fleet)
        if fleet is None:
            raise InvalidTurn("cargaison_populations_flotte_inconnue")
        if entry.count < 1 or fleet.owner not in players:
            raise InvalidTurn("cargaison_populations_invalide")
        if fleet.cargo_mp + entry.count > fleet.vc + fleet.vt * players[fleet.owner].car:
            raise InvalidTurn("cargaison_populations_au_dela_de_la_capacite")
        if entry.fleet in carriers:  # `carriers` vide dans `complet/1` (NBL-D368).
            raise UnsupportedScenario("cargaison_populations_et_bombe_hors_tranche")
    return {entry.fleet: entry.count for entry in cargo}


def check_convert_cargo(cargo, players, fleets, population=MappingProxyType({})) -> dict[str, int]:
    """Invariants des convertis transportés du lot C5 ; rend {flotte: convertis}.

    R02 § V.3 p. 23 : « Un missionnaire est le seul à pouvoir charger ses convertis » ; la Foi des convertis
    d'une flotte est donc celle de son propriétaire, un Missionnaire (NBL-D131). MP, non-convertis
    (`population`, rendu par `check_population_cargo`) et convertis partagent la place de la flotte.
    """
    if type(cargo) is not tuple or any(type(entry) is not ConvertCargo or type(entry.fleet) is not str
                                       or type(entry.faith) is not str or type(entry.count) is not int
                                       for entry in cargo):
        raise InvalidTurn("cargaison_convertis_invalide")
    idents = [entry.fleet for entry in cargo]
    if idents != sorted(set(idents)):
        raise InvalidTurn("cargaison_convertis_non_triee_ou_plusieurs_fois")
    for entry in cargo:
        fleet = fleets.get(entry.fleet)
        if fleet is None:
            raise InvalidTurn("cargaison_convertis_flotte_inconnue")
        owner = players.get(fleet.owner) if fleet.owner is not None else None
        if entry.count < 1 or owner is None or owner.role != "missionnaire" or entry.faith != owner.id:
            raise InvalidTurn("cargaison_convertis_invalide")
        if fleet.cargo_mp + population.get(entry.fleet, 0) + entry.count > fleet.vc + fleet.vt * owner.car:
            raise InvalidTurn("cargaison_populations_au_dela_de_la_capacite")
    return {entry.fleet: entry.count for entry in cargo}


def check_robot_cargo(cargo, players, fleets, population=MappingProxyType({}), carriers=frozenset()) -> dict[str, int]:
    """Invariants des robots transportés du lot R8 ; rend {flotte: robots}.

    R02 § V.3 p. 23 : MP, non-convertis (`population`, rendu par `check_population_cargo`) et robots partagent la
    place de la flotte (« Les MP et les populations ont un encombrement de 1 »). Une flotte chargée a un
    propriétaire et ne porte pas de bombe (NBL-D113, NBL-D136).
    """
    if type(cargo) is not tuple or any(type(entry) is not RobotCargo or type(entry.fleet) is not str
                                       or type(entry.count) is not int for entry in cargo):
        raise InvalidTurn("cargaison_robots_invalide")
    idents = [entry.fleet for entry in cargo]
    if idents != sorted(set(idents)):
        raise InvalidTurn("cargaison_robots_non_triee_ou_plusieurs_fois")
    for entry in cargo:
        fleet = fleets.get(entry.fleet)
        if fleet is None:
            raise InvalidTurn("cargaison_robots_flotte_inconnue")
        owner = players.get(fleet.owner) if fleet.owner is not None else None
        if entry.count < 1 or owner is None:
            raise InvalidTurn("cargaison_robots_invalide")
        if fleet.cargo_mp + population.get(entry.fleet, 0) + entry.count > fleet.vc + fleet.vt * owner.car:
            raise InvalidTurn("cargaison_populations_au_dela_de_la_capacite")
        if entry.fleet in carriers:  # `carriers` vide dans `complet/1` (NBL-D368).
            raise UnsupportedScenario("cargaison_populations_et_bombe_hors_tranche")
    return {entry.fleet: entry.count for entry in cargo}


_checked_snapshots = WeakValueDictionary()  # id → instantané admis ; l'entrée disparaît avec lui, l'id ne ressert donc pas.


def _check_snapshot(state):
    """Contrôle un instantané, une seule fois par objet : il est immuable et rouvrir une partie les présente tous de nouveau."""
    if _checked_snapshots.get(id(state)) is state and state is not None:
        return _index(state.players, Player), _index(state.worlds, World), _index(state.fleets, Fleet)
    indexes = _control_snapshot(state)
    _checked_snapshots[id(state)] = state
    return indexes


def _control_snapshot(state):
    if not isinstance(state, Snapshot):
        raise InvalidTurn("instantane_invalide")
    if not profile_supported(state.profile):
        raise UnsupportedScenario("profil_ou_variante_hors_tranche")
    if state.other_mechanics:
        raise UnsupportedScenario("mecanismes_hors_tranche:" + ",".join(state.other_mechanics))
    if not all(_label(v) for v in (state.game, state.revision)):
        raise InvalidTurn("identite_instantane_invalide")
    if not all(_natural(v) and v > 0 for v in (state.turn, state.final_turn)):
        raise InvalidTurn("numero_de_tour_invalide")
    if state.turn > state.final_turn:
        raise UnsupportedScenario("fin_de_partie")
    players = _index(state.players, Player)
    worlds = _index(state.worlds, World)
    fleets = _index(state.fleets, Fleet)
    if not players or not worlds:
        raise InvalidTurn("instantane_vide")
    if not valid_grants(players, state.plunder_grants):
        raise InvalidTurn("declarations_pilleurs_invalides")
    if not valid_grants(players, state.mp_loading_grants):
        raise InvalidTurn("declarations_chargeurs_mp_invalides")
    if not valid_grants(players, state.alliance_grants):
        raise InvalidTurn("declarations_allies_invalides")
    if not all(valid_grants(players, grants)
               for grants in (state.population_loading_grants, state.population_unloading_grants)):
        raise InvalidTurn("declarations_chargeurs_populations_invalides")
    for player in players.values():
        if player.role not in CLASSES:
            raise UnsupportedScenario("classe_hors_tranche")
        if player.rad not in (0, 1, 2, 3):
            raise UnsupportedScenario("niveau_rad_ou_ali_hors_tranche")
        if not all(_natural(v) for v in (player.rad, player.ali, player.dep, player.car)):
            raise InvalidTurn("technologie_invalide")
        if player.car < 1 or type(player.score) is not int:
            raise InvalidTurn("joueur_invalide")
        if type(player) is not ObservationResearchPlayer or not valid_combat_levels(player):
            raise InvalidTurn("technologie_de_combat_invalide")
        try:
            validate_research(player)
        except ValueError as error:
            raise InvalidTurn("technologie_de_recherche_invalide") from error
    for world in worlds.values():
        black_hole = world.kind == "trou_noir"
        if world.kind != "ordinaire" and not black_hole:
            raise UnsupportedScenario("monde_special")
        if world.owner is not None and world.owner not in players:
            raise InvalidTurn("proprietaire_de_monde_inconnu")
        quantities = (world.population, world.cap, world.industries, world.mp,
                      world.mining_capacity, world.vp, world.vi)
        if not all(_natural(v) for v in quantities):
            raise InvalidTurn("quantite_de_monde_invalide")
        if black_hole and (world.owner is not None or any(quantities)):
            raise InvalidTurn("trou_noir_non_vide")
        if world.mining_capacity > 10:
            raise InvalidTurn("capacite_miniere_invalide")
        if isinstance(world, PlunderedWorld):
            if world.kind != "ordinaire":
                raise UnsupportedScenario("historique_de_pillage_hors_tranche")
            if (not _natural(world.plunder_count) or not world.plunder_count
                    or not _natural(world.plunder_countdown) or world.plunder_countdown > 4):
                raise InvalidTurn("historique_de_pillage_invalide")
        if isinstance(world, NamedWorld):
            if world.kind != "ordinaire":  # NBL-D333
                raise UnsupportedScenario("nommage_monde_hors_tranche")
            if not valid_world_name(world.name):
                raise InvalidTurn("nom_de_monde_invalide")
        if world.owner is not None and world.population == 0:
            raise InvalidTurn("monde_possede_sans_population")
        if world.owner is not None and world.mining_capacity:
            if not isinstance(world, MiningWorld):
                raise InvalidTurn("compteur_mine_requis")
        if isinstance(world, MiningWorld):
            if world.owner is None or not world.mining_capacity or not _natural(world.possession_turns):
                raise InvalidTurn("compteur_mine_invalide")
            if world.active is not None:
                maximum = min(world.industries, world.population, world.mp)
                if not _natural(world.active) or world.active > maximum:
                    raise InvalidTurn("industrie_active_miniere_invalide")
        if (not isinstance(world.coordinates, tuple) or len(world.coordinates) != 2
                or not all(_natural(v) for v in world.coordinates)):
            raise InvalidTurn("coordonnees_invalides")
        if (not isinstance(world.links, tuple) or not 1 <= len(world.links) <= 8
                or any(not _label(link) for link in world.links)
                or len(set(world.links)) != len(world.links)
                or any(link == world.id or link not in worlds for link in world.links)):
            raise InvalidTurn("liaison_invalide")
    if any(world.id not in worlds[link].links for world in worlds.values() for link in world.links):
        raise InvalidTurn("liaison_non_reciproque")
    for fleet in fleets.values():
        if fleet.world not in worlds:
            raise InvalidTurn("position_de_flotte_inconnue")
        if worlds[fleet.world].kind == "trou_noir":
            raise UnsupportedScenario("flotte_sur_trou_noir_hors_tranche")
        if fleet.owner is None:
            if (fleet.peaceful is not False or not all(_natural(v) for v in (fleet.vc, fleet.vt, fleet.cargo_mp))
                    or fleet.cargo_mp):
                raise UnsupportedScenario("flotte_neutre_non_vide_ou_en_paix")
            continue
        stance_allowed = fleet.peaceful is True or fleet.peaceful is False
        if fleet.owner not in players or not stance_allowed:
            raise UnsupportedScenario("flotte_neutre_ou_en_guerre")
        if not all(_natural(v) for v in (fleet.vc, fleet.vt, fleet.cargo_mp)):
            raise InvalidTurn("quantite_de_flotte_invalide")
        if fleet.cargo_mp > fleet.vc + fleet.vt * players[fleet.owner].car:
            raise InvalidTurn("cargaison_hors_capacite")
    if not valid_inventory(state.treasures):
        raise InvalidTurn("inventaire_de_tresors_invalide")
    try:
        check_ledger(state.exploration,
                     explorers={p.id for p in players.values() if p.role == "explorateur"},
                     ordinary_worlds={w.id for w in worlds.values() if w.kind == "ordinaire"},
                     players=players.keys(), worlds=worlds.keys(),
                     owners={w.id: w.owner for w in worlds.values()})
    except ValueError as error:
        raise InvalidTurn(str(error)) from error
    if any(
            not worlds[ident].mining_capacity and advance >= 7 for ident, _, advance in state.exploration.mining):
        # Sur une capacité nulle, un compteur de 7 aurait déjà donné la capacité 1.
        raise InvalidTurn("avance_miniere_meva_invalide")
    check_converts(state.converts, players, worlds, released=ANY_OWNED)
    check_robots(state.robots, worlds)
    if {c.world for c in state.converts} & set(state.robots):
        raise InvalidTurn("convertis_sur_monde_robotise")  # NBL-D334, NBL-D335.
    check_bombs(state.bombs, worlds, fleets)
    carriers = frozenset()
    population = check_population_cargo(state.population_cargo, players, fleets, carriers)
    check_convert_cargo(state.convert_cargo, players, fleets, population)
    check_robot_cargo(state.robot_cargo, players, fleets, population, carriers)
    try:
        check_jihad_ledger(state.jihad, {p.id: p.role for p in players.values()}, worlds,
                           last_turn=state.turn - 1)
    except JihadLedgerError as error:
        raise InvalidTurn(str(error)) from error
    for item in state.treasures or ():
        if item.location is TreasureLocation.WORLD:
            holder = worlds.get(item.holder)
            if holder is None:
                raise InvalidTurn("contenant_de_tresor_inconnu")
            if holder.kind != "ordinaire":
                raise UnsupportedScenario("contenant_de_tresor_hors_tranche")
        else:
            holder = fleets.get(item.holder)
            if holder is None:
                raise InvalidTurn("contenant_de_tresor_inconnu")
    # Vérifier l'état d'ouverture. Le profil de capture revérifie l'éligibilité
    # des familles avec le détenteur final avant d'attribuer les points.
    if state.treasures:
        if collection_outside_slice(
            state.treasures, players, worlds):
            raise UnsupportedScenario("famille_de_tresors_hors_tranche")
    return players, worlds, fleets
