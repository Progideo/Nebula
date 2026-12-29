"""Les ordres préparés, leurs remarques, les rappels et les suggestions."""

from html import escape
from typing import Optional

from nebula.partie.order_families import GENERAL_ORDERS, world_of
from nebula.partie.order_review.exposure import production_cost, published_budget
from nebula.regles.orders import Action, Order
from nebula.regles.research import ResearchOutsideSlice, allocate_research
from .board_header import sending
from .board_icons import action_icon, icon
from .board_paths import world_order
from .draft_html import diagnostic_item, draft_fields, weight_one_notice
from .meva_form import meva_overflows, meva_warning
from .order_labels import order_words
from .page_frame import action_link, banner, hidden, plural
from .suggestions import owned_worlds, spent


def order_row(desk, order: Order, back: str = "", *, brief: bool = False) -> str:
    """Un ordre du brouillon, ses remarques et ses commandes, en icônes dans la fiche d'un monde (`brief`)."""
    pieces = getattr(desk.report, "own_treasures", ())
    world = world_of(desk.view, order, pieces, desk.report.foreign_fleets)
    progress = research_progress(desk, order.action)
    # La progression calculée ici dit mieux que ces deux remarques ce que donnera la recherche.
    told = ("credit_de_recherche_non_publie", "up_au_dela_du_plafond") if progress else ()
    remarks = "".join(diagnostic_item(d) for d in desk.review.diagnostics
                      if order.id in d.orders and d.code not in told) + progress
    overflows = meva_overflows(desk.view, desk.draft.orders)
    if order.action is Action.MEVA and world in overflows:
        remarks += (f'<li class="condition"><strong>Avertissement</strong> · '
                    f'{escape(meva_warning(overflows[world]))}</li>')
    for item in desk.exposures:
        if order.id in item.orders:
            remarks += ('<li class="condition"><strong>Condition</strong> · Cet ordre peut être refusé à la phase 1. '
                        f'{escape(weight_one_notice(item))}</li>')
    title, rest = order_words(desk.view, order, pieces)
    cost = _cost(desk, order)
    under = " · ".join(filter(None, (rest, f"{cost} UP" if cost and not rest.endswith(" UP") else "")))
    command = lambda name, word: f'{icon(name)}<span{" class=\"cache\"" if brief else ""}>{word}</span>'
    actions = ""
    if desk.open:
        change = ""
        if order.action not in GENERAL_ORDERS:
            where = dict(voir="ordres") if desk.legacy else dict(modifier=order.id)
            change = f'<a href="{desk.link(monde=world, **where)}">{command("crayon", "Modifier")}</a>'
        actions = (f'<div class="order-row-actions">{change}<form method="post" action="{desk.base}/carte">'
                   f'{draft_fields(desk.view, desk.draft, "enlever", order.id)}{hidden("retour", back) if back else ""}'
                   f'<button>{command("fermer", "Enlever")}</button></form></div>')
    return (f'<article class="order-row" data-ordre="{escape(order.id)}">{action_icon(order.action)}<p>'
            f'{escape(title)}{f"<small>{escape(under)}</small>" if under else ""}</p>'
            f'{f"<ul>{remarks}</ul>" if remarks else ""}{actions}</article>')


def _cost(desk, order: Order) -> int:
    """Unités de production qu'engage un ordre, quand son monde publie sa production."""
    details = next((w.details for w in desk.view.worlds if w.id == order.subject), None)
    return 0 if details is None else production_cost(order, details, desk.role) or 0


def research_progress(desk, action: Action) -> str:
    """Où mènera la recherche préparée, avec le crédit que la fiche du joueur garde d'un tour à l'autre."""
    if action not in desk.research:
        return ""
    category, terms, credit = desk.research[action]
    spent_up = sum(o.amount or 0 for o in desk.draft.orders if o.action is action)
    try:
        after = allocate_research(terms, credit, spent_up)
    except ResearchOutsideSlice:
        room = (terms.maximum - credit.level) * terms.cost - credit.retained_up
        return (f'<li class="blocking"><strong>Bloquant</strong> · {category.value} ne dépasse pas le niveau '
                f'{terms.maximum} : il n’y reste que {room} UP à investir.</li>')
    return (f"<li>{plural(spent_up, 'UP').replace('UPs', 'UP')} ce tour en {category.value} : "
            f"{research_level(terms, after)}.</li>")


def research_level(terms, credit) -> str:
    if credit.level == terms.maximum:
        return f"niveau {credit.level}, le plus haut"
    return f"niveau {credit.level}, avec {credit.retained_up} UP sur {terms.cost} vers le niveau {credit.level + 1}"


def order_list(desk, back: str) -> str:
    """Tout le brouillon, par monde, avec la production engagée. Le titre de chaque monde mène à la carte."""
    pieces = getattr(desk.report, "own_treasures", ())
    groups: dict[Optional[str], list[Order]] = {}
    for order in desk.draft.orders:
        groups.setdefault(world_of(desk.view, order, pieces, desk.report.foreign_fleets), []).append(order)
    general = "".join(diagnostic_item(d) for d in desk.review.diagnostics if not d.orders)
    parts = [f"<ul>{general}</ul>"] if general else []
    owned = {w.id: w for w in owned_worlds(desk.view)}
    for world in sorted(groups, key=lambda w: (w is not None, world_order(w or ""))):
        title = "Ordres généraux" if world is None else f'<a href="{desk.link(monde=world)}">Monde {escape(world)}</a>'
        budget = published_budget(owned[world]) if world in owned else 0
        used = ""
        if budget:
            used = f'<span class="up">{spent(desk.view, desk.draft.orders, world, desk.role)} / {budget} UP</span>'
        parts.append(f'<div class="order-group" data-monde="{escape(world or "")}"><h3>{title}{used}</h3>'
                     + "".join(order_row(desk, order, back, brief=back == "ordres") for order in groups[world])
                     + "</div>")
    return "".join(parts) or '<p class="muted">Aucun ordre préparé.</p>'


def dismiss_form(desk, key: str, back: str) -> str:
    return (f'<form method="post" action="{desk.base}/carte/ecarter">{hidden("jeton", desk.ticket("ecarter"))}'
            f'{hidden("cle", key)}{hidden("retour", back)}<button class="discret">Écarter</button></form>')


def reminder_list(desk, back: str) -> str:
    rows = ""
    for item in sorted(desk.reminders, key=lambda r: r.empty):
        place = desk.link(monde=item.world, flotte=item.subject if item.kind == "flotte" else None)
        empty = ' <span class="muted">Flotte vide</span>' if item.empty else ""
        rows += f'<li><a href="{place}">{escape(item.text)}</a>{empty}{dismiss_form(desk, item.key, back)}</li>'
    if desk.hidden_count:
        rows += (f'<li class="muted">{plural(desk.hidden_count, "rappel")} ou suggestions écartés pour ce tour'
                 f'{dismiss_form(desk, "", back).replace("Écarter", "Tout réafficher")}</li>')
    return f'<ul class="rappels">{rows}</ul>' if rows else '<p class="muted">Rien à signaler.</p>'


def suggestion_list(desk) -> str:
    rows = []
    for item in desk.suggestions:
        order = item.order
        fields = (draft_fields(desk.view, desk.draft, "ajouter") + hidden("action", order.action.value)
                  + hidden("sujet", order.subject) + (hidden("cible", order.target) if order.target else "")
                  + (hidden("quantite", order.amount) if order.amount else "") + hidden("retour", "ordres"))
        rows.append(f'<li><p><a href="{desk.link(monde=item.world)}">{escape(item.text)}</a>'
                    f'<br><span class="muted">{escape(item.reason)}</span></p>'
                    f'<form method="post" action="{desk.base}/carte">{fields}<button>Ajouter</button></form>'
                    f'{dismiss_form(desk, item.key, "ordres")}</li>')
    return f'<ul class="rappels">{"".join(rows)}</ul>' if rows else '<p class="muted">Aucune suggestion.</p>'


def changed_notice(desk) -> str:
    """En tête de l'onglet « Ordres », dans les deux modes : sur téléphone, le bas de la fiche ne le dit pas."""
    if not desk.open or desk.sent != "modifie" or desk.context.receipt is None:
        return ""
    return banner("condition", "Brouillon modifié", f"La version {desk.context.receipt.revision} reste valable "
                  "à la clôture tant que vous n’avez pas renvoyé vos ordres.")


def orders_panel(desk, *, opened: bool = False) -> str:
    """`opened` : un rappel vient d'être écarté, la liste des rappels reste dépliée."""
    if desk.draft is None:
        return '<p class="muted">Aucun ordre à donner sur ce rapport.</p>'
    send = ""
    if desk.open:
        simulate = action_link(f"{desk.base}/simulation", "Simuler le tour", "recherche", "bouton")
        review = action_link(f"{desk.base}/envoi", "Relire et envoyer mes ordres", "envoyer", "bouton principal")
        send = f'<div class="gros-boutons">{simulate}{review}</div>'
    return (f'{order_list(desk, "ordres")}<details class="pli">'
            f'<summary>Suggestions{icon("chevron", "chevron")}</summary>{suggestion_list(desk)}</details>'
            f'<details class="pli"{" open" if opened else ""}>'
            f'<summary>À vérifier{icon("chevron", "chevron")}</summary>{reminder_list(desk, "ordres")}</details>{send}')


def unsent_notice(desk) -> str:
    """Un ordre préparé mais pas envoyé est perdu à la clôture : le dire sur l'écran même où il se prépare. Une fois
    l'envoi à jour, le rappeler."""
    if not desk.open or desk.draft is None:
        return ""
    count = len(desk.draft.orders)
    if desk.sent == "a-jour":
        # Le même jugement que le bouton d'envoi : les deux ne se contredisent jamais.
        good = sending(desk)[0] == "vert"
        text = f"{plural(count, 'ordre')} envoyé{'s' if count > 1 else ''}"
        more, tone = ("Tout est à jour.", " fait") if good else ("Il reste des points à voir.", "")
        return (f'<div class="non-envoye envoi-fait{tone}"><p><strong>{text}</strong><small>{more}</small></p>'
                f'<a href="{desk.base}/envoi">Voir l’envoi</a></div>')
    if not (count or desk.sent == "modifie"):
        return ""
    text = ("Vous avez changé vos ordres depuis l’envoi. À la clôture, c’est l’ancien envoi qui comptera."
            if desk.sent == "modifie" else
            f"{plural(count, 'ordre')} au brouillon, rien d’envoyé. Sans envoi, rien ne sera joué à la clôture.")
    return (f'<div class="non-envoye{" rouge" if desk.sent == "jamais" else ""}"><p><strong>{text}</strong></p>'
            f'<a href="{desk.base}/envoi">Relire et envoyer</a></div>')
