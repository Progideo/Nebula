"""Résolution d'un tour : la suite des phases, dans l'ordre de R02 § VIII.1 pp. 46–47.

Le jeu numérote ses phases par « poids ». Chaque phase est dans `phases/` ; `turn.frame` en garde le résultat pour le
compte rendu et l'historique.
"""

from dataclasses import replace

from .phases import (
    arrivals, bombs, cargo, combat, conquest, control, faith, movement, opening, production, robots, scoring, upkeep,
)
from .phases.mines import follow_mines
from .result import DrawSource, Resolution
from .state import FrozenOrders, Snapshot


def resolve_turn(state: Snapshot, batch: FrozenOrders, source: DrawSource) -> Resolution:
    """Résout un tour, ou lève sans résultat partiel.

    `source(clé, borne)` fournit les tirages au sort : mêmes entrées et mêmes tirages, même résultat. Une partie appelle
    `fallback.resolve_turn`, qui rend sans effet un ordre non prévu au lieu de lever (NBL-D339).
    """
    turn = opening.open_turn(state, batch, source)
    opening.overpopulation(turn)
    turn.frame("initialisation")
    opening.declarations(turn)
    turn.frame("1")
    control.control_orders(turn)
    production.probes(turn)
    turn.frame("2")
    production.constructions(turn)
    turn.frame("3")
    production.raise_caps(turn)
    turn.frame("4")
    arrivals.arrivals(turn)
    turn.frame("5")
    production.build_industries(turn)
    turn.frame("6")
    production.convert_ships_to_industries(turn)
    turn.frame("7")
    cargo.unload_mp(turn)
    turn.frame("8")
    faith.unload_pc(turn)
    turn.frame("9")
    cargo.unload_treasures(turn)
    turn.frame("10")
    cargo.transfer_ships(turn)
    turn.frame("11")
    cargo.load_treasures(turn)
    turn.frame("12")
    production.develop_worlds(turn)
    turn.frame("12")
    cargo.load_people(turn)
    cargo.load_mp(turn)
    turn.frame("13")
    fight(turn)
    turn.frame("14")
    bombs.build_bombs(turn)
    conquest.thing_acts(turn)
    faith.conversion(turn)
    conquest.captures(turn)
    turn.frame("capture")
    conquest.name_worlds(turn)
    conquest.plunder_worlds(turn)
    turn.frame("16")
    conquest.piracy(turn)
    turn.frame("piratage")
    conquest.gifts(turn)
    turn.frame("17")
    upkeep.maintain_worlds(turn)
    turn.frame("mise_au_point")
    return scoring.close_turn(turn, scoring.score_players(turn))


def fight(turn) -> None:
    """Poids 14 : tirs, déplacements, attaques de robots, puis bombes."""
    battle = combat.shoot(turn)
    movement.movements(turn, battle)
    if battle.robot_attacks:
        start = len(turn.events)
        humans = {ident: world.population for ident, world in turn.worlds.items() if ident not in turn.robotized}
        robots.robot_attacks(turn, battle.robot_attacks, battle.fleets)
        faith.apply_faith_deaths(turn, start, humans)
    owners = turn.owners()
    bombs.drop_bombs(turn)
    scoring.score_destructions(turn, battle, owners)
    neutralize_emptied_worlds(turn)
    follow_mines(turn, battle.owners, turn.captured - battle.captured)


def neutralize_emptied_worlds(turn) -> None:
    """Un monde vidé par des chargements reste à son propriétaire jusqu'ici (NBL-D447)."""
    for ident, world in turn.worlds.items():
        if world.owner is not None and not world.population:
            turn.worlds[ident] = replace(world, owner=None)
            turn.robotized.discard(ident)
            turn.event("14", "monde_vide_apres_chargement", ident, world.owner)
