"""Combats de robots : contre des habitants, ou entre robots de plusieurs joueurs (poids 5 et 14)."""

from collections import Counter, defaultdict
from dataclasses import replace

from ..conversion import clash_robots
from .cargo import trim_cargo


def robots_lost(humans, robots, home=False) -> int:
    """Quatre humains détruisent un robot. Le reste en détruit un aussi (NBL-D397), ou est arrondi au plus proche quand
    des robots construits sur place attaquent leur propre monde (`home`)."""
    return min(robots, (humans + (2 if home else 3)) // 4)


def robot_attacks(turn, attacks, before_fire) -> None:
    """Poids 14 : des flottes transforment des VC en robots, deux par VC, et les lancent sur leur monde d'orbite.

    Les VC perdus sous le feu du même poids se prennent d'abord sur ceux qui devaient se transformer (NBL-D85).
    `before_fire` : ces flottes avant les tirs.
    """
    forces = defaultdict(Counter)
    for order in sorted(attacks, key=lambda order: order.id):
        fleet = turn.fleets[order.subject]
        robots = 2 * max(0, order.amount // 2 - (before_fire[fleet.id].vc - fleet.vc))
        if not robots:
            turn.outcome(order, "vc_d_attaque_insuffisants" if fleet.vc + fleet.vt else "flotte_vide")
            continue
        turn.fleets[fleet.id] = replace(fleet, vc=fleet.vc - robots // 2)
        turn.outcome(order)
        turn.event("14", "attaque_robots", fleet.id, order.player, fleet.world, robots)
        trim_cargo(turn, "14", fleet.id)
        forces[fleet.world][order.player] += robots
    for ident, by_player in sorted(forces.items()):
        if len(by_player) > 1:
            concurrent_robot_attacks(turn, ident, by_player)
        else:
            (attack,) = by_player.items()
            robot_assault(turn, ident, attack)


def robot_attack_clash(forces, world_owner=None, world_robots=0):
    """Combat entre les robots de plusieurs joueurs, `{joueur: robots}`, et ceux du monde s'il en a (NBL-D201).

    Le plus nombreux garde sa force moins la somme des autres ; à égalité en tête, personne. Rend `(vainqueur,
    survivants, [(joueur, adversaire, robots détruits)])`, l'adversaire étant la plus forte des autres forces.
    """
    total = Counter(forces)
    if world_owner is not None and world_robots:
        total[world_owner] += world_robots
    clash = clash_robots(dict(total))
    losses = []
    for player in sorted(total):
        lost = total[player] - (clash.robots if player == clash.winner else 0)
        if lost:
            rival = min((other for other in total if other != player), key=lambda other: (-total[other], other))
            losses.append((player, rival, lost))
    return clash.winner, clash.robots, losses


def concurrent_robot_attacks(turn, ident, forces, phase="14", emptied="monde_vide_apres_attaque"):
    """Robots de plusieurs joueurs sur un même monde. Rend le vainqueur du combat entre robots, ou `None`.

    Sur un monde robotisé, le vainqueur prend le monde avec ses survivants ; sans vainqueur, il devient neutre et vide.
    Ailleurs, les survivants attaquent ensuite les habitants comme une attaque seule. `emptied` : nom de l'évènement
    d'un monde vidé.
    """
    world = turn.worlds[ident]
    held = ident in turn.robotized
    garrison = (world.owner, world.population) if held else ()
    winner, survivors, losses = robot_attack_clash(forces, *garrison)
    for player, rival, lost in losses:
        turn.event(phase, "robots_detruits", ident, player, rival, lost)
    if not held:
        if survivors:
            robot_assault(turn, ident, (winner, survivors), (phase, emptied))
        return winner if survivors else None
    if survivors:
        if world.owner != winner:
            turn.captured.add(ident)
            turn.event(phase, "capture_robots", ident, winner, world.owner)
        turn.worlds[ident] = replace(world, owner=winner, population=survivors)
        return winner
    turn.robotized.discard(ident)
    leader = min(forces, key=lambda player: (-forces[player], player))
    turn.event(phase, emptied, ident, leader, world.owner)
    turn.worlds[ident] = replace(world, owner=None, population=0)
    return None


def robot_assault(turn, ident, attack, names=("14", "monde_vide_apres_attaque"), *, home=False) -> None:
    """Robots d'un seul joueur, `attack = (joueur, robots)`, arrivés sur un monde (R02 § VI.5.1 pp. 31–32).

    Sur son monde robotisé, ils s'ajoutent. S'il en reste après le combat, le monde est robotisé et passe au joueur avec
    ses protections, même sous des vaisseaux en guerre. `names` : phase, et évènement d'un monde vidé.
    """
    player, robots = attack
    phase, emptied = names
    world = turn.worlds[ident]
    if ident in turn.robotized and world.owner == player:
        turn.worlds[ident] = replace(world, population=world.population + robots)
        turn.event(phase, "renfort_robots", ident, player, amount=robots)
        return
    fight = fight_garrison if ident in turn.robotized else fight_inhabitants
    survivors, defenders = fight(turn, world, attack, phase, home)
    if defenders:
        turn.worlds[ident] = replace(world, population=defenders)
        return
    if survivors:
        turn.robotized.add(ident)
        if world.owner != player:
            turn.captured.add(ident)
            turn.event(phase, "capture_robots", ident, player, world.owner)
        elif phase == "5":
            turn.event(phase, "robotisation_par_dechargement", ident, player)
    else:
        turn.robotized.discard(ident)
        turn.event(phase, emptied, ident, player, world.owner)
    turn.worlds[ident] = replace(world, owner=player if survivors else None, population=survivors)


def fight_garrison(turn, world, attack, phase, home):
    """Robots contre robots : le plus nombreux garde la différence. Rend (attaquants, défenseurs) restants."""
    player, robots = attack
    clash = clash_robots({player: robots, world.owner: world.population})
    lost = min(robots, world.population)
    turn.event(phase, "robots_detruits", world.id, world.owner, player, lost)
    turn.event(phase, "robots_detruits", world.id, player, world.owner, lost)
    return (clash.robots, 0) if clash.winner == player else (0, clash.robots)


def fight_inhabitants(turn, world, attack, phase, home):
    """Un robot tue quatre habitants, et réciproquement. Rend (attaquants, défenseurs) restants."""
    player, robots = attack
    killed, lost = min(world.population, 4 * robots), robots_lost(world.population, robots, home)
    if killed:
        turn.event(phase, "populations_tuees", world.id, player, world.owner, killed)
    if lost:
        turn.event(phase, "robots_detruits", world.id, player, world.owner, lost)
    return robots - lost, world.population - killed
