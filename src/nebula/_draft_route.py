"""Saisie d'un itinéraire sur le seul graphe déjà publié au joueur."""

from dataclasses import dataclass
import json
from typing import Optional

from ._route_turn import connected_path
from .coloniser import Action, Profile, action_supported, complete_supported
from .knowledge import BlackHoleIntel, Knowledge, published_links


@dataclass(frozen=True)
class RouteSelection:
    fleet: str
    path: tuple[str, ...] = ()


def encode_path(path: tuple[str, ...]) -> str:
    return json.dumps(path, ensure_ascii=False, separators=(",", ":"))


def decode_path(serialized: str) -> tuple[str, ...]:
    try:
        values = json.loads(serialized)
    except RecursionError as error:
        raise ValueError from error
    if type(values) is not list or any(type(step) is not str or not step for step in values):
        raise ValueError
    return tuple(values)


def graph_of(view: Knowledge, profile: Optional[Profile] = None) -> dict[str, tuple[str, ...]]:
    """Dans `complet/1`, un trou noir connu termine un trajet (NBL-D367) : il n'a pas d'étape suivante."""
    holes = {w.id for w in view.worlds if isinstance(w, BlackHoleIntel)}
    allowed = {w.id for w in view.worlds}
    if profile is None or not complete_supported(profile):
        allowed -= holes
    links = {w.id: w.links for w in view.worlds} if profile is None or not complete_supported(profile) else published_links(view.worlds)
    return {ident: () if ident in holes else tuple(sorted(set(steps) & allowed)) for ident, steps in links.items() if ident in allowed}


def initial_steps(graph: dict[str, tuple[str, ...]], origin: str) -> tuple[str, ...]:
    return tuple(step for step in graph.get(origin, ()) if graph[step])


def route_origin(view: Knowledge, profile: Profile, selection: RouteSelection, *, complete=False) -> Optional[str]:
    if ((complete and len(selection.path) < 2) or view.dep < 2 or len(selection.path) > view.dep
            or not action_supported(profile, Action.ROUTE)):
        return None
    fleet = next((f for f in view.own_fleets if f.id == selection.fleet), None)
    if fleet is None:
        return None
    graph = graph_of(view, profile)
    if initial_steps(graph, fleet.world) and connected_path(fleet.world, selection.path, graph):
        return fleet.world
    return None


def next_steps(view: Knowledge, profile: Profile, origin: str, path: tuple[str, ...]) -> tuple[str, ...]:
    if len(path) >= view.dep:
        return ()
    graph = graph_of(view, profile)
    return graph.get(path[-1], ()) if path else initial_steps(graph, origin)
