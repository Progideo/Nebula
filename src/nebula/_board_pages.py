"""Les écrans autour de la carte : envoi, joueurs, messages, simulateur et fichiers importés (NBL-D370 à D375)."""

from datetime import timezone
from html import escape
from typing import Optional

from ._account_html import account_body
from ._board_html import (
    SHEET, header, map_section, map_tools, notice, order_list, order_row, plural, reminder_list, url,
)
from ._board_icons import icon
from ._board_map import Scene
from ._board_paths import dangers, world_order
from ._board_style import page
from ._combat_turn import _ATTACK, _DEFENCE
from ._deposit_html import _time
from ._diplomacy_html import _conversation, _label as _room_label, _room_link, _start, referee_thread
from ._forecast_html import forecast_body
from ._draft_html import _ACTIONS, _controls, _hidden, _message
from ._help import help_body
from ._page_frame import tabs, unread
from ._player_map import world_status
from ._team import share_form
from ._report_html import foreign_fleet_text, own_fleet_text, world_facts
from ._faith_odds import section as conversion_section
from ._rival_html import grant_fields, rival_body
from ._sheets import received_list
from .annexes import MAX_TEXT, TRUST, PlayerNote
from .coloniser import CATALOGUE, DIRECTIONAL_DECLARATIONS, Action
from .drafts import GENERAL_ORDERS
from .duel import NavalForce, resolve_ambush_attack, resolve_exchange
from .knowledge import NamedWorldIntel
from .nbt import ImportedTurn
from .start_setup import CLASSIC_ROLES
from .suggestions import owned_worlds

DECLARE_ALL = (Action.GRANT_LOAD_MP, Action.GRANT_LOAD_POPULATION, Action.GRANT_UNLOAD_POPULATION)


def _screen(desk, active: str, title: str, body: str, code: Optional[str] = None) -> str:
    return page(title, f'<body class="page">{header(desk, active)}<main><h1>{escape(title)}</h1>{notice(code)}{body}</main></body>')


def _rank(position: int) -> str:
    return f"{position}{'er' if position == 1 else 'e'}"


def standings_table(standings, own: Optional[str] = None) -> str:
    """Tableau du classement final ; `own` marque la ligne du lecteur."""
    rows = "".join(
        f'<tr{" class=\"moi\"" if s.player == own else ""}><td>{_rank(s.position)}{" ex æquo" if s.tied else ""}</td>'
        f'<th scope="row">{escape(s.player)}{" (vous)" if s.player == own else ""}</th><td>{escape(s.role.capitalize())}</td>'
        f'<td class="nombre">{s.total}</td></tr>' for s in standings)
    return ('<div class="referee-table"><table><thead><tr><th scope="col">Place</th><th scope="col">Joueur</th>'
            f'<th scope="col">Classe</th><th scope="col" class="nombre">Points</th></tr></thead><tbody>{rows}</tbody></table></div>')


def winners(standings) -> str:
    """Phrase qui nomme le ou les vainqueurs."""
    first = [s for s in standings if s.position == 1]
    names = " et ".join(f"{s.player} ({s.role.capitalize()})" for s in first)
    return (f"Vainqueurs ex æquo : {names}, avec {first[0].total} points." if len(first) > 1
            else f"Vainqueur : {names}, avec {first[0].total} points.")


def progress_table(standings) -> str:
    """Total de chacun à la fin de chaque tour."""
    head = "".join(f'<th scope="col" class="nombre">T{turn}</th>' for turn in range(1, len(standings[0].history) + 1))
    lines = "".join(f'<tr><th scope="row">{escape(s.player)}</th>' + "".join(f'<td class="nombre">{total}</td>' for total in s.history)
                    + "</tr>" for s in standings)
    return (f'<div class="referee-table"><table><thead><tr><th scope="col">Joueur</th>{head}</tr></thead>'
            f'<tbody>{lines}</tbody></table></div>')


def standings_page(desk, standings) -> str:
    """Écran de fin : vainqueur, classement complet, et les points de chacun tour après tour (NBL-D419)."""
    return _screen(desk, "classement", "Partie terminée", (
        f'<section><p class="avis ok" role="status">{escape(winners(standings))}</p>'
        f'<h2>Classement final</h2>{standings_table(standings, desk.view.player)}'
        '<p class="muted">Deux joueurs au même total partagent la même place.</p></section>'
        f'<section><h2>Points tour après tour</h2>{progress_table(standings)}</section>'
        f'<section><h2>Revoir la partie</h2><p><a class="bouton" href="{desk.base}/revoir?tour=0">L’univers, chaque monde, les ordres et les comptes rendus de tous, tour par tour</a></p>'
        f'<p><a href="{desk.base}/carte">Ma carte du dernier tour</a> · '
        f'<a href="{desk.base}/bilan">Mes comptes rendus, tour par tour</a></p></section>'))


def replay_page(desk, title: str, body: str) -> str:
    return _screen(desk, "revoir", title, body)


def account_page(desk) -> str:
    return _screen(desk, "bilan", f"Compte rendu du tour {desk.view.turn:02d}", account_body(desk))


def help_page(desk) -> str:
    return _screen(desk, "aide", "Comment jouer", help_body(desk.role, cruel=desk.cruel))


def forecast_page(desk, found) -> str:
    return _screen(desk, "simulation", f"Simuler le tour {desk.view.turn + 1:02d}", forecast_body(desk, found))


# ---------------------------------------------------------------------------------------------------- envoi


def _exact(at) -> str:
    """L'heure du reçu en UTC, à la seconde : la même pour tous, quel que soit le fuseau du navigateur."""
    return f"{at.astimezone(timezone.utc):%H:%M:%S} UTC"


def send_page(desk, code: Optional[str], rejected=None) -> str:
    context, draft = desk.context, desk.draft
    receipt = context.receipt
    count = len(draft.orders)
    if receipt is None:
        state = "<p>Vous n’avez encore rien envoyé pour ce tour.</p>"
    else:
        state = (f'<p id="recu" class="recu"><strong>Dernier envoi reçu</strong> : {plural(receipt.order_count, "ordre")}, le '
                 f'{_time(receipt.registered_at)} ({_exact(receipt.registered_at)}), version {receipt.revision}. '
                 f'{"Votre brouillon a changé depuis : envoyez-le de nouveau." if desk.sent == "modifie" else "C’est lui qui compte."}</p>')
    errors = [d for d in desk.review.diagnostics if d.severity == "erreur"]
    refusal = ""
    if rejected is not None:
        refusal = ('<div class="avis blocking" role="alert"><p>Envoi refusé. Votre envoi précédent, s’il existe, reste valable.</p>'
                   f'<ul>{"".join(_message(d) for d in rejected.diagnostics if d.severity == "erreur")}</ul></div>')
    if not desk.open:
        send = '<p class="blocking">Le tour est clos. Les ordres ne peuvent plus changer.</p>'
    else:
        empty = ('' if count else '<label><input type="checkbox" name="confirmer_vide" value="oui" required> '
                 'Je veux envoyer zéro ordre</label>')
        warn = (f'<p class="blocking">{plural(len(errors), "problème")} à corriger avant l’envoi : voir les ordres marqués '
                'Bloquant.</p>') if errors else ""
        send = (f'{warn}<form method="post" class="send-orders" action="{desk.base}/envoi">{_hidden("rapport", desk.view.turn)}'
                f'{_hidden("tour", context.number)}{_hidden("revision", draft.revision)}{_hidden("jeton", draft.token)}{empty}'
                f'<button class="principal"{" disabled" if errors else ""}>Envoyer {plural(count, "ordre")}</button></form>'
                '<p class="muted">Vous pourrez modifier puis renvoyer vos ordres jusqu’à l’échéance. Le dernier envoi compte.</p>')
    budget = "".join(f'<li class="condition">Monde {escape(i.world)} : au pire {i.lowest} UP pour {i.required} demandées. Des '
                     'ordres de production peuvent être refusés.</li>' for i in desk.exposures)
    body = (f'<p>Tour {context.number:02d} · échéance {_time(context.deadline)}</p>{refusal}'
            f'<div class="draft-columns"><section><h2>{plural(count, "ordre")} au brouillon</h2>{order_list(desk, "envoi")}</section>'
            f'<div><section><h2>Envoi</h2>{state}<p><a class="bouton" href="{desk.base}/simulation">Simuler le tour avec ces ordres</a></p>{send}</section>'
            f'<section><h2>À vérifier</h2>{f"<ul>{budget}</ul>" if budget else ""}{reminder_list(desk, "envoi")}</section></div></div>')
    return _screen(desk, "envoi", "Relire et envoyer mes ordres", body, code)


# -------------------------------------------------------------------------------------------------- joueurs


def known_players(desk) -> tuple[str, ...]:
    """Les seuls noms que le rapport du joueur publie déjà."""
    report, view = desk.report, desk.view
    names = {*view.encounters, *desk.recipients, *desk.player_notes}
    names |= {w.details.owner for w in view.worlds if w.details is not None}
    names |= {f.owner for f in report.foreign_fleets} | {t.owner for t in report.trails} | {t.player for t in report.known_military}
    if report.known_names is not None:
        names |= set(report.known_names.names)
    return tuple(sorted(names - {None, view.player}))


def _level_field(name: str, label: str, value: Optional[int]) -> str:
    options = "".join(f'<option value="{n}"{" selected" if n == value else ""}>{n}</option>' for n in range(1, 13))
    return f'<label>{label} <select name="{name}"><option value="">inconnu</option>{options}</select></label>'


def _player_note(desk, name: str) -> str:
    """Mes notes sur ce joueur, avec ce qu'il m'a dit m'accorder."""
    note = desk.player_notes.get(name, PlayerNote())
    roles = "".join(f'<option value="{r}"{" selected" if r == note.role else ""}>{r.capitalize()}</option>' for r in sorted(CLASSIC_ROLES))
    guess = f'<label>Classe supposée <select name="classe"><option value="">inconnue</option>{roles}</select></label>'
    trust = "".join(f'<option value="{key}"{" selected" if key == note.trust else ""}>{text}</option>' for key, text in TRUST.items())
    return (f'<form method="post" class="note" action="{desk.base}/joueurs/note">{_hidden("jeton", desk.ticket("note"))}'
            f'{_hidden("joueur", name)}{"" if desk.cruel else guess}'
            f'<label>Confiance <select name="confiance">{trust}</select></label>'
            f'{_level_field("att", "ATT estimée", note.attack)}{_level_field("def", "DEF estimée", note.defence)}'
            f'<label class="large">Note <textarea name="texte" rows="2" maxlength="2000">{escape(note.text)}</textarea></label>'
            f'{grant_fields(desk, name)}<button class="principal">Enregistrer mes notes</button></form>'
            '<p class="muted">Visibles de vous seul. Elles règlent le mode militaire de la carte et le chemin le plus sûr.</p>')


def _declarations(desk, name: str) -> str:
    offers = [c for c in desk.offers(None) if name in c.targets] if desk.open else []
    if not offers:
        return ""
    common = _hidden("retour", "joueurs") + _hidden("cible", name)
    options = "".join(f'<option value="{c.action.value}">{escape(_ACTIONS[c.action])}</option>' for c in offers)
    parts = [f'<form method="post" class="order-form" action="{desk.base}/carte">{_controls(desk.view, desk.draft, "ajouter")}'
             f'{_hidden("sujet", desk.view.player)}{common}<label>Déclaration <select name="action">{options}</select></label>'
             '<button>Ajouter</button></form>']
    if {c.action for c in offers} >= set(DECLARE_ALL):
        parts.append(f'<form method="post" action="{desk.base}/joueurs/declarer">{_hidden("jeton", desk.ticket("declarer"))}'
                     f'{_hidden("joueur", name)}<button>Tout déclarer à {escape(name)}</button> '
                     '<small>Chargeur de MP, chargeur et déchargeur de populations.</small></form>')
    fleets = "".join(f'<option value="{escape(f.id)}">Flotte {escape(f.id)} · {own_fleet_text(f)}</option>'
                     for f in sorted(desk.view.own_fleets, key=lambda f: world_order(f.id)))
    worlds = "".join(f'<option value="{escape(w.id)}">Monde {escape(w.id)}</option>' for w in owned_worlds(desk.view))
    if name in desk.recipients:
        for action, subjects in ((Action.GIFT_FLEET, fleets), (Action.GIFT_WORLD, worlds)):
            if subjects:
                parts.append(f'<form method="post" class="order-form" action="{desk.base}/carte">'
                             f'{_controls(desk.view, desk.draft, "ajouter")}{_hidden("action", action.value)}{common}'
                             f'<label>{escape(_ACTIONS[action])} <select name="sujet">{subjects}</select></label><button>Ajouter</button></form>')
    return "".join(parts)


def _general_orders(desk) -> str:
    offers = [c for c in desk.offers(None) if not c.targets] if desk.open else []
    rest = [o for o in desk.draft.orders if o.action in GENERAL_ORDERS and o.target is None] if desk.draft is not None else []
    if not offers and not rest:
        return ""
    forms = "".join(f'<form method="post" action="{desk.base}/carte">{_controls(desk.view, desk.draft, "ajouter")}'
                    f'{_hidden("action", c.action.value)}{_hidden("sujet", c.subject)}{_hidden("retour", "joueurs")}'
                    f'<button>{escape(_ACTIONS[c.action])}</button> <small>{escape(CATALOGUE[c.action].historical)}, pour ce tour '
                    'seulement.</small></form>' for c in offers if not rest)
    return f'<h3>Ordres généraux</h3>{"".join(order_row(desk, o, "joueurs") for o in rest)}{forms}'


def _prepared(desk, name: str) -> list:
    """Mes ordres du brouillon qui visent ce joueur."""
    kinds = DIRECTIONAL_DECLARATIONS | {Action.GIFT_FLEET, Action.GIFT_WORLD, Action.DECLARE_JIHAD}
    return [o for o in desk.draft.orders if o.target == name and o.action in kinds] if desk.draft is not None else []


def _sharing(desk, name: str) -> str:
    """Qui voit la carte de qui, entre ce joueur et moi."""
    form = share_form(desk, name, "joueurs")
    return "" if not form else (f'<h3>Partage de carte</h3><p>{"Ce joueur voit votre carte." if name in desk.shared_with else "Ce joueur ne voit pas votre carte."}</p>{form}'
                                f'<p class="muted">Montrer sa carte révèle aussi votre monde de départ. <a href="{desk.base}/equipe">Voir la carte d’équipe</a></p>')


def _player_sheet(desk, name: str, tab: str) -> str:
    met = name in desk.view.encounters
    talk = f'<a class="bouton" href="{desk.base}/messages">{icon("messages")}Écrire</a>' if desk.may_talk and met else ""
    orders = _prepared(desk, name)
    declared = "".join(order_row(desk, o, "joueurs") for o in orders) + _declarations(desk, name)
    return (f'<div class="titre-fiche"><h2>{escape(name)}</h2><span class="etiquette{"" if met else " attention"}">{"Rencontré" if met else "Pas encore rencontré"}</span>{talk}</div>'
            + tabs("fiche", (("observations", "Observations", rival_body(desk, name)), ("notes", "Mes notes privées", _player_note(desk, name)),
                             ("ordres", "Déclarations et cadeaux" + (f" ({len(orders)})" if orders else ""), declared),
                             ("partage", "Partage de carte", _sharing(desk, name))), tab))


def players_page(desk, code: Optional[str], name: Optional[str] = None, tab: str = "observations") -> str:
    """La liste des joueurs connus et la fiche de l'un d'eux. Sur un téléphone, la liste seule tant qu'aucun n'est choisi (NBL-D494)."""
    known, report = known_players(desk), desk.report
    shown = name or next(iter(sorted(known, key=lambda n: n not in desk.view.encounters)), None)
    levels, rows = {t.player: t for t in report.known_military}, ""
    for one in known:
        facts = ["rencontré" if one in desk.view.encounters else "pas encore rencontré"]
        if one in levels:
            facts.append(f"DEF {levels[one].defence}" + ("" if levels[one].attack is None else f", ATT {levels[one].attack}"))
        trust = desk.player_notes.get(one, PlayerNote()).trust
        facts += [TRUST[trust].lower()] if one in desk.player_notes and trust != PlayerNote().trust else []
        facts += [plural(len(_prepared(desk, one)), "ordre") + " au brouillon"] if _prepared(desk, one) else []
        rows += (f'<li><a href="{url(f"{desk.base}/joueurs", joueur=one)}"{" aria-current=\"page\"" if one == shown else ""}><strong>{escape(one)}</strong>'
                 f'<small>{escape(" · ".join(facts))}</small></a></li>')
    people = f'<h2>Joueurs connus</h2><ul class="liste-choix">{rows}</ul>' if rows else (
        "<p>Vous ne connaissez encore personne. Les joueurs apparaissent ici dès que votre rapport cite leur nom.</p>")
    if desk.cruel:
        people += "<p>Partie CRUEL : tous sont Empereurs, et aucune diplomatie n’est possible.</p>"
    elif desk.view.encounters and desk.archive is None:
        people += f'<p>Vous pouvez montrer votre carte à un joueur rencontré. <a href="{desk.base}/equipe">Carte d’équipe</a></p>'
    sheet = "" if shown is None else (f'<section class="detail-joueur"><p class="vers-liste"><a href="{desk.base}/joueurs">← Tous les joueurs</a></p>'
                                      f'{_player_sheet(desk, shown, tab)}</section>')
    return _screen(desk, "joueurs", "Joueurs", (
        f'<div class="deux{" choisi" if name else ""}"><section class="liste">{people}{_general_orders(desk)}</section>{sheet}</div>'), code)


# ------------------------------------------------------------------------------------------------- messages


def _referee_letters(desk) -> str:
    """Les messages de l'arbitre, et la réponse (NBL-D500)."""
    return (f'<section><h2>Messages de l’arbitre</h2>{referee_thread(desk.referee)}'
            f'<form method="post" action="{desk.base}/messages/arbitre">{_hidden("jeton", desk.ticket("arbitre"))}'
            f'<label>Votre réponse <textarea name="message" rows="4" maxlength="{MAX_TEXT}" required></textarea></label>'
            '<button>Répondre à l’arbitre</button></form><p class="muted">L’arbitre est un administrateur du site qui ne joue pas cette partie. Les autres joueurs ne voient pas cette conversation.</p></section>')


def referee_page(desk, code: Optional[str]) -> str:
    """Partie sans conversations, ou terminée : seuls ces messages existent."""
    return _screen(desk, "messages", "Messages", f'<div class="diplomacy">{_referee_letters(desk)}</div>', code)


def messages_tab(desk, code: Optional[str], room: bool) -> str:
    """Onglet ouvert : celui de l'action qui vient d'avoir lieu, sinon le premier qui a du nouveau."""
    done = {"posee": "fiches", "otee": "fiches", "message": "anonymes", "trop": "anonymes", "reponse": "arbitre", "trop_reponses": "arbitre"}.get(code)
    return done or "conversations" if done or room else next((tab for tab in ("arbitre", "fiches", "anonymes") if tab in desk.unread), "conversations")


def messages_page(desk, code: Optional[str], opened: str):
    """Rend la fonction de rendu attendue par le transport des conversations."""
    def render(route, player, peers, rooms, room, *, create_ticket, reply_ticket=""):
        rows = "".join(f'<li><a href="{_room_link(route, item.id)}"{" aria-current=\"page\"" if room is not None and room.id == item.id else ""}>'
                       f'{_room_label(item, player)}{unread(desk.unread.get(item.id, 0))}</a></li>' for item in rooms)
        received = "".join(f'<li><p class="muted">Reçu le {_time(m.at)}</p><p class="diplomacy-message">{escape(m.text)}</p></li>'
                           for m in desk.anonymous)
        options = "".join(f'<option value="{escape(peer)}">{escape(peer)}</option>' for peer in peers)
        form = "" if not peers else (
            f'<form method="post" action="{desk.base}/messages/anonyme">{_hidden("jeton", desk.ticket("anonyme"))}'
            f'<label>Destinataire <select name="destinataire">{options}</select></label>'
            '<label>Message anonyme <textarea name="message" rows="3" maxlength="2000" required></textarea></label>'
            '<button>Envoyer sans mon nom</button></form><p class="muted">Le destinataire ne voit pas qui écrit et ne peut pas '
            'répondre, mais peut deviner s’il connaît peu de joueurs. L’auteur reste connu du serveur, pour l’arbitre en cas d’abus. Dix messages par jour au plus.</p>')
        fresh = f'<h3>Écrire à un joueur rencontré</h3>{_start(route, peers, create_ticket)}'
        talks = (f'<div class="deux{" choisi" if room is not None else ""}"><section class="liste"><h2>Conversations</h2>'
                 f'{f"<ul class=\"liste-choix\">{rows}</ul>" if rows else "<p>Aucune conversation.</p>"}{fresh}</section>'
                 f'<div class="detail-joueur"><p class="vers-liste"><a href="{route}">← Toutes les conversations</a></p>{_conversation(room, route, player, reply_ticket)}</div></div>')
        anonymous = (f'<section><h2>Messages anonymes</h2>{f"<ul class=\"anonymes\">{received}</ul>" if received else "<p>Aucun message reçu.</p>"}{form}</section>')
        count = lambda items: f" ({len(items)})" if items else ""
        return _screen(desk, "messages", "Messages", '<div class="diplomacy">' + tabs("courrier", (
            ("arbitre", "Arbitre", _referee_letters(desk) if desk.referee else "", desk.unread.get("arbitre", 0)),
            ("conversations", "Conversations" + count(rooms), talks, sum(desk.unread.get(room.id, 0) for room in rooms)),
            ("fiches", "Fiches reçues" + count(desk.sheets), received_list(desk), desk.unread.get("fiches", 0)),
            ("anonymes", "Messages anonymes" + count(desk.anonymous), anonymous, desk.unread.get("anonymes", 0))), opened) + "</div>", code)
    return render


# ----------------------------------------------------------------------------------------------- simulateur

SIDES = (("vc", "VC", 0, 99999), ("vt", "VT", 0, 99999), ("cargo", "Cargaison", 0, 999999), ("att", "ATT", 1, 14),
         ("def", "DEF", 1, 12), ("car", "CAR", 1, 99))
CASES = {"echange": "Les deux flottes tirent", "a": "Seule A tire", "fuite": "A tire, B s’en va",
         "embuscade": "A embusque B au passage"}


def simulate(values: dict[str, int], case: str):
    """Forces avant et après, par le calcul même de la résolution (R02 § VII.1)."""
    a, b = (NavalForce(values[f"{s}_vc"], values[f"{s}_vt"], values[f"{s}_cargo"], _ATTACK[values[f"{s}_att"]],
                       _DEFENCE[values[f"{s}_def"]], values[f"{s}_car"]) for s in "ab")
    if case == "embuscade":
        after, _ = resolve_ambush_attack(a, b)
        return (a, a), (b, after)  # Celui qui passe ne riposte pas.
    duel = resolve_exchange(a, b, a_fires=True, b_fires=case == "echange", b_flees=case == "fuite")
    return (a, duel.a), (b, duel.b)


def simulator_page(desk, values: dict[str, int], case: str, asked: bool, faith: dict[str, int], faith_asked: bool) -> str:
    def side(key, title):
        fields = "".join(f'<label>{label} <input type="number" name="{key}_{name}" min="{low}" max="{high}" '
                         f'value="{values[f"{key}_{name}"]}" required></label>' for name, label, low, high in SIDES)
        return f'<fieldset><legend>{title}</legend>{fields}</fieldset>'
    cases = "".join(f'<option value="{key}"{" selected" if key == case else ""}>{text}</option>' for key, text in CASES.items())
    result = ""
    if asked:
        try:
            rows = ""
            for name, (before, after) in zip("AB", simulate(values, case)):
                rows += f'<tr><th scope="row">Flotte {name}</th>' + "".join(
                    f"<td>{getattr(before, f)} → <strong>{getattr(after, f)}</strong></td>" for f in ("vc", "vt", "cargo")) + "</tr>"
            result = ('<section><h2>Résultat</h2><div class="tableau"><table><thead><tr><th></th><th scope="col">VC</th>'
                      f'<th scope="col">VT</th><th scope="col">Cargaison</th></tr></thead><tbody>{rows}</tbody></table></div></section>')
        except ValueError:
            result = '<p class="avis blocking">La cargaison dépasse la place de la flotte : 1 par VC, CAR par VT.</p>'
    conversion = "" if desk.cruel else conversion_section(desk.base, faith, faith_asked)
    return _screen(desk, "simulateur", "Simulateur", (
        (f'<p>Pour voir ce que donneraient tous vos ordres : <a href="{desk.base}/simulation">simuler le tour suivant</a>.</p>'
         if desk.context is not None else "") +
        tabs("calcul", (("combat", "Combat", '<section><h2>Combat</h2><p>Calcule un combat entre deux flottes avec les règles de la partie. Pour les VI ou les VP d’un monde, saisissez-les '
        f'comme des VC. Rien n’est enregistré ni envoyé.</p><form method="get" class="simulateur" action="{desk.base}/simulateur">'
        f'{side("a", "Flotte A")}{side("b", "Flotte B")}<label>Situation <select name="cas">{cases}</select></label>'
        f'<button class="principal">Calculer</button></form></section>{result}'),
                         ("conversion", "Conversions", conversion)), "conversion" if faith_asked else "combat")))


# ------------------------------------------------------------------------------------------------- fichiers


def files_page(desk, files, code: Optional[str]) -> str:
    rows = "".join(
        f'<li><a href="{url(f"{desk.base}/fichiers/voir", id=f.id)}">{escape(f.name)}</a> <span class="muted">{f.kind.upper()}, '
        f'chargé le {_time(f.at)}</span><form method="post" action="{desk.base}/fichiers/retirer">'
        f'{_hidden("jeton", desk.ticket("fichier"))}{_hidden("id", f.id)}<button class="discret">Supprimer</button></form></li>' for f in files)
    return _screen(desk, "fichiers", "Fichiers Nebutil", (
        '<p>Chargez un fichier de l’ancien Nebula pour le consulter sur la carte : NBT (votre tour), NBA (archive d’une partie) '
        'ou TXT (compte rendu). Il reste privé et ne change rien à la partie en cours.</p>'
        f'<section><form method="post" enctype="multipart/form-data" class="order-form" action="{desk.base}/fichiers">'
        f'{_hidden("jeton", desk.ticket("fichier"))}<label>Fichier <input type="file" name="fichier" accept=".nbt,.nba,.txt" required></label>'
        '<button class="principal">Charger</button></form><p class="muted">1 Mo au plus. Les adresses de courriel sont retirées avant '
        f'l’enregistrement, ainsi que les noms réels et les mots de passe d’un NBT ou d’un NBA.</p></section><section><h2>Mes fichiers</h2>'
        f'{f"<ul class=\"rappels\">{rows}</ul>" if rows else "<p>Aucun fichier chargé.</p>"}</section>'), code)


def text_page(desk, stored) -> str:
    return _screen(desk, "fichiers", stored.name, f'<p><a href="{desk.base}/fichiers">Tous mes fichiers</a></p>'
                   f'<pre class="texte">{escape(stored.content)}</pre>')


def imported_page(desk, stored, turn: ImportedTurn, selected: Optional[str]) -> str:
    """Le tour importé sur la même carte, sans aucune commande de jeu."""
    report = turn.report
    view = report.knowledge
    link = lambda world: url(f"{desk.base}/fichiers/voir", id=stored.id, monde=world)
    pieces: dict[str, int] = {}
    for piece in report.own_treasures:
        pieces[piece.world] = pieces.get(piece.world, 0) + 1
    scene = Scene(view, report.foreign_fleets, homes=frozenset(turn.homes),
                  risks=dangers(view, report.foreign_fleets, {}), selected=selected, treasures=pieces, size=turn.size,
                  past=tuple((fleet, owner == view.player, tuple(w for w in path if w is not None))
                             for fleet, owner, path in turn.paths))
    world = next((w for w in view.worlds if w.id == selected), None)
    detail = "<p>Choisissez un monde sur la carte.</p>"
    if world is not None:
        name = f" « {escape(world.name)} »" if isinstance(world, NamedWorldIntel) else ""
        facts = "".join(f"<dt>{escape(a)}</dt><dd>{escape(b)}</dd>" for a, b in world_facts(view, world))
        fleets = "".join(f"<li>Flotte {escape(f.id)} · {escape(own_fleet_text(f))}</li>" for f in view.own_fleets if f.world == selected)
        fleets += "".join(f"<li>Flotte {escape(f.id)} · {escape(foreign_fleet_text(f))}</li>" for f in report.foreign_fleets if f.world == selected)
        around = " ".join(f'<a href="{link(n)}">{escape(n)}</a>' for n in sorted(world.links, key=world_order))
        extra = "".join(f"<li>{escape(text)}</li>" for text in turn.facts.get(selected, ()))
        detail = (f'<h2>Monde {escape(selected)}{name}</h2><p class="muted">{escape(world_status(world, view.turn)[1])}</p>'
                  f'<dl>{facts}</dl>{f"<ul>{extra}</ul>" if extra else ""}<p class="voisins">Voisins : {around}</p>'
                  f'{f"<h3>Flottes</h3><ul>{fleets}</ul>" if fleets else ""}')
    people = ""
    for player in turn.players:
        levels = ", ".join(f"{key} {value}" for key, value in player.levels.items() if value)
        facts = " · ".join(filter(None, (player.role and player.role.capitalize(), player.score and f"{player.score} points", levels,
                                         player.home and f"départ {player.home}", *(f"{label} : {', '.join(names)}" for label, names in player.relations))))
        motives = "".join(f"<li>{escape(label)} : {points}</li>" for label, points in player.motives)
        people += (f'<li><strong>{escape(player.name)}</strong> <span class="muted">{escape(facts)}</span>'
                   f'{f"<details><summary>Détail du score</summary><ul>{motives}</ul></details>" if motives else ""}</li>')
    treasures = "".join(f"<li>{escape(name)} · {escape(owner or 'sans propriétaire')} · {escape(where)}</li>" for name, owner, where in turn.treasures)
    whole = "archive de la partie" if turn.whole else f"vu par {escape(view.player)}"
    body = (f'<body class="jeu">{header(desk, "fichiers")}<main class="plateau">{map_section(scene, link, map_tools(view, past=bool(scene.past), rings=False))}{SHEET}'
            f'<aside id="panneau" aria-label="Détails"><p class="tours"><strong>{escape(view.game)}, tour {view.turn:02d}</strong> {whole} · '
            f'<a href="{desk.base}/fichiers">Tous mes fichiers</a></p><p class="condition">Fichier importé, non officiel, en lecture seule.</p>'
            f'{detail}<details class="bloc"><summary>{plural(len(turn.players), "joueur")}</summary><ul>{people}</ul></details>'
            f'{f"<details class=\"bloc\"><summary>{plural(len(turn.treasures), "trésor")}</summary><ul>{treasures}</ul></details>" if treasures else ""}'
            '</aside></main></body>')
    return page(stored.name, body)

