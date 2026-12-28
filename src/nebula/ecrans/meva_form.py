"""Le formulaire de mise en valeur d'un monde (MEVA), et l'avertissement si ses places ne suffisent pas."""

from collections import defaultdict
from html import escape
from typing import Optional

from nebula.partie.knowledge import Knowledge
from nebula.partie.order_choices import OrderChoice, meva_places
from nebula.partie.order_families import world_of
from nebula.regles.orders import Action, Order
from .order_labels import MEVA_EFFECTS
from .report_html import meva_indicator


def meva_warning(places: int) -> str:
    """Un avertissement, pas un refus : l'ordre reste permis (NBL-D35)."""
    if not places:
        return "Aucune place ne reste : tous les VC engagés seront perdus (D35)."
    return f"Au-delà de {places} place{'s' if places > 1 else ''}, tous les VC engagés seront perdus (D35)."


def meva_overflows(view: Knowledge, orders: tuple[Order, ...]) -> dict[str, int]:
    """Les mondes où ce joueur engage plus de VC qu'il ne reste de places au dernier rapport, et ces places."""
    engaged = defaultdict(int)
    for order in orders:
        world = world_of(view, order) if order.action is Action.MEVA else None
        if world is not None and order.amount is not None:
            engaged[world] += order.amount
    places = {world: meva_places(view, world) for world in engaged}
    return {world: places[world] for world, total in engaged.items()
            if places[world] is not None and total > places[world]}


def meva_fields(view: Knowledge, choice: OrderChoice, edit: Optional[Order]) -> list[str]:
    fleet = next(f for f in view.own_fleets if f.id == choice.subject)
    chosen = None if edit is None else edit.target
    options = "".join(f'<option value="{effect}"{" selected" if effect == chosen else ""}>'
                      f'{MEVA_EFFECTS[effect].capitalize()}</option>' for effect in choice.targets)
    amount = edit.amount if edit is not None and edit.amount is not None else ""
    return [
        f"<p>Flotte {escape(fleet.id)} · {fleet.vc} VC en orbite de {escape(fleet.world)}</p>",
        f'<label>VC sacrifiés <input name="quantite" type="number" min="1" max="{fleet.vc}" step="1" '
        f'value="{amount}" required></label>',
        f"<small>De 1 à {fleet.vc} VC, selon la flotte publiée.</small>",
        f'<label>Effet <select name="cible" required>{options}</select></label>',
        "<small>Capacité minière : chaque VC avance de trois tours la prochaine augmentation de la capacité minière du "
        "propriétaire. Le gain reste acquis si le monde est neutre, pris ou offert ce tour.</small>",
        *_places(view, fleet, amount or 0),
        "<small>Phase 12 · Effet conditionnel : dépend des MEVA d’autres Explorateurs et de la présence de la flotte "
        "et de ses VC à cette phase. Aucune place n’est réservée.</small>",
    ]


def _places(view, fleet, amount):
    """Ce que le rapport dit des places qui restent sur le monde."""
    places = meva_places(view, fleet.world)
    indicator = meva_indicator(next(item for item in view.worlds if item.id == fleet.world), view.turn)
    if places is None:
        known = f" Dernier indicateur connu : {indicator}." if indicator is not None else ""
        yield ("<small>Le dernier rapport ne publie pas d’indicateur à jour pour ce monde. Les places restantes ne "
               f"sont pas calculées.{escape(known)}</small>")
        return
    count = f"{places} place reste" if places < 2 else f"{places} places restent"
    yield (f"<p>Selon le rapport du tour {view.turn:02d}, {count} au plus sur {escape(fleet.world)} "
           f"({escape(indicator)}).</p>")
    yield ("<small>Si les VC engagés sur ce monde, par vous ou par d’autres Explorateurs, dépassent les places "
           "restantes, tous sont perdus. Les points et les effets sont limités aux places (règle D35).</small>")
    if max(fleet.vc, amount) > places:
        yield f'<p class="condition"><strong>Avertissement</strong> · {escape(meva_warning(places))}</p>'
