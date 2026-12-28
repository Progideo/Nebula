"""Écran « Simuler le tour » : ce que donneraient les ordres du brouillon, d'après les connaissances du joueur (NBL-D425)."""

from dataclasses import replace
from html import escape

from nebula.partie.order_families import WORLD_AIMING
from nebula.regles.fallback import UNFORESEEN
from nebula.regles.orders import MOVEMENTS
from .account_html import _table, change, events_section, fleets_section, order_text, points_section, worlds_section
from .board_icons import icon
from .board_paths import world_order
from .order_labels import order_words
from .page_frame import action_link, banner, chip


def _supposed(desk, found):
    """Le bureau du joueur, comme si le tour simulé était publié. Les mondes jamais observés n'y ont pas de chiffres."""
    report = replace(found.report, knowledge=replace(found.report.knowledge, worlds=tuple(
        w for w in found.report.knowledge.worlds if w.id not in found.unseen)))
    account = replace(found.account, facts=tuple(f for f in found.account.facts if f.world not in found.unseen))
    return replace(desk, report=report, current=False, _account=lambda turn: account)


def orders_part(desk, found) -> str:
    pieces = getattr(desk.report, "own_treasures", ())
    label = lambda order: " · ".join(map(escape, filter(None, order_words(desk.view, order, pieces))))
    unknown = [item for item in found.account.orders if item.reason == UNFORESEEN]
    failed = [item for item in found.account.orders if not item.applied and item.reason != UNFORESEEN]
    done = [item for item in found.account.orders if item.applied]
    parts = [f'<h3 class="surtitre{tone}">{title} ({len(items)})</h3><ul class="ordres-joues">{"".join(order_text(i, desk.report) for i in items)}</ul>'
             for title, items, tone in (("Seraient exécutés", done, " ok"), ("Seraient sans effet", failed, " condition")) if items]
    left = [*found.skipped, *(item.order for item in unknown)]
    if left:
        parts.append(f'<h3 class="surtitre muted">Pas simulés ({len(left)})</h3><p>Ordres bloquants, trésors envoyés à un joueur dont vous n’avez pas noté '
                     'la classe, ou cas que la simulation ne sait pas jouer.</p>'
                     f'<ul class="ordres-joues">{"".join(f"<li>{label(o)}</li>" for o in left)}</ul>')
    count = len(desk.draft.orders)
    return f'<div class="suite"><h2>Vos ordres</h2>{chip(f"{count} au brouillon", "cruel")}</div>' + ("".join(parts) or '<p class="muted">Aucun ordre au brouillon : voici le tour si vous ne faites rien.</p>')


def doubts_part(desk, found) -> str:
    """Les mondes où vos ordres vous mènent sans que votre rapport dise ce qui s'y trouve aujourd'hui."""
    touched = {f.world for f in found.report.knowledge.own_fleets} | {f.world for f in found.account.facts}
    # Les autres ordres visent une flotte ou un joueur, qui peuvent porter le même numéro qu'un monde.
    touched |= {o.order.target for o in found.account.orders if o.order.action in WORLD_AIMING | MOVEMENTS} | {
        world for item in found.account.orders for world in getattr(item.order, "path", ())}
    rows = []
    for world in sorted(touched - {None}, key=world_order):
        name = f'<a href="{desk.link(monde=world)}">Monde {escape(world)}</a>'
        if world in found.unseen:
            rows.append(f"<li>{chip(name, 'attention', 'alerte')}<p>Jamais observé. La simulation le suppose vide et neutre.</p></li>")
        elif world in found.dated:
            rows.append(f"<li>{chip(name)}<p>Dernier état connu au tour {found.dated[world]:02d}.</p></li>")
    return f'<h2>Mondes mal connus</h2><p class="muted">Le résultat peut y être tout autre.</p><ul class="mal-connus">{"".join(rows)}</ul>' if rows else ""


def populations_part(desk, found) -> str:
    """Population sur plafond de chaque monde, tour après tour."""
    tracks = [t for t in found.populations if t.world not in found.unseen]
    if not tracks:
        return ""

    def cell(step, before):
        if step is None:
            return "<td>–</td>"
        people, cap, converts = step
        return (f'<td>{people}{change(people, None if before is None else before[0])} <small>/ {cap}'
                f'{f", dont {converts} convertis" if converts else ""}</small></td>')

    rows = [f'<tr><th scope="row"><a href="{desk.link(monde=t.world)}">{escape(t.world)}</a></th>'
            + "".join(cell(step, t.steps[rank - 1] if rank else None) for rank, step in enumerate(t.steps)) + "</tr>"
            for t in sorted(tracks, key=lambda t: world_order(t.world))]
    sums = [sum(t.steps[rank][0] for t in tracks if t.steps[rank] is not None) for rank in range(len(tracks[0].steps))]
    rows.append('<tr class="total"><th scope="row">Total</th>' + "".join(
        f"<td>{total}{change(total, sums[rank - 1] if rank else None)}</td>" for rank, total in enumerate(sums)) + "</tr>")
    head = ["Monde", "Aujourd’hui", *(f"Fin du tour {desk.view.turn + rank:02d}" for rank in range(1, len(sums)))]
    return ("<h2>Évolution des populations</h2><p>Population, puis plafond du monde. Vos ordres jouent au premier tour ; ensuite, "
            "personne n’en donne plus.</p>" + _table(head, rows, "Évolution des populations"))


def _assumed(desk) -> str:
    trusted = "Seuls ceux que vous avez notés" if desk.cruel else "Seuls ceux que vous avez déclarés alliés ou notés"
    last = ("Les effets d’anciennes mises en valeur sur la croissance ne sont pas comptés." if desk.cruel else
            "Le dernier tour est secret : ni ses bonus, ni les effets d’anciennes mises en valeur sur la croissance ne sont comptés.")
    return ('<h3 class="surtitre projection">Hypothèses de calcul</h3>'
            '<p>Les estimations dépendent de votre dernier rapport et de vos notes sur les joueurs. Les tirages au sort sont fictifs.</p>'
            f'<details class="deplier"><summary>{icon("chevron", "chevron")}Toutes les hypothèses</summary><ul>'
            '<li>La simulation ne sait que ce que disent votre dernier rapport, votre fiche et vos notes sur les joueurs.</li>'
            f'<li>Les autres joueurs ne bougent pas, mais leurs flottes et leurs protections embusquent. {trusted} « Allié sûr » ou « Plutôt fiable » vous laissent passer.</li>'
            '<li>Un niveau ATT ou DEF que ni votre rapport ni vos notes ne donnent est supposé égal au vôtre.</li>'
            '<li>Les tirages au sort sont fictifs : une population peut finir à une ou deux unités près.</li>'
            '<li>Vos trésors sont comptés. Ceux d’un monde ou d’une flotte que vous prendriez ne le sont pas, car votre rapport ne les montre pas.</li>'
            f'<li>{last}</li></ul></details>')


def forecast_body(desk, found) -> str:
    """`found` : la simulation, ou rien si le moteur ne sait pas jouer ce tour supposé."""
    intro = banner("projection", "Projection du brouillon · Rien n’est envoyé",
                   "Elle joue votre brouillon avec les règles de la partie, comme si aucun autre joueur ne donnait d’ordre. Les défenses et les embuscades restent possibles.")
    send = (f'<div class="fin-page">{action_link(f"{desk.base}/envoi", "Relire et envoyer mes ordres", "envoyer", "bouton principal")}</div>' if desk.open else "")
    if found is None:
        return intro + f'<section>{banner("blocking", "Cette situation ne peut pas être simulée", "Vos ordres restent valables.")}{_assumed(desk)}</section>{send}'
    later, link = _supposed(desk, found), lambda world, fleet=None: desk.link(monde=world)
    fold = lambda title, body, opened="": f'<details class="deplier"{opened}><summary>{icon("chevron", "chevron")}{title}</summary>{body}</details>' if body else ""
    after = events_section(later, link) + worlds_section(later, link) + fleets_section(later, link) + points_section(later)
    return (f'{intro}<div class="deux large"><section>{orders_part(desk, found)}</section><section>{doubts_part(desk, found)}{_assumed(desk)}</section></div>'
            f'<section class="suites">{fold("Évolution des populations sur six tours", populations_part(desk, found), " open")}'
            f'{fold("Événements, mondes, flottes et points", after, " open")}</section>{send}')
