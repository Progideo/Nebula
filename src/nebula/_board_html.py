"""Rendu de l'écran de jeu : carte à gauche, monde, ordres, flottes et compte rendu à droite (NBL-D370)."""

from html import escape
from typing import Optional
from urllib.parse import urlencode

from ._account_html import orders_section
from ._board_map import MODES, RINGS, Scene, layout, legend, render_map
from ._board_paths import world_order
from ._board_style import page
from ._deposit_html import _time
from ._draft_html import _ACTIONS, _controls, _form, _hidden, _label, _message, _meva_overflows, \
    meva_warning, weight_one_notice
from ._draft_route import encode_path
from ._player_map import connections, world_status
from ._report_html import _report, _trail, foreign_fleet_text, own_fleet_text, world_facts, world_marks
from ._send_checks import _FLEET_SUBJECTS
from .annexes import MAX_CELL, WorldNote
from .coloniser import (
    BATTERY_FIRES, BUILD_ACTIONS, COMBAT_ACTIONS, CONVERT_EMIGRATIONS, MP_ACTIONS, POPULATION_CARGO_ACTIONS, POSTURES,
    PROTECTION_FIRES, ROBOT_ACTIONS, VESSEL_TRANSFERS, WORLD_FIRE_ACTIONS, WORLD_PROBES, Action, Order,
)
from .drafts import (
    DRAFT_RESEARCH, GENERAL_ORDERS, TREASURE_ORDERS, WORLD_DEVELOPMENT, OrderChoice, world_of,
)
from .knowledge import (
    NamedWorldIntel, published_budget, treasure_destinations, treasure_order_available, treasure_transfer_limited,
)
from .research import ResearchOutsideSlice, allocate_research
from .suggestions import owned_worlds, spent
from .treasure_inventory import TreasureLocation

_EMIGRATIONS = CONVERT_EMIGRATIONS | {Action.EMIGRATE, Action.EMIGRATE_ROBOTS}
_CATEGORIES = (
    ("Production", BUILD_ACTIONS | ROBOT_ACTIONS | frozenset(WORLD_DEVELOPMENT) | {Action.MEVA}),
    ("Population", _EMIGRATIONS),
    ("Recherche", frozenset(DRAFT_RESEARCH)),
    ("Cargaison", MP_ACTIONS | POPULATION_CARGO_ACTIONS | {Action.UNLOAD_PC}),
    ("Combat", COMBAT_ACTIONS | PROTECTION_FIRES | WORLD_FIRE_ACTIONS | BATTERY_FIRES
     | {Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.BUILD_BOMB, Action.SUPPRESS_AMBUSH}),
    ("Vaisseaux", frozenset(VESSEL_TRANSFERS)),
    ("Renseignement", frozenset(WORLD_PROBES) | {Action.PROBE_VC, Action.SPY}),
    ("Attitude", frozenset(POSTURES)),
)
_AIMS_WORLD = _EMIGRATIONS | frozenset(WORLD_PROBES) | {Action.PROBE_VC}

NOTICES = {
    "ajoute": ("ok", "Ordre ajouté au brouillon."), "modifie": ("ok", "Ordre modifié."),
    "deja": ("ok", "Cet ordre était déjà dans votre liste. Rien n’a été ajouté."),
    "place": ("ok", "Carte enregistrée : elle garde cette disposition."),
    "plan": ("ok", "La carte est de nouveau disposée automatiquement."),
    "enleve": ("ok", "Ordre retiré du brouillon."), "note": ("ok", "Note enregistrée."),
    "ecarte": ("ok", "Rappel écarté pour ce tour."), "envoye": ("ok", "Ordres envoyés."),
    "declare": ("ok", "Déclarations ajoutées au brouillon."), "message": ("ok", "Message anonyme remis."),
    "fichier": ("ok", "Fichier chargé."), "retire": ("ok", "Fichier supprimé."),
    "revision": ("blocking", "Le brouillon a changé entre-temps, dans un autre onglet peut-être. L’ordre n’a pas été "
                             "enregistré : vérifiez la liste, puis recommencez."),
    "indisponible": ("blocking", "Cet ordre n’est pas possible d’après votre rapport. Rien n’a été enregistré."),
    "case_prise": ("blocking", "Cette case est déjà occupée par un autre monde. Rien n’a été déplacé."),
    "case_invalide": ("blocking", f"La colonne et la ligne sont des nombres entiers de −{MAX_CELL} à {MAX_CELL}. Rien n’a été déplacé."),
    "saisie": ("blocking", "Saisie incomplète ou invalide. Rien n’a été enregistré."),
    "clos": ("blocking", "Le tour est clos : les ordres ne peuvent plus changer."),
    "introuvable": ("condition", "Aucun monde, aucune flotte ni aucun trésor connu ne correspond à cette recherche."),
    "vide": ("blocking", "Votre brouillon est vide : cochez la confirmation pour envoyer zéro ordre."),
    "plein": ("blocking", "Votre carnet est plein : supprimez d’abord des notes ou des fichiers."),
    "perime": ("blocking", "La page était périmée. Recommencez."),
    "illisible": ("blocking", "Ce fichier n’est ni un NBT, ni un NBA, ni un texte lisible de moins de 1 Mo."),
    "trop": ("blocking", "Vous avez déjà envoyé dix messages anonymes en 24 heures."),
}


def notice(code: Optional[str], what: str = "") -> str:
    if code not in NOTICES:
        return ""
    tone, text = NOTICES[code]
    return f'<p class="avis {tone}" role="status">{escape(text)}{f" <strong>{escape(what)}</strong>" if what else ""}</p>'


def plural(count: int, word: str) -> str:
    return f"{count} {word}{'s' if count > 1 else ''}"


def url(route: str, **values) -> str:
    kept = {key: value for key, value in values.items() if value is not None}
    return escape(f"{route}?{urlencode(kept)}" if kept else route)


# --------------------------------------------------------------------------------------------------- en-tête


def header(desk, active: str) -> str:
    links = [("carte", "Carte"), ("bilan", "Compte rendu"), ("joueurs", "Joueurs")]
    if desk.may_talk:
        links.append(("messages", "Messages"))
    links += [("simulateur", "Simulateur"), ("fichiers", "Fichiers")]
    nav = "".join(f'<a href="{desk.base}/{path}"{" aria-current=\"page\"" if path == active else ""}>{text}</a>'
                  for path, text in links)
    if desk.home is not None:
        nav += f'<a href="{desk.home}/">Mes parties</a>'
    role = f", {escape(desk.role.capitalize())}" if desk.role else ""
    state, send = "", ""
    if desk.archive is not None:
        rank = "ex æquo" if desk.archive.tied else ""
        state = (f'Partie terminée · vous êtes {desk.archive.position}{"er" if desk.archive.position == 1 else "e"} '
                 f'{rank} avec {desk.archive.total} points')
    elif desk.context is not None:
        when = f'<span class="echeance">{_time(desk.context.deadline)}</span>'
        state = f"Ordres du tour {desk.context.number:02d} · " + (f"jusqu’au {when}" if desk.open else "tour clos, calcul en cours")
        if desk.open:
            count = len(desk.draft.orders)
            status = ("envoyés" if desk.sent == "a-jour" else "modifiés depuis l’envoi" if desk.sent == "modifie"
                      else "pas encore envoyés")
            send = (f'<a class="envoyer {desk.sent}" href="{desk.base}/envoi">Envoyer mes ordres ({count})'
                    f'<small>{status}</small></a>')
    return (f'<header id="entete"><a class="marque" href="{desk.base}/carte">Nebula</a><nav aria-label="Écrans">{nav}</nav>'
            f'<p class="etat"><strong>{escape(desk.report.knowledge.player)}</strong>{role}<br>{state}</p>{send}'
            f'<form method="post" action="{desk.base if desk.home is None else desk.home}/deconnexion"><button class="discret">Se déconnecter</button></form></header>')


# ------------------------------------------------------------------------------------------- ordres préparés


def order_row(desk, order: Order, back: str = "") -> str:
    """Un ordre du brouillon, ses remarques et ses commandes."""
    pieces = getattr(desk.report, "own_treasures", ())
    world = world_of(desk.view, order, pieces, desk.report.foreign_fleets)
    progress = research_progress(desk, order.action)
    remarks = "".join(_message(d) for d in desk.review.diagnostics if order.id in d.orders
                      and not (progress and d.code in ("credit_de_recherche_non_publie", "up_au_dela_du_plafond"))) + progress
    overflows = _meva_overflows(desk.view, desk.draft.orders)
    if order.action is Action.MEVA and world in overflows:
        remarks += f'<li class="condition"><strong>Avertissement</strong> · {escape(meva_warning(overflows[world]))}</li>'
    for item in desk.exposures:
        if order.id in item.orders:
            remarks += ('<li class="condition"><strong>Condition</strong> · Cet ordre peut être refusé à la phase 1. '
                        f'{escape(weight_one_notice(item))}</li>')
    amount = "" if order.amount is None else f" · {order.amount}"
    actions = ""
    if desk.open:
        change = "" if order.action in GENERAL_ORDERS else f'<a href="{desk.link(monde=world, modifier=order.id)}">Modifier</a>'
        actions = (f'<div class="order-row-actions">{change}<form method="post" action="{desk.base}/carte">'
                   f'{_controls(desk.view, desk.draft, "enlever", order.id)}{_hidden("retour", back) if back else ""}'
                   f'<button>Enlever</button></form></div>')
    return (f'<article class="order-row" data-ordre="{escape(order.id)}"><p>{escape(_label(desk.view, order, pieces))}{amount}</p>'
            f'{f"<ul>{remarks}</ul>" if remarks else ""}{actions}</article>')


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
        return (f'<li class="blocking"><strong>Bloquant</strong> · {category.value} ne dépasse pas le niveau {terms.maximum} : '
                f'il n’y reste que {room} UP à investir.</li>')
    return f"<li>{plural(spent_up, 'UP').replace('UPs', 'UP')} ce tour en {category.value} : {_research_level(terms, after)}.</li>"


def _research_level(terms, credit) -> str:
    if credit.level == terms.maximum:
        return f"niveau {credit.level}, le plus haut"
    return f"niveau {credit.level}, avec {credit.retained_up} UP sur {terms.cost} vers le niveau {credit.level + 1}"


def order_list(desk, back: str) -> str:
    """Tout le brouillon, par monde. Le titre de chaque monde mène à la carte."""
    pieces = getattr(desk.report, "own_treasures", ())
    groups: dict[Optional[str], list[Order]] = {}
    for order in desk.draft.orders:
        groups.setdefault(world_of(desk.view, order, pieces, desk.report.foreign_fleets), []).append(order)
    general = "".join(_message(d) for d in desk.review.diagnostics if not d.orders)
    parts = [f"<ul>{general}</ul>"] if general else []
    for world in sorted(groups, key=lambda w: (w is not None, world_order(w or ""))):
        title = "Ordres généraux" if world is None else f'<a href="{desk.link(monde=world)}">Monde {escape(world)}</a>'
        parts.append(f'<div class="order-group" data-monde="{escape(world or "")}"><h3>{title}</h3>'
                     + "".join(order_row(desk, order, back) for order in groups[world]) + "</div>")
    return "".join(parts) or '<p class="muted">Aucun ordre préparé.</p>'


def dismiss_form(desk, key: str, back: str) -> str:
    return (f'<form method="post" action="{desk.base}/carte/ecarter">{_hidden("jeton", desk.ticket("ecarter"))}'
            f'{_hidden("cle", key)}{_hidden("retour", back)}<button class="discret">Écarter</button></form>')


def reminder_list(desk, back: str) -> str:
    rows = "".join(f'<li><a href="{desk.link(monde=item.world, flotte=item.subject if item.kind == "flotte" else None)}">'
                   f'{escape(item.text)}</a>{dismiss_form(desk, item.key, back)}</li>' for item in desk.reminders)
    if desk.hidden_count:
        rows += (f'<li class="muted">{plural(desk.hidden_count, "rappel")} ou suggestions écartés pour ce tour'
                 f'{dismiss_form(desk, "", back).replace("Écarter", "Tout réafficher")}</li>')
    return f'<ul class="rappels">{rows}</ul>' if rows else '<p class="muted">Rien à signaler.</p>'


def suggestion_list(desk) -> str:
    rows = []
    for item in desk.suggestions:
        order = item.order
        fields = (_controls(desk.view, desk.draft, "ajouter") + _hidden("action", order.action.value)
                  + _hidden("sujet", order.subject) + (_hidden("cible", order.target) if order.target else "")
                  + (_hidden("quantite", order.amount) if order.amount else "") + _hidden("retour", "ordres"))
        rows.append(f'<li><p><a href="{desk.link(monde=item.world)}">{escape(item.text)}</a>'
                    f'<br><span class="muted">{escape(item.reason)}</span></p>'
                    f'<form method="post" action="{desk.base}/carte">{fields}<button>Ajouter</button></form>'
                    f'{dismiss_form(desk, item.key, "ordres")}</li>')
    return f'<ul class="rappels">{"".join(rows)}</ul>' if rows else '<p class="muted">Aucune suggestion.</p>'


# --------------------------------------------------------------------------------------------------- saisie


def _on_fleet(action: Action) -> bool:
    transfer = VESSEL_TRANSFERS.get(action)
    return action in _FLEET_SUBJECTS or action is Action.MEVA or transfer is not None and not transfer.source_world


def _category(action: Action) -> str:
    return next((name for name, actions in _CATEGORIES if action in actions), "Autres")


def _menu(desk, offers: list[OrderChoice]) -> str:
    """Les ordres par famille ; un titre ouvre son formulaire, un seul à la fois."""
    families: dict[str, list[str]] = {}
    for choice in offers:
        aim = " vers-monde" if choice.action in _AIMS_WORLD else ""
        level = (f'<p class="muted">Aujourd’hui : {_research_level(*desk.research[choice.action][1:])}.</p>'
                 if choice.action in desk.research else "")
        families.setdefault(_category(choice.action), []).append(
            f'<details class="ordre{aim}" name="ordre"><summary>{escape(_ACTIONS[choice.action])}</summary>{level}'
            f'{_form(f"{desk.base}/carte", desk.view, desk.profile, desk.draft, choice, None)}</details>')
    order = [name for name, _ in _CATEGORIES] + ["Autres"]
    return "".join(f'<div class="famille"><h4>{name}</h4>{"".join(families[name])}</div>'
                   for name in order if name in families)


def _treasure_forms(desk, piece, edit: Optional[Order], planned: frozenset = frozenset()) -> str:
    limited = treasure_transfer_limited(desk.profile, desk.role)
    controls = _controls(desk.view, desk.draft, "ajouter" if edit is None else "modifier", edit.id if edit else None)
    forms = ""
    targets = treasure_destinations(desk.view, desk.report.foreign_fleets, piece, limited=limited)
    if targets and Action.LOAD_TREASURE not in planned and (edit is None or edit.action is Action.LOAD_TREASURE):
        options = "".join(
            f'<option value="{escape(f.id)}"{" selected" if edit is not None and edit.target == f.id else ""}>'
            f'Flotte {escape(f.id)} · {escape(getattr(f, "owner", None) or desk.view.player)}</option>'
            for f in sorted(targets, key=lambda f: world_order(f.id)))
        forms += (f'<form method="post" class="order-form" action="{desk.base}/carte">{controls}'
                  f'{_hidden("action", Action.LOAD_TREASURE.value)}{_hidden("sujet", piece.id)}'
                  f'<label>Charger sur <select name="cible" required>{options}</select></label><button>Charger</button>'
                  f'{"<small>Un autre joueur ne le reçoit que s’il est Antiquaire.</small>" if limited else ""}</form>')
    unload = Order("en-attente", desk.view.player, Action.UNLOAD_TREASURE, piece.id)
    if treasure_order_available(desk.report, unload) and Action.UNLOAD_TREASURE not in planned and (edit is None or edit.action is Action.UNLOAD_TREASURE):
        forms += (f'<form method="post" class="order-form" action="{desk.base}/carte">{controls}'
                  f'{_hidden("action", Action.UNLOAD_TREASURE.value)}{_hidden("sujet", piece.id)}'
                  '<button>Décharger sur le monde</button></form>')
    return forms


def _treasures(desk, world: str, edit: Optional[Order] = None) -> str:
    rows = []
    for piece in sorted(getattr(desk.report, "own_treasures", ()), key=lambda p: (p.label, p.id)):
        if piece.world == world and (edit is None or edit.subject == piece.id):
            where = "au sol" if piece.location is TreasureLocation.WORLD else f"à bord de la flotte {piece.holder}"
            planned = [] if edit is not None or desk.draft is None else [
                o for o in desk.draft.orders if o.subject == piece.id and o.action in TREASURE_ORDERS]
            done = "".join(f'<br><span class="fait">Ordre préparé : {escape(_label(desk.view, o, (piece,)))}</span> '
                           f'<a href="{desk.link(voir="ordres")}">Voir mes ordres</a>' for o in planned)
            rows.append(f'<li><strong>{escape(piece.label)}</strong> <span class="muted">{escape(where)}</span>{done}'
                        f'{_treasure_forms(desk, piece, edit, frozenset(o.action for o in planned)) if desk.open else ""}</li>')
    museum = '<p class="muted">Musée actif.</p>' if world in getattr(desk.report, "museum_worlds", ()) else ""
    return f'<section class="bloc"><h3>Mes trésors</h3>{museum}<ul class="tresors">{"".join(rows)}</ul></section>' if rows else ""


def move_order(desk, fleet: str) -> Optional[Order]:
    return next((o for o in desk.draft.orders if o.subject == fleet and o.action in (Action.MOVE, Action.ROUTE)), None)


def _empty_fleet(fleet) -> str:
    return ('<p class="condition">Flotte vide : construisez-y ou transférez-y des vaisseaux ce tour-ci pour qu’elle parte.</p>'
            if fleet.vc + fleet.vt == 0 else "")


def _move_link(desk, fleet) -> str:
    known = {w.id for w in desk.view.worlds}
    links = next(w.links for w in desk.view.worlds if w.id == fleet.world)
    if not set(links) & known:
        return ""
    label = "Changer le déplacement" if move_order(desk, fleet.id) else "Déplacer sur la carte"
    return f'<a class="bouton" href="{desk.link(trajet=fleet.id)}">{label}</a>'


def _fleet_orders(desk, fleet: str) -> list[Order]:
    return [o for o in desk.draft.orders if o.subject == fleet and _on_fleet(o.action)]


# ----------------------------------------------------------------------------------------------- fiche monde


def _facts(desk, world) -> str:
    """L'essentiel d'un coup d'œil, le reste du rapport sous un titre à ouvrir."""
    details, brief = world.details, ""
    if details is not None:
        owner = "Neutre" if details.owner is None else "À moi" if details.owner == desk.view.player else details.owner
        figures = (("Propriétaire", owner), ("Population", f"{details.population}/{details.cap}"), ("Industries", details.industries),
                   ("MP", details.mp), ("Mine", details.mining_capacity), ("VI", details.vi), ("VP", details.vp))
        brief = '<ul class="chiffres">' + "".join(f"<li><span>{a}</span> <strong>{escape(str(b))}</strong></li>" for a, b in figures) + "</ul>"
    rows = "".join(f"<dt>{escape(label)}</dt><dd>{escape(value)}</dd>" for label, value in world_facts(desk.view, world))
    return (f'{world_marks(desk.report, world)}{brief}<details class="faits"><summary>Tout ce que dit le rapport</summary>'
            f"<dl>{rows}</dl></details>")


def _history(desk, world: str) -> str:
    """Ce que les rapports successifs du joueur ont publié sur ce monde, rien d'autre."""
    rows = []
    for turn, seen, fleets in desk.history(world):
        details = seen.details
        cells = ("—",) * 6 if details is None else (
            "Neutre" if details.owner is None else details.owner, details.population, details.industries, details.mp,
            details.vi, details.vp)
        rows.append(f'<tr><th scope="row"><a href="{desk.link(tour=turn, monde=world)}">{turn:02d}</a></th>'
                    + "".join(f"<td>{escape(str(cell))}</td>" for cell in cells) + f"<td>{escape(', '.join(fleets))}</td></tr>")
    if not rows:
        return ""
    heads = "".join(f'<th scope="col">{h}</th>' for h in ("Tour", "À", "P", "I", "MP", "VI", "VP", "Flottes"))
    return (f'<details class="bloc"><summary>Historique ({plural(len(rows), "observation")})</summary><div class="tableau">'
            f'<table><thead><tr>{heads}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></details>')


def _note_form(desk, world) -> str:
    note = desk.world_notes.get(world.id, WorldNote())
    return (f'<details class="bloc"{" open" if note.text or note.home else ""}><summary>Mes notes privées</summary>'
            f'<form method="post" class="note" action="{desk.base}/carte/note">{_hidden("jeton", desk.ticket("note"))}'
            f'{_hidden("monde", world.id)}<label>Note <textarea name="texte" rows="2" maxlength="2000">{escape(note.text)}'
            f'</textarea></label><label><input type="checkbox" name="depart" value="oui"{" checked" if note.home else ""}> '
            f'Monde de départ d’un joueur</label><button>Enregistrer la note</button></form>'
            '<p class="muted">Visible de vous seul. Sans effet sur le jeu.</p></details>')


def place_panel(desk, scene, world, cell) -> str:
    """Mode « Déplacer les mondes » : ceux dont le rapport ne publie pas les coordonnées."""
    ident = "" if world is None else world.id
    start = (f'<form method="post" class="valider" action="{desk.base}/carte/placer">{_hidden("jeton", desk.ticket("placer"))}'
             f'{_hidden("monde", ident)}')
    step = ("Glissez un monde vers une case libre, ou cliquez-le pour le choisir et entrer ses coordonnées." if world is None else
            f"Monde {ident} choisi : glissez-le, cliquez une case libre, ou entrez ses coordonnées." if cell is None else
            f"Voici le monde {ident} à sa nouvelle place.")
    save = ("" if cell is None else f'{start}{_hidden("x", cell[0])}{_hidden("y", cell[1])}'
            '<button class="principal">Garder cette place</button></form>')
    if world is not None and cell is None:
        plan = layout(scene.view.worlds, scene.notes)
        column, row = plan.named(plan.grid[ident])
        save = (f'{start}<label>Colonne <input type="number" name="x" value="{column}" min="-{MAX_CELL}" max="{MAX_CELL}" required></label> '
                f'<label>Ligne <input type="number" name="y" value="{row}" min="-{MAX_CELL}" max="{MAX_CELL}" required></label> '
                '<button class="principal">Placer</button></form>')
    return (f'<h2>Déplacer les mondes</h2><p id="placer" data-jeton="{desk.ticket("placer")}">{escape(step)}</p>{save}'
            '<p class="muted">Chaque case porte sa colonne, puis sa ligne. Seuls les mondes sans coordonnées publiées se déplacent ; les autres restent en place. Cette disposition '
            'n’est vue que de vous et ne change rien au jeu.</p>'
            f'<p><a class="bouton" href="{desk.link(placer="oui", proposer="oui")}">Placement automatique</a> '
            '<span class="muted">Propose des liaisons droites ou en diagonale. Le calcul prend quelques secondes.</span></p>'
            f'{start}{_hidden("automatique", "oui")}<button class="discret">Effacer toutes mes places</button></form>'
            f'<p><a class="bouton principal" href="{desk.link(monde=ident or None)}">Terminer</a></p>')


def proposal_panel(desk, proposal) -> str:
    """Placement automatique : rien n'est enregistré tant que le joueur ne garde pas la proposition."""
    count = len(proposal.faults)
    if not proposal.links:
        result = "Aucun monde sans coordonnées n’a de liaison connue : il n’y a rien à aligner."
    elif not count:
        result = "Toutes les liaisons de ces mondes sont droites ou en diagonale, et aucune ne traverse un monde."
    else:
        result = (f"Meilleure solution trouvée : {count} liaison{'s' if count > 1 else ''} sur {proposal.links} "
                  f"rest{'ent' if count > 1 else 'e'} imparfaite{'s' if count > 1 else ''}, en orange sur la carte."
                  + ("" if proposal.sized else " La taille de la carte n’est pas encore connue : une liaison qui passe par un bord peut rester en biais."))
    flaws = "".join(f"<li>{escape(one)} – {escape(other)} : {'en biais' if why == 'oblique' else f'traverse le monde {escape(why)}'}</li>"
                    for (one, other), why in proposal.faults.items())
    mine = any(note.x is not None for note in desk.world_notes.values())
    places = " ".join(f"{ident}:{x}:{y}" for ident, (x, y) in proposal.places.items())
    moved = (f'{plural(proposal.moved, "monde")} {"changent" if proposal.moved > 1 else "change"} de place.' if proposal.moved else
             "Le calcul ne trouve pas mieux que votre carte actuelle : rien ne change.")
    return (f'<h2>Placement automatique</h2><p>{moved} '
            f'{result}</p>{f"<ul>{flaws}</ul>" if flaws else ""}'
            f'<p class="{"condition" if mine else "muted"}">Rien n’est encore enregistré. C’est une proposition, pas la vraie position des mondes.'
            f'{" La garder remplace aussi les places que vous avez choisies." if mine else ""}</p>'
            f'<form method="post" class="valider" action="{desk.base}/carte/placer">{_hidden("jeton", desk.ticket("placer"))}'
            f'{_hidden("places", places)}<button class="principal">Garder cette proposition</button></form>'
            f'<p><a class="bouton" href="{desk.link(placer="oui")}">Annuler</a></p>')


def world_panel(desk, world, *, fleet: Optional[str] = None, edit: Optional[Order] = None) -> str:
    view = desk.view
    name = f" « {escape(world.name)} »" if isinstance(world, NamedWorldIntel) else ""
    parts = [f'<h2>Monde {escape(world.id)}{name}</h2><p class="muted">{escape(world_status(world, view.turn)[1])}</p>',
             _facts(desk, world)]
    neighbours = sorted({b if a == world.id else a for a, b in connections(view.worlds) if world.id in (a, b)}, key=world_order)
    if neighbours:
        parts.append('<p class="voisins">Voisins : ' + " ".join(
            f'<a href="{desk.link(monde=n)}">{escape(n)}</a>' for n in neighbours) + "</p>")
    pieces = getattr(desk.report, "own_treasures", ())
    here = [o for o in desk.draft.orders if world_of(view, o, pieces, desk.report.foreign_fleets) == world.id] if desk.draft is not None else []
    if edit is not None:
        if edit.action in TREASURE_ORDERS:
            form = _treasures(desk, world.id, edit)
        else:
            form = "".join(_form(f"{desk.base}/carte", view, desk.profile, desk.draft, c, edit)
                           for c in desk.offers(world.id) if c.action is edit.action and c.subject == edit.subject)
        parts.append(f'<section class="bloc saisie{" vers-monde" if edit.action in _AIMS_WORLD else ""}"><h3>Modifier l’ordre</h3>{form}'
                     f'<p><a href="{desk.link(monde=world.id)}">Annuler</a></p></section>')
    if here:
        parts.append(f'<section class="bloc"><h3>Ordres préparés ici</h3>{"".join(order_row(desk, o) for o in here)}</section>')

    owned = any(w.id == world.id for w in owned_worlds(view))
    offers = desk.offers(world.id) if desk.open and edit is None else ()
    fleets = [f for f in sorted(view.own_fleets, key=lambda f: world_order(f.id)) if f.world == world.id]
    if fleets:
        cards = []
        for item in fleets:
            orders = _menu(desk, [c for c in offers if _on_fleet(c.action) and c.subject == item.id
                                  and c.action not in (Action.MOVE, Action.ROUTE)])
            done = len(_fleet_orders(desk, item.id)) if desk.draft is not None else 0
            state = f' <span class="fait">{plural(done, "ordre")}</span>' if done else ""
            more = (f'<details class="menu-flotte"{" open" if fleet == item.id else ""}><summary>Autres ordres de la flotte'
                    f'</summary>{orders}</details>') if orders else ""
            cards.append(f'<article class="flotte{" vise" if fleet == item.id else ""}" id="flotte-{escape(item.id)}">'
                         f'<h4>Flotte {escape(item.id)}{state}</h4><p>{own_fleet_text(item)}</p>'
                         f'{_move_link(desk, item) if desk.open else ""}{more}</article>')
        parts.append(f'<section class="bloc"><h3>Mes flottes ici</h3>{"".join(cards)}</section>')
    menu = _menu(desk, [c for c in offers if not _on_fleet(c.action)])
    if menu and owned:
        used, budget = spent(view, desk.draft.orders, world.id, desk.role), published_budget(world.details)
        parts.append(f'<section class="bloc"><h3>Ordres du monde</h3><p class="budget{" blocking" if used > budget else ""}">'
                     f'Production : {used} UP engagées sur {budget} publiées</p>{menu}</section>')
    others = [(f, foreign_fleet_text(f)) for f in desk.report.foreign_fleets if f.world == world.id]
    if any(text for _, text in others):
        rows = "".join(f'<li>Flotte {escape(f.id)} · {escape(text)}{_simulate_link(desk, fleets, f)}</li>' for f, text in others if text)
        parts.append(f'<section class="bloc"><h3>Autres flottes</h3><ul>{rows}</ul></section>')
    trails = "".join(f"<li>{escape(_trail(t))}</li>" for t in desk.report.trails if t.world == world.id)
    if trails:
        parts.append(f'<section class="bloc"><h3>Mouvements observés ce tour</h3><ul>{trails}</ul></section>')
    parts.append(_treasures(desk, world.id) if edit is None else "")
    if menu and not owned:
        parts.append(f'<details class="bloc"><summary>Si vous prenez ce monde ce tour</summary><p class="muted">Ces ordres ne '
                     f'valent que si le monde devient le vôtre avant leur phase.</p>{menu}</details>')
    parts += [_note_form(desk, world), _history(desk, world.id)]
    return "".join(parts)


def _simulate_link(desk, mine, target) -> str:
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


# ------------------------------------------------------------------------------------------------- trajets


def route_panel(desk, plan) -> str:
    """Le trajet tracé sur la carte, étape par étape, avec ses dangers."""
    fleet, order = plan.fleet, plan.edit
    common = dict(trajet=fleet.id, modifier=order.id if order is not None else None)
    parts = [f'<h2>Déplacer la flotte {escape(fleet.id)}</h2><p>{own_fleet_text(fleet)}</p>{_empty_fleet(fleet)}'
             f'<p>Départ : monde {escape(fleet.world)}. Votre DEP permet {plural(plan.limit, "déplacement")}. '
             'Cliquez la destination sur la carte, ou choisissez-la ici.</p>']
    if plan.reach:
        options = "".join(f'<option value="{escape(w)}"{" selected" if w == plan.target else ""}>Monde {escape(w)} · '
                          f'{plural(n, "déplacement")}</option>'
                          for w, n in sorted(plan.reach.items(), key=lambda item: (item[1], world_order(item[0]))))
        fields = _hidden("trajet", fleet.id) + (_hidden("modifier", order.id) if order is not None else "")
        if plan.fixed:
            fields += _hidden("chemin", encode_path(plan.fixed))
        parts.append(f'<form method="get" class="order-form" action="{desk.base}/carte">{fields}'
                     f'<label>Destination <select name="vers">{options}</select></label>'
                     f'<label>Chemin <select name="calcul"><option value="court">le plus court</option>'
                     f'<option value="sur"{" selected" if plan.safest else ""}>le plus sûr</option></select></label>'
                     '<button>Tracer</button></form>')
    if plan.path:
        steps = "".join(f'<li>Monde {escape(w)} <span class="risque r{plan.risks[w].level}">{escape(plan.risks[w].text)}</span></li>'
                        for w in plan.path)
        parts.append(f'<ol class="etapes" aria-label="Étapes du trajet">{steps}</ol>')
        operation = "ajouter" if order is None else "modifier"
        fields = _controls(desk.view, desk.draft, operation, order.id if order is not None else None) + _hidden("sujet", fleet.id)
        fields += (_hidden("action", Action.MOVE.value) + _hidden("cible", plan.path[0]) if len(plan.path) == 1
                   else _hidden("action", Action.ROUTE.value) + _hidden("chemin", encode_path(plan.path)))
        links = []
        if plan.target is not None:
            other = "court" if plan.safest else "sur"
            links.append(f'<a href="{desk.link(**common, chemin=encode_path(plan.fixed), vers=plan.target, calcul=other)}">'
                         f'{"Chemin le plus court" if plan.safest else "Chemin le plus sûr"}</a>')
        if plan.path != plan.fixed and len(plan.path) < plan.limit:
            links.append(f'<a href="{desk.link(**common, chemin=encode_path(plan.path))}">Continuer depuis le monde '
                         f'{escape(plan.path[-1])}</a>')
        links.append(f'<a href="{desk.link(**common, chemin=encode_path(plan.path[:-1]))}">Retirer la dernière étape</a>')
        parts.append(f'<form method="post" class="valider" action="{desk.base}/carte">{fields}'
                     f'<button class="principal">{"Enregistrer ce déplacement" if order is None else "Modifier le déplacement"}'
                     f'</button></form><p class="actions">{" ".join(links)}</p>')
        if plan.risks[plan.path[-1]].level == 4:
            parts.append('<p class="condition">Un trou noir termine le trajet : la sortie est tirée au hasard et la flotte '
                         'peut perdre des vaisseaux.</p>')
    elif not plan.reach:
        parts.append('<p class="condition">Aucun monde connu n’est à portée.</p>')
    parts.append(f'<p class="muted">Le danger vient de votre dernier rapport et de vos notes sur les joueurs. Il ne prédit rien.</p>'
                 f'<p><a href="{desk.link(monde=fleet.world, flotte=fleet.id)}">Revenir au monde {escape(fleet.world)}</a></p>')
    return "".join(parts)


# ------------------------------------------------------------------------------------------- flottes, écran


def fleet_list(desk) -> str:
    rows = []
    for fleet in sorted(desk.view.own_fleets, key=lambda f: world_order(f.id)):
        orders = _fleet_orders(desk, fleet.id) if desk.draft is not None else []
        state = "; ".join(_label(desk.view, o) for o in orders) or "sans ordre"
        rows.append(f'<li class="mienne{"" if orders else " libre"}"><a href="{desk.link(monde=fleet.world, flotte=fleet.id)}">'
                    f'Flotte {escape(fleet.id)}</a> · monde {escape(fleet.world)}<br><span>{own_fleet_text(fleet)}</span>'
                    + (f'<br><span class="muted">{escape(state)}</span>' if desk.open else "") + "</li>")
    for fleet in sorted(desk.report.foreign_fleets, key=lambda f: world_order(f.id)):
        text = foreign_fleet_text(fleet)
        if text:
            rows.append(f'<li class="autre"><a href="{desk.link(monde=fleet.world)}">Flotte {escape(fleet.id)}</a> · monde '
                        f'{escape(fleet.world)}<br><span>{escape(text)}</span></li>')
    filters = "".join(f'<label><input type="radio" name="filtre" id="filtre-{key}"{" checked" if key == "toutes" else ""}> {text}</label>'
                      for key, text in (("toutes", "Toutes"), ("miennes", "Les miennes"), ("libres", "Sans ordre"), ("autres", "Autres joueurs")))
    return (f'<div class="filtres" role="group" aria-label="Filtrer les flottes">{filters}</div>'
            f'<label class="avec-script" hidden>Filtrer <input type="search" id="filtre-texte" placeholder="numéro, monde, joueur"></label>'
            f'<ul class="flottes">{"".join(rows)}</ul>') if rows else '<p class="muted">Aucune flotte connue.</p>'


def orders_panel(desk) -> str:
    if desk.draft is None:
        return '<p class="muted">Aucun ordre à donner sur ce rapport.</p>'
    send = f'<p><a class="bouton principal" href="{desk.base}/envoi">Relire et envoyer mes ordres</a></p>' if desk.open else ""
    return (f'{order_list(desk, "ordres")}{send}<h3>Suggestions</h3>{suggestion_list(desk)}<h3>À vérifier</h3>'
            f'{reminder_list(desk, "ordres")}')


def search_box(desk, index) -> str:
    options = "".join(f'<option value="{escape(text)}">' for text, _, _ in index)
    return (f'<form method="get" id="recherche" class="recherche" role="search" action="{desk.base}/carte">'
            f'{_hidden("tour", desk.view.turn) if not desk.current else ""}'
            '<input type="search" name="cherche" list="connus" placeholder="Monde, flotte ou trésor" '
            f'aria-label="Chercher un monde, une flotte ou un trésor" required><datalist id="connus">{options}</datalist>'
            '<button>Aller</button></form>')


def map_tools(view, *, past: bool, rings: bool = True) -> str:
    modes = "".join(f'<label><input type="radio" name="mode" id="mode-{key}"{" checked" if key == "general" else ""}> {text}</label>'
                    for key, text in MODES.items())
    choice = "".join(f'<option value="{n}">{plural(n, "déplacement")}</option>' for n in range(1, RINGS + 1))
    return (f'<fieldset class="modes"><legend>Carte</legend>{modes}</fieldset>'
            + (f'<label>À portée du monde choisi <select id="couronnes"><option value="0">ne pas montrer</option>{choice}</select></label>'
               if rings else "")
            + ('<label class="choix-passes"><input type="checkbox" id="voir-passes" checked> Trajets du tour passé</label>' if past else "")
            + '<span class="zoom avec-script" hidden><button type="button" data-zoom="1.25" aria-label="Agrandir">+</button>'
              '<button type="button" data-zoom="0.8" aria-label="Réduire">−</button>'
              '<button type="button" data-recentrer>Recentrer</button><button type="button" data-tout>Tout voir</button></span>')


def map_section(scene: Scene, href, tools: str, spot=None) -> str:
    return (f'<section id="carte" aria-label="Carte"><div id="reglages">{tools}</div>'
            f'<div id="dessin" class="map" role="region" aria-label="Zone de carte" tabindex="0">{render_map(scene, href, spot)}</div>'
            f'<div id="legende">{legend(scene.view)}</div></section>')


def unsent_notice(desk) -> str:
    """Un ordre préparé mais pas envoyé est perdu à la clôture : le dire sur l'écran même où il se prépare."""
    if not desk.open or desk.sent == "a-jour" or not (desk.draft.orders or desk.sent == "modifie"):
        return ""
    count = len(desk.draft.orders)
    text = ("Vous avez changé vos ordres depuis l’envoi. À la clôture, c’est l’ancien envoi qui comptera."
            if desk.sent == "modifie" else
            f"{plural(count, 'ordre')} au brouillon, rien d’envoyé. Sans envoi, rien ne sera joué à la clôture.")
    return f'<p class="non-envoye"><strong>{text}</strong> <a href="{desk.base}/envoi">Relire et envoyer</a></p>'


def report_tab(desk) -> str:
    full = f'<p><a class="bouton principal" href="{desk.base}/bilan?tour={desk.view.turn}">Voir le compte rendu complet</a></p>'
    return full + _report(desk.report, lambda w: desk.link(monde=w), orders=orders_section(desk, title="h3"))


def board_page(desk, scene: Scene, href, index, *, tab: str, code: Optional[str], world_html: str,
               done: Optional[Order] = None, spot=None) -> str:
    view = desk.view
    before = desk.link(tour=view.turn - 1, monde=scene.selected) if view.turn > desk.first else None
    turns = (f'<a href="{before}">← tour {view.turn - 1:02d}</a> ' if before else "") + f"<strong>Rapport du tour {view.turn:02d}</strong>"
    if not desk.current:
        turns += f' <a href="{desk.link(tour=view.turn + 1, monde=scene.selected)}">tour {view.turn + 1:02d} →</a>'
        turns += f' <a href="{desk.base}/carte">Revenir au tour en cours</a>'
    tabs = (("monde", "Monde", world_html), ("ordres", f"Ordres ({len(desk.draft.orders)})" if desk.draft is not None else "Ordres", orders_panel(desk)),
            ("flottes", "Flottes", fleet_list(desk)),
            ("rapport", "Compte rendu", report_tab(desk)))
    marks = "".join(f'<input type="radio" name="onglet" id="ong-{key}"{" checked" if key == tab else ""}><label for="ong-{key}">{escape(title)}</label>'
                    for key, title, _ in tabs)
    folds = "".join(f'<div class="volet" id="volet-{key}">{content}</div>' for key, _, content in tabs)
    what = "" if done is None else _label(view, done, getattr(desk.report, "own_treasures", ()))
    move = ""
    if desk.current and any(w.coordinates is None for w in view.worlds):
        move = (f'<a class="bouton principal" href="{desk.link(monde=scene.selected or None)}">Terminer le déplacement</a>' if scene.placing is not None
                else f'<a class="bouton" href="{desk.link(placer="oui")}">Déplacer les mondes</a>')
    tools = f'{search_box(desk, index)}{map_tools(view, past=bool(scene.past))}<span id="placement">{move}</span>'
    body = (f'<body class="jeu">{header(desk, "carte")}<main class="plateau">{map_section(scene, href, tools, spot)}'
            f'<aside id="panneau" aria-label="Détails et ordres"><p class="tours">{turns}</p>{unsent_notice(desk)}{notice(code, what)}'
            f'<div class="onglets">{marks}{folds}</div></aside></main></body>')
    return page(f"Tour {view.turn:02d}", body)

