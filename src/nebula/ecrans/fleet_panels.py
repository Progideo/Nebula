"""Les flottes : la liste, et le trajet tracé sur la carte."""

from html import escape
from typing import Optional

from nebula.partie.draft_route import encode_path
from nebula.partie.send_checks import _FLEET_SUBJECTS
from nebula.regles.orders import VESSEL_TRANSFERS, Action, Order
from .board_icons import icon
from .board_paths import world_order
from .draft_html import draft_fields
from .order_labels import order_words
from .page_frame import action_link, hidden, plural, url
from .report_html import foreign_fleet_text, own_fleet_text


def on_fleet(action: Action) -> bool:
    transfer = VESSEL_TRANSFERS.get(action)
    return action in _FLEET_SUBJECTS or transfer is not None and not transfer.source_world


def move_order(desk, fleet: str) -> Optional[Order]:
    return next((o for o in desk.draft.orders if o.subject == fleet and o.action in (Action.MOVE, Action.ROUTE)), None)


def _empty_fleet(fleet) -> str:
    return ('<p class="condition">Flotte vide : construisez-y ou transférez-y des vaisseaux ce tour-ci pour qu’elle '
            'parte.</p>'
            if fleet.vc + fleet.vt == 0 else "")


def move_link(desk, fleet) -> str:
    known = {w.id for w in desk.view.worlds}
    links = next(w.links for w in desk.view.worlds if w.id == fleet.world)
    if not set(links) & known:
        return ""
    label = "Changer le déplacement" if move_order(desk, fleet.id) else "Déplacer sur la carte"
    return action_link(desk.link(trajet=fleet.id), label, "carte", "bouton principal")


def fleet_orders(desk, fleet: str) -> list[Order]:
    return [o for o in desk.draft.orders if o.subject == fleet and on_fleet(o.action)]


def simulate_link(desk, mine, target) -> str:
    best = max(mine, key=lambda f: f.vc, default=None)
    if best is None or not hasattr(target, "vc"):
        return ""
    levels = {t.player: t for t in desk.report.known_military}
    known = levels.get(target.owner)
    note = desk.player_notes.get(target.owner)
    href = url(f"{desk.base}/simulateur", a_vc=best.vc, a_vt=best.vt, a_cargo=best.cargo_mp, a_car=desk.car or 1,
               b_vc=target.vc, b_vt=target.vt,
               b_att=(known and known.attack) or (note and note.attack) or None,
               b_def=(known and known.defence) or (note and note.defence) or None)
    return f' · <a href="{href}">Simuler</a>'


def fleet_notice(fleet) -> str:
    """Une flotte en paix se déplace sans rien prendre : le dire avant le départ (NBL-D429)."""
    if not getattr(fleet, "peaceful", False):
        return ""
    return ('<p class="condition">En paix, cette flotte ne prendra aucun monde. Sa fiche permet de la mettre en guerre.'
            '</p>')


def route_panel(desk, plan) -> str:
    """Le trajet tracé sur la carte, étape par étape, avec ses dangers."""
    fleet, order = plan.fleet, plan.edit
    common = dict(trajet=fleet.id, modifier=order.id if order is not None else None)
    back = action_link(desk.link(monde=fleet.world, flotte=fleet.id),
                       f"Flotte {escape(fleet.id)} / Monde {escape(fleet.world)}", "retour")
    parts = [f'<p class="revenir">{back}</p>'
             f'<h2>Déplacer la flotte {escape(fleet.id)}</h2><p>{own_fleet_text(fleet)}</p>'
             f'{_empty_fleet(fleet)}{fleet_notice(fleet)}<p>Départ : monde {escape(fleet.world)}. Votre DEP permet '
             f'{plural(plan.limit, "déplacement")}. '
             'Cliquez la destination sur la carte, ou choisissez-la ici.</p>']
    if plan.reach:
        options = "".join(f'<option value="{escape(w)}"{" selected" if w == plan.target else ""}>Monde {escape(w)} · '
                          f'{plural(n, "déplacement")}</option>'
                          for w, n in sorted(plan.reach.items(), key=lambda item: (item[1], world_order(item[0]))))
        fields = hidden("trajet", fleet.id) + (hidden("modifier", order.id) if order is not None else "")
        if plan.fixed:
            fields += hidden("chemin", encode_path(plan.fixed))
        parts.append(f'<form method="get" class="order-form" action="{desk.base}/carte">{fields}'
                     f'<label>Destination <select name="vers">{options}</select></label>'
                     f'<label>Chemin <select name="calcul"><option value="court">le plus court</option>'
                     f'<option value="sur"{" selected" if plan.safest else ""}>le plus sûr</option></select></label>'
                     '<button>Tracer</button></form>')
    if plan.path:
        steps = (f'<li>Monde {escape(fleet.world)} <span class="muted">Origine du trajet</span>'
                 f'</li>') + "".join(f'<li>Monde {escape(w)} <span class="risque r{plan.risks[w].level}">'
                                     f'{escape(plan.risks[w].text)}</span></li>'
                        for w in plan.path)
        parts.append(f'<ol class="etapes" aria-label="Étapes du trajet">{steps}</ol>')
        operation = "ajouter" if order is None else "modifier"
        fields = draft_fields(desk.view, desk.draft, operation, order.id if order is not None
                              else None) + hidden("sujet", fleet.id)
        fields += (hidden("action", Action.MOVE.value) + hidden("cible", plan.path[0]) if len(plan.path) == 1
                   else hidden("action", Action.ROUTE.value) + hidden("chemin", encode_path(plan.path)))
        links = []
        if plan.target is not None:
            other = "court" if plan.safest else "sur"
            again = desk.link(**common, chemin=encode_path(plan.fixed), vers=plan.target, calcul=other)
            links.append(f'<a href="{again}">{"Chemin le plus court" if plan.safest else "Chemin le plus sûr"}</a>')
        if plan.path != plan.fixed and len(plan.path) < plan.limit:
            links.append(f'<a href="{desk.link(**common, chemin=encode_path(plan.path))}">Continuer depuis le monde '
                         f'{escape(plan.path[-1])}</a>')
        links.append(f'<a href="{desk.link(**common, chemin=encode_path(plan.path[:-1]))}">Retirer la dernière étape'
                     f'</a>')
        save = "Enregistrer ce déplacement" if order is None else "Modifier le déplacement"
        parts.append(f'<form method="post" class="valider" action="{desk.base}/carte">{fields}'
                     f'<button class="principal">{save}'
                     f'</button></form><p class="actions">{" ".join(links)}</p>')
        if plan.risks[plan.path[-1]].level == 4:
            parts.append('<p class="condition">Un trou noir termine le trajet : la sortie est tirée au hasard et la '
                         'flotte peut perdre des vaisseaux.</p>')
    elif not plan.reach:
        parts.append('<p class="condition">Aucun monde connu n’est à portée.</p>')
    parts.append('<p class="muted">Le danger vient de votre dernier rapport et de vos notes sur les joueurs. '
                 'Il ne prédit rien.</p>')
    return f'<div class="trajet-panneau">{"".join(parts)}</div>'


def fleet_list(desk) -> str:
    """Une ligne par flotte, à ouvrir : ce qu'elle porte, ses ordres et son déplacement."""
    rows, opened = [], False
    see = "Ouvrir la flotte et ses ordres" if desk.open else "Voir la flotte"
    for fleet in sorted(desk.view.own_fleets, key=lambda f: (f.vc + f.vt == 0, world_order(f.id))):
        orders = fleet_orders(desk, fleet.id) if desk.draft is not None else []
        state = "; ".join(" · ".join(filter(None, order_words(desk.view, o))) for o in orders) or "Sans ordre"
        waiting = not orders and fleet.vc + fleet.vt > 0
        first, opened = waiting and not opened, opened or waiting  # La première flotte qui attend un ordre est ouverte.
        move = move_link(desk, fleet) if desk.open else ""
        rows.append(f'<li class="mienne{"" if orders else " libre"}"><details{" open" if first else ""}><summary>'
                    f'{icon("flotte")}<strong>Flotte {escape(fleet.id)}</strong>'
                    f'<span>Monde {escape(fleet.world)}</span>{icon("suite", "chevron")}</summary><p>'
                    f'{own_fleet_text(fleet)}</p>'
                    + (f'<p class="muted">{escape(state)}</p>' if desk.open else "") + move
                    + f'<p>{action_link(desk.link(monde=fleet.world, flotte=fleet.id), see, "aller")}</p></details>'
                      f'</li>')
    for fleet in sorted(desk.report.foreign_fleets, key=lambda f: world_order(f.id)):
        text = foreign_fleet_text(fleet)
        if text:
            world = action_link(desk.link(monde=fleet.world), f"Voir le monde {escape(fleet.world)}", "aller")
            rows.append(f'<li class="autre"><details><summary>{icon("flotte")}<strong>'
                        f'Flotte {escape(fleet.id)}</strong><span>Monde {escape(fleet.world)}</span>'
                        f'{icon("suite", "chevron")}</summary><p>{escape(text)}</p><p>{world}</p></details></li>')
    filters = "".join(f'<input type="radio" name="filtre" id="filtre-{key}"{" checked" if key == "toutes" else ""}>'
                      f'<label for="filtre-{key}">{text}</label>'
                      for key, text in (("toutes", "Toutes"), ("miennes", "Les miennes"), ("libres", "Sans ordre"),
                                        ("autres", "Autres")))
    return (f'<label class="avec-script filtre" hidden><span class="cache">Filtrer les flottes</span>'
            f'<input type="search" id="filtre-texte" placeholder="Numéro, monde ou joueur"></label>'
            f'<div class="onglets filtres" role="group" aria-label="Filtrer les flottes">{filters}</div>'
            f'<ul class="flottes">{"".join(rows)}</ul>') if rows else '<p class="muted">Aucune flotte connue.</p>'
