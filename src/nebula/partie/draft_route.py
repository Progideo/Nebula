"""Saisie d'un itinéraire sur le seul graphe déjà publié au joueur."""

from dataclasses import dataclass
import json
from typing import Optional

from nebula.regles.orders import Action, Profile, action_supported
from nebula.regles.route_turn import connected_path
from .knowledge import Knowledge, published_links
from .known_worlds import BlackHoleIntel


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
    """Un trou noir connu termine un trajet (NBL-D367) : il n'a pas d'étape suivante."""
    holes = {w.id for w in view.worlds if isinstance(w, BlackHoleIntel)}
    return {ident: () if ident in holes else tuple(sorted(steps)) for ident, steps in links_of(view).items()}


def links_of(view: Knowledge) -> dict[str, set[str]]:
    known = {w.id for w in view.worlds}
    return {ident: set(steps) & known for ident, steps in published_links(view.worlds).items() if ident in known}


def initial_steps(graph: dict[str, tuple[str, ...]], origin: str) -> tuple[str, ...]:
    return tuple(step for step in graph.get(origin, ()) if graph[step])


def route_origin(view: Knowledge, profile: Profile, selection: RouteSelection) -> Optional[str]:
    if ((len(selection.path) < 2) or view.dep < 2 or len(selection.path) > view.dep
            or not action_supported(profile, Action.ROUTE)):
        return None
    fleet = next((f for f in view.own_fleets if f.id == selection.fleet), None)
    if fleet is None:
        return None
    graph = graph_of(view)
    if initial_steps(graph, fleet.world) and connected_path(fleet.world, selection.path, graph):
        return fleet.world
    return None
