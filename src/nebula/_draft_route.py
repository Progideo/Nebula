"""Saisie d'un itinéraire sur le seul graphe déjà publié au joueur."""

from dataclasses import dataclass
import json
from typing import Optional

from ._route_turn import connected_path
from .coloniser import Action, Profile, action_supported
from .knowledge import BlackHoleIntel, Knowledge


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


def graph_of(view: Knowledge) -> dict[str, tuple[str, ...]]:
    allowed = {w.id for w in view.worlds if not isinstance(w, BlackHoleIntel)}
    return {w.id: tuple(sorted(set(w.links) & allowed)) for w in view.worlds if w.id in allowed}


def initial_steps(graph: dict[str, tuple[str, ...]], origin: str) -> tuple[str, ...]:
    return tuple(step for step in graph.get(origin, ()) if graph[step])


def route_origin(view: Knowledge, profile: Profile, selection: RouteSelection, *, complete=False) -> Optional[str]:
    if ((complete and len(selection.path) < 2) or view.dep < 2 or len(selection.path) > view.dep
            or not action_supported(profile, Action.ROUTE)):
        return None
    fleet = next((f for f in view.own_fleets if f.id == selection.fleet), None)
    if fleet is None:
        return None
    graph = graph_of(view)
    if initial_steps(graph, fleet.world) and connected_path(fleet.world, selection.path, graph):
        return fleet.world
    return None


def next_steps(view: Knowledge, origin: str, path: tuple[str, ...]) -> tuple[str, ...]:
    if len(path) >= view.dep:
        return ()
    graph = graph_of(view)
    return graph.get(path[-1], ()) if path else initial_steps(graph, origin)
