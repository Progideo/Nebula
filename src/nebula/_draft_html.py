"""Rendu serveur des ordres structurés, sans calcul officiel du tour."""

from collections import defaultdict
from html import escape
from typing import Optional
from urllib.parse import urlencode

from ._report_html import shell
from .coloniser import Action, Order, Profile
from .drafts import Draft, OrderChoice, choices, world_of
from .knowledge import Diagnostic, Knowledge, preview, validate


_ACTIONS = {
    Action.EMIGRATE: "Émigrer",
    Action.MOVE: "Déplacer la flotte",
    Action.VP_TO_VI: "Convertir des VP en VI",
}
_DIAGNOSTICS = {
    "profil_hors_tranche": "Profil hors de la tranche disponible.",
    "ordres_exclusifs": "Ordres exclusifs pour une même flotte.",
    "source_ou_liaison_non_autorisee": "Monde de départ ou liaison indisponible.",
    "flotte_ou_liaison_non_autorisee": "Flotte ou liaison indisponible d’après le rapport.",
    "budget_connu_insuffisant": "Ressources connues insuffisantes pour l’ensemble des émigrations de ce monde.",
    "vp_connus_insuffisants": "Protections connues insuffisantes pour les conversions de ce monde.",
    "possession_et_vp_a_verifier": "Possession et protections à vérifier à la phase 11.",
    "possession_non_etablie": "Le brouillon et les renseignements publiés n’établissent pas la possession de ce monde.",
}
_CONDITIONS = {
    "preconditions_au_poids_5": "Préconditions de l’émigration à vérifier à la phase 5.",
    "aucune_capture_garantie": "Aucune capture garantie.",
    "possession_au_poids_11": "Confirmer la conversion uniquement si le monde vous appartient à la phase 11.",
    "stock_vp_au_poids_11": "Le nombre de protections nécessaire doit être disponible à cette phase.",
    "flotte_en_mesure_de_se_deplacer_au_poids_14": "Flotte en mesure de se déplacer à la phase 14.",
}


def _label(view: Knowledge, order: Order) -> str:
    if order.action is Action.EMIGRATE:
        return f"Émigrer de {order.subject} vers {order.target}"
    if order.action is Action.MOVE:
        return f"Déplacer {order.subject} de {world_of(view, order)} vers {order.target}"
    if order.action is Action.VP_TO_VI:
        return f"Convertir des VP en VI sur {order.subject}"
    return "Ordre non pris en charge"


def _link(route: str, view: Knowledge, **values: str) -> str:
    return escape(route + "?" + urlencode({"rapport": view.turn, **values}))


def _hidden(name: str, value) -> str:
    return f'<input type="hidden" name="{name}" value="{escape(str(value))}">'


def _controls(view: Knowledge, draft: Draft, operation: str, order: Optional[str] = None) -> str:
    fields = [
        _hidden("operation", operation), _hidden("rapport", view.turn),
        _hidden("revision", draft.revision), _hidden("jeton", draft.token),
    ]
    if order is not None:
        fields.append(_hidden("ordre", order))
    return "".join(fields)


def _form(route: str, view: Knowledge, draft: Draft, choice: OrderChoice, edit: Optional[Order]) -> str:
    operation = "ajouter" if edit is None else "modifier"
    title = _ACTIONS[choice.action]
    if choice.action is Action.MOVE:
        title += f" {choice.subject}"
    fields = []
    if choice.targets:
        options = "".join(f'<option value="{escape(target)}"'
                          f'{" selected" if edit is not None and edit.target == target else ""}>'
                          f'{escape(target)}</option>' for target in choice.targets)
        fields.append(f'<label>Destination <select name="cible" required>{options}</select></label>')
    if choice.action in {Action.EMIGRATE, Action.VP_TO_VI}:
        label = "Population" if choice.action is Action.EMIGRATE else "Protections VP"
        amount = edit.amount if edit is not None else ""
        fields.append(f'<label>{label} <input name="quantite" type="number" min="1" step="1" '
                      f'value="{amount}" required></label>')
        if choice.action is Action.VP_TO_VI:
            fields.append('<small>La possession et les protections doivent être vérifiées.</small>')
    return (
        f'<form method="post" action="{route}" class="order-form"><fieldset><legend>{escape(title)}</legend>'
        f'{_controls(view, draft, operation, None if edit is None else edit.id)}'
        f'{_hidden("action", choice.action.value)}{_hidden("sujet", choice.subject)}'
        f'{"".join(fields)}<button>{"Ajouter l’ordre" if edit is None else "Enregistrer la modification"}</button>'
        '</fieldset></form>'
    )


def _message(diagnostic: Diagnostic) -> str:
    tone, title = ("blocking", "Bloquant") if diagnostic.severity == "erreur" else ("condition", "Condition")
    explanation = _DIAGNOSTICS.get(diagnostic.code, "Ordre indisponible d’après ce rapport.")
    return f'<li class="{tone}"><strong>{title}</strong> · {escape(explanation)}</li>'


def _listing(route: str, view: Knowledge, draft: Draft, diagnostics: tuple[Diagnostic, ...]) -> str:
    rows = defaultdict(list)
    for order in draft.orders:
        rows[world_of(view, order)].append(order)
    content = ['<section aria-labelledby="brouillon"><h2 id="brouillon">Brouillon par monde</h2>']
    generic = "".join(_message(diagnostic) for diagnostic in diagnostics if not diagnostic.orders)
    if generic:
        content.append(f"<ul>{generic}</ul>")
    if not rows:
        content.append("<p>Aucun ordre préparé.</p>")
    for world in sorted(rows, key=lambda name: (name is None, name or "")):
        name = "Sans monde" if world is None else f"Monde {world}"
        content.append(f'<div class="order-group" data-monde="{escape(world or "")}"><h3>{escape(name)}</h3>')
        for order in rows[world]:
            feedback = "".join(_message(diagnostic) for diagnostic in diagnostics if order.id in diagnostic.orders)
            amount = "" if order.amount is None else f" · Quantité {order.amount}"
            content.append(
                f'<article class="order-row" data-ordre="{escape(order.id)}">'
                f'<p><strong>{escape(_label(view, order))}</strong>{amount}</p>'
                f'{f"<ul>{feedback}</ul>" if feedback else ""}'
                '<div class="order-row-actions">'
                f'<a href="{_link(route, view, modifier=order.id)}">Modifier</a>'
                f'<form method="post" action="{route}">{_controls(view, draft, "enlever", order.id)}'
                '<button>Enlever</button></form></div></article>'
            )
        content.append("</div>")
    content.append("</section>")
    return "".join(content)


def _entry(
    route: str, view: Knowledge, draft: Draft, world: Optional[str], edit: Optional[Order],
) -> str:
    links = []
    for item in sorted(view.worlds, key=lambda ident: ident.id):
        current = ' aria-current="true"' if item.id == world else ""
        links.append(f'<a href="{_link(route, view, monde=item.id)}"{current}>{escape(item.id)}</a>')
    rendered = []
    if world is not None:
        for choice in choices(view, world):
            if edit is None or choice.action is edit.action and choice.subject == edit.subject:
                rendered.append(_form(route, view, draft, choice, edit))
    heading = ("Modifier l’ordre" if edit is not None else "Ajouter un ordre")
    if world is not None:
        heading += f" · Monde {world}"
    actions = "".join(rendered) or "<p>Aucune action disponible dans ce contexte.</p>"
    return (f'<section aria-labelledby="saisie"><h2 id="saisie">{escape(heading)}</h2>'
            f'<nav aria-label="Choisir un monde connu">{"".join(links)}</nav>{actions}</section>')


def render_draft(
    view: Knowledge, profile: Profile, draft: Draft, selected: Optional[str], edit: Optional[Order], route: str,
    *, deposit_href: Optional[str] = None,
) -> str:
    heading = f"Ordres du tour {view.turn + 1:02d}"
    simulation = preview(view, profile, draft.orders) if draft.preview_revision == draft.revision else None
    review = simulation.review if simulation is not None else validate(view, profile, draft.orders)
    if simulation is None:
        detail = ("<p>Aperçu périmé. Recalculez-le pour cette révision.</p>"
                  if draft.preview_revision is not None else "<p>Aucun aperçu pour cette révision.</p>")
    elif not review.accepted:
        detail = "<p>Aperçu bloqué. Corrigez les diagnostics du brouillon.</p>"
    else:
        labels = {order.id: _label(view, order) for order in draft.orders}
        items = "".join(f'<li>{escape(labels[effect.order])}<ul>'
                        + "".join(f"<li>{escape(_CONDITIONS[condition])}</li>"
                                  for condition in effect.conditions) + "</ul></li>"
                        for effect in simulation.conditional)
        detail = (f'<p>Rapport {view.turn:02d} · révision {draft.revision}</p>'
                  + (f"<ul>{items}</ul>" if items else "<p>Aucun effet à présenter.</p>"))

    back = f'{route.rsplit("/", 1)[0]}/rapport'
    query = urlencode({"tour": view.turn, **({"monde": selected} if selected is not None else {})})
    deposit = "" if deposit_href is None else f'<a href="{escape(deposit_href)}">Dépôt et reçu</a>'
    content = (
        '<body><header><strong>Nebula</strong>'
        f'<nav aria-label="Joueur"><a href="{escape(f"{back}?{query}#fiche")}">Rapport et carte</a>{deposit}</nav></header>'
        f'<main><h1>{heading}</h1><p>Brouillon · Non déposé · révision {draft.revision} · rapport {view.turn:02d}</p>'
        '<p class="muted">Le brouillon n’est pas un dépôt.</p><div class="draft-columns">'
        f'{_listing(route, view, draft, review.diagnostics)}{_entry(route, view, draft, selected, edit)}'
        '</div><section id="apercu" aria-labelledby="apercu-titre">'
        f'<h2 id="apercu-titre">Aperçu non officiel</h2>{detail}'
        '<p class="muted">Les effets conditionnels reposent uniquement sur votre rapport publié. '
        'L’aperçu ne prédit ni résultat officiel, ni rencontre, ni tirage.</p>'
        f'<form method="post" action="{route}">{_controls(view, draft, "apercu")}'
        '<button>Calculer l’aperçu</button></form></section></main></body>'
    )
    return shell(heading, content)
