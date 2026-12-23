"""Suivi arbitre avec l'accord affiché dans l'étape Résolution."""

from html import escape
from typing import Optional

from ._deposit_html import _time
from ._draft_html import _hidden
from ._report_html import shell
from .refereeing import RefereeTurn
from .turns import Mode, Role


def _resolution_status(view: RefereeTurn) -> str:
    if view.published:
        return "Résolution terminée"
    if view.resolved:
        return "Résolu, non publié"
    if view.approval is not None:
        return "Accord enregistré · résultat en attente"
    if view.reference is None:
        return "En attente du gel"
    if view.role is Role.REFEREE:
        return "En attente de l’accord de l’arbitre"
    return "En attente de l’accord de l’administrateur de garde ONR"


def _milestones(view: RefereeTurn, cutoff: bool, status: str) -> str:
    published = (f"Rapport {view.number:02d} publié" if view.published
                 else f"Rapport {view.number - 1:02d} visible")
    deposits = "Dépôts clos" if cutoff else "Dépôts ouverts"
    frozen = f"Scellé le {_time(view.closed_at)}" if view.closed_at is not None else "Gel en attente"
    items = [("Dépôts", deposits), ("Gel", frozen), ("Résolution", status), ("Publication", published)]
    rendered = "".join(f"<li><strong>{label}</strong><br>{detail}</li>" for label, detail in items)
    return f'<ol class="milestones" aria-label="Étapes du tour">{rendered}</ol>'


def _deposits(view: RefereeTurn) -> str:
    rows = []
    for entry in view.deposits:
        receipt = entry.receipt
        if receipt is None:
            details, status = "Aucun dépôt", "ONR" if entry.onr else "Pas encore de dépôt"
        else:
            count = receipt.order_count
            label = "ordre" if count <= 1 else "ordres"
            details = f"Rév. {receipt.revision:02d} · {count} {label} · {_time(receipt.registered_at)}"
            status = "Vide explicite" if not count else "Accepté"
        rows.append(f'<tr><th scope="row">{escape(entry.pseudonym)}</th><td>{details}</td><td>{status}</td></tr>')
    return (
        '<section aria-labelledby="suivi-depots"><h2 id="suivi-depots">Dépôts · lecture seule</h2>'
        '<div class="referee-table"><table><thead><tr><th scope="col">Joueur</th>'
        '<th scope="col">Dernier dépôt à temps</th><th scope="col">Statut</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
        '<p class="muted">Les ordres ne peuvent pas être consultés ni modifiés ici.</p></section>'
    )


def _resolution(view: RefereeTurn, status: str, route: str, ticket: Optional[str]) -> str:
    details = ""
    reference = view.reference
    if reference is not None:
        details += (
            '<dl><dt>Partie</dt><dd>' + escape(reference.game) + '</dd>'
            f'<dt>Tour</dt><dd>{reference.turn:02d}</dd>'
            f'<dt>Instantané</dt><dd>{escape(reference.snapshot_revision)}</dd>'
            f'<dt>Empreinte du gel</dt><dd><code>{escape(reference.digest)}</code></dd></dl>'
        )
    if view.approval is not None:
        role = "Arbitre désigné" if view.role is Role.REFEREE else "Administrateur habilité"
        details += (
            f'<h3>Accord enregistré</h3><p>{role} · {_time(view.approval.recorded_at)}</p>'
            f'<p><strong>Motif</strong> · {escape(view.approval.reason)}</p>'
        )
    elif ticket is not None and reference is not None:
        fields = "".join(_hidden(key, value) for key, value in (
            ("partie", reference.game), ("tour", reference.turn),
            ("instantane", reference.snapshot_revision), ("empreinte", reference.digest), ("jeton", ticket),
        ))
        details += (
            f'<form method="post" action="{route}">{fields}'
            '<label for="motif">Motif de la décision · journal privé</label>'
            '<textarea id="motif" name="motif" rows="3" maxlength="500" required></textarea>'
            '<button>Autoriser la résolution</button></form>'
            '<p class="muted">Sans accord, le lot reste gelé et aucun calcul ne démarre.</p>'
        )
    return (
        '<section id="resolution"><h2>Résolution du lot</h2>'
        f'<p>{status}</p>{details}{_unforeseen(view)}'
        '<p class="muted">L’accord est distinct du calcul et de la publication.</p></section>'
    )


def _unforeseen(view: RefereeTurn) -> str:
    if not view.unforeseen:
        return ""
    rows = "".join(f"<li><code>{escape(code)}</code> · {count} ordre{'s' if count > 1 else ''} sans effet</li>"
                   for code, count in view.unforeseen)
    return f"<h3>Cas non prévus par les règles codées</h3><ul>{rows}</ul>"


def referee_html(view: RefereeTurn, *, route: str, ticket: Optional[str], cutoff: bool) -> str:
    title = f"Suivi du tour {view.number:02d}"
    status = _resolution_status(view)
    mode = "Mode arbitré" if view.mode is Mode.REFEREED else "Mode automatique avec garde ONR"
    role = "Arbitre désigné" if view.role is Role.REFEREE else "Administrateur habilité"
    return shell(title, (
        f'<body><header><strong>Nebula</strong><span>{role} · Privé</span></header>'
        f'<main><h1>{title}</h1><p>{mode} · Échéance {_time(view.deadline)}</p>'
        f'{_milestones(view, cutoff, status)}<div class="draft-columns">'
        f'{_deposits(view)}{_resolution(view, status, route, ticket)}</div></main></body>'
    ))
