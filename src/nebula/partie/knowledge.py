"""La connaissance d’un joueur à la fin d’un tour : ses mondes, ses flottes et ses rencontres."""

from dataclasses import dataclass
from typing import Union

from nebula.regles.industry_turn import INDUSTRY_COST_ROLES
from .known_fleets import (
    OwnBombFleet, OwnConvertFleet, OwnFleet, OwnLoadedBombFleet, OwnMixedFleet, OwnPopulationFleet,
    OwnPosturedFleet, OwnRobotFleet,
)
from .known_worlds import (
    BlackHoleIntel, BombedWorldIntel, IndustryMineDetails, IndustryWorldDetails, NamedWorldIntel,
    PlunderedBombedWorldIntel, PlunderedNamedWorldIntel, PlunderedWorldIntel, WorldIntel,
)


@dataclass(frozen=True)
class _KnowledgeData:
    game: str
    player: str
    turn: int
    dep: int
    worlds: tuple[Union[WorldIntel, BlackHoleIntel, NamedWorldIntel, PlunderedWorldIntel, PlunderedNamedWorldIntel,
                        BombedWorldIntel, PlunderedBombedWorldIntel], ...]
    own_fleets: tuple[Union[OwnFleet, OwnPosturedFleet, OwnBombFleet, OwnPopulationFleet, OwnConvertFleet,
                            OwnRobotFleet, OwnMixedFleet, OwnLoadedBombFleet], ...]
    encounters: tuple[str, ...] = ()


@dataclass(frozen=True)
class Knowledge(_KnowledgeData):
    """Connaissance déjà publiée, fournie par l'appelant de confiance."""


def published_links(worlds: tuple[WorldIntel, ...]) -> dict[str, tuple[str, ...]]:
    """Voisins de chaque monde publié. Une liaison lue sur un seul de ses deux mondes vaut dans les deux sens (NBL-D413) :
    un monde signalé, jamais observé, n'en publie aucune lui-même. Un trou noir identifié n'a pas de suite (NBL-D367)."""
    found: dict[str, set[str]] = {w.id: set(w.links) for w in worlds}
    for world in worlds:
        for step in world.links:
            if step in found:
                found[step].add(world.id)
    return {w.id: () if isinstance(w, BlackHoleIntel) else tuple(sorted(found[w.id])) for w in worlds}


@dataclass(frozen=True)
class ProjectedKnowledge(_KnowledgeData):
    """Prochaine vue candidate. Ce type n'est pas accepté à la saisie."""


def require_published(view):
    if type(view) is not Knowledge:
        raise TypeError("connaissance_publiee_requise")


def industry_role(details):
    if isinstance(details, (IndustryWorldDetails, IndustryMineDetails)) and details.own_role in INDUSTRY_COST_ROLES:
        return details.own_role
    return None


def merchant_is_published(view: Knowledge) -> bool:
    """La classe est fixe et ne se déduit que des données propres déjà publiées."""
    return {industry_role(w.details) for w in view.worlds
            if w.details and w.details.owner == view.player} - {None} == {"marchand"}
