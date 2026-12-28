"""Rendu de l'écran de jeu : carte à gauche, monde, ordres, flottes et compte rendu à droite (NBL-D370)."""

from html import escape
from typing import Optional
from urllib.parse import urlencode

from nebula.partie.annexes import MAX_CELL, MAX_REPLIES, MAX_SHEETS
from nebula.partie.draft_route import encode_path
from nebula.partie.known_treasures import treasure_destinations, treasure_order_available, treasure_transfer_limited
from nebula.partie.order_families import DRAFT_RESEARCH, GENERAL_ORDERS, TREASURE_ORDERS, WORLD_DEVELOPMENT, world_of
from nebula.partie.order_review.exposure import production_cost, published_budget
from nebula.partie.send_checks import _FLEET_SUBJECTS
from nebula.regles.orders import (
    BATTERY_FIRES, BUILD_ACTIONS, COMBAT_ACTIONS, CONVERT_EMIGRATIONS, CRUEL_TURNS, MP_ACTIONS,
    POPULATION_CARGO_ACTIONS, POSTURES, PROTECTION_FIRES, ROBOT_ACTIONS, VESSEL_TRANSFERS, WORLD_FIRE_ACTIONS,
    WORLD_PROBES, Action, Order,
)
from nebula.regles.research import ResearchOutsideSlice, allocate_research
from nebula.regles.treasure_inventory import TreasureLocation
from .account_html import orders_section
from .board_icons import action_icon, icon
from .board_map import MODES, RINGS, Scene, layout, legend, render_map
from .board_paths import world_order
from .board_style import page
from .deposit_html import _time
from .draft_html import (
    _controls, _hidden, _label, _message, _meva_overflows, meva_warning, order_words, weight_one_notice,
)
from .page_frame import action_link, banner, sign_out, top_bar, unread
from .report_html import _report, foreign_fleet_text, own_fleet_text
from .suggestions import owned_worlds, spent

_EMIGRATIONS = CONVERT_EMIGRATIONS | {Action.EMIGRATE, Action.EMIGRATE_ROBOTS}
_FAMILIES = (  # Rang des ordres dans une fiche.
    BUILD_ACTIONS | ROBOT_ACTIONS | frozenset(WORLD_DEVELOPMENT) | {Action.MEVA},
    _EMIGRATIONS,
    frozenset(DRAFT_RESEARCH),
    MP_ACTIONS | POPULATION_CARGO_ACTIONS | {Action.UNLOAD_PC},
    COMBAT_ACTIONS | PROTECTION_FIRES | WORLD_FIRE_ACTIONS | BATTERY_FIRES
     | {Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.BUILD_BOMB, Action.SUPPRESS_AMBUSH},
    frozenset(VESSEL_TRANSFERS),
    frozenset(WORLD_PROBES) | {Action.PROBE_VC, Action.SPY},
    frozenset(POSTURES),
)
_AIMS_WORLD = _EMIGRATIONS | frozenset(WORLD_PROBES) | {Action.PROBE_VC}

NOTICES = {
    "ajoute": ("ok", "Ordre ajouté au brouillon."), "modifie": ("ok", "Ordre modifié."),
    "deja": ("ok", "Cet ordre était déjà dans votre liste. Rien n’a été ajouté."),
    "place": ("ok", "Carte enregistrée : elle garde cette disposition."),
    "plan": ("ok", "La carte est de nouveau disposée automatiquement."),
    "enleve": ("ok", "Ordre retiré du brouillon."), "note": ("ok", "Note enregistrée."),
    "ecarte": ("ok", "Rappel écarté pour ce tour."), "envoye": ("ok", "Ordres envoyés."),
    "reponse": ("ok", "Réponse remise à l’arbitre."),
    "trop_reponses": ("blocking", f"Vous avez déjà envoyé {MAX_REPLIES} réponses à l’arbitre en 24 heures."),
    "declare": ("ok", "Déclarations ajoutées au brouillon."), "message": ("ok", "Message anonyme remis."),
    "montree": ("ok", "Ce joueur voit maintenant votre carte. Vous pouvez arrêter quand vous voulez."),
    "cachee": ("ok", "Ce joueur ne voit plus votre carte."),
    "fiche": ("ok", "Fiche envoyée. Ce joueur la trouvera dans ses messages."),
    "posee": ("ok", "Fiche ajoutée à votre carte."), "otee": ("ok", "Fiche retirée de votre carte."),
    "trop_fiches": ("blocking", f"Vous avez déjà envoyé {MAX_SHEETS} fiches en 24 heures."),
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
    return banner(tone, escape(text), escape(what), role="status")


def plural(count: int, word: str) -> str:
    return f"{count} {word}{'s' if count > 1 else ''}"


def url(route: str, **values) -> str:
    kept = {key: value for key, value in values.items() if value is not None}
    return escape(f"{route}?{urlencode(kept)}" if kept else route)


# --------------------------------------------------------------------------------------------------- en-tête


def sending(desk) -> tuple[str, str]:
    """Couleur et mots du bouton d'envoi (NBL-D415) : rouge, rien d'envoyé ; orange, à compléter ou à corriger ; vert, tout semble bon."""
    if desk.sent == "jamais":
        return "rouge", "Rien d’envoyé"
    orders = desk.draft.orders
    errors = [d.orders for d in desk.review.diagnostics if d.severity == "erreur"]
    if errors:  # Un refus d'ensemble ne nomme aucun ordre.
        wrong = len(set().union(*errors))
        return "orange", f"{plural(wrong, 'ordre')} à corriger" if wrong else "Ordres à corriger"
    if desk.sent == "modifie":
        return "orange", "Modifiés depuis l’envoi"
    if not orders:
        return "orange", "Zéro ordre envoyé"
    if desk.exposures or _meva_overflows(desk.view, orders):
        return "orange", "Envoyés, à vérifier"
    # Une flotte vide ne peut rien faire d'elle-même : son rappel ne rend pas les ordres incomplets.
    missing = sum(not r.empty for r in desk.reminders)
    if missing:
        return "orange", f"Envoyés, {plural(missing, 'rappel')} à voir"
    return "vert", "Envoi reçu, encore modifiable"


_SCREENS = {  # Adresse : nom et icône de chaque écran.
    "classement": ("Classement", "trophee"), "revoir": ("Revoir", "historique"), "carte": ("Carte", "carte"), "bilan": ("Compte rendu", "rapport"),
    "joueurs": ("Joueurs", "population"), "equipe": ("Équipe", "drapeau"), "messages": ("Messages", "messages"),
    "simulation": ("Simuler le tour", "recherche"), "simulateur": ("Simulateur", "tir"), "fichiers": ("Fichiers", "charger"), "aide": ("Aide", "aide"),
}


def header(desk, active: str, step=None) -> str:
    """`step(tour)` : adresse du même écran à un autre tour ; sans elle, le rapport affiché est nommé sans flèches."""
    link = lambda path: (f"{desk.base}/{path}", *_SCREENS[path], path == active)
    main = (["classement", "revoir"] if desk.archive is not None else []) + ["carte", "bilan", "joueurs"]
    if desk.may_talk or desk.referee:
        main.append("messages")
    new = sum(desk.unread.values()) if "messages" in main else 0
    tools = (["equipe"] if desk.shared_with or desk.sharers else []) + (["simulation"] if desk.active.open else []) + ["simulateur", "fichiers", "aide"]
    home = desk.base if desk.home is None else desk.home
    back = "" if desk.home is None else f'<a class="retour" href="{desk.home}/">{icon("retour")}<span>Mes parties</span></a>'
    role = f" <span>/</span> {escape(desk.role.capitalize())}" if desk.role else ""
    state, send = "", ""
    if desk.archive is not None:
        rank = "ex æquo" if desk.archive.tied else ""
        state = (f'<a href="{desk.base}/classement">Partie terminée · vous êtes {desk.archive.position}'
                 f'{"er" if desk.archive.position == 1 else "e"} {rank} avec {desk.archive.total} points</a>')
    turn, latest = desk.view.turn, desk.view.turn if desk.current else desk.latest
    arrow = lambda to, name, more: (f'<a href="{step(to)}" title="{name}" aria-label="{name}">{icon("suite", more)}</a>'
                                    if step is not None and desk.first <= to <= latest else "")
    report = (f'<span class="rapport-lu">{arrow(turn - 1, "Tour précédent", "avant")}{icon("rapport")}Rapport T{turn:02d}{arrow(turn + 1, "Tour suivant", "")}</span>')
    aim = ""
    if desk.archive is None and desk.active.context is not None:
        now = desk.active  # Un tour passé ne dit rien de l'échéance ni de l'envoi du tour en cours (NBL-D491).
        when = f'<span class="echeance">{_time(now.context.deadline)}</span>'
        aim = f'{icon("aller")}<strong>Ordres T{now.context.number:02d}{f" / {CRUEL_TURNS}" if now.cruel else ""}</strong>'
        state = f'<span class="jusque">Clôture </span>{when}' if now.open else "Tour clos, calcul en cours"
        if now.open:
            count = len(now.draft.orders)
            colour, status = sending(now)
            send = (f'<a class="envoyer {colour}" href="{desk.base}/envoi">{icon("envoyer")}<span>Mes ordres · {count}'
                    f'<small>{status}</small></span>{icon("suite", "chevron")}</a>')
    strip = (f'<div class="bandeau">{back}<p class="partie">{escape(desk.view.game)}</p>'
             f'<p class="qui">{escape(desk.view.player)}{role}</p><p class="tour-lu">{report}{aim}</p>'
             f'<p class="etat">{icon("trophee" if desk.archive is not None else "historique")}<span>{state}</span></p></div>')
    links = [(href, text + unread(new) if path == "messages" else text, *rest) for path in main for href, text, *rest in (link(path),)]
    return top_bar(f"{desk.base}/carte", links, alert=bool(new), tools=[link(path) for path in tools], more=sign_out(home), right=send, strip=strip,
                   name=f'<p class="partie-etroite"><strong>{escape(desk.view.game)}</strong><small>{escape(desk.view.player)} <span>/</span> T{turn if desk.archive is not None or desk.active.context is None else desk.active.context.number:02d}</small></p>',
                   leave=f'<p class="qui replie"><strong>{escape(desk.view.player)}</strong>{role} · {escape(desk.view.game)}</p>'
                   + ("" if desk.home is None else f'<a class="rentrer" href="{desk.home}/">{icon("retour")}Mes parties</a>') + sign_out(home, " replie"))


# ------------------------------------------------------------------------------------------- ordres préparés


def order_row(desk, order: Order, back: str = "", *, brief: bool = False) -> str:
    """Un ordre du brouillon, ses remarques et ses commandes, en icônes dans la fiche d'un monde (`brief`)."""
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
    title, rest = order_words(desk.view, order, pieces)
    cost = _cost(desk, order)
    under = " · ".join(filter(None, (rest, f"{cost} UP" if cost and not rest.endswith(" UP") else "")))
    command = lambda name, word: f'{icon(name)}<span{" class=\"cache\"" if brief else ""}>{word}</span>'
    actions = ""
    if desk.open:
        change = "" if order.action in GENERAL_ORDERS else f'<a href="{desk.link(monde=world, modifier=order.id)}">{command("crayon", "Modifier")}</a>'
        actions = (f'<div class="order-row-actions">{change}<form method="post" action="{desk.base}/carte">'
                   f'{_controls(desk.view, desk.draft, "enlever", order.id)}{_hidden("retour", back) if back else ""}'
                   f'<button>{command("fermer", "Enlever")}</button></form></div>')
    return (f'<article class="order-row" data-ordre="{escape(order.id)}">{action_icon(order.action)}<p>{escape(title)}{f"<small>{escape(under)}</small>" if under else ""}</p>'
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
        return (f'<li class="blocking"><strong>Bloquant</strong> · {category.value} ne dépasse pas le niveau {terms.maximum} : '
                f'il n’y reste que {room} UP à investir.</li>')
    return f"<li>{plural(spent_up, 'UP').replace('UPs', 'UP')} ce tour en {category.value} : {_research_level(terms, after)}.</li>"


def _research_level(terms, credit) -> str:
    if credit.level == terms.maximum:
        return f"niveau {credit.level}, le plus haut"
    return f"niveau {credit.level}, avec {credit.retained_up} UP sur {terms.cost} vers le niveau {credit.level + 1}"


def order_list(desk, back: str) -> str:
    """Tout le brouillon, par monde, avec la production engagée. Le titre de chaque monde mène à la carte."""
    pieces = getattr(desk.report, "own_treasures", ())
    groups: dict[Optional[str], list[Order]] = {}
    for order in desk.draft.orders:
        groups.setdefault(world_of(desk.view, order, pieces, desk.report.foreign_fleets), []).append(order)
    general = "".join(_message(d) for d in desk.review.diagnostics if not d.orders)
    parts = [f"<ul>{general}</ul>"] if general else []
    owned = {w.id: w.details for w in owned_worlds(desk.view)}
    for world in sorted(groups, key=lambda w: (w is not None, world_order(w or ""))):
        title = "Ordres généraux" if world is None else f'<a href="{desk.link(monde=world)}">Monde {escape(world)}</a>'
        budget = published_budget(owned[world]) if world in owned else 0
        used = f'<span class="up">{spent(desk.view, desk.draft.orders, world, desk.role)} / {budget} UP</span>' if budget else ""
        parts.append(f'<div class="order-group" data-monde="{escape(world or "")}"><h3>{title}{used}</h3>'
                     + "".join(order_row(desk, order, back, brief=back == "ordres") for order in groups[world]) + "</div>")
    return "".join(parts) or '<p class="muted">Aucun ordre préparé.</p>'


def dismiss_form(desk, key: str, back: str) -> str:
    return (f'<form method="post" action="{desk.base}/carte/ecarter">{_hidden("jeton", desk.ticket("ecarter"))}'
            f'{_hidden("cle", key)}{_hidden("retour", back)}<button class="discret">Écarter</button></form>')


def reminder_list(desk, back: str) -> str:
    rows = "".join(f'<li><a href="{desk.link(monde=item.world, flotte=item.subject if item.kind == "flotte" else None)}">'
                   f'{escape(item.text)}</a>{" <span class=\"muted\">Flotte vide</span>" if item.empty else ""}{dismiss_form(desk, item.key, back)}</li>'
                   for item in sorted(desk.reminders, key=lambda r: r.empty))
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
    return action in _FLEET_SUBJECTS or transfer is not None and not transfer.source_world


def _treasure_forms(desk, piece, edit: Optional[Order], planned: frozenset = frozenset()) -> str:
    limited = treasure_transfer_limited(desk.role)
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
    return f'{museum}<ul class="tresors">{"".join(rows)}</ul>' if rows else ""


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
    return action_link(desk.link(trajet=fleet.id), label, "carte", "bouton principal")


def _fleet_orders(desk, fleet: str) -> list[Order]:
    return [o for o in desk.draft.orders if o.subject == fleet and _on_fleet(o.action)]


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


def fleet_notice(fleet) -> str:
    """Une flotte en paix se déplace sans rien prendre : le dire avant le départ (NBL-D429)."""
    if not getattr(fleet, "peaceful", False):
        return ""
    return '<p class="condition">En paix, cette flotte ne prendra aucun monde. Sa fiche permet de la mettre en guerre.</p>'


def route_panel(desk, plan) -> str:
    """Le trajet tracé sur la carte, étape par étape, avec ses dangers."""
    fleet, order = plan.fleet, plan.edit
    common = dict(trajet=fleet.id, modifier=order.id if order is not None else None)
    parts = [f'<p class="revenir">{action_link(desk.link(monde=fleet.world, flotte=fleet.id), f"Flotte {escape(fleet.id)} / Monde {escape(fleet.world)}", "retour")}</p>'
             f'<h2>Déplacer la flotte {escape(fleet.id)}</h2><p>{own_fleet_text(fleet)}</p>{_empty_fleet(fleet)}{fleet_notice(fleet)}'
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
        steps = f'<li>Monde {escape(fleet.world)} <span class="muted">Origine du trajet</span></li>' + "".join(f'<li>Monde {escape(w)} <span class="risque r{plan.risks[w].level}">{escape(plan.risks[w].text)}</span></li>'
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
    parts.append('<p class="muted">Le danger vient de votre dernier rapport et de vos notes sur les joueurs. Il ne prédit rien.</p>')
    return f'<div class="trajet-panneau">{"".join(parts)}</div>'


# ------------------------------------------------------------------------------------------- flottes, écran


def fleet_list(desk) -> str:
    """Une ligne par flotte, à ouvrir : ce qu'elle porte, ses ordres et son déplacement."""
    rows, opened = [], False
    for fleet in sorted(desk.view.own_fleets, key=lambda f: (f.vc + f.vt == 0, world_order(f.id))):
        orders = _fleet_orders(desk, fleet.id) if desk.draft is not None else []
        state = "; ".join(" · ".join(filter(None, order_words(desk.view, o))) for o in orders) or "Sans ordre"
        first, opened = not opened and not orders and fleet.vc + fleet.vt > 0, opened or not orders and fleet.vc + fleet.vt > 0
        move = _move_link(desk, fleet) if desk.open else ""
        rows.append(f'<li class="mienne{"" if orders else " libre"}"><details{" open" if first else ""}><summary>{icon("flotte")}<strong>Flotte {escape(fleet.id)}</strong>'
                    f'<span>Monde {escape(fleet.world)}</span>{icon("suite", "chevron")}</summary><p>{own_fleet_text(fleet)}</p>'
                    + (f'<p class="muted">{escape(state)}</p>' if desk.open else "") + move
                    + f'<p>{action_link(desk.link(monde=fleet.world, flotte=fleet.id), "Ouvrir la flotte et ses ordres" if desk.open else "Voir la flotte", "aller")}</p></details></li>')
    for fleet in sorted(desk.report.foreign_fleets, key=lambda f: world_order(f.id)):
        text = foreign_fleet_text(fleet)
        if text:
            rows.append(f'<li class="autre"><details><summary>{icon("flotte")}<strong>Flotte {escape(fleet.id)}</strong><span>Monde {escape(fleet.world)}</span>'
                        f'{icon("suite", "chevron")}</summary><p>{escape(text)}</p><p>{action_link(desk.link(monde=fleet.world), f"Voir le monde {escape(fleet.world)}", "aller")}</p></details></li>')
    filters = "".join(f'<input type="radio" name="filtre" id="filtre-{key}"{" checked" if key == "toutes" else ""}><label for="filtre-{key}">{text}</label>'
                      for key, text in (("toutes", "Toutes"), ("miennes", "Les miennes"), ("libres", "Sans ordre"), ("autres", "Autres")))
    return (f'<label class="avec-script filtre" hidden><span class="cache">Filtrer les flottes</span><input type="search" id="filtre-texte" placeholder="Numéro, monde ou joueur"></label>'
            f'<div class="onglets filtres" role="group" aria-label="Filtrer les flottes">{filters}</div>'
            f'<ul class="flottes">{"".join(rows)}</ul>') if rows else '<p class="muted">Aucune flotte connue.</p>'


def orders_panel(desk, *, opened: bool = False) -> str:
    """`opened` : un rappel vient d'être écarté, la liste des rappels reste dépliée."""
    if desk.draft is None:
        return '<p class="muted">Aucun ordre à donner sur ce rapport.</p>'
    changed = banner("condition", "Brouillon modifié", f"La version {desk.context.receipt.revision} reste valable à la clôture tant que vous n’avez pas renvoyé vos ordres.") \
        if desk.open and desk.sent == "modifie" and desk.context.receipt is not None else ""
    send = (f'<div class="gros-boutons">{action_link(f"{desk.base}/simulation", "Simuler le tour", "recherche", "bouton")}'
            f'{action_link(f"{desk.base}/envoi", "Relire et envoyer mes ordres", "envoyer", "bouton principal")}</div>') if desk.open else ""
    return (f'{changed}{order_list(desk, "ordres")}<details class="pli"><summary>Suggestions{icon("chevron", "chevron")}</summary>{suggestion_list(desk)}</details>'
            f'<details class="pli"{" open" if opened else ""}><summary>À vérifier{icon("chevron", "chevron")}</summary>{reminder_list(desk, "ordres")}</details>{send}')


def search_box(desk, index) -> str:
    options = "".join(f'<option value="{escape(text)}">' for text, _, _ in index)
    return (f'<form method="get" id="recherche" class="recherche" role="search" action="{desk.base}/carte">'
            f'{_hidden("tour", desk.view.turn) if not desk.current else ""}'
            '<input type="search" name="cherche" list="connus" placeholder="Monde, flotte ou trésor" '
            f'aria-label="Chercher un monde, une flotte ou un trésor" required><datalist id="connus">{options}</datalist>'
            f'<button aria-label="Aller" title="Chercher">{icon("loupe")}</button><kbd aria-hidden="true">/</kbd></form>')


_MODE_FACTS = {"general": "Propriétaires et flottes", "eco": "Production, population et matières", "mil": "Défenses, vaisseaux et risque",
               "explo": "Ancienneté et mises en valeur", "tresors": "Pièces et musées actifs"}


def _fold(key: str, title: str, picture: str, body: str, more: str = "") -> str:
    """Un menu de la carte : il s'ouvre par-dessus elle, sans script."""
    return (f'<details class="menu-carte {key}"><summary>{icon(picture)}{title}{icon("chevron", "chevron")}</summary>'
            f'<div>{body}</div></details>' + more)


def map_tools(*, past: bool, rings: bool = True, more: str = "") -> str:
    """Les réglages de la carte, rangés dans trois menus. `more` : commandes à ajouter aux options."""
    modes = "".join(f'<label><input type="radio" name="mode" id="mode-{key}"{" checked" if key == "general" else ""}><span><strong>{text}</strong>'
                    f'<small>{_MODE_FACTS[key]}</small></span></label>' for key, text in MODES.items())
    current = "".join(f'<span class="mode m-{key}">{text}</span>' for key, text in MODES.items())
    choice = "".join(f'<option value="{n}">{plural(n, "déplacement")}</option>' for n in range(1, RINGS + 1))
    options = ('<label class="choix-passes"><input type="checkbox" id="voir-passes" checked> Afficher les trajets du tour passé</label>' if past else "") + more
    return (_fold("modes", current, "carte", f'<fieldset><legend>Affichage de la carte</legend>{modes}</fieldset>')
            + (_fold("portee", "Portée", "cible", '<label>Portée depuis le monde choisi <select id="couronnes"><option value="0">Ne pas montrer</option>'
                     f'{choice}</select></label>') if rings else "")
            + (_fold("options", "Options", "reglages", options) if options else "")
            + f'<button type="button" class="avec-script tout-voir" data-tout hidden>{icon("cadre")}Tout voir</button>')


_ZOOM = '<span class="zoom avec-script" hidden>' + "".join(
    f'<button type="button" {what} aria-label="{name}" title="{name}">{icon(picture)}</button>' for what, name, picture in (
        ('data-zoom="1.25"', "Agrandir", "plus"), ('data-zoom="0.8"', "Réduire", "moins"),
        ("data-recentrer", "Recentrer", "cible"))) + "</span>"


def map_section(scene: Scene, href, tools: str, spot=None) -> str:
    """La carte et ses réglages. Sur un téléphone, la légende et les réglages rares se replient derrière deux cases à cocher."""
    more = "".join(f'<input type="checkbox" class="bascule" id="voir-{key}" aria-label="{text}"><label class="outil" for="voir-{key}" title="{text}">'
                   f'{icon(picture)}</label>' for key, text, picture in (("reglages", "Réglages de la carte", "reglages"), ("legende", "Légende", "aide")))
    return (f'<section id="carte" aria-label="Carte"><div class="petits-outils">{more}</div><div id="reglages">{tools}</div>'
            f'<div class="cadre-carte"><span class="reperes-bord" aria-hidden="true"></span><div id="dessin" class="map" role="region" aria-label="Zone de carte" tabindex="0">{render_map(scene, href, spot)}</div>{_ZOOM}</div>'
            f'<div id="legende">{legend(scene.view, received=bool(scene.received), homes=bool(scene.homes), supposed=any(n.home for n in scene.notes.values()))}</div></section>')


# Sous 960 pixels, la fiche est une feuille en bas de l'écran : repliée, à mi-hauteur ou haute. Trois boutons radio, sans script.
SHEET = ('<input type="radio" name="feuille" class="bascule" id="feuille-basse" aria-label="Fiche repliée">'
         '<input type="radio" name="feuille" class="bascule" id="feuille-mi" aria-label="Carte et fiche" checked>'
         '<input type="radio" name="feuille" class="bascule" id="feuille-haute" aria-label="Fiche en grand">'
         f'<div class="poignee"><label for="feuille-basse" class="vers-basse">{icon("chevron")}Réduire</label>'
         f'<label for="feuille-mi" class="vers-mi">{icon("outils")}Carte et fiche</label>'
         f'<label for="feuille-haute" class="vers-haute">{icon("monter")}Agrandir la fiche</label></div>')


def unsent_notice(desk) -> str:
    """Un ordre préparé mais pas envoyé est perdu à la clôture : le dire sur l'écran même où il se prépare. Une fois l'envoi à jour, le rappeler."""
    if not desk.open or desk.draft is None:
        return ""
    count = len(desk.draft.orders)
    if desk.sent == "a-jour":
        good = sending(desk)[0] == "vert"  # Le même jugement que le bouton d'envoi : les deux ne se contredisent jamais.
        text, more, tone = f"{plural(count, 'ordre')} envoyé{'s' if count > 1 else ''}", "Tout est à jour." if good else "Il reste des points à voir.", " fait" if good else ""
        return f'<div class="non-envoye envoi-fait{tone}"><p><strong>{text}</strong><small>{more}</small></p><a href="{desk.base}/envoi">Voir l’envoi</a></div>'
    if not (count or desk.sent == "modifie"):
        return ""
    text = ("Vous avez changé vos ordres depuis l’envoi. À la clôture, c’est l’ancien envoi qui comptera."
            if desk.sent == "modifie" else
            f"{plural(count, 'ordre')} au brouillon, rien d’envoyé. Sans envoi, rien ne sera joué à la clôture.")
    return f'<div class="non-envoye{" rouge" if desk.sent == "jamais" else ""}"><p><strong>{text}</strong></p><a href="{desk.base}/envoi">Relire et envoyer</a></div>'


def report_tab(desk) -> str:
    full = action_link(f"{desk.base}/bilan?tour={desk.view.turn}", "Voir le compte rendu complet", "rapport", "bouton principal")
    return f'<div class="gros-boutons">{full}</div>' + _report(desk.report, lambda w: desk.link(monde=w), orders=orders_section(desk, title="h3"))


def next_world(desk, scene: Scene) -> str:
    """D'un monde sans ordre au suivant (NBL-D497)."""
    if not desk.open or scene.placing is not None or scene.route:
        return ""
    here, following, count = scene.selected in desk.waiting, desk.next_world(scene.selected), len(desk.waiting)
    if not count:
        return '<p class="suite fait-ok">Aucun monde n’attend d’ordre.</p>'
    go = "" if following is None else f'<a class="bouton" href="{desk.link(monde=following)}">Monde suivant à traiter ({count - here})</a>'
    skip = "" if not here else (f'<form method="post" action="{desk.base}/carte/ecarter">{_hidden("jeton", desk.ticket("ecarter"))}'
                                f'{_hidden("lieu", scene.selected)}{_hidden("tour", desk.view.turn)}<button class="discret" title="Ne plus me rappeler ce monde pendant ce tour">Rien à faire ici</button></form>')
    return f'<div class="suite">{go or "<span>Dernier monde à traiter.</span>"}{skip}</div>'


def board_page(desk, scene: Scene, href, index, *, tab: str, code: Optional[str], world_html: str,
               done: Optional[Order] = None, spot=None) -> str:
    view = desk.view
    past = "" if desk.current else banner("archive", f"Archive T{view.turn:02d} · Lecture seule", f'<a href="{desk.base}/carte">Revenir au tour en cours</a>')
    tabs = (("monde", "Monde", world_html), ("ordres", f"Ordres ({len(desk.draft.orders)})" if desk.draft is not None else "Ordres", orders_panel(desk, opened=code == "ecarte")),
            ("flottes", "Flottes", fleet_list(desk)),
            ("rapport", "Résumé", report_tab(desk)))
    marks = "".join(f'<input type="radio" name="onglet" id="ong-{key}"{" checked" if key == tab else ""}><label for="ong-{key}">{escape(title)}</label>'
                    for key, title, _ in tabs)
    folds = "".join(f'<div class="volet" id="volet-{key}">{content}</div>' for key, _, content in tabs)
    what = "" if done is None else _label(view, done, getattr(desk.report, "own_treasures", ()))
    more, end = "", ""
    if desk.current and any(w.coordinates is None for w in view.worlds):
        if scene.placing is not None:
            end = f'<a class="bouton principal" href="{desk.link(monde=scene.selected or None)}">Terminer le déplacement</a>'
        else:
            more = action_link(desk.link(placer="oui"), "Déplacer les mondes", "carte", "bouton")
    if desk.shared_with or desk.sharers:
        more += action_link(f"{desk.base}/equipe", "Carte d’équipe", "population", "bouton")
    tools = f'{search_box(desk, index)}{map_tools(past=bool(scene.past), more=f"<span id=\"placement\">{more}</span>")}<span id="fin-placement">{end}</span>'
    foot = f"{notice(code, what)}{unsent_notice(desk)}{next_world(desk, scene)}"
    body = (f'<body class="jeu">{header(desk, "carte", lambda turn: desk.link(tour=turn, monde=scene.selected))}<main class="plateau">{map_section(scene, href, tools, spot)}{SHEET}'
            f'<aside id="panneau" aria-label="Détails et ordres"><div class="onglets">{marks}{folds}</div>{past}'
            f'{f"<div class=\"pied-panneau\">{foot}</div>" if foot else ""}</aside></main></body>')
    return page(f"Tour {view.turn:02d}", body)
