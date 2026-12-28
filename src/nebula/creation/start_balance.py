"""Répartition des richesses autour des départs, comme l'outil de création des parties d'origine (NBL-D466).

Chaque départ reçoit autant de flottes neutres que les autres à deux sauts au plus. Les mondes voisins valent ensuite la même
chose à 10 % près, puis les mondes à un ou deux sauts à 5 % près, en tirant de nouveau le moins bon ou le meilleur monde.
Le projet ajoute la couronne suivante : à trois sauts au plus, la valeur est la même à 5 % près.
"""

from collections import Counter
from typing import Callable

from nebula.regles.state import Fleet, World
from .galaxy import DraftGalaxy, distances

_ROUNDS = 100       # Retouches au plus pour un départ.
_PASSES = 5         # Un monde à trois sauts de deux départs compte pour les deux : retoucher l'un dérègle l'autre.
_RAISES, _CUTS = 5, 100  # Tirages au plus pour un même monde, vers le haut puis vers le bas.


def surroundings(galaxy: DraftGalaxy, jumps: int) -> dict[str, tuple[str, ...]]:
    """Mondes à `jumps` sauts au plus de chaque départ, sans le départ, ni trou noir, ni autre départ."""
    homes = set(galaxy.starts)
    return {home: tuple(sorted(world for world, length in distances(galaxy, home).items()
                               if length <= jumps and world not in homes)) for home in galaxy.starts}


def worth(world: World, fleets: int = 0) -> int:
    """Valeur d'un monde neutre : populations et plafond, mine, industries, flottes, et industries qui tournent d'elles-mêmes."""
    ready = min(world.industries, world.mining_capacity)
    now, later = min(ready, world.population // 2), min(ready, world.cap // 2)
    return ((world.population + world.cap) // 2 + 20 * world.mining_capacity + 30 * world.industries + 100 * fleets
            + 15 * (now + later) + (40 if now else 0))


def share_fleets(galaxy: DraftGalaxy, fleets: list[Fleet], neutral: list[str], rng) -> list[Fleet]:
    """Même nombre de flottes neutres, la moyenne arrondie, à deux sauts au plus de chaque départ."""
    near = surroundings(galaxy, 2)
    around = {world for worlds in near.values() for world in worlds}
    away = [world for world in neutral if world not in around]
    places = {fleet.id: fleet.world for fleet in fleets if fleet.owner is None}
    held = {home: [name for name, world in places.items() if world in set(worlds)] for home, worlds in near.items()}
    spare = [name for name, world in places.items() if world not in around]
    wanted = round(sum(map(len, held.values())) / len(held))
    for home, names in held.items():
        while len(names) > wanted and away:
            name = names.pop(rng.randrange(len(names)))
            places[name] = rng.choice(away)
            spare.append(name)
        while len(names) < wanted and spare:
            name = spare.pop(rng.randrange(len(spare)))
            places[name] = rng.choice(near[home])
            names.append(name)
    return [Fleet(f.id, f.owner, places.get(f.id, f.world), f.vc, f.vt, f.cargo_mp, f.peaceful) for f in fleets]


def level_worlds(galaxy: DraftGalaxy, worlds: dict[str, World], fleets: list[Fleet], draw: Callable[[World], World]) -> None:
    """Rapproche la valeur des mondes proches de chaque départ. Modifie `worlds` ; `draw` tire un monde neutre à neuf."""
    parked = Counter(fleet.world for fleet in fleets if fleet.owner is None)
    first, second, third = (surroundings(galaxy, jumps) for jumps in (1, 2, 3))
    for near, fixed, margin in ((first, {}, 0.10), (second, first, 0.05), *[(third, second, 0.05)] * _PASSES):
        def total(home):
            return sum(worth(worlds[name], parked[name]) for name in near[home])

        mean = sum(map(total, near)) / len(near)
        for home, names in near.items():
            open_ones = [name for name in names if name not in fixed.get(home, ())]
            for _ in range(_ROUNDS):
                value = total(home)
                if not open_ones or (1 - margin) * mean <= value <= (1 + margin) * mean:
                    break
                poor = value < mean
                name = (min if poor else max)(open_ones, key=lambda n: worth(worlds[n]))
                before = worth(worlds[name])
                for _ in range(_RAISES if poor else _CUTS):
                    worlds[name] = draw(worlds[name])
                    after = worth(worlds[name])
                    if after > before if poor else 0.7 * before <= after < before:
                        break
