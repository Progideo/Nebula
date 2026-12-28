"""L’écran de la carte : de l’adresse demandée à la page, dans l’un de ses trois modes (monde, trajet, placement)."""

from collections import Counter
from dataclasses import dataclass, replace
from re import IGNORECASE, fullmatch
from typing import Callable, Optional

from nebula.partie.draft_route import decode_path, encode_path, graph_of
from nebula.partie.knowledge import published_links
from nebula.partie.order_families import GENERAL_ORDERS, world_of
from nebula.partie.publication import PlayerAccessDenied, PublishedReport
from nebula.regles.orders import MOVEMENTS, Order, RouteOrder
from nebula.regles.route_turn import connected_path
from .answers import Answer, go, ok
from .board_html import board_page
from .board_map import RINGS, Scene, layout, propose
from .board_paths import best_path, dangers, distances, world_order
from .desk import Desk
from .desks import Desks
from .draft_web import _number
from .fleet_panels import move_order, route_panel
from .map_places import arranged, noted, placed, read_cell
from .placing_panel import place_panel, proposal_panel
from .sheets import merged, on_map, origin, panel as sheet_panel
from .suggestions import owned_worlds
from .world_panel import world_panel


_FIELDS = frozenset(("tour", "rapport", "monde", "flotte", "modifier", "trajet", "chemin", "vers", "calcul", "voir",
                     "cherche", "fait", "placer", "proposer", "x", "y"))


@dataclass(frozen=True)
class Plan:
    fleet: object
    edit: Optional[Order]
    limit: int
    fixed: tuple[str, ...]
    path: tuple[str, ...]
    target: Optional[str]
    safest: bool
    reach: dict[str, int]
    risks: dict


@dataclass(frozen=True)
class _Shown:
    """Ce qu'un mode met à l'écran : la carte, le panneau d'à côté et l'adresse derrière chaque monde."""

    scene: Scene
    panel: str
    href: Callable[[str], str]
    spot: Optional[Callable] = None  # Adresse d'une case libre, en placement.
    code: Optional[str] = None  # Message à montrer, s'il diffère de celui de l'adresse.


def map_page(desks: Desks, values: dict[str, str], code: Optional[str], account: str, base: str) -> Answer:
    if values.keys() - _FIELDS:
        raise PlayerAccessDenied()
    turn = values.get("tour") or values.get("rapport")
    return desk_page(desks.desk(base, account, None if turn is None else _number(turn)), values, code)


def desk_page(desk: Desk, values: dict[str, str], code: Optional[str]) -> Answer:
    received = on_map(desk.view, desk.sheets) if desk.current else {}
    worlds = {w.id for w in desk.view.worlds}
    index = [*search_index(desk.report), *((f"Monde {ident} · {origin(sheet)}", ident, None)
                                           for ident, sheet in received.items() if ident not in worlds)]
    if "cherche" in values:
        return _go_to_found(desk, search(index, values["cherche"]))
    selected = values.get("monde") or None
    if selected is not None and selected not in worlds and selected not in received:
        # Monde inconnu à ce tour : l'écran reste utilisable, sans dire si ce monde existe.
        selected, code = None, code or "introuvable"
    shown = _shown(desk.without_forms, values, selected, received)
    tab = values.get("voir") if values.get("voir") in ("monde", "ordres", "flottes", "rapport") else "monde"
    orders = () if desk.draft is None else desk.draft.orders
    done = next((o for o in orders if o.id == values.get("fait")), None)
    return ok(board_page(desk, shown.scene, shown.href, index, tab=tab, code=shown.code or code,
                         world_html=shown.panel, done=done, spot=shown.spot))


def search_index(report: PublishedReport) -> list[tuple[str, str, Optional[str]]]:
    """(texte, monde, flotte) de tout ce que la recherche sait trouver."""
    found = []
    for world in sorted(report.knowledge.worlds, key=lambda w: world_order(w.id)):
        name = getattr(world, "name", None)
        found.append((f"Monde {world.id}" + (f" · {name}" if name else ""), world.id, None))
    for fleet in sorted((*report.knowledge.own_fleets, *report.foreign_fleets), key=lambda f: world_order(f.id)):
        owner = getattr(fleet, "owner", report.knowledge.player) or "neutre"
        found.append((f"Flotte {fleet.id} · {owner}", fleet.world, fleet.id))
    found += [(f"{piece.label}", piece.world, piece.holder if piece.holder != piece.world else None)
              for piece in getattr(report, "own_treasures", ())]
    return found


def search(index, text: str) -> Optional[tuple[str, Optional[str]]]:
    wanted = " ".join(text.split()).casefold()
    numbered = fullmatch(r"(?:(m|monde|f|flotte)[ _]?)?(\d+)", wanted, IGNORECASE)
    if numbered:
        kind = (numbered[1] or "")[:1]
        for prefix, start in (("m", "monde"), ("f", "flotte")):
            if kind in ("", prefix):
                for label, world, fleet in index:
                    if label.casefold().split(" · ")[0] == f"{start} {numbered[2]}":
                        return world, fleet
        return None
    for match in (lambda label: label == wanted, lambda label: label.partition(" · ")[2].startswith(wanted),
                  lambda label: wanted in label):
        for label, world, fleet in index:
            if match(label.casefold()):
                return world, fleet
    return None


def _go_to_found(desk: Desk, found: Optional[tuple[str, Optional[str]]]) -> Answer:
    turn = None if desk.current else desk.view.turn
    if found is None:
        return go(f"{desk.base}/carte", tour=turn, avis="introuvable")
    return go(f"{desk.base}/carte", tour=turn, monde=found[0], flotte=found[1])


def _shown(desk: Desk, values: dict[str, str], selected: Optional[str], received: dict) -> _Shown:
    """Un trajet passe avant le placement, et le placement avant la fiche d'un monde."""
    edit = None
    if desk.draft is not None and desk.open and values.get("modifier"):
        edit = next((o for o in desk.draft.orders if o.id == values["modifier"]), None)
    moving = values.get("trajet") or (edit.subject if edit is not None and edit.action in MOVEMENTS else None)
    plan = _plan(desk, moving, values, edit) if moving and desk.open else None
    if plan is not None:
        return _route_mode(desk, plan)
    if values.get("placer") and any(can_place(desk, w.id) for w in desk.view.worlds):
        return _placing_mode(desk, values)
    return _world_mode(desk, selected, edit, values.get("flotte"), received)


def _route_mode(desk: Desk, plan: Plan) -> _Shown:
    common = dict(trajet=plan.fleet.id, modifier=plan.edit.id if plan.edit is not None else None,
                  chemin=encode_path(plan.fixed) if plan.fixed else None, calcul="sur" if plan.safest else None)
    return _Shown(_scene(desk, plan.fleet.world, plan), route_panel(desk, plan),
                  lambda ident: desk.link(**common, vers=ident))


def _placing_mode(desk: Desk, values: dict[str, str]) -> _Shown:
    href = lambda ident: desk.link(placer=ident)
    chosen = values["placer"] if can_place(desk, values["placer"]) else ""
    scene = _scene(desk, chosen)
    code = cell = None
    if chosen and {"x", "y"} & set(values):
        try:
            cell = read_cell(values)
            scene = replace(scene, notes=placed(scene, chosen, cell))
        except ValueError as error:  # Case prise depuis, ou adresse retouchée.
            code, cell = error.args[0], None
    if values.get("proposer") == "oui":
        proposal = propose(desk.view.worlds, scene.notes)
        scene = replace(scene, selected=None, notes=arranged(scene, proposal.places), proposed=proposal.faults,
                        placing="", reachable=None)
        return _Shown(scene, proposal_panel(desk, proposal), href, code=code)
    world = next((w for w in desk.view.worlds if w.id == chosen), None)
    scene = replace(scene, placing=chosen, reachable=None)
    return _Shown(scene, place_panel(desk, scene, world, cell), href, code=code,
                  spot=lambda x, y: desk.link(placer=chosen, x=x, y=y) if chosen else None)


def _world_mode(desk: Desk, selected: Optional[str], edit: Optional[Order], fleet: Optional[str],
                received: dict) -> _Shown:
    view, report = desk.view, desk.report
    if edit is not None:
        selected = world_of(view, edit, getattr(report, "own_treasures", ()), report.foreign_fleets) or selected
    if selected is None:
        choices = owned_worlds(view) or view.worlds
        selected = min((w.id for w in choices), key=world_order, default=None)
    scene = _scene(desk, selected)
    if received:  # Pour l'affichage seul : les mondes du joueur gardent leur place.
        whole, place = merged(view, received), layout(view.worlds, scene.notes)
        scene = replace(scene, view=whole, received={ident: origin(sheet) for ident, sheet in received.items()},
                        risks=dangers(whole, report.foreign_fleets, desk.player_notes),
                        notes=noted(scene, place, place.grid))
    world = next((w for w in view.worlds if w.id == selected), None)
    if edit is not None and edit.action in GENERAL_ORDERS:
        edit = None
    panel = "" if world is None else world_panel(desk, world, fleet=fleet, edit=edit)
    if selected in received:
        panel += sheet_panel(desk, received[selected], alone=world is None)
    return _Shown(scene, panel, lambda ident: desk.link(monde=ident))


def can_place(desk: Desk, ident: Optional[str]) -> bool:
    return desk.current and any(w.id == ident and w.coordinates is None for w in desk.view.worlds)


def _plan(desk: Desk, ident: str, values: dict[str, str], edit: Optional[Order]) -> Optional[Plan]:
    view, risks = desk.view, _risks(desk)
    fleet = next((f for f in view.own_fleets if f.id == ident), None)
    if fleet is None:
        return None
    if edit is None or edit.subject != ident:
        edit = move_order(desk, ident)
    graph, limit = graph_of(view), max(1, view.dep)
    fixed = decode_path(values["chemin"]) if values.get("chemin") else ()
    # Un déplacement déjà préparé se montre tel quel ; en choisir un autre repart du monde de la flotte.
    saved = () if edit is None else edit.path if isinstance(edit, RouteOrder) else (edit.target,)
    fixed, saved = (p if len(p) <= limit and connected_path(fleet.world, p, graph) else () for p in (fixed, saved))
    end = fixed[-1] if fixed else fleet.world
    reach = distances(graph, end, limit - len(fixed))
    safest, target, path = values.get("calcul") == "sur", values.get("vers"), fixed
    if target in reach:
        path = (*fixed, *best_path(graph, end, target, limit - len(fixed), risks, safest=safest))
    else:
        target = None
        if not {"chemin", "vers"} & set(values):
            path = saved
    return Plan(fleet, edit, limit, fixed, path, target, safest, reach, risks)


def _risks(desk: Desk) -> dict:
    return dangers(desk.view, desk.report.foreign_fleets, desk.player_notes)


def _scene(desk: Desk, selected: Optional[str], plan: Optional[Plan] = None) -> Scene:
    report, view = desk.report, desk.view
    planned, prepared = _prepared(desk, None if plan is None else plan.fleet.id)
    return Scene(
        view, report.foreign_fleets, desk.player_notes, desk.world_notes, desk.homes,
        risks=_risks(desk) if plan is None else plan.risks, selected=selected,
        rings={} if selected is None else distances(published_links(view.worlds), selected, RINGS),
        treasures=Counter(piece.world for piece in getattr(report, "own_treasures", ())),
        museums=getattr(report, "museum_worlds", ()), past=_past_moves(desk), planned=planned, prepared=prepared,
        route=(plan.fleet.world, *plan.path) if plan is not None else (),
        reachable=frozenset(plan.reach) if plan is not None else None)


def _past_moves(desk: Desk) -> tuple:
    """(flotte, si elle est au joueur, mondes) des déplacements vus au tour publié."""
    moves = []
    if desk.view.turn > desk.first:
        before = {f.id: f.world for f in desk._read(desk.view.turn - 1).knowledge.own_fleets}
        moves = [(f.id, True, (before[f.id], f.world)) for f in desk.view.own_fleets
                 if before.get(f.id, f.world) != f.world]
    return (*moves, *((trail.fleet, False, tuple(w for w in (trail.origin, trail.world, trail.destination) if w))
                      for trail in desk.report.trails))


def _prepared(desk: Desk, moving: Optional[str]) -> tuple[tuple, Counter]:
    """Trajets du brouillon, sauf celui de la flotte `moving`, tracé à part ; et le nombre d'ordres par monde."""
    routes, count = [], Counter()
    pieces = getattr(desk.report, "own_treasures", ())
    for order in () if desk.draft is None else desk.draft.orders:
        world = world_of(desk.view, order, pieces, desk.report.foreign_fleets)
        if world is not None:
            count[world] += 1
        if order.action in MOVEMENTS and order.subject != moving:
            path = order.path if isinstance(order, RouteOrder) else (order.target,)
            routes.append((order.subject, (world, *path)))
    return tuple(routes), count
