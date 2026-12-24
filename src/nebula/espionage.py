"""Statistiques d'un joueur et espions de `complet/1` (R02 § IV.4 pp. 18–20 ; NBL-D363, NBL-D364).

« M_m C x E y » : le monde m dépense x UP au poids 3 pour espionner la catégorie y. Le relevé porte sur la fin du tour :
chaque joueur y reçoit une valeur estimée, tirée au sort dans la marge d'erreur, et le classement suit ces estimations.
Le relevé complet reste interne ; `published_survey` en extrait ce que le joueur a le droit de lire.
"""

from collections import Counter
from dataclasses import dataclass
from typing import Optional

from .treasure_inventory import TreasureLocation

# Colonne de `OwnStatistics` de chaque catégorie, par numéro (p. 19).
CATEGORIES = {"1": "mining", "2": "population", "3": "cargo", "4": "worlds", "5": "fleets", "6": "industries",
              "7": "ships", "8": "treasures", "9": "active"}
LABELS = {"mining": "Capacité minière", "population": "Populations", "converts": "Convertis", "robots": "Robots",
          "cargo": "Cargaison transportée", "worlds": "Mondes", "fleets": "Flottes", "industries": "Industries",
          "active": "Industries actives", "ships": "Vaisseaux", "treasures": "Trésors"}
ERRORS = (50, 30, 20, 10, 5, 2, 0)  # Marge en pour cent pour 1, 2, 3, 4, 5, 6 et 7 espions ou plus.


@dataclass(frozen=True)
class OwnStatistics:
    """Statistiques en tête du compte rendu, exactes, pour leur seul joueur."""
    mining: int
    population: int  # Sans les robots, convertis compris.
    converts: int
    robots: int
    cargo: int  # MP et populations de toute nature à bord des flottes.
    worlds: int
    fleets: int
    industries: int
    active: int
    ships: int  # VC, VT, VI et VP.
    treasures: int


@dataclass(frozen=True)
class Survey:
    """Relevé interne d'un joueur dans une catégorie : une estimation par participant."""
    player: str
    category: str
    spies: int
    estimates: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class SurveyEntry:
    rank: int
    player: Optional[str]  # `None` : premier ou dernier que le lecteur n'a jamais rencontré.
    value: int


@dataclass(frozen=True)
class PublishedSurvey:
    category: str
    spies: int
    error: int
    entries: tuple[SurveyEntry, ...]
    average: int


def spy_error(spies: int) -> int:
    return ERRORS[min(spies, len(ERRORS)) - 1]


def statistics(result) -> dict[str, OwnStatistics]:
    """Statistiques de chaque joueur à la fin du tour résolu."""
    from .coloniser import weight_one_budget
    counts = {p.id: Counter() for p in result.players}
    roles = {p.id: p.role for p in result.players}
    robotized = frozenset(result.robots or ())
    converts = {entry.world: entry for entry in result.converts or ()}
    owners = {}
    for w in result.final.worlds:
        if w.owner is None:
            continue
        owners[TreasureLocation.WORLD, w.id] = w.owner
        c = counts[w.owner]
        c.update(mining=w.mining_capacity, worlds=1, industries=w.industries, ships=w.vi + w.vp,
                 active=weight_one_budget(result.profile, w))
        c.update(**{"robots" if w.id in robotized else "population": w.population})
        # Les convertis de son monde ; ceux de sa Foi, où qu'ils soient, pour le Missionnaire (ci-dessous).
        if w.id in converts and roles[w.owner] != "missionnaire":
            c.update(converts=converts[w.id].count)
    for entry in converts.values():
        counts[entry.faith].update(converts=entry.count)
    aboard = Counter()
    for hold in (result.population_cargo, result.convert_cargo, result.robot_cargo):
        aboard.update({entry.fleet: entry.count for entry in hold or ()})
    for f in result.final.fleets:
        if f.owner is not None:
            owners[TreasureLocation.FLEET, f.id] = f.owner
            counts[f.owner].update(fleets=1, ships=f.vc + f.vt, cargo=f.cargo_mp + aboard[f.id])
    for piece in result.treasures or ():
        owner = owners.get((piece.location, piece.holder))
        if owner is not None:
            counts[owner].update(treasures=1)
    return {player: OwnStatistics(**{name: c[name] for name in LABELS}) for player, c in counts.items()}


def take_surveys(result, orders, draw) -> tuple[Survey, ...]:
    """Relevés du tour. `orders` : ordres d'espionnage exécutés ; les espions d'un joueur dans une même catégorie
    s'additionnent, quel que soit le monde qui les envoie."""
    spies = Counter()
    for o in orders:
        spies[o.player, o.target] += o.amount
    if not spies:
        return ()
    values = statistics(result)
    surveys = []
    for (player, category), count in sorted(spies.items()):
        margin = 10 * spy_error(count)  # En millièmes.
        estimates = []
        for other in sorted(values):
            value = getattr(values[other], CATEGORIES[category])
            if other != player and margin:
                shift = draw((result.game, result.turn, f"espionnage-{category}", player, other, 0),
                             2 * margin + 1) - margin
                value = (value * (1000 + shift) + 500) // 1000
            estimates.append((other, value))
        surveys.append(Survey(player, category, count, tuple(estimates)))
    return tuple(surveys)


def published_survey(survey: Survey, known) -> PublishedSurvey:
    """Rangs du joueur, des joueurs qu'il connaît, du premier et du dernier ; ces deux-là sans nom s'il ne les connaît
    pas. La moyenne porte sur tous les joueurs (p. 20)."""
    named = {survey.player, *known}
    ranking = sorted(survey.estimates, key=lambda item: (-item[1], item[0]))
    entries = tuple(SurveyEntry(rank, player if player in named else None, value)
                    for rank, (player, value) in enumerate(ranking, 1)
                    if player in named or rank in (1, len(ranking)))
    total = sum(value for _, value in ranking)
    return PublishedSurvey(survey.category, survey.spies, spy_error(survey.spies), entries,
                           (2 * total + len(ranking)) // (2 * len(ranking)))
