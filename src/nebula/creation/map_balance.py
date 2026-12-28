"""Égalité de la carte autour des départs : liaisons des mondes proches, et comparaison de plusieurs cartes.

« Proche » veut dire à trois sauts au plus d'un départ, sans traverser de trou noir.
"""

from .galaxy import DraftGalaxy
from .start_balance import surroundings

_RING_LINKS = (12, 22, 31)  # Liaisons visées pour les mondes à un, deux et trois sauts : la moyenne d'un tirage libre.
_ROUNDS, _TRIES = 400, 60   # Ajouts au plus par départ, et liaisons essayées au plus pour un ajout.


class NearLinks:
    """Compte des liaisons des mondes proches de chaque départ, couronne par couronne."""

    def __init__(self, links: dict, rings: dict):
        """`links` : monde → voisins. `rings` : départ → (mondes à un saut, à deux, à trois)."""
        self.links = links
        self.places = {}  # Monde → départs dont il est proche, avec le rang de sa couronne (0 à 2).
        for home, found in rings.items():
            for rank, worlds in enumerate(found):
                for world in worlds:
                    self.places.setdefault(world, []).append((home, rank))
        self.counts = {home: [sum(len(links[world]) for world in worlds) for worlds in found]
                       for home, found in rings.items()}
        # Une couronne déjà mieux reliée que la cible chez un départ sur quatre relève la cible de tous.
        self.goal = [max(aim, sorted(count[rank] for count in self.counts.values())[len(rings) * 3 // 4])
                     for rank, aim in enumerate(_RING_LINKS)]

    def near(self, world) -> bool:
        return world in self.places

    def touched(self, one, other):
        return [place for world in (one, other) for place in self.places.get(world, ())]

    def missing(self, home) -> int:
        return sum(max(0, aim - count) for aim, count in zip(self.goal, self.counts[home]))

    def helps(self, home, one, other) -> bool:
        """La liaison sert ce départ, sans faire dépasser la cible à un autre de plus d'une (aucune à un saut)."""
        touched = self.touched(one, other)
        if any(self.counts[who][rank] >= self.goal[rank] + (rank > 0) for who, rank in touched):
            return False
        return any(who == home and self.counts[who][rank] < self.goal[rank] for who, rank in touched)

    def add(self, one, other) -> None:
        for home, rank in self.touched(one, other):
            self.counts[home][rank] += 1


def level_links(near: NearLinks, pairs: list, may_join, join, rng) -> None:
    """Ajoute des liaisons au départ le moins bien relié, jusqu'à la cible. `pairs` : (longueur, monde, monde)."""
    around = {home: [pair for pair in pairs if home in dict(near.touched(*pair[1:]))] for home in near.counts}
    open_homes = sorted(home for home in around if around[home])
    for _ in range(_ROUNDS * len(around)):
        open_homes = [home for home in open_homes if near.missing(home)]
        if not open_homes:
            return
        home = max(open_homes, key=lambda name: (near.missing(name), rng.random()))
        for _ in range(_TRIES):
            _, one, other = min(rng.choice(around[home]), rng.choice(around[home]))  # Plutôt une liaison courte.
            if other not in near.links[one] and may_join(one, other) and near.helps(home, one, other):
                join(one, other)
                near.add(one, other)
                break
        else:
            open_homes.remove(home)  # Rien de mieux n'est possible pour lui.


def map_gap(galaxy: DraftGalaxy) -> float:
    """Inégalité d'une carte, avant ses ressources : zéro si tous les départs se valent.

    Additionne les écarts entre le mieux et le moins bien placé : mondes proches, leurs liaisons, mondes proches aussi
    d'un adversaire, culs-de-sac, et liaisons qui mènent plus loin. Les poids sont un choix du projet.
    """
    links = {world.id: world.links for world in galaxy.worlds}
    holes = {world.id for world in galaxy.worlds if world.black_hole}
    near = {home: set(worlds) for home, worlds in surroundings(galaxy, 3).items()}
    measures = []
    for home, worlds in near.items():
        others = set().union(*(found for name, found in near.items() if name != home))
        measures.append((
            100 * len(worlds),
            sum(len(links[world]) for world in worlds),
            2 * len(worlds & others),
            2 * sum(len(links[world]) == 1 for world in worlds),
            0.5 * sum(other not in worlds | holes | {home} for world in worlds for other in links[world]),
        ))
    return sum(max(column) - min(column) for column in zip(*measures))
