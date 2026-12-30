"""Fiche d'un monde à côté de la carte : l'essentiel en icônes, le détail et les ordres au clic (NBL-D414).

Chaque icône est un bouton radio et son étiquette : la fiche s'ouvre et se ferme sans script. Les ordres proposés sont ceux du
dépôt (`Desk.offers`) ; ceux qu'aucune icône ne réclame vont sous « Autres ordres », pour qu'aucun ne disparaisse.
"""

from dataclasses import replace
from html import escape
from typing import Optional

from nebula.partie.annexes import WorldNote
from nebula.partie.known_fleets import (
    OwnPosturedFleet, TotalFleet, carried_converts, carried_population, carried_robots, carries_bomb,
)
from nebula.partie.known_worlds import ROBOT_DETAILS, BlackHoleIntel, NamedWorldIntel
from nebula.partie.order_choices import OrderChoice
from nebula.partie.order_families import DRAFT_RESEARCH, TREASURE_ORDERS, WORLD_AIMING, WORLD_DEVELOPMENT, world_of
from nebula.partie.order_review.exposure import published_budget
from nebula.regles.orders import (
    ALL_RESEARCH_ACTIONS, BATTERY_FIRES, BATTERY_FLEET_FIRES, BUILD_ACTIONS, COMBAT_ACTIONS, CONVERT_EMIGRATIONS,
    INDUSTRY_ACTIONS, MP_ACTIONS, POPULATION_CARGO_ACTIONS, POSTURES, PROTECTION_FIRES, ROBOT_ACTIONS,
    VESSEL_TRANSFERS, WORLD_FIRE_ACTIONS, WORLD_PROBES, Action, Order,
)
from .board_icons import action_icon, icon, planet
from .board_paths import world_order
from .draft_html import order_form
from .draft_list import research_level, order_row
from .faith_odds import world_link
from .fleet_panels import fleet_orders, move_link, on_fleet, simulate_link, move_order
from .order_labels import ACTIONS
from .page_frame import hidden, plural
from .player_map import connections, world_status
from .report_html import _trail, foreign_fleet_text, industries_text, own_fleet_text, world_facts, world_marks
from .sheets import send_form
from .suggestions import owned_worlds, spent
from .treasure_forms import treasures_section

# (clé, nom, icône, ordres du monde rangés sous cette icône, débuts des lignes du rapport qu'elle reprend)
_PIECES = (
    ("population", "Population", "population",
     CONVERT_EMIGRATIONS | {Action.EMIGRATE, Action.EMIGRATE_ROBOTS, Action.RAISE_POPULATION_CAP},
     ("Population", "Plafond de population", "Convertis")),
    ("industries", "Industries", "industrie", BUILD_ACTIONS | INDUSTRY_ACTIONS | ROBOT_ACTIONS, ("Industries",)),
    ("mp", "Matières", "mp", frozenset(), ("Matières premières",)),
    ("mine", "Mine", "mine", frozenset(), ("Capacité minière", "Mises en valeur", "Pillages", "Tours de récupération", "Extraction")),
    ("defenses", "Défenses", "bouclier",
     frozenset(BATTERY_FIRES) | frozenset(VESSEL_TRANSFERS) | frozenset(WORLD_PROBES) | {Action.SUPPRESS_AMBUSH},
     ("Protections VP", "Vaisseaux VI")),
    ("recherche", "Recherche", "recherche", frozenset(ALL_RESEARCH_ACTIONS) | {Action.SPY}, ()),
)
# Sous l'icône d'un ordre, un ou deux mots ; le nom complet reste au survol et en tête de la saisie.
_SHORT = {
    Action.EMIGRATE: "Émigrer", Action.EMIGRATE_CONVERTS: "Émigrer convertis", Action.EMIGRATE_POPULATIONS: "Émigrer tous",
    Action.EMIGRATE_ROBOTS: "Émigrer robots", Action.RAISE_POPULATION_CAP: "Plafond",
    Action.BUILD_VC: "VC", Action.BUILD_VT: "VT", Action.BUILD_VI: "VI", Action.BUILD_VP: "VP", Action.BUILD_INDUSTRY: "Industries",
    Action.CONVERT_VI_TO_INDUSTRY: "VI en industries", Action.BUILD_ROBOTS: "Robots", Action.ROBOTS_TO_VC: "Robots en VC",
    Action.ROBOTS_TO_VI: "Robots en VI", Action.ROBOTS_TO_VP: "Robots en VP", Action.ROBOTS_TO_INDUSTRY: "Robots en industries",
    Action.RESEARCH_DEP: "DEP", Action.RESEARCH_CAR: "CAR", Action.RESEARCH_ATT: "ATT", Action.RESEARCH_DEF: "DEF",
    Action.RESEARCH_RAD: "RAD", Action.RESEARCH_ALI: "ALI", Action.SPY: "Espions",
    Action.VP_TO_VI: "VP en VI", Action.VI_TO_VP: "VI en VP", Action.TRANSFER_VI_TO_FLEET: "VI vers flotte",
    Action.TRANSFER_VP_TO_FLEET: "VP vers flotte", Action.CONVERT_VI_TO_VT_ON_FLEET: "VI en VT", Action.CONVERT_VP_TO_VT_ON_FLEET: "VP en VT",
    Action.TRANSFER_VC_TO_VI: "VC en VI", Action.TRANSFER_VC_TO_VP: "VC en VP", Action.TRANSFER_VC: "Donner VC", Action.TRANSFER_VT: "Donner VT",
    Action.CONVERT_VC_TO_VT: "VC en VT", Action.CONVERT_VC_TO_VT_ON_FLEET: "VC en VT ailleurs",
    Action.FIRE_VI: "Tir VI", Action.FIRE_VP: "Tir VP", Action.CONDITIONAL_VI: "Tir VI conditionnel", Action.CONDITIONAL_VP: "Tir VP conditionnel",
    Action.FIRE_VP_NONCONVERTS: "Tir sur non-convertis", Action.FIRE_VP_CONVERTS: "Tir sur convertis",
    Action.CONDITIONAL_VP_CONVERTS: "Convertis conditionnel", Action.SUPPRESS_AMBUSH: "Sans embuscade",
    Action.PROBE_VI: "Sonder VI", Action.PROBE_VP: "Sonder VP", Action.PROBE_VC: "Sonder",
    Action.LOAD_MP: "Charger MP", Action.UNLOAD_MP: "Décharger MP", Action.LOAD_POPULATION: "Embarquer", Action.UNLOAD_POPULATION: "Débarquer",
    Action.LOAD_CONVERTS: "Embarquer convertis", Action.UNLOAD_CONVERTS: "Débarquer convertis", Action.LOAD_POPULATIONS: "Embarquer tous",
    Action.UNLOAD_POPULATIONS: "Débarquer tous", Action.LOAD_ROBOTS: "Charger robots", Action.UNLOAD_ROBOTS: "Décharger robots",
    Action.UNLOAD_PC: "Décharger PC", Action.MEVA: "Mise en valeur",
    Action.FIRE: "Tirer", Action.CONDITIONAL_FIRE: "Tir conditionnel", Action.FIRE_PROTECTIONS: "Tir défenses",
    Action.FIRE_POPULATIONS: "Tir population", Action.FIRE_INDUSTRIES: "Tir industries", Action.CONDITIONAL_PROTECTIONS: "Défenses conditionnel",
    Action.CONDITIONAL_POPULATIONS: "Population conditionnel", Action.CONDITIONAL_INDUSTRIES: "Industries conditionnel",
    Action.ROBOT_ATTACK: "Attaque robots", Action.BUILD_BOMB: "Faire la bombe", Action.DROP_BOMB: "Larguer",
    Action.SET_PEACE: "Paix", Action.SET_WAR: "Guerre", Action.GIFT_FLEET: "Offrir", Action.GIFT_WORLD: "Offrir",
    Action.NAME_WORLD: "Nommer", Action.PLUNDER_WORLD: "Piller",
}
# Rang des ordres dans une fiche, famille après famille.
_FAMILIES = (
    BUILD_ACTIONS | ROBOT_ACTIONS | frozenset(WORLD_DEVELOPMENT) | {Action.MEVA},
    CONVERT_EMIGRATIONS | {Action.EMIGRATE, Action.EMIGRATE_ROBOTS},
    frozenset(DRAFT_RESEARCH),
    MP_ACTIONS | POPULATION_CARGO_ACTIONS | {Action.UNLOAD_PC},
    COMBAT_ACTIONS | PROTECTION_FIRES | WORLD_FIRE_ACTIONS | BATTERY_FIRES
    | {Action.ROBOT_ATTACK, Action.DROP_BOMB, Action.BUILD_BOMB, Action.SUPPRESS_AMBUSH},
    frozenset(VESSEL_TRANSFERS),
    frozenset(WORLD_PROBES) | {Action.PROBE_VC, Action.SPY},
    frozenset(POSTURES),
)
_ORDER = {action: rank for rank, actions in enumerate(_FAMILIES) for action in actions}
_IF_TAKEN = '<p class="condition">Ces ordres ne valent que si le monde devient le vôtre avant leur phase.</p>'
_DIRECT_FIRES = (Action.FIRE, Action.FIRE_VI, Action.FIRE_VP)


def tile_of(action: Action) -> str:
    """Le nom de la case de la fiche où cet ordre du monde se donne."""
    return next((name for _, name, _, actions, _ in _PIECES if action in actions), "Autres ordres du monde")


def _switch(key: str, opened: bool) -> str:
    return f'<input type="radio" name="piece" class="bascule" id="p-{escape(key)}"{" checked" if opened else ""}>'


def _detail(title: str, body: str, more: str = "") -> str:
    return (f'<div class="detail{more}"><div class="detail-tete"><label for="p-aucune" class="fermer" title="Revenir à la fiche">{icon("retour")}<span class="cache">Fermer</span></label>'
            f'<h3>{title}</h3></div>{body}</div>')


def _badge(count: int) -> str:
    return f'<span class="badge">{count}<span class="cache"> {"ordre" if count == 1 else "ordres"}</span></span>' if count else ""


def _tile(key: str, name: str, value: str, picture: str, title: str, body: str, *, count: int = 0, more: str = "", opened=False) -> str:
    return (f'{_switch(key, opened)}<label class="tuile t-{more or key}" for="p-{escape(key)}">{picture}<strong>{escape(value)}</strong>'
            f'<span>{name}</span>{_badge(count)}{icon("suite", "chevron")}</label>{_detail(title, body, " vise" if opened else "")}')


def _limit(desk, choice: OrderChoice, details, left: int) -> int:
    """Quantité que le bouton « Max » propose, ou 0 si le rapport ne la donne pas. Le contrôle du dépôt reste seul juge."""
    action, transfer = choice.action, VESSEL_TRANSFERS.get(choice.action)
    if transfer is not None:
        source = details if transfer.source_world else next(f for f in desk.view.own_fleets if f.id == choice.subject)
        same = lambda t: t is not None and (t.source_world, t.source_ship) == (transfer.source_world, transfer.source_ship)
        return (getattr(source, transfer.source_ship, 0) or 0) - sum(
            o.amount or 0 for o in desk.draft.orders if o.subject == choice.subject and same(VESSEL_TRANSFERS.get(o.action)))
    if action in desk.research:  # Le niveau est au joueur : les UP préparées sur ses autres mondes comptent aussi.
        _, terms, credit = desk.research[action]
        if terms.maximum is None:
            return left
        ready = sum(o.amount or 0 for o in desk.draft.orders if o.action is action)
        return min(left, (terms.maximum - credit.level) * terms.cost - credit.retained_up - ready)
    return left if action in BUILD_ACTIONS else 0


def _gesture(desk, group: str, key: str, choice: OrderChoice, *, most: int = 0, short: Optional[str] = None, name: Optional[str] = None) -> str:
    """Un ordre à ouvrir. Un groupe par détail : sans script, Tab ne s'arrête que sur le bouton coché d'un groupe."""
    name, ident = name or ACTIONS[choice.action], escape(f"o-{key}-{choice.action.value}")
    level = (f'<p class="muted">Aujourd’hui : {research_level(*desk.research[choice.action][1:])}.</p>'
             if choice.action in desk.research else "")
    limit = f' data-max="{most}"' if most > 0 else ""
    return (f'<input type="radio" name="ordre-{escape(group)}" class="bascule choix{" vers-monde" if choice.action in WORLD_AIMING else ""}" id="{ident}">'
            f'<label class="geste" for="{ident}" title="{escape(name)}">{action_icon(choice.action)}'
            f'<span aria-hidden="true">{escape(short or _SHORT.get(choice.action, name))}</span><span class="cache">{escape(name)}</span></label>'
            f'<div class="saisie-ordre"{limit}><h4>{escape(name)}</h4>{level}'
            f'{order_form(f"{desk.base}/carte", desk.view, desk.draft, choice, None)}</div>')


def _gestures(items: list[str]) -> str:
    return f'<div class="gestes">{"".join(items)}</div>' if items else ""


def _ranked(offers) -> list[OrderChoice]:
    return sorted(offers, key=lambda c: _ORDER.get(c.action, len(_FAMILIES)))


def _facts_list(rows) -> str:
    return "<dl>" + "".join(f"<dt>{escape(a)}</dt><dd>{escape(b)}</dd>" for a, b in rows) + "</dl>" if rows else ""


def _history(desk, world: str) -> tuple[int, str]:
    """Ce que les rapports successifs du joueur ont publié sur ce monde, rien d'autre."""
    rows = []
    for turn, seen, fleets in desk.history(world):
        details = seen.details
        cells = ("—",) * 6 if details is None else (
            "Neutre" if details.owner is None else details.owner, details.population, details.industries, details.mp,
            details.vi, details.vp)
        rows.append(f'<tr><th scope="row"><a href="{desk.link(tour=turn, monde=world)}">{turn:02d}</a></th>'
                    + "".join(f"<td>{escape(str(cell))}</td>" for cell in cells) + f"<td>{escape(', '.join(fleets))}</td></tr>")
    heads = "".join(f'<th scope="col">{h}</th>' for h in ("Tour", "À", "P", "I", "MP", "VI", "VP", "Flottes"))
    return len(rows), (f'<div class="tableau"><table><thead><tr>{heads}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def _note_form(desk, world) -> str:
    note = desk.world_notes.get(world.id, WorldNote())
    return (f'<form method="post" class="note" action="{desk.base}/carte/note">{hidden("jeton", desk.ticket("note"))}'
            f'{hidden("monde", world.id)}<label>Note <textarea name="texte" rows="2" maxlength="2000">{escape(note.text)}'
            f'</textarea></label><label><input type="checkbox" name="depart" value="oui"{" checked" if note.home else ""}> '
            'Monde de départ d’un joueur</label><button>Enregistrer la note</button></form>'
            '<p class="muted">Visible de vous seul. Sans effet sur le jeu.</p>')


def _head(desk, world, others: str, count: int) -> tuple[str, str]:
    """(le monde, ses onglets et leur contenu ; tout ce que dit le rapport, à déplier au bas de la fiche)."""
    view, details = desk.view, world.details
    name = f" « {escape(world.name)} »" if isinstance(world, NamedWorldIntel) else ""
    owner, kind = "", "trou" if isinstance(world, BlackHoleIntel) else "inconnu"
    if details is not None:
        kind = "neutre" if details.owner is None else "moi" if details.owner == view.player else "autre"
        owner = {"neutre": "Neutre", "moi": "À moi"}.get(kind) or f"À {details.owner}"
    status = " · ".join(filter(None, (owner, "Mon monde de départ" if world.id == desk.start else "", world_status(world, view.turn)[1])))
    neighbours = sorted({b if a == world.id else a for a, b in connections(view.worlds) if world.id in (a, b)}, key=world_order)
    links = ('<p class="voisins">Voisins : ' + " ".join(f'<a href="{desk.link(monde=n)}">{escape(n)}</a>' for n in neighbours) + "</p>"
             if neighbours else "")
    trails = "".join(f"<li>{escape(_trail(t))}</li>" for t in desk.report.trails if t.world == world.id)
    seen, table = _history(desk, world.id)
    note = desk.world_notes.get(world.id, WorldNote())
    whole = (_facts_list(world_facts(view, world)) + links + (f"<h4>Mouvements observés ce tour</h4><ul>{trails}</ul>" if trails else ""))
    # Chaque onglet remplace la fiche ; « Rapport » la montre. L'icône « … » garde les ordres plus rares.
    tools = [("historique", "Historique", f"Historique ({plural(seen, 'observation')})", table, False)] if seen else []
    tools.append(("notes", "Notes", "Mes notes privées", _note_form(desk, world), bool(note.text or note.home)))
    send = send_form(desk, world)
    if send:
        tools.append(("envoyer", "Envoyer la fiche", "Envoyer cette fiche à un joueur", send, False))
    marks = '<label for="p-aucune" class="vers-rapport">Rapport</label>' + "".join(
        f'{_switch(key, False)}<label{" class=\"garni\"" if full else ""} for="p-{key}" title="{title}">{text}</label>' for key, text, title, _, full in tools)
    folds = "".join(_detail(title, body, f" d-{key}") for key, _, title, body, _ in tools)
    rare = "" if not others else (f'<div class="outils">{_switch("autres", False)}<label class="outil" for="p-autres" title="Autres ordres du monde">{icon("autres")}'
                                  f'<span class="cache">Autres ordres du monde</span>{_badge(count)}</label></div>')
    more = _detail("Autres ordres du monde", others, " d-autres") if others else ""
    return (f'<div class="monde-tete">{planet(kind)}<div><h2>Monde {escape(world.id)}{name}</h2><p class="muted">{escape(status)}</p></div>{rare}</div>'
            f'<div class="sous-onglets">{marks}</div>{folds}{more}{world_marks(desk.report, world)}',
            f'<details class="pli"><summary>Tout ce que dit le rapport{icon("chevron", "chevron")}</summary>{whole}</details>')


def _world_tiles(desk, world, offers, here, owned: bool) -> str:
    details, tiles = world.details, []
    if details is None:
        return ""
    budget = published_budget(world) if owned else 0
    left = budget - spent(desk.view, desk.draft.orders, world.id, desk.role) if owned and desk.draft is not None else 0
    robots = isinstance(details, ROBOT_DETAILS)
    values = {"population": f"{details.population}{'R' if robots else ''} / {details.cap}", "industries": industries_text(world), "mp": f"{details.mp} MP",
              "mine": f"{details.mining_capacity} MP / tour", "defenses": f"{details.vi} VI  {details.vp} VP"}
    facts = world_facts(desk.view, world)
    late = "" if owned else _IF_TAKEN
    for key, name, picture, actions, labels in _PIECES:
        items = [_gesture(desk, key, "monde", c, most=_limit(desk, c, details, left)) for c in _ranked(offers) if c.action in actions]
        if key == "recherche":
            if not items:
                continue
            count = sum(c.action in ALL_RESEARCH_ACTIONS for c in offers)
            values[key] = f"{count} axes" if count else "Espions"
        body = _facts_list([(a, b) for a, b in facts if a.startswith(labels)] if labels else []) + (late if items else "") + _gestures(items)
        if key == "population":
            body += world_link(desk, world)
        if key == "mp" and owned and desk.open:
            body += '<p class="muted">Pour en charger ou en décharger, choisissez une flotte en orbite.</p>'
        tiles.append(_tile(key, name, str(values[key]), icon("robot" if robots and key == "population" else picture), name, body,
                           count=sum(o.action in actions and not on_fleet(o.action) for o in here)))
    gauge = ""
    if owned and desk.open:
        used = budget - left
        gauge = (f'<p class="jauge{" blocking" if used > budget else ""}"><label for="jauge">Production engagée</label>'
                 f'<strong title="Unités de production engagées, sur celles que le rapport publie">{used} / {budget} UP</strong><progress id="jauge" max="{max(budget, 1)}" value="{min(used, budget)}"></progress></p>')
    return f'{gauge}<div class="tuiles">{"".join(tiles)}</div>'


def _ships(fleet) -> str:
    return " · ".join(f"{count} {kind}" for count, kind in ((fleet.vc, "VC"), (fleet.vt, "VT")) if count) or "Vide"


def _flags(fleet) -> str:
    """Petits signes à côté du numéro. Le détail les redit en toutes lettres."""
    cargo = getattr(fleet, "cargo_mp", 0) or carried_population(fleet) or carried_converts(fleet) or carried_robots(fleet)
    return ((icon("mp", "signe") + '<span class="cache"> avec cargaison</span>' if cargo else "")
            + (icon("bombe", "signe") + '<span class="cache"> avec la bombe</span>' if carries_bomb(fleet) else "")
            + (icon("drapeau", "signe") + '<span class="cache"> en paix</span>' if isinstance(fleet, OwnPosturedFleet) and fleet.peaceful else ""))


def _mood(fleet) -> str:
    return "" if _ships(fleet) == "Vide" else " · En paix" if getattr(fleet, "peaceful", False) else " · En guerre"


def _move_gesture(desk, fleet) -> str:
    if not move_link(desk, fleet):
        return ""
    name = "Changer le déplacement" if move_order(desk, fleet.id) else "Déplacer sur la carte"
    return (f'<a class="geste" href="{desk.link(trajet=fleet.id)}" title="{name}">{icon("aller")}'
            f'<span aria-hidden="true">Déplacer</span><span class="cache">{name}</span></a>')


def _orbit(desk, world, offers, here, fleets, fleet: Optional[str], treasures: str) -> str:
    draft = () if desk.draft is None else desk.draft.orders
    busy = {ident for o in draft for ident in (o.subject if on_fleet(o.action) else None, o.target)}
    idle = [f for f in fleets if _ships(f) == "Vide" and not _flags(f) and f.id not in busy and f.id != fleet]
    if len(idle) < 2:
        idle = []
    tiles = []
    for item in fleets:
        if item in idle:
            continue
        gestures = [_move_gesture(desk, item)] if desk.open else []
        gestures += [_gesture(desk, f"f{item.id}", f"f{item.id}", c, most=_limit(desk, c, world.details, 0)) for c in _ranked(offers)
                     if c.subject == item.id and on_fleet(c.action) and c.action not in (Action.MOVE, Action.ROUTE)]
        tiles.append(_tile(f"f{item.id}", f"{_ships(item)}{_mood(item)}{_flags(item)}", f"Flotte {item.id}", icon("flotte"),
                           f"Flotte {escape(item.id)}", f"<p>{own_fleet_text(item)}</p>{_gestures(gestures)}",
                           count=len(fleet_orders(desk, item.id)) if draft else 0, more="mienne", opened=item.id == fleet))
    if idle:
        rows = "".join(f'<li><a href="{desk.link(monde=world.id, flotte=f.id)}">Flotte {escape(f.id)}</a>{move_link(desk, f) if desk.open else ""}</li>'
                       for f in idle)
        tiles.append(_tile("vides", "Flottes vides", f"{len(idle)} vides", icon("flotte"), "Flottes vides",
                           ('<p class="muted">Construisez-y ou transférez-y des vaisseaux pour les faire partir. '
                            'Choisissez-en une pour ses autres ordres.</p>' if desk.open else "") + f'<ul class="vides">{rows}</ul>', more="vide"))
    for item in sorted(desk.report.foreign_fleets, key=lambda f: world_order(f.id)):
        text = foreign_fleet_text(item) if item.world == world.id else None
        if not text:
            continue
        gestures = []
        for choice in offers:
            if choice.action in _DIRECT_FIRES and item.id in choice.targets:
                arm = f"les {BATTERY_FLEET_FIRES[choice.action].upper()} du monde" if choice.action in BATTERY_FLEET_FIRES else f"la flotte {choice.subject}"
                aimed = replace(choice, targets=(item.id,), neutral_targets=tuple(t for t in choice.neutral_targets if t == item.id))
                gestures.append(_gesture(desk, f"a{item.id}", f"a{item.id}-{choice.subject}", aimed, short=f"Avec {arm}", name=f"Tirer avec {arm}"))
        gestures += [_gesture(desk, f"a{item.id}", f"a{item.id}", c) for c in offers
                     if c.subject == item.id and on_fleet(c.action) and all(f.id != item.id for f in fleets)]
        owner = "neutre" if item.owner is None else escape(item.owner)
        value = f"{item.total} vaisseaux" if isinstance(item, TotalFleet) else _ships(item)
        bomb = icon("bombe", "signe") + '<span class="cache"> avec la bombe</span>' if carries_bomb(item) else ""
        tiles.append(_tile(f"a{item.id}", f"{value} · {owner}{bomb}", f"Flotte {item.id}", icon("flotte"), f"Flotte {escape(item.id)}",
                           f"<p>{escape(text)}{simulate_link(desk, fleets, item)}</p>{_gestures(gestures)}",
                           count=sum(o.target == item.id or o.subject == item.id and on_fleet(o.action) for o in draft), more="etrangere", opened=item.id == fleet))
    if treasures:
        count = sum(p.world == world.id for p in getattr(desk.report, "own_treasures", ()))
        tiles.append(_tile("tresors", "Trésors", str(count), icon("tresor"), "Mes trésors", treasures,
                           count=sum(o.action in TREASURE_ORDERS for o in here)))
    return f'<h3 class="surtitre">{"Flotte en orbite" if len(tiles) == 1 else "Flottes en orbite"}</h3><div class="tuiles flottes-tuiles">{"".join(tiles)}</div>' if tiles else ""


def world_panel(desk, world, *, fleet: Optional[str] = None, edit: Optional[Order] = None) -> str:
    view, pieces = desk.view, getattr(desk.report, "own_treasures", ())
    here = [o for o in desk.draft.orders if world_of(view, o, pieces, desk.report.foreign_fleets) == world.id] if desk.draft is not None else []
    owned = any(w.id == world.id for w in owned_worlds(view))
    offers = desk.offers(world.id) if desk.open and edit is None else ()
    fleets = [f for f in sorted(view.own_fleets, key=lambda f: world_order(f.id)) if f.world == world.id]
    shown = {f.id for f in fleets} | {f.id for f in desk.report.foreign_fleets if f.world == world.id and foreign_fleet_text(f)}
    claimed = frozenset().union(*(actions for _, _, _, actions, _ in _PIECES)) if world.details is not None else frozenset()
    unclaimed = lambda o: o.subject not in shown if on_fleet(o.action) else o.action not in claimed
    rest = [c for c in _ranked(offers) if c.action not in (Action.MOVE, Action.ROUTE) and unclaimed(c)]
    others = _gestures([_gesture(desk, "autres", f"r{c.subject}", c) for c in rest])
    if not owned and any(not on_fleet(c.action) for c in rest):
        others = _IF_TAKEN + others
    head, whole = _head(desk, world, others, sum(o.action not in TREASURE_ORDERS and unclaimed(o) for o in here))
    parts = [f'<input type="radio" name="piece" class="bascule" id="p-aucune" aria-label="Aucun détail"{"" if fleet in shown else " checked"}>',
             head]
    if edit is not None:
        if edit.action in TREASURE_ORDERS:
            form = treasures_section(desk, world.id, edit)
        else:
            form = "".join(order_form(f"{desk.base}/carte", view, desk.draft, c, edit)
                           for c in desk.offers(world.id) if c.action is edit.action and c.subject == edit.subject)
        aiming = " vers-monde" if edit.action in WORLD_AIMING else ""
        parts.append(f'<section class="bloc saisie{aiming}"><h3>Modifier l’ordre</h3>{form}'
                     f'<p><a href="{desk.link(monde=world.id)}">Annuler</a></p></section>')
    parts += ['<div class="corps">', _world_tiles(desk, world, [c for c in offers if not on_fleet(c.action)], here, owned),
              _orbit(desk, world, offers, here, fleets, fleet, treasures_section(desk, world.id) if edit is None else "")]
    if desk.open or here:  # Tour clos, calcul en cours : les ordres préparés restent lisibles.
        parts.append('<section class="ordres-ici"><h3 class="surtitre">Ordres préparés ici</h3>'
                     + ("".join(order_row(desk, o, brief=True) for o in here) or '<p class="muted">Aucun ordre pour l’instant.</p>') + "</section>")
    parts.append(whole + "</div>")
    return f'<div class="fiche">{"".join(parts)}</div>'
