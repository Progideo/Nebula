"""L’écran de jeu : la carte à gauche ; à droite, le monde choisi, les ordres, les flottes et le résumé du rapport
(NBL-D370)."""

from html import escape
from typing import Optional

from nebula.regles.orders import Order
from .account_html import orders_section
from .board_header import header
from .board_map import Scene
from .draft_list import changed_notice, orders_panel, reminder_list, unsent_notice
from .fleet_panels import fleet_list
from .legacy_html import legacy_panel, mode_switch
from .map_frame import SHEET, map_section, map_tools, search_box
from .notices import notice
from .order_labels import order_label
from .page_frame import action_link, banner, hidden
from .page_shell import page
from .report_html import _report


def report_tab(desk) -> str:
    full = action_link(f"{desk.base}/bilan?tour={desk.view.turn}", "Voir le compte rendu complet", "rapport",
                       "bouton principal")
    return (f'<div class="gros-boutons">'
            f'{full}</div>') + _report(desk.report, lambda w: desk.link(monde=w),
                                       orders=orders_section(desk, title="h3"))


def next_world(desk, scene: Scene) -> str:
    """D'un monde sans ordre au suivant (NBL-D497)."""
    if not desk.open or scene.placing is not None or scene.route:
        return ""
    here, following, count = scene.selected in desk.waiting, desk.next_world(scene.selected), len(desk.waiting)
    if not count:
        return '<p class="suite fait-ok">Aucun monde n’attend d’ordre.</p>'
    go = "" if following is None else (f'<a class="bouton" href="{desk.link(monde=following)}">Monde suivant à traiter '
                                       f'({count - here})</a>')
    skip = ""
    if here:
        fields = (hidden("jeton", desk.ticket("ecarter")) + hidden("lieu", scene.selected)
                  + hidden("tour", desk.view.turn))
        skip = (f'<form method="post" action="{desk.base}/carte/ecarter">{fields}<button class="discret" '
                'title="Ne plus me rappeler ce monde pendant ce tour">Rien à faire ici</button></form>')
    return f'<div class="suite">{go or "<span>Dernier monde à traiter.</span>"}{skip}</div>'


def board_page(desk, scene: Scene, href, index, *, tab: str, code: Optional[str], world_html: str,
               done: Optional[Order] = None, spot=None) -> str:
    view = desk.view
    past = "" if desk.current else banner("archive", f"Archive T{view.turn:02d} · Lecture seule",
                                          f'<a href="{desk.base}/carte">Revenir au tour en cours</a>')
    orders = "Ordres" if desk.draft is None else f"Ordres ({len(desk.draft.orders)})"
    writing = desk.legacy and desk.draft is not None
    if writing:
        written = legacy_panel(desk, scene.selected, reminder_list(desk, "ordres"))
        if desk.open and scene.selected:
            world_html = action_link(desk.link(monde=scene.selected, voir="ordres"), "Écrire les ordres de ce monde",
                                     "crayon", "bouton ecrire-ici") + world_html
    else:
        written = orders_panel(desk, opened=code == "ecarte")
    tabs = (("monde", "Monde", world_html),
            ("ordres", orders, mode_switch(desk) + changed_notice(desk) + written),
            ("flottes", "Flottes", fleet_list(desk.without_forms)),
            ("rapport", "Résumé", report_tab(desk)))
    marks = "".join(f'<input type="radio" name="onglet" id="ong-{key}"{" checked" if key == tab else ""}>'
                    f'<label for="ong-{key}">{escape(title)}</label>'
                    for key, title, _ in tabs)
    folds = "".join(f'<div class="volet" id="volet-{key}">{content}</div>' for key, _, content in tabs)
    what = "" if done is None else order_label(view, done, getattr(desk.report, "own_treasures", ()))
    more, end = "", ""
    if desk.current and any(w.coordinates is None for w in view.worlds):
        if scene.placing is not None:
            end = (f'<a class="bouton principal" href="{desk.link(monde=scene.selected or None)}">'
                   f'Terminer le déplacement</a>')
        else:
            more = action_link(desk.link(placer="oui"), "Déplacer les mondes", "carte", "bouton")
    if desk.shared_with or desk.sharers:
        more += action_link(f"{desk.base}/equipe", "Carte d’équipe", "population", "bouton")
    tools = (search_box(desk, index) + map_tools(past=bool(scene.past), more=f'<span id="placement">{more}</span>')
             + f'<span id="fin-placement">{end}</span>')
    foot = f"{notice(code, what)}{unsent_notice(desk)}{next_world(desk, scene)}"
    body = (f'<body class="jeu">{header(desk, "carte", lambda turn: desk.link(tour=turn, monde=scene.selected))}<main '
            f'class="plateau">{map_section(scene, href, tools, spot)}{SHEET}<aside id="panneau" aria-label="Détails '
            f'et ordres"><div class="onglets">{marks}{folds}</div>'
            f'{past}{f"<div class=\"pied-panneau\">{foot}</div>" if foot else ""}</aside></main></body>')
    return page(f"Tour {view.turn:02d}", body)
