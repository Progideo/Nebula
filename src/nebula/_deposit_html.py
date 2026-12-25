"""Écran privé du dépôt explicite et de son reçu de référence."""

from datetime import datetime
from html import escape
from typing import Optional
from urllib.parse import urlencode

from ._draft_html import _hidden, _message
from ._report_html import shell
from .coloniser import treasure_web_supported
from .drafts import Draft
from .knowledge import Review
from .turns import PlayerTurn, Receipt


def _time(timestamp: datetime) -> str:
    value = timestamp.isoformat()
    display = timestamp.replace(microsecond=0).isoformat().replace("T", " ").removesuffix("+00:00") + " UTC"
    return f'<time datetime="{escape(value)}">{escape(display)}</time>'


def _receipt(receipt: Optional[Receipt]) -> str:
    if receipt is None:
        details = "<p>Aucun reçu pour ce tour. Le brouillon n’a pas encore été envoyé.</p>"
    else:
        details = (
            f'<dl><dt>Tour</dt><dd>{receipt.turn:02d}</dd>'
            f'<dt>Révision</dt><dd>{receipt.revision}</dd>'
            f'<dt>Heure serveur</dt><dd>{_time(receipt.registered_at)}</dd>'
            f'<dt>Nombre d’ordres</dt><dd>{receipt.order_count}</dd></dl>'
            '<p>Ce reçu est la référence.</p><p>Ce reçu confirme un dépôt, pas la réussite des ordres.</p>'
        )
    return '<section id="recu"><h2>Dernier dépôt accepté</h2>' + details + '</section>'


def historical_receipt(number: int, receipt: Optional[Receipt], route: str) -> str:
    base = route.rsplit("/", 1)[0]
    title = f"Reçu du tour {number:02d}"
    return shell(title, (
        '<body><header><strong>Nebula</strong><nav aria-label="Joueur">'
        f'<a href="{base}/rapport">Rapport et carte</a><a href="{route}">Dépôt et reçu courant</a>'
        f'</nav></header><main><h1>{title}</h1>{_receipt(receipt)}</main></body>'
    ))


def render_confirmation(
    turn: PlayerTurn, draft: Draft, route: str, *, reminders: tuple[str, ...],
    token: str,
) -> str:
    base = route.rsplit("/", 1)[0]
    cancel = escape(f"{base}/ordres#fin-des-ordres")
    count = len(draft.orders)
    label = "ordre" if count <= 1 else "ordres"
    checks = "".join(f"<li>{escape(item)}</li>" for item in reminders)
    items = f"<ul>{checks}</ul>" if checks else "<p>Aucun point suspect détecté.</p>"
    fields = (_hidden("rapport", turn.knowledge.turn) + _hidden("tour", turn.number)
              + _hidden("revision", draft.revision) + _hidden("jeton", draft.token)
              + _hidden("confirmation_envoi", token))
    empty = ('' if count else
             '<p><label><input type="checkbox" name="confirmer_vide" value="oui" required>'
             ' Je confirme que je dépose zéro ordre pour ce tour.</label></p>')
    return (
        '<div class="send-overlay"><dialog class="send-dialog" open aria-modal="true" '
        'aria-labelledby="confirmation-titre" aria-describedby="confirmation-detail">'
        '<h2 id="confirmation-titre">Vérifier mes ordres</h2>'
        f'<p id="confirmation-detail">{count} {label} pour le tour {turn.number:02d}. '
        'Aucun nouvel envoi pour l’instant.</p>'
        f'{items}<form method="get" action="{cancel}"><button autofocus>Annuler</button></form>'
        f'<form method="post" action="{escape(route)}">{fields}{empty}'
        '<div class="send-actions"><button>Confirmer l’envoi</button></div></form>'
        '</dialog></div>'
    )


def render_deposit(
    turn: PlayerTurn, draft: Draft, route: str, *, closed: bool,
    notice: str = "", rejected: Optional[Review] = None,
) -> str:
    base = route.rsplit("/", 1)[0]
    orders_href = escape(f"{base}/ordres?{urlencode({'rapport': turn.knowledge.turn})}")
    explanation = f'<p role="alert">{escape(notice)}</p>' if notice else ""
    if rejected is not None and rejected.diagnostics:
        explanation += f'<ul>{"".join(_message(item) for item in rejected.diagnostics)}</ul>'
    if closed:
        form = '<p><strong>Dépôts clos</strong> · Aucun ajout possible, même avant le gel technique.</p>'
    else:
        label = "Voir mon brouillon complet" if treasure_web_supported(turn.profile) else "Vérifier et envoyer mes ordres"
        form = f'<p><a href="{orders_href}#fin-des-ordres">{label}</a></p>'
    h = f"Dépôt du tour {turn.number:02d}"
    count = len(draft.orders)
    label = "ordre" if count <= 1 else "ordres"
    return shell(h, (
        '<body><header><strong>Nebula</strong><nav aria-label="Joueur">'
        f'<a href="{base}/rapport">Rapport et carte</a><a href="{orders_href}">Brouillon</a>'
        f'</nav></header><main><h1>{h}</h1>'
        f'<p>Échéance stricte · {_time(turn.deadline)}. Un dépôt doit être enregistré avant cette heure.</p>'
        f'<div class="draft-columns">{_receipt(turn.receipt)}'
        '<section><h2>Déposer le brouillon</h2>'
        f'<p>Rapport {turn.knowledge.turn:02d} · brouillon révision {draft.revision} · {count} {label}</p>'
        f'{explanation}{form}</section></div></main></body>'
    ))
