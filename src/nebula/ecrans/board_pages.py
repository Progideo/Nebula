"""Les écrans autour de la carte : envoi, joueurs, messages, simulateur et fichiers importés (NBL-D370 à NBL-D375)."""

from datetime import timezone
from html import escape
from typing import Optional

from nebula.partie.annexes import MAX_TEXT, TRUST, PlayerNote
from nebula.partie.known_worlds import NamedWorldIntel
from nebula.partie.nbt import ImportedTurn
from nebula.partie.order_families import GENERAL_ORDERS
from nebula.regles.combat_turn import _ATTACK, _DEFENCE
from nebula.regles.duel import NavalForce, resolve_ambush_attack, resolve_exchange
from nebula.regles.orders import CATALOGUE, DIRECTIONAL_DECLARATIONS, Action
from nebula.regles.research import CLASSES
from .account_html import account_body
from .board_header import header
from .board_icons import icon, planet
from .board_map import Scene
from .board_paths import dangers, world_order
from .deposit_html import _time
from .diplomacy_html import _conversation, _label as _room_label, _room_link, _start, initial, referee_thread
from .draft_html import diagnostic_item, draft_fields
from .draft_list import order_list, order_row, reminder_list
from .faith_odds import section as conversion_section
from .forecast_html import forecast_body
from .help import help_body
from .legacy_html import left_out
from .map_frame import SHEET, map_section, map_tools
from .notices import notice
from .order_labels import ACTIONS
from .page_frame import action_link, banner, chip, heading, hidden, plural, tabs, unread, url
from .page_shell import page
from .player_map import world_status
from .report_html import foreign_fleet_text, own_fleet_text, world_facts
from .rival_html import first_meetings, grant_fields, rival_body
from .rulebook import reading_links
from .sheets import received_list
from .suggestions import owned_worlds
from .team import share_form

DECLARE_ALL = (Action.GRANT_LOAD_MP, Action.GRANT_LOAD_POPULATION, Action.GRANT_UNLOAD_POPULATION)


def _screen(desk, active: str, title: str, body: str, code: Optional[str] = None, *, above: str = "", **head) -> str:
    """`above` : ce qui passe avant le titre ; `head` : le reste du haut d'écran, voir `heading`."""
    return page(title, f'<body class="page">{header(desk, active)}<main>{above}{heading(title, **head)}{notice(code)}{body}</main></body>')


def _tools(desk, active: str) -> str:
    """Les outils partagent une même rangée : combat, conversion, fichiers, aide, et la simulation du tour."""
    screens = [("combat", "Combat", "/simulateur"), ("conversion", "Conversion", "/simulateur?calcul=conversion"), ("fichiers", "Fichiers", "/fichiers"), ("aide", "Aide", "/aide")]
    links = "".join(f'<a href="{desk.base}{path}"{" aria-current=\"page\"" if key == active else ""}>{text}</a>'
                    for key, text, path in screens if key != "conversion" or not desk.cruel)
    whole = action_link(f"{desk.base}/simulation", "Simuler le tour complet", "recherche") if desk.context is not None else ""
    return f'<nav class="sous-ecrans" aria-label="Outils"><div>{links}</div>{whole}</nav>'


def _fold(title: str, body: str, *, style: str = "", opened: bool = False) -> str:
    """Une partie secondaire de l'écran, à déplier."""
    return f'<details class="deplier{f" {style}" if style else ""}"{" open" if opened else ""}><summary>{icon("chevron", "chevron")}{title}</summary>{body}</details>'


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
    first, own = [s for s in standings if s.position == 1], next((s for s in standings if s.player == desk.view.player), None)
    title = (f"{escape(first[0].player)} remporte la partie" if len(first) == 1 else f"{escape(' et '.join(s.player for s in first))} gagnent ex æquo")
    mine = ("" if own is None else f"Vous gagnez avec {own.total} points." if own in first else f"Vous terminez {_rank(own.position)} avec {own.total} points.")
    return _screen(desk, "classement", "Classement final", (
        f'<div class="deux large"><section>{standings_table(standings, desk.view.player)}'
        '<p class="muted">Deux joueurs au même total partagent la même place.</p></section>'
        f'<section class="vainqueur"><div class="ciel-etoile">{planet("ambre")}</div><h2>{title}</h2><p class="muted">{mine or escape(winners(standings))}</p>'
        f'<div class="gros-boutons">{action_link(f"{desk.base}/revoir?tour=0", "Revoir la partie", "historique", "bouton principal")}</div>'
        f'<ul class="liens"><li>{action_link("#points", "Points tour après tour", "chevron")}</li>'
        f'<li>{action_link(f"{desk.base}/carte", "Ma carte du dernier tour", "carte")}</li>'
        f'<li>{action_link(f"{desk.base}/bilan", "Mes comptes rendus", "rapport")}</li></ul></section></div>'
        f'<section id="points"><h2>Points tour après tour</h2>{progress_table(standings)}</section>'),
        lead=f"{escape(desk.name)} / {plural(len(standings[0].history), 'tour')} / {plural(len(standings), 'joueur')}")


def replay_page(desk, title: str, body: str, **head) -> str:
    return _screen(desk, "revoir", title, body, **head)


def account_page(desk) -> str:
    turn, live = desk.view.turn, desk.current
    step = lambda n, text, picture: action_link(f"{desk.base}/bilan?tour={n}", text, picture, "bouton")
    actions = step(turn - 1, "Tour précédent", "retour") if turn > desk.first else ""
    if live:
        actions += action_link(desk.link(), f"Voir la carte T{turn:02d}", "carte", "bouton principal")
    else:
        actions += (step(turn + 1, "Tour suivant", "aller") if turn + 1 < desk.latest else "") + action_link(desk.link(), f"Carte T{turn:02d}", "carte", "bouton")
        actions += action_link(f"{desk.base}/bilan", f"Revenir au rapport T{desk.latest:02d}", "aller", "bouton principal")
    past = "" if live else banner("archive", f"Archive T{turn:02d} · Lecture seule",
                                  f"Vous consultez vos observations du tour {turn:02d}. Le dernier rapport publié est celui du tour {desk.latest:02d}.")
    return _screen(desk, "bilan", f"Compte rendu du tour {turn:02d}", past + account_body(desk), mark=chip("Publié", "ok", "coche") if live else "", actions=actions)


def help_page(desk) -> str:
    return _screen(desk, "aide", "Comment jouer",
                   help_body(desk.role, cruel=desk.cruel, diplomacy=desk.diplomacy), above=_tools(desk, "aide"),
                   lead="Les règles simplifiées, pour votre partie"
                   + (f" / {escape(desk.role.capitalize())}" if desk.role else ""), actions=reading_links())


def reading_page(desk, reading) -> str:
    return _screen(desk, "aide", reading.title, reading.body, **reading.head)


def forecast_page(desk, found) -> str:
    return _screen(desk, "simulation", f"Simulation du tour {desk.view.turn + 1:02d}", forecast_body(desk, found),
                   actions=action_link(desk.link(voir="ordres"), "Modifier mes ordres", "retour", "bouton"))


# ---------------------------------------------------------------------------------------------------- envoi


def _exact(at) -> str:
    """L'heure du reçu en UTC, à la seconde : la même pour tous, quel que soit le fuseau du navigateur."""
    return f"{at.astimezone(timezone.utc):%H:%M:%S} UTC"


def _outcome(desk, count: int, rejected) -> str:
    """Le bandeau du haut : ce que la clôture retiendra si le joueur s'arrête là."""
    receipt = desk.context.receipt
    kept = "" if receipt is None else f"l’envoi de la version {receipt.revision} ({plural(receipt.order_count, 'ordre')})"
    if rejected is not None:
        errors = "".join(diagnostic_item(d) for d in rejected.diagnostics if d.severity == "erreur")
        return (f'<div class="avis blocking" role="alert">{icon("alerte")}<div><strong>Envoi refusé</strong>'
                '<p>Votre envoi précédent, s’il existe, reste valable.</p>'
                f'<ul>{errors}</ul></div></div>')
    if not desk.open:
        return banner("archive", f"Tour {desk.context.number:02d} clos", "Les ordres ne peuvent plus changer. " + (f"C’est {kept} qui compte." if kept else "Vous n’avez rien envoyé."))
    if receipt is None:
        return banner("blocking", "Rien d’envoyé", f"{plural(count, 'ordre')} au brouillon. Sans envoi, rien ne sera joué à la clôture.")
    if desk.sent == "modifie":
        return banner("condition", "Vous avez modifié votre brouillon", f"Si vous ne renvoyez rien, seul {kept} sera pris en compte à la clôture.")
    return banner("ok", f"Envoi accepté · Version {receipt.revision}", f"{'Votre ordre a été reçu' if receipt.order_count == 1 else f'Vos {receipt.order_count} ordres ont été reçus' if receipt.order_count else 'Vous avez envoyé zéro ordre'}. "
                  f"Vous pouvez modifier et renvoyer jusqu’à la clôture, {_time(desk.context.deadline)}.")


def send_page(desk, code: Optional[str], rejected=None) -> str:
    context, draft = desk.context, desk.draft
    receipt, count = context.receipt, len(draft.orders)
    errors = [d for d in desk.review.diagnostics if d.severity == "erreur"]
    if receipt is None:
        state = '<div id="recu"><h2 class="surtitre">Dernier envoi reçu</h2><p class="grand">Aucun</p><p class="muted">Vous n’avez encore rien envoyé pour ce tour.</p></div>'
    else:
        word = ('<p class="condition">Un nouvel envoi remplacera la version ' + f'{receipt.revision} par {"l’ordre" if count == 1 else f"les {count} ordres"} du brouillon.</p>' if desk.sent == "modifie"
                else '<p class="ok">Votre brouillon correspond au dernier envoi reçu.</p>')
        state = (f'<div id="recu"><h2 class="surtitre ok">Dernier envoi reçu{icon("coche")}</h2><p class="grand">{plural(receipt.order_count, "ordre")}{chip(f"Version {receipt.revision}", "ok")}</p>'
                 f'<p class="precis">Tour {context.number:02d} / {_time(receipt.registered_at)} ({_exact(receipt.registered_at)})</p>{word}</div>')
    trial = action_link(f"{desk.base}/simulation", "Simuler le tour avec ces ordres", "recherche", "bouton")
    send = trial
    if desk.open:
        empty = "" if count else '<label><input type="checkbox" name="confirmer_vide" value="oui" required> Je veux envoyer zéro ordre</label>'
        warn = f'<p class="blocking">{plural(len(errors), "problème")} à corriger avant l’envoi : voir les ordres marqués Bloquant.</p>' if errors else ""
        again = desk.sent == "a-jour"
        send = (f'{warn}{trial}<form method="post" class="send-orders" action="{desk.base}/envoi">{hidden("rapport", desk.view.turn)}'
                f'{hidden("tour", context.number)}{hidden("revision", draft.revision)}{hidden("jeton", draft.token)}{empty}'
                f'<button class="{"action" if again else "principal"}"{" disabled" if errors else ""}>{icon("envoyer")}{"Renvoyer" if again else "Envoyer"} {plural(count, "ordre")}</button></form>'
                '<p class="muted">Vous pourrez modifier puis renvoyer vos ordres jusqu’à l’échéance. Le dernier envoi compte.</p>')
    budget = "".join(f'<li class="condition">Monde {escape(i.world)} : au pire {i.lowest} UP pour {i.required} demandées. Des '
                     'ordres de production peuvent être refusés.</li>' for i in desk.exposures)
    seen = sum(not r.empty for r in desk.reminders) + len(desk.exposures)
    checks = _fold(f"À vérifier et rappels{f' ({seen})' if seen else ''}", f'{f"<ul>{budget}</ul>" if budget else ""}{reminder_list(desk, "envoi")}', style="neutre", opened=bool(budget))
    body = (f'{_outcome(desk, count, rejected)}{left_out(desk)}<div class="deux moitie"><section><div class="suite"><h2>Brouillon du tour {context.number:02d}</h2>{chip(plural(count, "ordre"), "actif")}</div>'
            f'{order_list(desk, "envoi")}{checks}</section><section class="envoi">{state}<div class="gros-boutons">{send}</div></section></div>')
    return _screen(desk, "envoi", "Relire et envoyer mes ordres", body, code, actions=action_link(desk.link(voir="ordres"), "Retour à la carte", "retour"))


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
    roles = "".join(f'<option value="{r}"{" selected" if r == note.role else ""}>{r.capitalize()}</option>' for r in sorted(CLASSES))
    guess = f'<label>Classe supposée <select name="classe"><option value="">inconnue</option>{roles}</select></label>'
    trust = "".join(f'<option value="{key}"{" selected" if key == note.trust else ""}>{text}</option>' for key, text in TRUST.items())
    return (f'<form method="post" class="notes-joueur" action="{desk.base}/joueurs/note">{hidden("jeton", desk.ticket("note"))}{hidden("joueur", name)}'
            f'<div class="champs"><label>Confiance <select name="confiance">{trust}</select></label>{"" if desk.cruel else guess}'
            f'{_level_field("att", "ATT estimée", note.attack)}{_level_field("def", "DEF estimée", note.defence)}'
            f'<label class="large">Note privée <textarea name="texte" rows="3" maxlength="2000">{escape(note.text)}</textarea></label>'
            f'<button class="principal">{icon("coche")}Enregistrer mes notes</button></div>{grant_fields(desk, name)}</form>'
            '<p class="muted">Visibles de vous seul. Elles règlent le mode militaire de la carte et le chemin le plus sûr.</p>')


def _declarations(desk, name: str) -> str:
    offers = [c for c in desk.offers(None) if name in c.targets] if desk.open else []
    if not offers:
        return ""
    common = hidden("retour", "joueurs") + hidden("cible", name)
    options = "".join(f'<option value="{c.action.value}">{escape(ACTIONS[c.action])}</option>' for c in offers)
    parts = [f'<form method="post" class="order-form" action="{desk.base}/carte">{draft_fields(desk.view, desk.draft, "ajouter")}'
             f'{hidden("sujet", desk.view.player)}{common}<label>Déclaration <select name="action">{options}</select></label>'
             '<button>Ajouter</button></form>']
    if {c.action for c in offers} >= set(DECLARE_ALL):
        parts.append(f'<form method="post" action="{desk.base}/joueurs/declarer">{hidden("jeton", desk.ticket("declarer"))}'
                     f'{hidden("joueur", name)}<button>Tout déclarer à {escape(name)}</button> '
                     '<small>Chargeur de MP, chargeur et déchargeur de populations.</small></form>')
    fleets = "".join(f'<option value="{escape(f.id)}">Flotte {escape(f.id)} · {own_fleet_text(f)}</option>'
                     for f in sorted(desk.view.own_fleets, key=lambda f: world_order(f.id)))
    worlds = "".join(f'<option value="{escape(w.id)}">Monde {escape(w.id)}</option>' for w in owned_worlds(desk.view))
    if name in desk.recipients:
        for action, subjects in ((Action.GIFT_FLEET, fleets), (Action.GIFT_WORLD, worlds)):
            if subjects:
                parts.append(f'<form method="post" class="order-form" action="{desk.base}/carte">'
                             f'{draft_fields(desk.view, desk.draft, "ajouter")}{hidden("action", action.value)}{common}'
                             f'<label>{escape(ACTIONS[action])} <select name="sujet">{subjects}</select></label><button>Ajouter</button></form>')
    return "".join(parts)


def _general_orders(desk) -> str:
    offers = [c for c in desk.offers(None) if not c.targets] if desk.open else []
    rest = [o for o in desk.draft.orders if o.action in GENERAL_ORDERS and o.target is None] if desk.draft is not None else []
    if not offers and not rest:
        return ""
    forms = "".join(f'<form method="post" action="{desk.base}/carte">{draft_fields(desk.view, desk.draft, "ajouter")}'
                    f'{hidden("action", c.action.value)}{hidden("sujet", c.subject)}{hidden("retour", "joueurs")}'
                    f'<button>{escape(ACTIONS[c.action])}</button> <small>{escape(CATALOGUE[c.action].historical)}, pour ce tour '
                    'seulement.</small></form>' for c in offers if not rest)
    return _fold("Ordres généraux", f'{"".join(order_row(desk, o, "joueurs") for o in rest)}{forms}', opened=bool(rest))


def _prepared(desk, name: str) -> list:
    """Mes ordres du brouillon qui visent ce joueur."""
    kinds = DIRECTIONAL_DECLARATIONS | {Action.GIFT_FLEET, Action.GIFT_WORLD, Action.DECLARE_JIHAD}
    return [o for o in desk.draft.orders if o.target == name and o.action in kinds] if desk.draft is not None else []


def _sharing(desk, name: str) -> str:
    """Qui voit la carte de qui, entre ce joueur et moi."""
    form = share_form(desk, name, "joueurs")
    return "" if not form else (f'<h3>Partage de carte</h3><p>{"Ce joueur voit votre carte." if name in desk.shared_with else "Ce joueur ne voit pas votre carte."}</p>{form}'
                                f'<p class="muted">Montrer sa carte révèle aussi votre monde de départ. <a href="{desk.base}/equipe">Voir la carte d’équipe</a></p>')


def _met(name: str, desk, met: dict[str, int]) -> str:
    return f"Rencontré au tour {met[name]:02d}" if name in met else "Rencontré" if name in desk.view.encounters else "Pas encore rencontré"


def _player_sheet(desk, name: str, tab: str, met: dict[str, int]) -> str:
    known = name in desk.view.encounters
    talk = action_link(f"{desk.base}/messages", f"Écrire à {escape(name)}", "messages", "bouton principal") if desk.may_talk and known else ""
    orders = _prepared(desk, name)
    declared = "".join(order_row(desk, o, "joueurs") for o in orders) + _declarations(desk, name)
    return (f'<div class="titre-fiche"><h2>{escape(name)}</h2>{chip(_met(name, desk, met), "" if known else "attention")}{talk}</div>'
            + tabs("fiche", (("observations", "Observations", rival_body(desk, name)), ("notes", "Mes notes privées", _player_note(desk, name)),
                             ("ordres", "Déclarations et cadeaux" + (f" ({len(orders)})" if orders else ""), declared),
                             ("partage", "Partage de carte", _sharing(desk, name))), tab))


def players_page(desk, code: Optional[str], name: Optional[str] = None, tab: str = "observations") -> str:
    """La liste des joueurs connus et la fiche de l'un d'eux. Sur un téléphone, la liste seule tant qu'aucun n'est choisi (NBL-D494)."""
    known, report = known_players(desk), desk.report
    shown = name or next(iter(sorted(known, key=lambda n: n not in desk.view.encounters)), None)
    levels, met, rows = {t.player: t for t in report.known_military}, first_meetings(desk), ""
    for one in known:
        number = desk.number_of(one)
        facts = ([] if number is None else [f"n° {number}"]) + [_met(one, desk, met)]
        if one in levels:
            facts.append(f"DEF {levels[one].defence}" + ("" if levels[one].attack is None else f", ATT {levels[one].attack}"))
        trust = desk.player_notes.get(one, PlayerNote()).trust
        facts += [TRUST[trust].lower()] if one in desk.player_notes and trust != PlayerNote().trust else []
        facts += [plural(len(_prepared(desk, one)), "ordre") + " au brouillon"] if _prepared(desk, one) else []
        rows += (f'<li><a href="{url(f"{desk.base}/joueurs", joueur=one)}"{" aria-current=\"page\"" if one == shown else ""}><span class="signe-joueur {"ami" if trust in ("allie", "fiable") else ""}" aria-hidden="true"></span><strong>{escape(one)}</strong>'
                 f'<small>{escape(" · ".join(facts))}</small></a></li>')
    people = f'<h2 class="surtitre">Noms connus</h2><ul class="liste-choix">{rows}</ul>' if rows else (
        "<p>Vous ne connaissez encore personne. Les joueurs apparaissent ici dès que votre rapport cite leur nom.</p>")
    if desk.cruel:
        people += "<p>Partie CRUEL : tous sont Empereurs.</p>"
    if not desk.diplomacy:
        people += ("<p>Partie sans diplomatie : ni message, ni accord, ni cadeau entre joueurs."
                   f"{' Vous pouvez écrire à l’arbitre.' if desk.may_write_referee else ''}</p>")
    elif desk.view.encounters and desk.archive is None:
        people += '<p class="muted apart">Une rencontre publiée permet d’écrire à ce joueur et de lui montrer votre carte.</p>'
    sheet = "" if shown is None else (f'<section class="detail-joueur"><p class="vers-liste"><a class="lien" href="{desk.base}/joueurs">{icon("retour")}Tous les joueurs</a></p>'
                                      f'{_player_sheet(desk, shown, tab, met)}</section>')
    return _screen(desk, "joueurs", "Joueurs", (
        f'<div class="deux{" choisi" if name else ""}"><section class="liste">{people}{_general_orders(desk)}</section>{sheet}</div>'), code,
        actions="" if not desk.diplomacy else action_link(f"{desk.base}/equipe", "Carte d’équipe", "carte", "bouton"))


# ------------------------------------------------------------------------------------------------- messages


def _referee_letters(desk) -> str:
    """Les messages de l'arbitre, et la réponse (NBL-D500)."""
    return (f'<section><h2>Messages de l’arbitre</h2>{referee_thread(desk.referee)}'
            f'<form method="post" action="{desk.base}/messages/arbitre">{hidden("jeton", desk.ticket("arbitre"))}'
            f'<label>{"Votre réponse" if desk.referee else "Votre message"} <textarea name="message" rows="4" maxlength="{MAX_TEXT}" required></textarea></label>'
            f'<button class="principal">{icon("envoyer")}{"Répondre" if desk.referee else "Écrire"} à l’arbitre</button></form><p class="muted">L’arbitre est un administrateur du site qui ne joue pas cette partie. Les autres joueurs ne voient pas cette conversation.</p></section>')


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
                       f'{initial(_room_label(item, player))}<strong>{_room_label(item, player)}{unread(desk.unread.get(item.id, 0))}</strong>'
                       f'<small>{"Conversation privée" if len(item.participants) == 2 else f"Groupe de {len(item.participants)}"}</small></a></li>' for item in rooms)
        received = "".join(f'<li><p class="muted">Reçu le {_time(m.at)}</p><p class="diplomacy-message">{escape(m.text)}</p></li>'
                           for m in desk.anonymous)
        options = "".join(f'<option value="{escape(peer)}">{escape(peer)}</option>' for peer in peers)
        form = "" if not peers else (
            f'<form method="post" action="{desk.base}/messages/anonyme">{hidden("jeton", desk.ticket("anonyme"))}'
            f'<label>Destinataire <select name="destinataire">{options}</select></label>'
            '<label>Message anonyme <textarea name="message" rows="3" maxlength="2000" required></textarea></label>'
            f'<button class="principal">{icon("envoyer")}Envoyer sans mon nom</button></form><p class="muted">Le destinataire ne voit pas qui écrit et ne peut pas '
            'répondre, mais peut deviner s’il connaît peu de joueurs. L’auteur reste connu du serveur, pour l’arbitre en cas d’abus. Dix messages par jour au plus.</p>')
        fresh = (f'<details class="nouvelle"{"" if rooms else " open"}><summary class="bouton">{icon("plus")}Nouvelle conversation</summary>{_start(route, peers, create_ticket)}</details>')
        talks = (f'<div class="deux{" choisi" if room is not None else ""}"><section class="liste">{fresh}'
                 f'{f"<ul class=\"liste-choix\">{rows}</ul>" if rows else "<p>Aucune conversation.</p>"}<p class="muted apart prive">{icon("cadenas")}Seuls les joueurs rencontrés peuvent recevoir vos messages.</p></section>'
                 f'<div class="detail-joueur"><p class="vers-liste"><a class="lien" href="{route}">{icon("retour")}Toutes les conversations</a></p>{_conversation(room, route, player, reply_ticket, f"{desk.base}/joueurs")}</div></div>')
        anonymous = (f'<section><h2>Messages anonymes</h2>{f"<ul class=\"anonymes\">{received}</ul>" if received else "<p>Aucun message reçu.</p>"}{form}</section>')
        count = lambda items: f" ({len(items)})" if items else ""
        return _screen(desk, "messages", "Messages", '<div class="diplomacy">' + tabs("courrier", (
            ("arbitre", "Arbitre", _referee_letters(desk) if desk.referee else "", desk.unread.get("arbitre", 0)),
            ("conversations", "Conversations" + count(rooms), talks, sum(desk.unread.get(room.id, 0) for room in rooms)),
            ("fiches", "Fiches reçues" + count(desk.sheets), received_list(desk), desk.unread.get("fiches", 0)),
            ("anonymes", "Messages anonymes" + count(desk.anonymous), anonymous, desk.unread.get("anonymes", 0))), opened) + "</div>", code)
    return render


# ----------------------------------------------------------------------------------------------- simulateur

SIDES = (("vc", "Combat · VC", 0, 99999), ("vt", "Transport · VT", 0, 99999), ("cargo", "Cargaison", 0, 999999), ("att", "Attaque · ATT", 1, 14),
         ("def", "Défense · DEF", 1, 12), ("car", "Capacité · CAR", 1, 99))
CASES = {"echange": "Les deux flottes tirent", "a": "Seule A tire", "fuite": "A tire, B s’en va",
         "embuscade": "A embusque B au passage"}


def simulate(values: dict[str, int], case: str):
    """Forces avant et après, par le calcul même de la résolution (R02 § VII.1)."""
    a, b = (NavalForce(values[f"{s}_vc"], values[f"{s}_vt"], values[f"{s}_cargo"], _ATTACK[values[f"{s}_att"]],
                       _DEFENCE[values[f"{s}_def"]], values[f"{s}_car"]) for s in "ab")
    if case == "embuscade":
        after, _ = resolve_ambush_attack(a, b)
        return (a, a), (b, after)  # Celui qui passe ne riposte pas.
    duel = resolve_exchange(a, b, b_fires=case == "echange", b_flees=case == "fuite")
    return (a, duel.a), (b, duel.b)


def simulator_page(desk, values: dict[str, int], case: str, asked: bool, faith: dict[str, int], faith_asked: bool, converting: bool = False) -> str:
    def side(key, title):
        fields = "".join(f'<label>{label} <input type="number" name="{key}_{name}" min="{low}" max="{high}" '
                         f'value="{values[f"{key}_{name}"]}" required></label>' for name, label, low, high in SIDES)
        return f'<section class="camp-{key}"><h2>{icon("flotte")}{title}</h2><div class="champs trois">{fields}</div></section>'
    cases = "".join(f'<option value="{key}"{" selected" if key == case else ""}>{text}</option>' for key, text in CASES.items())
    result = ""
    if asked:
        try:
            rows = ""
            for name, (before, after) in zip("AB", simulate(values, case)):
                rows += f'<tr><th scope="row">Flotte {name}</th>' + "".join(
                    f"<td>{getattr(before, f)} → <strong>{getattr(after, f)}</strong></td>" for f in ("vc", "vt", "cargo")) + "</tr>"
            result = ('<section aria-live="polite"><h2>Résultat</h2><div class="tableau"><table><thead><tr><th></th><th scope="col">VC</th>'
                      f'<th scope="col">VT</th><th scope="col">Cargaison</th></tr></thead><tbody>{rows}</tbody></table></div></section>')
        except ValueError:
            result = '<p class="avis blocking">La cargaison dépasse la place de la flotte : 1 par VC, CAR par VT.</p>'
    if (faith_asked or converting) and not desk.cruel:
        return _screen(desk, "simulateur", "Chances de conversion", conversion_section(desk.base, faith, faith_asked), above=_tools(desk, "conversion"),
                       lead="Choisissez le monde et les Fois en présence. Rien ne sera enregistré ni envoyé.")
    return _screen(desk, "simulateur", "Simulateur de combat", (
        f'<form method="get" class="simulateur" action="{desk.base}/simulateur"><div class="deux moitie">{side("a", "Flotte A")}{side("b", "Flotte B")}</div>'
        f'<div class="lancer"><label>Situation <select name="cas">{cases}</select></label><button class="principal">{icon("recherche")}Calculer</button>'
        f'<p class="muted">Pour les VI et les VP d’un monde, utilisez le champ VC.<br><a class="lien" href="{desk.base}/aide">Consulter le lexique</a></p></div></form>{result}'),
        above=_tools(desk, "combat"), lead="Choisissez les forces à comparer. Rien ne sera enregistré ni envoyé.")


# ------------------------------------------------------------------------------------------------- fichiers


_KINDS = {"nbt": "Tour personnel", "nba": "Archive de partie", "txt": "Compte rendu"}


def files_page(desk, files, code: Optional[str]) -> str:
    rows = "".join(
        f'<li>{icon("dossier")}<div><strong>{escape(f.name)}</strong><small>{_KINDS.get(f.kind, f.kind.upper())} · chargé le {_time(f.at)}</small></div>'
        f'<a class="lien" href="{url(f"{desk.base}/fichiers/voir", id=f.id)}">Consulter</a><form method="post" action="{desk.base}/fichiers/retirer">'
        f'{hidden("jeton", desk.ticket("fichier"))}{hidden("id", f.id)}<button class="effacer">Supprimer</button></form></li>' for f in files)
    return _screen(desk, "fichiers", "Fichiers Nebutil", (
        f'<div class="deux large"><section><h2>Mes fichiers</h2>{f"<ul class=\"fichiers\">{rows}</ul>" if rows else "<p class=\"muted\">Aucun fichier chargé.</p>"}</section>'
        f'<section><h2>Charger un fichier</h2><p class="muted">NBT (votre tour), NBA (archive d’une partie) ou TXT (compte rendu) · 1 Mo au plus</p>'
        f'<form method="post" enctype="multipart/form-data" class="gros-boutons" action="{desk.base}/fichiers">{hidden("jeton", desk.ticket("fichier"))}'
        '<label>Fichier de l’ancien Nebula <input type="file" name="fichier" accept=".nbt,.nba,.txt" required></label><button class="principal">Charger</button></form>'
        f'<p>{chip("Fichier importé · Lecture seule", "cruel", "cadenas")}</p><p class="muted">Les adresses de courriel sont retirées avant l’enregistrement, ainsi que les noms réels '
        'et les mots de passe d’un NBT ou d’un NBA.</p></section></div>'), code, above=_tools(desk, "fichiers"), lead="Ces fichiers restent privés et ne changent rien à votre partie.")


def text_page(desk, stored) -> str:
    return _screen(desk, "fichiers", stored.name, f'<pre class="texte">{escape(stored.content)}</pre>',
                   back=action_link(f"{desk.base}/fichiers", "Tous mes fichiers", "retour"))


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
    body = (f'<body class="jeu">{header(desk, "fichiers")}<main class="plateau">{map_section(scene, link, map_tools(past=bool(scene.past), rings=False))}{SHEET}'
            f'<aside id="panneau" class="simple" aria-label="Détails"><p class="revenir">{action_link(f"{desk.base}/fichiers", "Tous mes fichiers", "retour")}</p>'
            f'{banner("archive", f"{escape(view.game)}, tour {view.turn:02d}", f"Fichier importé, {whole}. Lecture seule.")}{detail}<details class="bloc"><summary>{plural(len(turn.players), "joueur")}</summary><ul>{people}</ul></details>'
            f'{f"<details class=\"bloc\"><summary>{plural(len(turn.treasures), "trésor")}</summary><ul>{treasures}</ul></details>" if treasures else ""}'
            '</aside></main></body>')
    return page(stored.name, body)
