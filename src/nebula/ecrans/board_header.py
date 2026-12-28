"""Le haut de tous les écrans d’une partie : écrans, tour lu, échéance et bouton d’envoi."""

from html import escape

from nebula.regles.orders import CRUEL_TURNS
from .board_icons import icon
from .deposit_html import _time
from .meva_form import meva_overflows
from .page_frame import plural, sign_out, top_bar, unread


def sending(desk) -> tuple[str, str]:
    """Couleur et mots du bouton d'envoi (NBL-D415) : rouge, rien d'envoyé ; orange, à compléter ou à corriger ; vert,
    tout semble bon."""
    if desk.sent == "jamais":
        return "rouge", "Rien d’envoyé"
    orders = desk.draft.orders
    errors = [d.orders for d in desk.review.diagnostics if d.severity == "erreur"]
    if errors:  # Un refus d'ensemble ne nomme aucun ordre.
        wrong = len(set().union(*errors))
        return "orange", f"{plural(wrong, 'ordre')} à corriger" if wrong else "Ordres à corriger"
    if desk.legacy and desk.order_text.problems:
        return "orange", f"{plural(len(desk.order_text.problems), 'ligne')} à corriger"
    if desk.sent == "modifie":
        return "orange", "Modifiés depuis l’envoi"
    if not orders:
        return "orange", "Zéro ordre envoyé"
    if desk.exposures or meva_overflows(desk.view, orders):
        return "orange", "Envoyés, à vérifier"
    # Une flotte vide ne peut rien faire d'elle-même : son rappel ne rend pas les ordres incomplets.
    missing = sum(not r.empty for r in desk.reminders)
    if missing:
        return "orange", f"Envoyés, {plural(missing, 'rappel')} à voir"
    return "vert", "Envoi reçu, encore modifiable"


_SCREENS = {  # Adresse : nom et icône de chaque écran.
    "classement": ("Classement", "trophee"), "revoir": ("Revoir", "historique"), "carte": ("Carte", "carte"),
    "bilan": ("Compte rendu", "rapport"),
    "joueurs": ("Joueurs", "population"), "equipe": ("Équipe", "drapeau"), "messages": ("Messages", "messages"),
    "simulation": ("Simuler le tour", "recherche"), "simulateur": ("Simulateur", "tir"),
    "fichiers": ("Fichiers", "charger"), "aide": ("Aide", "aide"),
}


def header(desk, active: str, step=None) -> str:
    """`step(tour)` : adresse du même écran à un autre tour ; sans elle, le rapport affiché est nommé sans flèches."""
    link = lambda path: (f"{desk.base}/{path}", *_SCREENS[path], path == active)
    main = (["classement", "revoir"] if desk.archive is not None else []) + ["carte", "bilan", "joueurs"]
    if desk.may_talk or desk.may_write_referee:
        main.append("messages")
    new = sum(desk.unread.values()) if "messages" in main else 0
    tools = ["simulateur", "fichiers", "aide"]
    if desk.active.open:
        tools.insert(0, "simulation")
    if desk.shared_with or desk.sharers:
        tools.insert(0, "equipe")
    home = desk.base if desk.home is None else desk.home
    back = "" if desk.home is None else (f'<a class="retour" href="{desk.home}/">{icon("retour")}<span>Mes parties'
                                         f'</span></a>')
    role = f" <span>/</span> {escape(desk.role.capitalize())}" if desk.role else ""
    state, send = "", ""
    if desk.archive is not None:
        rank = "ex æquo" if desk.archive.tied else ""
        state = (f'<a href="{desk.base}/classement">Partie terminée · vous êtes {desk.archive.position}'
                 f'{"er" if desk.archive.position == 1 else "e"} {rank} avec {desk.archive.total} points</a>')
    turn, latest = desk.view.turn, desk.view.turn if desk.current else desk.latest
    arrow = lambda to, name, more: (f'<a href="{step(to)}" title="{name}" aria-label="{name}">{icon("suite", more)}</a>'
                                    if step is not None and desk.first <= to <= latest else "")
    report = (f'<span class="rapport-lu">{arrow(turn - 1, "Tour précédent", "avant")}{icon("rapport")}Rapport '
              f'T{turn:02d}{arrow(turn + 1, "Tour suivant", "")}</span>')
    aim = ""
    if desk.archive is None and desk.active.context is not None:
        now = desk.active  # Un tour passé ne dit rien de l'échéance ni de l'envoi du tour en cours (NBL-D491).
        when = f'<span class="echeance">{_time(now.context.deadline)}</span>'
        aim = (f'{icon("aller")}<strong>'
               f'Ordres T{now.context.number:02d}{f" / {CRUEL_TURNS}" if now.cruel else ""}</strong>')
        state = f'<span class="jusque">Clôture </span>{when}' if now.open else "Tour clos, calcul en cours"
        if now.open:
            count = len(now.draft.orders)
            colour, status = sending(now)
            send = (f'<a class="envoyer {colour}" href="{desk.base}/envoi">{icon("envoyer")}<span>Mes ordres · {count}'
                    f'<small>{status}</small></span>{icon("suite", "chevron")}</a>')
    strip = (f'<div class="bandeau">{back}<p class="partie">{escape(desk.view.game)}</p>'
             f'<p class="qui">{escape(desk.view.player)}{role}</p><p class="tour-lu">{report}{aim}</p>'
             f'<p class="etat">{icon("trophee" if desk.archive is not None else "historique")}<span>{state}</span></p>'
             f'</div>')
    playing = turn if desk.archive is not None or desk.active.context is None else desk.active.context.number
    links = [(href, text + unread(new) if path == "messages" else text, *rest) for path in main for href, text,
             *rest in (link(path),)]
    return top_bar(f"{desk.base}/carte", links, alert=bool(new), tools=[link(path) for path in tools],
                   more=sign_out(home), right=send, strip=strip,
                   name=f'<p class="partie-etroite"><strong>{escape(desk.view.game)}</strong><small>'
                        f'{escape(desk.view.player)} <span>/</span>'
                        f' T{playing:02d}</small></p>',
                   leave=f'<p class="qui replie"><strong>{escape(desk.view.player)}</strong>'
                         f'{role} · {escape(desk.view.game)}</p>'
                   + ("" if desk.home is None else f'<a class="rentrer" href="{desk.home}/">'
                                                   f'{icon("retour")}Mes parties</a>') + sign_out(home, " replie"))
