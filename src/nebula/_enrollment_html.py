"""Écran joueur des trois préférences d'inscription."""

from html import escape

from ._report_html import shell
from .enrollment import PSEUDONYM_LIMIT, EnrollmentView
from .start_setup import CLASSIC_ROLES
from .turns import Mode


_MODES = {
    Mode.REFEREED: "Mode arbitré",
    Mode.AUTOMATED: "Mode automatisé",
    Mode.AUTOMATED_ONR: "Mode automatisé avec validation ONR",
}
_ERRORS = {
    "invalid": "Vérifiez la classe, le pseudonyme et la durée de chacune des trois préférences.",
    "conflict": "Vos préférences n’ont pas été modifiées. Vérifiez le dernier enregistrement.",
}


def _preference(rank, choice, low, high):
    name = "" if choice is None else escape(choice.pseudonym, quote=True)
    duration = "" if choice is None else str(choice.final_turn)
    role = "" if choice is None else choice.role
    options = ''.join(f'<option value="{key}"{" selected" if key == role else ""}>{key.capitalize()}</option>'
                      for key in sorted(CLASSIC_ROLES))
    return (
        f'<fieldset><legend>Préférence {rank}</legend>'
        f'<label>Classe <select required name="classe{rank}">'
        f'<option value="">Choisir</option>{options}</select></label>'
        f'<label>Pseudonyme <input type="text" name="pseudonyme{rank}" value="{name}" '
        f'maxlength="{PSEUDONYM_LIMIT}" autocomplete="off" required></label>'
        f'<label>Tour final souhaité <input type="number" name="duree{rank}" value="{duration}" '
        f'min="{low}" max="{high}" step="1" required></label></fieldset>'
    )


def render_enrollment(view: EnrollmentView, route: str, revision: int, token: str, error=None) -> str:
    config = view.config
    rhythm = "1 jour par tour" if config.cadence_days == 1 else f"{config.cadence_days} jours par tour"
    saved = view.latest
    status = ('<p role="status">Dernier enregistrement de vos préférences.</p>' if saved else
              '<p>Aucune préférence enregistrée.</p>')
    alert = f'<p class="blocking" role="alert">{_ERRORS[error]}</p>' if error else ""
    if view.sealed:
        body = '<h2>Inscriptions verrouillées</h2>'
        if saved:
            body += '<ol>' + ''.join(f'<li>{choice.role.capitalize()} · {escape(choice.pseudonym)} · '
                                     f'{choice.final_turn} tours souhaités</li>' for choice in saved.choices) + '</ol>'
    else:
        preferences = saved.choices if saved is not None else (None, None, None)
        body = (f'<form method="post" class="order-form" action="{escape(route, quote=True)}">'
                f'<input type="hidden" name="revision" value="{revision}">'
                f'<input type="hidden" name="jeton" value="{token}">' + ''.join(
                    _preference(rank, choice, config.duration_min, config.duration_max)
                    for rank, choice in enumerate(preferences, 1)
                ) + '<button type="submit">Enregistrer mes préférences</button></form>')
    return shell("Inscription", '<header><strong>Nebula</strong><span>Parcours de partie</span></header>'
                 '<main class="enrollment"><section><h1>S’inscrire à la partie</h1>'
                 f'<p>{_MODES[config.mode]} · {rhythm}</p>'
                 f'<p class="muted">Règles {escape(config.rules)} · '
                 f'{config.duration_min}–{config.duration_max} tours · Sans dépôt d’ordres = ONR</p>'
                 f'{alert}{status}{body}</section><aside><h2>Votre compte reste privé</h2>'
                 '<p>Les autres joueurs ne voient ni vos choix ni votre compte. '
                 'La durée retenue reste secrète jusqu’à la fin de la partie.</p></aside></main>')
