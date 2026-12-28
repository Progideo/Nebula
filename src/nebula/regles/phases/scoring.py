"""Points du tour, puis assemblage et contrôle du résultat."""

from dataclasses import replace
from types import MappingProxyType

from ..destruction_scores import Destruction, Drop, destruction_motives, holy_destruction, trace_kind
from ..errors import InvalidTurn, UnsupportedScenario
from ..espionage import take_surveys
from ..exploration_turn import settle_explorers
from ..jihad_turn import is_corrupted
from ..merchant_turn import pc_points, trade_points
from ..orders import Action
from ..result import Resolution, Score
from ..state import BombLedger, ConvertCargo, Converts, PopulationCargo, RobotCargo
from ..people_checks import (
    check_convert_cargo, check_converts, check_population_cargo, check_robot_cargo, check_robots,
)
from ..treasure_inventory import collection_motives, collection_outside_slice, treasure_motives

MARTYR_POINTS = 2
# Évènements des destructions par les robots ou par une bombe : (moyen, nature) pour les points.
EVENT_DESTRUCTIONS = MappingProxyType({
    "populations_tuees": ("robots", "populations"),
    "populations_comptees": ("robots", "populations"),
    "populations_tuees_par_bombe": ("bombe", "populations"),
    "industries_detruites_par_bombe": ("bombe", "industries"),
    "protections_detruites_par_bombe": ("bombe", "vaisseaux"),
})


def complete_destructions(entries, events) -> list:
    """Destructions des tirs (`entries`), puis celles des robots et des bombes, lues dans le journal."""
    found = list(entries)
    for event in events:
        if event.phase == "5" and event.kind == "populations_tuees":
            continue  # Au poids 5, `populations_comptees` les remplace (NBL-D465).
        if event.kind in EVENT_DESTRUCTIONS and event.amount and event.player is not None:
            means, nature = EVENT_DESTRUCTIONS[event.kind]
            found.append(Destruction(event.player, means, nature, event.amount, event.target, event.subject))
    return found


def score_destructions(turn, battle, bomb_owners) -> None:
    """Points des destructions, selon la classe de l'auteur, le moyen et le Jihad (barème de `destruction_scores`).

    `bomb_owners` : propriétaire de chaque monde bombé au moment du largage.
    """
    roles = {player.id: player.role for player in turn.players.values()}
    aims = turn.aims

    def corrupted(aim, ident):
        return is_corrupted(battle.corruption.get(ident), battle.owners.get(ident), aim)

    decided = [replace(entry, holy=holy_destruction(entry, roles[entry.author], aims, corrupted))
               for entry in complete_destructions(battle.destructions, turn.events)]
    for entry in decided:  # Traces non publiées.
        turn.event("14", trace_kind(entry), entry.site, entry.author, entry.victim, entry.count)
    drops = [Drop(event.player, event.target, bomb_owners.get(event.target),
                  event.player in aims and corrupted(aims[event.player], event.target))
             for event in turn.events if event.kind == "largage_bombe"]
    turn.destruction_motives = destruction_motives(decided, drops, roles, aims)


def score_players(turn) -> tuple[Score, ...]:
    """Le total de chaque joueur et le détail de ses points du tour, dans l'ordre où le compte rendu les montre."""
    trade = trade_points(turn.state.game, turn.state.turn, turn.events, turn.trade_markets, turn.players, turn.draw)
    unloaded = pc_points(turn.events, turn.players)
    if turn.treasures and collection_outside_slice(turn.treasures, turn.players, turn.worlds):
        raise UnsupportedScenario("famille_de_tresors_hors_tranche")
    treasures = treasure_points(turn)
    scores = []
    for player in turn.players.values():
        if player.role == "empereur":
            motives = emperor_motives(turn, player)
        elif trade[player.id] or unloaded[player.id]:
            motives = (("livraisons_mp", trade[player.id]), ("dechargements_pc", unloaded[player.id]))
            motives = tuple(motive for motive in motives if motive[1])
        elif player.role == "pirate":
            motives = (("flottes_possedees", 5 * sum(fleet.owner == player.id for fleet in turn.fleets.values())),)
        elif player.role == "missionnaire":
            motives = missionary_motives(turn, player)
        elif player.role == "robotron":
            motives = robotron_motives(turn, player)
        else:
            motives = ()
        motives += common_motives(turn, player) + treasures[player.id]
        if turn.thing_points.get(player.id):
            motives += (("la_chose", turn.thing_points[player.id]),)
        scores.append(Score(player.id, player.score + sum(points for _, points in motives), motives))
    return tuple(scores)


def treasure_points(turn) -> dict[str, tuple]:
    if not turn.treasures:
        return dict.fromkeys(turn.players, ())
    held = treasure_motives(turn.treasures, turn.players, turn.worlds, turn.fleets)
    collected = collection_motives(turn.treasures, turn.players, turn.worlds, turn.fleets,
                                   final=turn.state.turn == turn.state.final_turn)
    return {ident: held.get(ident, ()) + collected.get(ident, ()) for ident in turn.players}


def owned_worlds(turn, player) -> list:
    return [world for world in turn.worlds.values() if world.owner == player.id]


def aboard_of(turn, player, *cargoes) -> int:
    """Passagers des flottes d'un joueur : ils comptent dans ses populations et ses convertis (NBL-D394)."""
    return sum(count for cargo in cargoes for ident, count in cargo.items() if turn.fleets[ident].owner == player.id)


def emperor_motives(turn, player) -> tuple:
    """Un point pour dix habitants, robots exceptés, et par industrie, industrie active et point de capacité minière."""
    owned = owned_worlds(turn, player)
    people = (sum(world.population for world in owned if world.id not in turn.robotized)
              + aboard_of(turn, player, turn.population_cargo, turn.convert_cargo))
    return (("populations", people // 10),
            ("industries", sum(world.industries for world in owned)),
            ("industries_actives", sum(world.active for world in owned)),
            ("capacite_miniere", sum(world.mining_capacity for world in owned)))


def missionary_motives(turn, player) -> tuple:
    """R02 § VI.4 p. 29. Un monde entièrement converti compte quelle que soit la Foi de ses convertis (NBL-D455)."""
    owned = owned_worlds(turn, player)
    whole = sum(0 < world.population == turn.converts.get(world.id, (None, 0))[1] for world in owned)
    faithful = (sum(count for faith, count in turn.converts.values() if faith == player.id)
                + aboard_of(turn, player, turn.convert_cargo))
    return ("mondes_possedes", 5 * len(owned)), ("mondes_convertis", 20 * whole), ("convertis", faithful // 10)


def robotron_motives(turn, player) -> tuple:
    """R02 § VI.5 p. 31. Tous ses motifs sont publiés à chaque tour, même à zéro."""
    points = turn.destruction_motives[player.id]
    robotized = sum(world.id in turn.robotized for world in owned_worlds(turn, player))
    return (("vaisseaux_detruits", points["vaisseaux_detruits"]),
            ("mondes_robotises", 20 * robotized),
            ("populations_detruites", points["populations_detruites"]),
            ("bombes_larguees", points["bombes_larguees"]),
            ("industries_detruites", points["industries_detruites"]))


def common_motives(turn, player) -> tuple:
    """Motifs que toute classe peut avoir, publiés seulement s'ils ne sont pas nuls."""
    motives = ()
    if player.role != "robotron":
        points = turn.destruction_motives[player.id]
        motives = tuple((motive, points.get(motive, 0)) for motive in (
            "bombes_larguees", "populations_detruites", "destructions_en_combat", "destructions_en_jihad"))
    motives += (("martyrs", MARTYR_POINTS * turn.martyrs[player.id]), ("pillages", turn.plunder_points[player.id]))
    return tuple(motive for motive in motives if motive[1])


def close_turn(turn, scores) -> Resolution:
    """Assemble le résultat, le contrôle comme un état d'ouverture, puis ajoute espionnage et exploration."""
    result = assemble(turn, scores)
    surveys = take_surveys(result, tuple(order for order in turn.orders if order.action is Action.SPY), turn.draw)
    if surveys:
        result = replace(result, draws=tuple(turn.draws), surveys=surveys)
    check_result(result)
    motives, exploration = settle_explorers(result, turn.exploration, turn.meva_points)
    scores = tuple(
        replace(score, total=score.total + sum(points for _, points in motives[score.player]),
                motives=score.motives + motives[score.player]) if score.player in motives else score
        for score in result.scores)
    return replace(result, scores=scores, exploration=exploration)


def assemble(turn, scores) -> Resolution:
    state = turn.state
    converts = tuple(Converts(ident, faith, count) for ident, (faith, count) in sorted(turn.converts.items()))
    check_converts(converts, turn.players, turn.worlds, released=turn.gifted)
    if set(turn.converts) & turn.robotized:
        raise InvalidTurn("convertis_sur_monde_robotise")  # Garde interne : les robots ont tué tous les convertis.
    return Resolution(
        state.game, state.turn, state.revision, state.profile, tuple(turn.players.values()), tuple(turn.phases),
        tuple(turn.outcomes), tuple(turn.events), tuple(turn.draws), scores, turn.plunderers, turn.mp_loaders,
        turn.treasures, converts=converts, jihad=turn.jihads, robots=tuple(sorted(turn.robotized)),
        bombs=BombLedger(tuple(sorted(turn.bomb_carriers)), tuple(sorted(turn.bombed_worlds))),
        population_loading_grants=turn.population_loaders, population_unloading_grants=turn.population_unloaders,
        population_cargo=tuple(PopulationCargo(ident, count) for ident, count in loaded(turn.population_cargo)),
        convert_cargo=tuple(ConvertCargo(ident, turn.fleets[ident].owner, count)
                            for ident, count in loaded(turn.convert_cargo)),
        robot_cargo=tuple(RobotCargo(ident, count) for ident, count in loaded(turn.robot_cargo)),
        alliance_grants=turn.alliances)


def loaded(cargo) -> list:
    return sorted((ident, count) for ident, count in cargo.items() if count)


def check_result(result) -> None:
    """Le tour suivant s'ouvrira sur cet état : il doit respecter les mêmes règles."""
    fleets = {fleet.id: fleet for fleet in result.final.fleets}
    players = {player.id: player for player in result.players}
    check_convert_cargo(result.convert_cargo, players, fleets,
                        check_population_cargo(result.population_cargo, players, fleets))
    check_robot_cargo(result.robot_cargo, players, fleets,
                      check_population_cargo(result.population_cargo, players, fleets))
    check_robots(result.robots, {world.id: world for world in result.final.worlds})


