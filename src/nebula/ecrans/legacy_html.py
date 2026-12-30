"""L'onglet « Ordres » en mode Legacy : une zone de texte, ses lignes à corriger, l'aide-mémoire (NBL-D505)."""

from html import escape

from nebula.partie.order_families import DRAFT_ACTIONS
from nebula.partie.order_text import codes
from nebula.regles.orders import Action, action_supported
from .board_icons import icon
from .draft_html import diagnostic_item
from .legacy_orders import MAX_TEXT, MODE, lines_of
from .order_labels import ACTIONS
from .page_frame import banner, hidden, plural

_FORM = "texte-des-ordres"
_IMPORT = "fichier-d-ordres"
_SHOWN = 100  # Lignes écartées montrées, au plus.
ORDER_NAMES = {**ACTIONS, Action.ROUTE: "Suivre un trajet"}


def mode_switch(desk) -> str:
    """Les deux façons d'écrire ses ordres. En mode Legacy, le texte est enregistré avant d'en changer."""
    if not desk.open:
        return ""
    if desk.legacy:
        forms = f'<button form="{_FORM}" name="suite" value="formulaires">Formulaires</button>'
        text = '<strong aria-current="true">Legacy (texte)</strong>'
    else:
        forms = '<strong aria-current="true">Formulaires</strong>'
        text = (f'<form method="post" action="{desk.base}/carte/mode">{hidden("jeton", desk.ticket("mode"))}'
                f'{hidden("mode", MODE)}<button title="Écrire ses ordres dans un seul texte, comme dans Nebutil">'
                'Legacy (texte)</button></form>')
    return f'<div class="modes" role="group" aria-label="Mode de saisie"><span>Saisie</span>{forms}{text}</div>'


def legacy_panel(desk, world, reminders: str) -> str:
    """`world` : le monde choisi sur la carte ; le script y mène dans le texte."""
    read, draft = desk.order_text, desk.draft
    fields = hidden("rapport", desk.view.turn) + hidden("revision", draft.revision) + hidden("jeton", draft.token)
    return (f'<form method="post" id="{_FORM}" class="legacy" action="{desk.base}/carte/texte">'
            f'{fields}{_commands(desk, read)}{_area(desk, read, world)}{_onward(desk)}</form>'
            f'{_left_lines(read)}{_remarks(desk, read)}'
            f'<form method="post" id="{_IMPORT}" action="{desk.base}/carte/importer" enctype="multipart/form-data">'
            f'{fields}</form>'
            f'{_fold("Aide-mémoire des ordres", cheat_sheet(desk))}{_fold("À vérifier", reminders)}')


def _fold(title: str, body: str, *, opened: bool = False) -> str:
    return (f'<details class="pli"{" open" if opened else ""}><summary>{title}{icon("chevron", "chevron")}</summary>'
            f'{body}</details>')


def _area(desk, read, world) -> str:
    """Un navigateur retire le premier retour à la ligne d'une zone de texte : on en met un de trop."""
    state = ("" if desk.open else " readonly") + (" data-refuse" if desk.typed is not None else "")
    return (f'<textarea id="texte" name="texte" rows="24" maxlength="{MAX_TEXT}" wrap="off" spellcheck="false" '
            f'autocomplete="off" autocapitalize="off" aria-label="Texte des ordres" data-monde="{escape(world or "")}"'
            f'{state}>\n{escape(read.text)}</textarea>')


def _commands(desk, read) -> str:
    export = f'<button class="action" formaction="{desk.base}/carte/exporter">{icon("rapport")}Exporter</button>'
    if not desk.open:
        return f'<div class="commandes">{export}</div>'
    count = len(read.problems)
    wrong = f'<a class="condition" href="#lignes-a-corriger">{plural(count, "ligne")} à corriger</a>' if count else ""
    return (f'<div class="commandes"><button class="action">{icon("coche")}Enregistrer</button>{export}'
            f'{_import_choice()}'
            '<small class="muted avec-script" id="texte-modifie" role="status" hidden>Enregistré</small>'
            f'{wrong}</div>')


def _onward(desk) -> str:
    if not desk.open:
        return ""
    return ('<div class="gros-boutons">'
            f'<button class="action" name="suite" value="simulation">{icon("recherche")}'
            'Enregistrer et simuler le tour</button>'
            f'<button class="principal" name="suite" value="envoi">{icon("envoyer")}Enregistrer et relire pour envoyer'
            '</button></div>')


def _import_choice() -> str:
    """À côté d'« Exporter ». Un formulaire n'en contient pas un autre : `form` rattache ces champs au leur."""
    return (f'<details class="importer"><summary class="bouton">{icon("charger")}Importer</summary>'
            '<p class="muted">Un fichier texte, de Nebutil ou exporté d’ici. Il remplace tout le texte et tous vos '
            f'ordres préparés.</p><label>Fichier <input form="{_IMPORT}" type="file" name="fichier" '
            f'accept=".txt,text/plain" required></label><button class="action" form="{_IMPORT}">{icon("coche")}'
            'Importer ce fichier</button></details>')


def _line_link(number: int) -> str:
    return f'<a href="#texte" data-ligne="{number}">Ligne {number}</a>'


def _left_lines(read) -> str:
    """Les lignes écartées, qui ne partiront pas avec l'envoi, et pourquoi."""
    if not read.problems:
        return ""
    rows = "".join(f'<li>{_line_link(line.number)} · <code>{escape(line.text[:80])}</code><br>'
                   f'{escape(line.problem)}</li>' for line in read.problems[:_SHOWN])
    if len(read.problems) > _SHOWN:
        rows += f"<li>… et {len(read.problems) - _SHOWN} autres.</li>"
    if len(read.problems) == 1:
        title, advice = "1 ligne n’est pas dans vos ordres", "Corrigez-la, ou mettez-la en commentaire."
    else:
        title = f"{len(read.problems)} lignes ne sont pas dans vos ordres"
        advice = "Corrigez-les, ou mettez-les en commentaire."
    return f'<div id="lignes-a-corriger">{banner("condition", title, advice)}<ul class="lignes">{rows}</ul></div>'


def left_out(desk) -> str:
    """Au moment d'envoyer : les lignes du texte que l'envoi n'emportera pas."""
    count = len(desk.order_text.problems) if desk.legacy and desk.open else 0
    if not count:
        return ""
    title = "1 ligne de votre texte ne partira pas"
    if count > 1:
        title = f"{count} lignes de votre texte ne partiront pas"
    return banner("condition", title, f'<a href="{desk.link(voir="ordres")}">Voir pourquoi et corriger</a>')


def _remarks(desk, read) -> str:
    """Les remarques du contrôle sur les ordres compris, chacune avec sa ligne."""
    head = (f'<p class="muted">{plural(len(read.orders), "ordre")} dans ce texte. Les lignes en « ? » et les ordres '
            'incomplets ne comptent pas.</p>')
    found, lines = desk.review.diagnostics, lines_of(desk, read)
    if not found:
        return head
    rows = "".join(f'<li>{" · ".join(_line_link(lines[ident]) for ident in d.orders if ident in lines)}'
                   f'<ul>{diagnostic_item(d)}</ul></li>' for d in sorted(found, key=lambda d: d.severity != "erreur"))
    return head + _fold(f"Remarques sur vos ordres ({len(found)})", f'<ul class="lignes">{rows}</ul>',
                        opened=any(d.severity == "erreur" for d in found))


def cheat_sheet(desk) -> str:
    rows = "".join(f"<dt><code>{escape(code)}</code></dt><dd>{escape(ORDER_NAMES[action])}</dd>"
                   for action, code in codes() if action in DRAFT_ACTIONS and action_supported(desk.profile, action))
    return ('<p class="muted">Un ordre par ligne. Majuscules, espaces et soulignés ne comptent pas ; <code>;</code> et '
            '<code>#</code> ouvrent un commentaire. <code>(x)</code> : nombre facultatif. <code>j</code> : le '
            'numéro du joueur, ou son pseudonyme. <code>M_m C x E y</code> : <code>y</code> est CM, P, CAR, M, F, '
            'I, V, T ou IA. <code>F_12 -&gt; 34</code> cherche un trajet à l’enregistrement ; <code>Md</code> : '
            'votre monde de départ. Si deux lignes se contredisent, la première compte ; pour une posture ou '
            'une déclaration, c’est la dernière. Deux chargements d’une même flotte s’additionnent.</p>'
            f'<dl class="codes">{rows}</dl>')
