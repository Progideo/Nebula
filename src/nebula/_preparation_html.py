"""Écran de préparation, réservé aux projections autorisées par le service."""

from html import escape

from ._report_html import shell
from .galaxy import MIN_HOME_JUMPS
from .turns import Mode, Role


_MODES = {Mode.REFEREED: "Arbitré", Mode.AUTOMATED: "Automatisé",
          Mode.AUTOMATED_ONR: "Automatisé · Validation administrateur si ONR"}
_PROBLEMS = {"departs_trop_proches": "Deux départs sont à moins de six sauts ordinaires.",
             "mondes_jouables_isoles": "Un trou noir est la seule liaison vers un groupe de mondes ordinaires.",
             "galaxie_non_connexe": "La galaxie comporte plusieurs groupes séparés.",
             "degre_invalide": "Un monde a moins d’une ou plus de huit liaisons."}


def _number(name, label, initial, *, maximum=None):
    limit = "" if maximum is None else f' max="{maximum}"'
    return f'<label>{label}<input type="number" name="{name}" value="{initial}" min="0"{limit} required></label>'


def _select(name, label, choices):
    return f'<label>{label}<select name="{name}" required><option value="">Choisir</option>' + ''.join(
        f'<option value="{escape(str(value), quote=True)}">{escape(text)}</option>' for value, text in choices
    ) + '</select></label>'


def _resources(view):
    def row(name, resources):
        return (f'<tr><th scope="row">{name}</th><td>{resources.population}/{resources.capacity}</td>'
                f'<td>{resources.industries}</td><td>{resources.mp}</td><td>{resources.mining}</td>'
                f'<td>{resources.vi}/{resources.vp}</td></tr>')

    return ('<details><summary>Voir les ressources de départ</summary><div class="referee-table">'
            '<table><thead><tr><th>Type</th><th>Population/plafond</th><th>Industries</th><th>MP</th>'
            '<th>Capacité minière</th><th>VI/VP</th></tr></thead><tbody>'
            f'{row("Départ", view.home_resources)}{row("Monde ordinaire", view.other_resources)}'
            '</tbody></table></div></details>')


def _crowns(view):
    if not view.crowns:
        return ""
    rows = "".join(f'<tr><th scope="row">{escape(name)} · C{value.jumps}</th>'
                   f'<td>{value.worlds}</td><td>{value.industries}</td><td>{value.mining_capacity}</td></tr>'
                   for name, sequence in view.crowns for value in sequence)
    return ('<details><summary>Comparer les couronnes C1 à C4</summary><p>Sans téléportation.</p>'
            '<div class="referee-table"><table><thead><tr><th>Départ et distance</th><th>Mondes</th>'
            f'<th>Industries</th><th>Capacité minière</th></tr></thead><tbody>{rows}</tbody></table></div></details>')


def preparation_html(view, route, ticket, error=None):
    def form(operation, foreground, content=""):
        fields = {"operation": operation, "revision": str(view.revision), "jeton": ticket(operation)}
        if operation in {"valider", "geler"}:
            fields["inscriptions"] = view.enrollment_ref
        hidden = ''.join(f'<input type="hidden" name="{key}" value="{escape(value, quote=True)}">'
                         for key, value in fields.items())
        return (f'<form method="post" class="order-form" action="{escape(route, quote=True)}">'
                f'{hidden}{content}<button type="submit">{foreground}</button></form>')

    draft = view.draft
    map_status = "Aucune carte générée"
    controls = "Contrôles non effectués sur cette version de la carte."
    if draft is not None:
        spec = draft.spec
        map_status = (f'{spec.width} × {spec.height} · graine {draft.seed} · '
                      f'{spec.worlds} mondes, {spec.black_holes} trous noirs · {len(draft.starts)} départs')
    if view.checked:
        controls = f'Carte vérifiée · départs séparés d’au moins {MIN_HOME_JUMPS} sauts, sans téléportation.'
    elif view.problem:
        controls = _PROBLEMS.get(view.problem, "La carte ne passe pas les contrôles. Vérifiez ses départs et liaisons.")
    if view.final_turn is not None:
        controls += f' Dernier tour calculé · {view.final_turn}.'
    elif view.validated:
        controls += ' Les affectations ont été validées pour ces inscriptions.'

    assignments = ""
    if view.selections:
        rows = []
        for preference, choices in zip(view.selections, view.choices):
            choice = choices[preference.preference - 1]
            rows.append(f'<li>{escape(choice.pseudonym)} · préférence {preference.preference} · '
                        f'départ {escape(preference.world)}</li>')
        assignments = '<h3>Affectations validées</h3><ol>' + ''.join(rows) + '</ol>'

    work = ""
    if not view.sealed and view.role is Role.ADMINISTRATOR:
        spec = draft.spec if draft else None
        generate = ''.join((_number("largeur", "Largeur", spec.width if spec else 18),
                            _number("hauteur", "Hauteur", spec.height if spec else 12),
                            _number("mondes", "Mondes", spec.worlds if spec else 74, maximum=512),
                            _number("departs", "Départs", spec.players if spec else max(1, min(view.registered, 24)), maximum=24),
                            _number("trous", "Trous noirs", spec.black_holes if spec else 5),
                            _number("densite", "Liaisons supplémentaires (%)", spec.density if spec else 20, maximum=100),
                            _number("graine", "Graine", draft.seed if draft else 1229)))
        work = form("generer", "Recréer la carte" if draft else "Générer la carte", generate)
        if draft is not None:
            worlds = tuple((world.id, world.id) for world in draft.worlds)
            retouch = (_select("premier", "Premier monde", worlds) + _select("second", "Second monde", worlds)
                       + _select("liaison", "Action sur la liaison", (("ajouter", "Ajouter"), ("retirer", "Retirer"))))
            work += form("retoucher", "Retoucher la liaison", retouch) + form("verifier", "Vérifier la carte")
    elif not view.sealed and view.role is Role.REFEREE and view.checked:
        if view.registered != len(draft.starts):
            work = '<p>Le nombre d’inscriptions enregistrées doit correspondre au nombre de départs.</p>'
        else:
            starts = tuple((world, f"Monde {world}") for world in draft.starts)
            picks = []
            for i, choices in enumerate(view.choices, 1):
                options = tuple((rank, f"{rank} · {choice.role.capitalize()} · {choice.pseudonym} · {choice.final_turn} tours")
                                for rank, choice in enumerate(choices, 1))
                picks.append(f'<fieldset><legend>Inscription {i}</legend>'
                             f'{_select(f"choix{i}", "Préférence", options)}{_select(f"depart{i}", "Départ", starts)}'
                             '</fieldset>')
            work = form("valider", "Valider les affectations", ''.join(picks))
            if view.validated:
                work += form("geler", "Geler la configuration")

    listing = ""
    if draft is not None:
        rows = ''.join(f'<tr><th scope="row">{escape(w.id)}</th>'
                       f'<td>{"Trou noir" if w.black_hole else "Départ" if w.id in draft.starts else "Ordinaire"}</td>'
                       f'<td>{escape(", ".join(w.links))}</td></tr>' for w in draft.worlds)
        listing = ('<details><summary>Voir les mondes et les liaisons</summary><div class="referee-table">'
                   '<table><thead><tr><th>Monde</th><th>Type</th><th>Liaisons</th></tr></thead>'
                   f'<tbody>{rows}</tbody></table></div></details>')
    alert = f'<p class="blocking" role="alert">{escape(error)}</p>' if error else ""
    status = "Configuration gelée" if view.sealed else "Brouillon de configuration"
    return shell("Préparation", '<header><strong>Nebula</strong><span>Parcours de partie</span></header>'
                 '<main class="enrollment"><section><h1>Préparer la partie</h1>'
                 f'<p>{status}</p><p>Règles {escape(view.rules)} · {_MODES[view.mode]} · La Chose désactivée</p>'
                 f'<p>{map_status} · {view.registered} inscriptions enregistrées</p>{alert}'
                 f'<h2>Contrôles de carte</h2><p>{controls}</p>{listing}{_resources(view)}{_crowns(view)}'
                 f'{assignments}{work}</section>'
                 '<aside><h2>Geler ne lance pas la partie</h2>'
                 '<p>Aucun rapport n’est publié depuis cet écran.</p></aside></main>')
