"""Écran « Simuler le tour » : ce que donneraient les ordres du brouillon, d'après les connaissances du joueur (NBL-D425)."""

from dataclasses import replace
from html import escape

from ._account_html import _table, change, events_section, fleets_section, order_text, points_section, worlds_section
from ._board_html import _AIMS_WORLD
from ._board_paths import world_order
from ._draft_html import _label
from .coloniser import MOVEMENTS
from .fallback import UNFORESEEN


def _supposed(desk, found):
    """Le bureau du joueur, comme si le tour simulé était publié. Les mondes jamais observés n'y ont pas de chiffres."""
    report = replace(found.report, knowledge=replace(found.report.knowledge, worlds=tuple(
        w for w in found.report.knowledge.worlds if w.id not in found.unseen)))
    account = replace(found.account, facts=tuple(f for f in found.account.facts if f.world not in found.unseen))
    return replace(desk, report=report, current=False, _account=lambda turn: account)


def orders_part(desk, found) -> str:
    pieces = getattr(desk.report, "own_treasures", ())
    label = lambda order: escape(_label(desk.view, order, pieces)) + ("" if order.amount is None else f" · {order.amount}")
    unknown = [item for item in found.account.orders if item.reason == UNFORESEEN]
    failed = [item for item in found.account.orders if not item.applied and item.reason != UNFORESEEN]
    done = [item for item in found.account.orders if item.applied]
    parts = [f'<h3>{title} ({len(items)})</h3><ul class="ordres-joues">{"".join(order_text(i, desk.report) for i in items)}</ul>'
             for title, items in (("Seraient sans effet", failed), ("Seraient exécutés", done)) if items]
    left = [*found.skipped, *(item.order for item in unknown)]
    if left:
        parts.append(f'<h3>Pas simulés ({len(left)})</h3><p>Ordres bloquants, trésors envoyés à un joueur dont vous n’avez pas noté '
                     'la classe, ou cas que la simulation ne sait pas jouer.</p>'
                     f'<ul class="ordres-joues">{"".join(f"<li>{label(o)}</li>" for o in left)}</ul>')
    return "<h2>Vos ordres</h2>" + ("".join(parts) or '<p class="muted">Aucun ordre au brouillon : voici le tour si vous ne faites rien.</p>')


def doubts_part(desk, found) -> str:
    """Les mondes où vos ordres vous mènent sans que votre rapport dise ce qui s'y trouve aujourd'hui."""
    touched = {f.world for f in found.report.knowledge.own_fleets} | {f.world for f in found.account.facts}
    # Les autres ordres visent une flotte ou un joueur, qui peuvent porter le même numéro qu'un monde.
    touched |= {o.order.target for o in found.account.orders if o.order.action in _AIMS_WORLD | MOVEMENTS} | {
        world for item in found.account.orders for world in getattr(item.order, "path", ())}
    rows = []
    for world in sorted(touched - {None}, key=world_order):
        name = f'<a href="{desk.link(monde=world)}">Monde {escape(world)}</a>'
        if world in found.unseen:
            rows.append(f"<li>{name} : jamais observé. La simulation le suppose vide et neutre.</li>")
        elif world in found.dated:
            rows.append(f"<li>{name} : dernier état connu au tour {found.dated[world]:02d}.</li>")
    return f'<h2>Mondes mal connus</h2><p>Le résultat peut y être tout autre.</p><ul>{"".join(rows)}</ul>' if rows else ""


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


def forecast_body(desk, found) -> str:
    """`found` : la simulation, ou rien si le moteur ne sait pas jouer ce tour supposé."""
    turn = desk.view.turn + 1
    back = (f'<p><a class="bouton" href="{desk.link(voir="ordres")}">Changer mes ordres</a> '
            + (f'<a class="bouton principal" href="{desk.base}/envoi">Relire et envoyer mes ordres</a>' if desk.open else "") + "</p>")
    intro = (f'<section><p class="avis condition"><strong>Simulation du tour {turn:02d}, rien n’est envoyé.</strong> Elle joue votre brouillon '
             'avec les règles de la partie, comme si aucun autre joueur ne donnait d’ordre.</p>'
             '<details><summary>Ce que la simulation suppose</summary><ul>'
             '<li>Elle ne sait que ce que disent votre dernier rapport, votre fiche et vos notes sur les joueurs.</li>'
             '<li>Les autres joueurs ne bougent pas, mais leurs flottes et leurs protections embusquent. '
             f'{"Seuls ceux que vous avez notés" if desk.cruel else "Seuls ceux que vous avez déclarés alliés ou notés"} « Allié sûr » ou '
             '« Plutôt fiable » vous laissent passer.</li>'
             '<li>Un niveau ATT ou DEF que ni votre rapport ni vos notes ne donnent est supposé égal au vôtre.</li>'
             '<li>Les tirages au sort sont fictifs : une population peut finir à une ou deux unités près.</li>'
             '<li>Vos trésors sont comptés. Ceux d’un monde ou d’une flotte que vous prendriez ne le sont pas, car votre rapport ne les montre pas.</li>'
             + ('<li>Les effets d’anciennes mises en valeur sur la croissance ne sont pas comptés.</li>' if desk.cruel else
                '<li>Le dernier tour est secret : ni ses bonus, ni les effets d’anciennes mises en valeur sur la croissance '
                'ne sont comptés.</li>') + '</ul></details>'
             f'{back}</section>')
    if found is None:
        return intro + '<section><p class="avis blocking">Cette situation ne peut pas être simulée. Vos ordres restent valables.</p></section>'
    later, link = _supposed(desk, found), lambda world, fleet=None: desk.link(monde=world)
    sections = (orders_part(desk, found), doubts_part(desk, found), populations_part(desk, found), events_section(later, link),
                worlds_section(later, link), fleets_section(later, link),
                points_section(later))
    return intro + "".join(f"<section>{section}</section>" for section in sections if section)
