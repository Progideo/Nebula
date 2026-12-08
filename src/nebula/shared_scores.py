"""Barèmes partagés isolés du tour (T09, NBL-D05)."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .coloniser import DrawSource, Fleet, World
from .score_split import ScoreSplit, SplitContext, split_points


@dataclass(frozen=True)
class ExplorationAward:
    points: ScoreSplit
    remaining: int


@dataclass(frozen=True)
class StartingWorldPotential:
    initial_owner: str
    previous_pe: int

    def __post_init__(self):
        if not _valid_id(self.initial_owner):
            raise ValueError("titulaire_depart_invalide")
        if type(self.previous_pe) is not int or self.previous_pe < 0:
            raise ValueError("pe_invalide")


def _valid_id(value):
    return type(value) is str and bool(value.strip())


def merchant_points(context: SplitContext, industries: int, eligible_mp: Mapping[str, int],
                    draw: DrawSource) -> ScoreSplit:
    """MP éligibles déjà filtrées (ni monde propre ni reprise le même tour)."""
    if type(industries) is not int or industries < 0:
        raise ValueError("industries_invalides")
    if any(type(value) is not int or value < 0 for value in eligible_mp.values()):
        raise ValueError("mp_invalides")
    credited = min(sum(eligible_mp.values()), 2 * industries)
    return split_points(context, 7 * credited, eligible_mp, draw)


def explorer_points(context: SplitContext, previous_pe: int, eligible: tuple[str, ...],
                    draw: DrawSource) -> ExplorationAward:
    """Ajoute 100 PE à un départ, paie les explorateurs éligibles puis solde."""
    if type(previous_pe) is not int or previous_pe < 0:
        raise ValueError("pe_invalide")
    if (type(eligible) is not tuple or any(type(p) is not str or not p.strip() for p in eligible)
            or len(set(eligible)) != len(eligible)):
        raise ValueError("explorateurs_invalides")
    available = previous_pe + 100
    total = min(available, 300 * len(eligible))
    result = split_points(context, total, dict.fromkeys(eligible, 1), draw)
    return ExplorationAward(result, available - total)


def settle_starting_world_potential(
    game: str, turn: int, starts: Mapping[str, StartingWorldPotential], explorers: frozenset[str],
    *, worlds: Iterable[World], fleets: Iterable[Fleet], draw: DrawSource,
) -> tuple[tuple[str, ExplorationAward], ...]:
    """Bilan privé du PE des départs encore détenus par leur titulaire initial."""
    if not _valid_id(game) or type(turn) is not int or turn < 1 or not callable(draw):
        raise ValueError("contexte_pe_invalide")
    if (not isinstance(starts, Mapping) or
            any(not _valid_id(ident) or type(start) is not StartingWorldPotential
                for ident, start in starts.items())):
        raise ValueError("departs_pe_invalides")
    if type(explorers) is not frozenset or any(not _valid_id(player) for player in explorers):
        raise ValueError("explorateurs_invalides")

    checked = set()
    for world in worlds:
        if world.id not in starts:
            continue
        if world.kind != "ordinaire" or world.id in checked:
            raise ValueError("monde_depart_pe_invalide")
        if world.owner != starts[world.id].initial_owner:
            raise ValueError("proprietaire_depart_pe_hors_perimetre")
        checked.add(world.id)
    if checked != starts.keys():
        raise ValueError("monde_depart_pe_absent")

    eligible = {ident: set() for ident in starts}
    for fleet in fleets:
        start = starts.get(fleet.world)
        if (start is not None and fleet.owner in explorers and fleet.owner != start.initial_owner
                and (fleet.vc or fleet.vt)):
            eligible[fleet.world].add(fleet.owner)
    return tuple(
        (ident, explorer_points(
            SplitContext(game, turn, "mise_au_point", "potentiel_exploration", ident),
            starts[ident].previous_pe, tuple(sorted(eligible[ident])), draw,
        ))
        for ident in sorted(starts)
    )
