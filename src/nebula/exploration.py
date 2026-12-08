"""Faits et mémoire de découverte de l'Explorateur, sans publication."""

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


def exploration_presence(player: str, worlds, fleets) -> frozenset[str]:
    """Présence finale dans un instantané, pas une vue du joueur."""
    if type(player) is not str or not player.strip():
        raise ValueError("joueur_exploration_invalide")
    ordinary = {world.id: world for world in worlds if world.kind == "ordinaire"}
    here = {world.id for world in ordinary.values() if world.owner == player and (world.vi or world.vp)}
    here.update(f.world for f in fleets if f.owner == player and f.world in ordinary and (f.vc or f.vt))
    return frozenset(here)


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
