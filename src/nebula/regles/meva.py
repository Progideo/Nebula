"""Arbitrage pur de sacrifices MEVA déjà admissibles sur un seul monde."""

from collections import Counter
from dataclasses import dataclass

from .result import Draw, DrawSource
from .score_split import SplitContext, split_points


@dataclass(frozen=True)
class MevaSacrifice:
    player: str
    fleet: str
    kind: str  # Codes historiques P (population) ou CM (capacité minière).
    vc: int


@dataclass(frozen=True)
class MevaAward:
    losses: tuple[tuple[str, int], ...]
    points: tuple[tuple[str, int], ...]
    population: int
    mining: int
    draws: tuple[Draw, ...]


@dataclass(frozen=True)
class CountedMeva:
    award: MevaAward
    count_after_meva: int


def _valid_id(value):
    return type(value) is str and bool(value.strip())


def settle_meva(
    game: str, turn: int, world: str, available: int,
    sacrifices: tuple[MevaSacrifice, ...], draw: DrawSource,
) -> MevaAward:
    """R02 § VI.6.2, NBL-D05 et NBL-D35, sans valider d'ordre ni modifier l'état du monde."""
    if not _valid_id(game) or not _valid_id(world) or type(turn) is not int or turn < 1 or not callable(draw):
        raise ValueError("contexte_meva_invalide")
    if type(available) is not int or not 0 <= available <= 8:
        raise ValueError("places_meva_invalides")
    if type(sacrifices) is not tuple:
        raise ValueError("sacrifices_meva_invalides")

    losses, contributions, remaining = Counter(), Counter(), Counter()
    fleet_players = {}
    for item in sacrifices:
        if (type(item) is not MevaSacrifice or not _valid_id(item.player) or not _valid_id(item.fleet)
                or type(item.kind) is not str or item.kind not in ("P", "CM")
                or type(item.vc) is not int or item.vc < 1):
            raise ValueError("sacrifices_meva_invalides")
        if fleet_players.setdefault(item.fleet, item.player) != item.player:
            raise ValueError("flotte_meva_incoherente")
        losses[item.fleet] += item.vc
        contributions[item.player] += item.vc
        remaining[item.kind] += item.vc

    spent = sum(contributions.values())
    applied = min(spent, available)
    # Au-delà des places, seul ou à plusieurs, tous les VC engagés sont perdus (NBL-D35). Sans place, aucun point ni
    # effet.
    scores = split_points(SplitContext(game, turn, "12", "points-meva", world), 20 * applied, contributions, draw)

    trace = list(scores.draws)
    mining = remaining["CM"]
    if spent > available:
        mining = 0
        for index in range(applied):
            # Si un seul type reste, toutes les unités encore à appliquer
            # ont le même effet quelle que soit l'identité des coques.
            if not remaining["CM"] or not remaining["P"]:
                if remaining["CM"]:
                    mining += applied - index
                break
            # Deux intervalles pondérés représentent tous les VC restants.
            # On retire un VC de l'intervalle choisi, sans construire de liste de coques.
            key = (game, turn, "12", "effets-meva/1", world, index)
            bound = spent - index
            try:
                pick = draw(key, bound)
            except LookupError as exc:
                raise ValueError("tirage_effets_meva_manquant") from exc
            if type(pick) is not int or not 0 <= pick < bound:
                raise ValueError("tirage_effets_meva_hors_borne")
            kind = "CM" if pick < remaining["CM"] else "P"
            mining += kind == "CM"
            remaining[kind] -= 1
            trace.append(Draw(key, bound, pick))

    return MevaAward(tuple(sorted(losses.items())), scores.points, applied - mining, mining, tuple(trace))


def settle_meva_from_exploration_count(
    game: str, turn: int, world: str, count_before_meva: int,
    sacrifices: tuple[MevaSacrifice, ...], draw: DrawSource,
) -> CountedMeva:
    """Places au poids 12 depuis le compteur brut, avant les observations du tour (NBL-D31)."""
    if type(count_before_meva) is not int or count_before_meva < 0:
        raise ValueError("compteur_exploration_invalide")
    award = settle_meva(game, turn, world, max(0, 8 - count_before_meva), sacrifices, draw)
    return CountedMeva(award, count_before_meva + award.population + award.mining)
