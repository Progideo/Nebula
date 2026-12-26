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


def explorer_points(context: SplitContext, previous_pe: int, eligible: tuple[str, ...]) -> ExplorationAward:
    """Ajoute 100 PE à un départ, paie à parts égales les explorateurs éligibles puis solde.

    D32 : chacun reçoit min(300, ⌊PE disponible / n⌋), sans tirage. Le reste
    indivisible demeure au monde pour le tour suivant.
    """
    if (type(context) is not SplitContext or type(context.turn) is not int or context.turn < 0
            or not all(_valid_id(v) for v in (context.game, context.phase, context.reason, context.world))):
        raise ValueError("contexte_pe_invalide")
    if type(previous_pe) is not int or previous_pe < 0:
        raise ValueError("pe_invalide")
    if (type(eligible) is not tuple or any(type(p) is not str or not p.strip() for p in eligible)
            or len(set(eligible)) != len(eligible)):
        raise ValueError("explorateurs_invalides")
    available = previous_pe + 100
    share = min(300, available // len(eligible)) if eligible else 0
    points = tuple((player, share) for player in sorted(eligible))
    return ExplorationAward(ScoreSplit(points, ()), available - share * len(eligible))


def settle_starting_world_potential(
    game: str, turn: int, starts: Mapping[str, StartingWorldPotential], explorers: frozenset[str],
    *, worlds: Iterable[World], fleets: Iterable[Fleet], protections: bool = False,
) -> tuple[tuple[str, ExplorationAward], ...]:
    """Bilan privé du PE des départs, quel que soit leur propriétaire courant (D34).

    `protections` (`complet/1`, NBL-D454) : les VI et VP d'un départ possédé l'observent aussi (R02 § VI.6.1)."""
    if not _valid_id(game) or type(turn) is not int or turn < 1:
        raise ValueError("contexte_pe_invalide")
    if (not isinstance(starts, Mapping) or
            any(not _valid_id(ident) or type(start) is not StartingWorldPotential
                for ident, start in starts.items())):
        raise ValueError("departs_pe_invalides")
    if type(explorers) is not frozenset or any(not _valid_id(player) for player in explorers):
        raise ValueError("explorateurs_invalides")

    checked = set()
    eligible = {ident: set() for ident in starts}
    for world in worlds:
        if world.id not in starts:
            continue
        if world.kind != "ordinaire" or world.id in checked:
            raise ValueError("monde_depart_pe_invalide")
        checked.add(world.id)
        if (protections and world.owner in explorers and world.owner != starts[world.id].initial_owner
                and (world.vi or world.vp)):
            eligible[world.id].add(world.owner)
    if checked != starts.keys():
        raise ValueError("monde_depart_pe_absent")

    for fleet in fleets:
        start = starts.get(fleet.world)
        if (start is not None and fleet.owner in explorers and fleet.owner != start.initial_owner
                and (fleet.vc or fleet.vt)):
            eligible[fleet.world].add(fleet.owner)
    return tuple(
        (ident, explorer_points(
            SplitContext(game, turn, "mise_au_point", "potentiel_exploration", ident),
            starts[ident].previous_pe, tuple(sorted(eligible[ident])),
        ))
        for ident in sorted(starts)
    )
