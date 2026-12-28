"""Mise au point de fin de tour : croissance, extraction, industries actives et compteurs (R02 § VIII.1 p. 47)."""

from dataclasses import dataclass, field, replace

from nebula.regles.blockade_turn import BlockadeWindow
from nebula.regles.errors import UnsupportedScenario
from nebula.regles.jihad_turn import settle_counters
from nebula.regles.mining import settle_meva_mine, settle_ordinary_mine, transfer_mine
from nebula.regles.state import MiningWorld, PlunderedWorld, retyped_world


@dataclass
class Upkeep:
    """Ce que la mise au point lit pour tous les mondes, et les avances de mine qu'elle laisse au tour suivant."""

    owners: dict  # Propriétaires à l'ouverture du tour.
    possession: dict  # Compteurs de possession à l'ouverture.
    advances: dict  # Avances de mine à l'ouverture (MEVA).
    pending: dict  # {monde: (propriétaire, avance)} après les MEVA du tour.
    growth: dict  # VC de MEVA qui accélèrent la croissance.
    bombed: set
    next_mines: dict = field(default_factory=dict)


def maintain_worlds(turn) -> None:
    state = turn.state
    # Le blocage des industries se lit sur les orbites et les alliances de la fin du tour (NBL-D50, NBL-D103).
    turn.blockades = BlockadeWindow(turn.worlds, turn.fleets, turn.alliances or ())
    upkeep = Upkeep(
        owners={world.id: world.owner for world in state.worlds},
        possession={world.id: getattr(world, "possession_turns", 0) for world in state.worlds},
        advances={ident: advance for ident, _, advance in state.exploration.mining},
        pending={ident: (owner, advance) for ident, owner, advance in turn.exploration.mining},
        growth=dict(turn.exploration.growth),
        bombed={event.subject for event in turn.events if event.kind == "monde_bombe"})
    for world in turn.worlds.values():
        turn.worlds[world.id] = maintain_world(turn, upkeep, world)
    turn.jihads = settle_counters(turn.jihads, turn.worlds.values(), turn.events)
    turn.exploration = replace(turn.exploration, mining=tuple(
        (ident, owner, advance) for ident, (owner, advance) in sorted(upkeep.next_mines.items())))


def maintain_world(turn, upkeep, world):
    """Rend le monde tel que le tour suivant l'ouvrira."""
    advance = None  # Avance de mine d'une MEVA, si le monde n'a pas changé de mains ce tour.
    if world.id in upkeep.pending:
        if world.owner is not None and not changed_hands(turn, upkeep, world):
            advance = upkeep.pending[world.id][1]
        elif world.id not in upkeep.bombed:  # Une bombe efface aussi l'avance (NBL-D388).
            world = transfer_advance(turn, upkeep, world)
    population = grown_population(turn, upkeep, world)
    settle_converted_growth(turn, world, population)
    mine = None
    if advance is not None:
        world, mine = extract_advanced_mine(turn, upkeep, world, advance)
    elif isinstance(world, MiningWorld) and world.id not in turn.captured:
        mine = settle_ordinary_mine(world.mining_capacity, world.possession_turns, free_workers(turn, world),
                                    gifted=world.id in turn.gifted)
    return settled_world(turn, world, population, mine)


def settled_world(turn, world, population, mine):
    """Applique la croissance et le décompte de la mine, `None` sans mine, et compte les industries actives."""
    if mine is not None and mine.capacity > world.mining_capacity:
        record_capacity(turn, world, mine.capacity)
    if population > world.population:
        turn.event("mise_au_point", "croissance", world.id, amount=population - world.population)
    changes = {"population": population}
    if isinstance(world, PlunderedWorld) and world.id not in turn.plundered:
        changes["plunder_countdown"] = max(0, world.plunder_countdown - 1)
    if mine is None:
        return replace(world, active=turn.blockades.active(world, population), **changes)
    if mine.extracted:
        turn.event("mise_au_point", "extraction_mp", world.id, world.owner, amount=mine.extracted)
    mp = world.mp + mine.extracted
    # Toute la population compte pour les industries actives, comme sur un monde sans mine (NBL-D387).
    active = turn.blockades.restrict(world, min(world.industries, mp, population))
    return replace(world, active=active, mp=mp, mining_capacity=mine.capacity, possession_turns=mine.possession_turns,
                   **changes)


def changed_hands(turn, upkeep, world) -> bool:
    return world.owner != upkeep.owners[world.id] or world.id in turn.captured or world.id in turn.gifted


def record_capacity(turn, world, capacity) -> None:
    turn.event("mise_au_point", "augmentation_capacite_miniere", world.id, world.owner,
               amount=capacity - world.mining_capacity)


def transfer_advance(turn, upkeep, world):
    """Mine d'un monde neutre, pris ou offert : le gain du poids 12 est acquis, le compteur repart (NBL-D390)."""
    advance = upkeep.pending[world.id][1]
    capacity, kept = transfer_mine(world.mining_capacity, upkeep.possession[world.id],
                                   upkeep.advances.get(world.id, 0), advance)
    if capacity > world.mining_capacity:
        record_capacity(turn, world, capacity)
        world = (replace(world, mining_capacity=capacity) if world.owner is None else
                 retyped_world(world, mining=True, possession_turns=0, mining_capacity=capacity))
    if world.owner is None and upkeep.owners[world.id] is None:
        kept = advance  # Toujours neutre : les tours d'avance déjà comptés le restent.
    if kept:
        upkeep.next_mines[world.id] = (world.owner, kept)
    return world


def grown_population(turn, upkeep, world) -> int:
    """10 % de croissance, plus 2,5 % par VC de MEVA ; la fraction d'habitant se tire au sort.

    Ni les robots, ni les mondes neutres, pris ou pillés ce tour ne croissent (NBL-D72, NBL-D385).
    """
    if (world.owner is None or world.population >= world.cap or world.id in turn.robotized
            or world.id in turn.captured or world.id in turn.plundered):
        return world.population
    bonus = upkeep.growth.get(world.id, 0)
    # Par quarantièmes avec une MEVA, sinon par dixièmes : la borne du tirage fait partie de la partie rejouée.
    parts, bound, label = (4 + bonus, 40, "croissance_meva") if bonus else (1, 10, "croissance")
    births, remainder = divmod(world.population * parts, bound)
    if remainder and world.population + births < world.cap:
        births += turn.draw(turn.key("mise_au_point", label, world.id), bound) < remainder
    return min(world.cap, world.population + births)


def settle_converted_growth(turn, world, population) -> None:
    """Les enfants d'un monde entièrement converti sont convertis, et eux seuls (R02 § III.1.5 p. 8)."""
    if world.id in turn.converts:
        faith, count = turn.converts[world.id]
        if count > population:
            raise UnsupportedScenario("convertis_au_dela_de_la_population")
        if count == world.population:
            turn.converts[world.id] = (faith, population)


def free_workers(turn, world) -> int:
    """Habitants libres pour extraire des MP. Un monde pillé n'extrait rien, mais son compteur avance (NBL-D17).

    Qui naît ce tour n'extrait pas encore (NBL-D387), ni les robots construits ce tour (NBL-D79).
    """
    if world.id in turn.plundered or getattr(world, "plunder_countdown", 0) > 1:
        return 0
    idle = turn.construction_workers[world.id] + turn.built_robots[world.id]
    return max(0, min(turn.crews[world.id] - idle, world.population))


def extract_advanced_mine(turn, upkeep, world, advance):
    """Mine avancée par une MEVA. Rend le monde, devenu une mine si sa capacité vient de naître, et le décompte."""
    mine = settle_meva_mine(world.mining_capacity, getattr(world, "possession_turns", None),
                            upkeep.advances.get(world.id, 0), advance, free_workers(turn, world), immediate=True)
    upkeep.next_mines[world.id] = (world.owner, mine.advance)
    if mine.possession_turns is None:
        return world, None  # Capacité toujours nulle : l'avance attend au registre.
    if not isinstance(world, MiningWorld):
        world = retyped_world(world, mining=True, possession_turns=0)
    return world, mine
