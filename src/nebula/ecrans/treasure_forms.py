"""Les trésors d’un monde, et les formulaires pour les charger ou les décharger."""

from html import escape
from typing import Optional

from nebula.partie.known_treasures import treasure_destinations, treasure_order_available, treasure_transfer_limited
from nebula.partie.order_families import TREASURE_ORDERS
from nebula.regles.orders import Action, Order
from nebula.regles.treasure_inventory import TreasureLocation
from .board_paths import world_order
from .draft_html import draft_fields
from .order_labels import order_label
from .page_frame import hidden


def _treasure_forms(desk, piece, edit: Optional[Order], planned: frozenset = frozenset()) -> str:
    limited = treasure_transfer_limited(desk.role)
    controls = draft_fields(desk.view, desk.draft, "ajouter" if edit is None else "modifier", edit.id if edit else None)
    forms = ""
    targets = treasure_destinations(desk.view, desk.report.foreign_fleets, piece, limited=limited)
    if targets and Action.LOAD_TREASURE not in planned and (edit is None or edit.action is Action.LOAD_TREASURE):
        options = "".join(
            f'<option value="{escape(f.id)}"{" selected" if edit is not None and edit.target == f.id else ""}>'
            f'Flotte {escape(f.id)} · {escape(getattr(f, "owner", None) or desk.view.player)}</option>'
            for f in sorted(targets, key=lambda f: world_order(f.id)))
        forms += (f'<form method="post" class="order-form" action="{desk.base}/carte">{controls}'
                  f'{hidden("action", Action.LOAD_TREASURE.value)}{hidden("sujet", piece.id)}'
                  f'<label>Charger sur <select name="cible" required>{options}</select></label><button>Charger</button>'
                  f'{"<small>Un autre joueur ne le reçoit que s’il est Antiquaire.</small>" if limited else ""}</form>')
    unload = Order("en-attente", desk.view.player, Action.UNLOAD_TREASURE, piece.id)
    wanted = edit is None or edit.action is Action.UNLOAD_TREASURE
    if wanted and Action.UNLOAD_TREASURE not in planned and treasure_order_available(desk.report, unload):
        forms += (f'<form method="post" class="order-form" action="{desk.base}/carte">{controls}'
                  f'{hidden("action", Action.UNLOAD_TREASURE.value)}{hidden("sujet", piece.id)}'
                  '<button>Décharger sur le monde</button></form>')
    return forms


def treasures_section(desk, world: str, edit: Optional[Order] = None) -> str:
    rows = []
    for piece in sorted(getattr(desk.report, "own_treasures", ()), key=lambda p: (p.label, p.id)):
        if piece.world == world and (edit is None or edit.subject == piece.id):
            where = "au sol" if piece.location is TreasureLocation.WORLD else f"à bord de la flotte {piece.holder}"
            planned = [] if edit is not None or desk.draft is None else [
                o for o in desk.draft.orders if o.subject == piece.id and o.action in TREASURE_ORDERS]
            done = "".join(f'<br><span class="fait">Ordre préparé : '
                           f'{escape(order_label(desk.view, o, (piece,)))}</span>'
                           f' <a href="{desk.link(voir="ordres")}">Voir mes ordres</a>' for o in planned)
            forms = _treasure_forms(desk, piece, edit, frozenset(o.action for o in planned)) if desk.open else ""
            rows.append(f'<li><strong>{escape(piece.label)}</strong> <span class="muted">{escape(where)}</span>{done}'
                        f'{forms}</li>')
    museum = '<p class="muted">Musée actif.</p>' if world in getattr(desk.report, "museum_worlds", ()) else ""
    return f'{museum}<ul class="tresors">{"".join(rows)}</ul>' if rows else ""
