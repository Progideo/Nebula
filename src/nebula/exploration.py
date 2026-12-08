"""Faits et mémoire de découverte de l'Explorateur, sans publication."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass


def _world_ids(values):
    if (type(values) is not frozenset
            or any(type(ident) is not str or not ident.strip() for ident in values)):
        raise ValueError("identifiants_exploration_invalides")


@dataclass(frozen=True)
class ExplorationMemory:
    localized: frozenset[str] = frozenset()
    observed: frozenset[str] = frozenset()

    def __post_init__(self):
        _world_ids(self.localized)
        _world_ids(self.observed)
        if not self.observed <= self.localized:
            raise ValueError("observation_sans_localisation")


@dataclass(frozen=True)
class Discovery:
    memory: ExplorationMemory
    localized: frozenset[str]
    observed: frozenset[str]

    @property
    def localization_points(self) -> int:
        return 20 * len(self.localized)


def _exploration_presences(players, worlds, fleets):
    """Index des présences éligibles, limité aux joueurs demandés."""
    present = {player: set() for player in players}
    ordinary = {world.id: world for world in worlds if world.kind == "ordinaire"}
    for world in ordinary.values():
        if world.owner in present and (world.vi or world.vp):
            present[world.owner].add(world.id)
    for fleet in fleets:
        if fleet.owner in present and fleet.world in ordinary and (fleet.vc or fleet.vt):
            present[fleet.owner].add(fleet.world)
    return {player: frozenset(sites) for player, sites in present.items()}


def exploration_presence(player: str, worlds, fleets) -> frozenset[str]:
    """Présence finale dans un instantané, pas une vue du joueur."""
    if type(player) is not str or not player.strip():
        raise ValueError("joueur_exploration_invalide")
    return _exploration_presences((player,), worlds, fleets)[player]


def discover(memory: ExplorationMemory, mentioned: frozenset[str], present: frozenset[str]) -> Discovery:
    """Sépare les nouveaux mondes publiables des premières présences finales."""
    if type(memory) is not ExplorationMemory:
        raise ValueError("memoire_exploration_invalide")
    _world_ids(mentioned)
    _world_ids(present)
    if not present <= mentioned:
        raise ValueError("presence_sans_localisation_publiable")
    return Discovery(
        ExplorationMemory(memory.localized | mentioned, memory.observed | present),
        mentioned - memory.localized,
        present - memory.observed,
    )


def observation_points(previous_count: int) -> int:
    """Barème pour un compteur antérieur attesté (R02, complété par R99)."""
    if type(previous_count) is not int or previous_count < 0:
        raise ValueError("compteur_exploration_invalide")
    return max(0, 40 - 10 * previous_count)


@dataclass(frozen=True)
class ObservationAward:
    scores: tuple[tuple[str, int], ...]
    increments: tuple[tuple[str, int], ...]


def award_simultaneous_observations(
    previous_counts: Mapping[str, int], first_observations: Mapping[str, frozenset[str]],
) -> ObservationAward:
    """D30 : le même compteur antérieur sert à tous les observateurs du tour."""
    if not isinstance(previous_counts, Mapping) or not isinstance(first_observations, Mapping):
        raise ValueError("observations_simultanees_invalides")
    _world_ids(frozenset(previous_counts))
    _world_ids(frozenset(first_observations))
    rate = {ident: observation_points(count) for ident, count in previous_counts.items()}
    scores, increments = [], Counter()
    for player, worlds in sorted(first_observations.items()):
        _world_ids(worlds)
        if not worlds <= rate.keys():
            raise ValueError("compteur_exploration_absent")
        scores.append((player, sum(rate[ident] for ident in worlds)))
        increments.update(worlds)
    return ObservationAward(tuple(scores), tuple(sorted(increments.items())))


@dataclass(frozen=True)
class ExplorationFacts:
    memory: ExplorationMemory
    mentioned: frozenset[str]
    present: frozenset[str]


@dataclass(frozen=True)
class ExplorationInput:
    """Mémoire privée et mentions du tour déjà autorisées pour ce joueur."""
    memory: ExplorationMemory
    mentioned: frozenset[str]


@dataclass(frozen=True)
class ExplorerTurnDiscovery:
    player: str
    discovery: Discovery
    observation_points: int


@dataclass(frozen=True)
class ExplorationTurn:
    players: tuple[ExplorerTurnDiscovery, ...]
    next_counts: tuple[tuple[str, int], ...]


def settle_exploration(
    previous_counts: Mapping[str, int], facts: Mapping[str, ExplorationFacts],
) -> ExplorationTurn:
    """Bilan privé des découvertes, sur faits filtrés et compteurs après les MEVA."""
    if (not isinstance(facts, Mapping) or
            any(type(entry) is not ExplorationFacts for entry in facts.values())):
        raise ValueError("faits_exploration_invalides")
    _world_ids(frozenset(facts))
    discoveries = {
        player: discover(entry.memory, entry.mentioned, entry.present)
        for player, entry in facts.items()
    }
    award = award_simultaneous_observations(
        previous_counts, {player: discovery.observed for player, discovery in discoveries.items()},
    )
    increments = dict(award.increments)
    return ExplorationTurn(
        tuple(ExplorerTurnDiscovery(player, discoveries[player], score) for player, score in award.scores),
        tuple((world, previous_counts[world] + increments.get(world, 0)) for world in sorted(previous_counts)),
    )


def settle_exploration_from_final_state(
    previous_counts: Mapping[str, int], inputs: Mapping[str, ExplorationInput], *, worlds, fleets,
) -> ExplorationTurn:
    """Compose le bilan privé depuis un seul état final, sans choisir les mentions."""
    if (not isinstance(inputs, Mapping) or
            any(type(entry) is not ExplorationInput for entry in inputs.values())):
        raise ValueError("entrees_exploration_invalides")
    _world_ids(frozenset(inputs))
    present = _exploration_presences(inputs, worlds, fleets)
    return settle_exploration(previous_counts, {
        player: ExplorationFacts(entry.memory, entry.mentioned, present[player])
        for player, entry in inputs.items()
    })
