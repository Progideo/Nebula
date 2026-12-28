"""Mondes et flottes d'une partie CRUEL, comme l'outil de création des parties d'origine (NBL-D470).

Les mondes sont plus peuplés et leurs industries jamais sans défense. Autour des départs, l'égalité est plus stricte que dans une
partie standard : mêmes industries, même capacité minière, populations presque égales, même nombre de flottes neutres par couronne.
"""

from collections import Counter
from dataclasses import replace

from nebula.regles.state import Fleet, World
from .galaxy import DraftGalaxy
from .start_balance import surroundings

_CAPS, _CAP_WEIGHTS = ((20, 99), (70, 149), (120, 199), (150, 299)), (3, 4, 2, 1)
_MINES = (15, 22, 25, 10, 10, 8, 3, 3, 2, 2)  # Capacités minières de 0 à 9, pour cent mondes : comme dans une partie standard.
_MOST_INDUSTRIES, _MOST_MINING = 4, 9
_POPULATION_STEP, _POPULATION_MARGIN, _POPULATION_FLOOR = 25, 20, 50
_NEAR_FLEETS = 3  # Flottes neutres à un saut ; au moins autant à trois sauts.


def draw_world(world: World, rng) -> World:
    """Un monde neutre tiré à neuf."""
    cap = rng.randint(*rng.choices(_CAPS, _CAP_WEIGHTS)[0])
    mining = rng.choices(range(len(_MINES)), _MINES)[0]
    industries = rng.randint(1, _MOST_INDUSTRIES) if rng.randrange(7) < 2 else 0
    vi = vp = 0
    if industries:
        vi, vp = (rng.randint(1, 2) if rng.randrange(3) < 2 else 0 for _ in range(2))
        if not vi and not vp:
            vi = 1
        mining = mining or rng.randint(1, 2)
    return replace(world, cap=cap, population=rng.randint(3, cap - 1), mp=rng.randint(0, 7), industries=industries, vi=vi, vp=vp,
                   mining_capacity=mining)


def _rings(galaxy: DraftGalaxy) -> dict[str, tuple[tuple[str, ...], ...]]:
    """Pour chaque départ : mondes à un saut, à deux, puis à trois sans ceux qui sont aussi à trois sauts d'un autre."""
    one, two, three = (surroundings(galaxy, jumps) for jumps in (1, 2, 3))
    third = {home: set(three[home]) - set(two[home]) for home in galaxy.starts}
    shared = Counter(world for worlds in third.values() for world in worlds)
    return {home: (one[home], tuple(sorted(set(two[home]) - set(one[home]))),
                   tuple(sorted(world for world in third[home] if shared[world] == 1))) for home in galaxy.starts}


def share_cruel_fleets(galaxy: DraftGalaxy, fleets: list[Fleet], neutral: list[str], rng) -> list[Fleet]:
    """Flottes neutres : trois à un saut de chaque départ, la moyenne à deux sauts, la moyenne à trois sauts (trois au moins)."""
    rings = _rings(galaxy)
    around = {world for home in rings.values() for ring in home for world in ring}
    away = [world for world in neutral if world not in around]
    places = {fleet.id: fleet.world for fleet in fleets if fleet.owner is None}
    at = {}
    for name, world in places.items():
        at.setdefault(world, []).append(name)
    held = {(home, rank): [name for world in ring for name in at.get(world, ())]
            for home, found in rings.items() for rank, ring in enumerate(found)}

    def mean(rank):
        return sum(len(names) for (_, at_rank), names in held.items() if at_rank == rank) // len(rings)

    wanted = (_NEAR_FLEETS, mean(1), max(_NEAR_FLEETS, mean(2)))
    spare = [name for name, world in places.items() if world not in around]
    for (_, rank), names in held.items():  # D'abord ce qui est en trop : la réserve doit suffire à compléter les autres.
        while len(names) > wanted[rank]:
            spare.append(names.pop(rng.randrange(len(names))))
            if away:
                places[spare[-1]] = rng.choice(away)
    for (home, rank), names in held.items():
        while len(names) < wanted[rank] and spare and rings[home][rank]:
            names.append(spare.pop(rng.randrange(len(spare))))
            places[names[-1]] = rng.choice(rings[home][rank])
    return [replace(fleet, world=places.get(fleet.id, fleet.world)) for fleet in fleets]


def level_cruel(galaxy: DraftGalaxy, worlds: dict[str, World], rng) -> None:
    """Égalise industries, populations et capacités minières à trois sauts au plus de chaque départ. Modifie `worlds`."""
    near = {home: [world for ring in rings for world in ring] for home, rings in _rings(galaxy).items()}

    def total(home, name):
        return sum(getattr(worlds[world], name) for world in near[home])

    def mean(name):
        return sum(total(home, name) for home in near) // len(near)

    wanted = mean("industries")
    for home in near:
        _level_industries(worlds, near[home], wanted - total(home, "industries"), rng)
    wanted = mean("population") + 1
    for home in near:
        _level_population(worlds, near[home], wanted - total(home, "population"), rng)
    wanted = mean("mining_capacity") + 1
    for home in near:
        _level_mining(worlds, near[home], wanted - total(home, "mining_capacity"), rng)


def _level_industries(worlds, names, missing: int, rng) -> None:
    while missing:
        open_ones = [n for n in names if (worlds[n].industries < _MOST_INDUSTRIES if missing > 0 else worlds[n].industries)]
        if not open_ones:
            return
        world = worlds[rng.choice(open_ones)]
        if missing < 0:
            taken = min(world.industries, -missing)
            missing += taken
            left = world.industries - taken
            world = replace(world, industries=left, **({} if left else {"vi": 0, "vp": 0}))
        else:
            added = min(_MOST_INDUSTRIES - world.industries, missing)
            if not world.industries:  # Un monde qui reçoit ses premières industries reçoit aussi une défense et une mine.
                world = replace(world, **{rng.choice(("vi", "vp")): rng.randint(1, 2)})
                if not world.mining_capacity:
                    world = replace(world, mining_capacity=rng.randint(1, 3))
            world = replace(world, industries=world.industries + added)
            missing -= added
        worlds[world.id] = world


def _level_population(worlds, names, missing: int, rng) -> None:
    while abs(missing) > _POPULATION_MARGIN:
        open_ones = names if missing > 0 else [n for n in names if worlds[n].population > _POPULATION_FLOOR]
        if not open_ones:
            return
        world, step = worlds[rng.choice(open_ones)], _POPULATION_STEP if missing > 0 else -_POPULATION_STEP
        worlds[world.id] = replace(world, population=world.population + step, cap=world.cap + max(0, step))
        missing -= step


def _level_mining(worlds, names, missing: int, rng) -> None:
    step = 1 if missing > 0 else -1
    while missing:
        open_ones = [n for n in names if (worlds[n].mining_capacity < _MOST_MINING if step > 0 else worlds[n].mining_capacity > 1)]
        if not open_ones:
            return
        world = worlds[rng.choice(open_ones)]
        worlds[world.id] = replace(world, mining_capacity=world.mining_capacity + step)
        missing -= step
