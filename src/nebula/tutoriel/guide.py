"""Un guide dans l’en-tête que la carte renouvelle, avec ou sans script."""

from dataclasses import dataclass
from hmac import compare_digest, digest
from html import escape
from urllib.parse import parse_qs, urlsplit

from nebula.ecrans.board_icons import icon
from nebula.ecrans.page_frame import hidden
from nebula.ecrans.page_shell import _digest, page
from .progress import Progress
from .scenario import Step


BADGE = f'<span class="repere-guide">{icon("cible")}Tutoriel</span>'
BADGE_STYLE = """
#tutoriel .repere-guide { display: inline-flex; align-items: center; gap: .42rem; font-size: .83rem;
  font-weight: 800; letter-spacing: .05em; text-transform: uppercase; padding: .25rem .62rem;
  border-radius: .38rem; color: #ffcf7d; background: #282019; line-height: 1.35; }
#tutoriel .repere-guide .icone { width: 1.2rem; height: 1.2rem; stroke-width: 2; }
@media (max-width: 42rem) {
  #tutoriel .repere-guide { font-size: .73rem; padding: .2rem .38rem; gap: .27rem; }
  #tutoriel .repere-guide .icone { width: 1rem; height: 1rem; }
}
"""

# Le fond clair et l’insigne restent distincts de la carte même quand le joueur replie le guide.
_STYLE = BADGE_STYLE + """
#tutoriel { background: #fff2d3; border-block: .2rem solid #ffb749; color: #231c11; overflow-wrap: anywhere; }
#tutoriel summary { display: flex; align-items: center; gap: .55rem; list-style: none; cursor: pointer; }
#tutoriel > summary, #tutoriel .lecon { padding-inline: clamp(.7rem, 2vw, 2rem); }
#tutoriel > summary { padding-block: .52rem; font-size: 1.18rem; font-weight: 750; line-height: 1.3; gap: .8rem; }
#tutoriel > summary > .chevron { margin-left: auto; }
#tutoriel .numero { color: #73410c; font-size: .96rem; flex: none; }
#tutoriel .lecon { max-height: min(26dvh, 14rem); overflow: auto; padding-bottom: .5rem; }
#tutoriel .lecon, #tutoriel .commandes { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem 1rem; }
#tutoriel .consigne { flex: 1 1 28rem; }
#tutoriel .consigne > p { color: #352911; line-height: 1.42; }
#tutoriel .consigne > p[role="alert"] { color: #902510; font-weight: 650; }
#tutoriel .commandes { margin-left: auto; }
#tutoriel .commandes button { min-height: 2.5rem; padding: .35rem .85rem; }
#tutoriel button.action { color: #352911; background: transparent; border-color: #87562a; }
#tutoriel .principal { color: white; background: #163f43; border-color: #163f43; }
#tutoriel button.danger { color: white; background: #9e3019; border-color: #9e3019; }
#tutoriel :focus-visible { outline: 3px solid #854000; outline-offset: -3px; }
#tutoriel .aides { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 1rem; font-size: .94rem; }
#tutoriel a:not(.principal), #tutoriel .aides summary { color: #124750; font-weight: 650; }
#tutoriel .aides summary, #tutoriel .aides a { min-height: 2rem; padding-block: .35rem; }
#tutoriel .aides a.principal { min-height: 2.3rem; padding-inline: .85rem; margin-top: .2rem; }
#tutoriel .aides .icone { flex: none; }
#tutoriel .aides details[open] { flex-basis: 100%; }
#tutoriel .aides .commandes { justify-content: flex-start; margin: .35rem 0; }
#tutoriel form { margin: 0; }
@media (max-width: 42rem) {
  #tutoriel > summary { display: grid; grid-template-columns: auto 1fr auto;
    font-size: 1rem; padding-block: .35rem; gap: .25rem .7rem; }
  #tutoriel .numero { font-size: .86rem; }
  #tutoriel [aria-live] { grid-row: 2; grid-column: 1 / -1; }
  #tutoriel .lecon { font-size: .92rem; max-height: min(18dvh, 8rem); }
  #tutoriel .lecon:has(.aides a.principal) { max-height: min(22dvh, 9.5rem); }
  #tutoriel .aides details[open] { scroll-margin-block: 1rem; }
  #tutoriel .commandes { margin-left: 0; }
  #tutoriel .lecon > .commandes:has(button.principal) { order: -1; }
  #tutoriel .lecon:has([role="alert"]) .consigne { display: contents; }
  #tutoriel .lecon:has([role="alert"]) .aides { order: 1; }
  #tutoriel .aides { gap: 0 .65rem; }
}
@media (max-height: 43rem) {
  #tutoriel .consigne:has(.aides a.principal) { display: flex; flex-wrap: wrap; align-items: center; gap: 0 .65rem; }
  #tutoriel .consigne:has(.aides a.principal) .aides { display: contents; }
  #tutoriel .aides a.principal { order: -1; }
}
"""


@dataclass(frozen=True)
class Forms:
    base: str
    key: bytes
    number: int

    def token(self, action: str) -> str:
        return digest(self.key, f"{self.base}/{self.number}/{action}".encode(), "sha256").hex()

    def accepts(self, form, action: str) -> bool:
        return (form.keys() == {"jeton", "tour"} and form["tour"] == str(self.number)
                and compare_digest(form["jeton"].encode(), self.token(action).encode()))

    def button(self, action: str, label: str, style="action", sign=None) -> str:
        return (f'<form method="post" action="{escape(self.base)}/{action}">'
                f'{hidden("tour", self.number)}{hidden("jeton", self.token(sign or action))}'
                f'<button class="{style}">{label}</button></form>')


def _fold(title, content):
    return f'<details><summary>{icon("chevron", "chevron")}{title}</summary>{content}</details>'


def _options(forms, home, retry):
    back = forms.button("refaire", "Refaire le tour précédent") if retry else ""
    return _fold("Reprise",
                 '<p>Le tutoriel garde votre progression pendant 30 jours sans visite. Refaire un tour annule '
                 'la suite. Recommencer efface toute la partie d’entraînement.</p>'
                 f'<div class="commandes"><a href="{escape(home)}/">Quitter et reprendre plus tard</a>'
                 f'<a href="{escape(forms.base)}/introduction">Revoir la présentation</a>'
                 f'{back}{forms.button("recommencer", "Recommencer", "danger")}</div>')


def _next(base, step):
    if not step.link:
        return ""
    address = escape(base + step.link)
    if step.advance:
        return f'<a class="principal suivante" href="{address}">Étape suivante{icon("aller")}</a>'
    if step.link in ("/envoi", "/bilan"):
        name = "Mes ordres" if step.link == "/envoi" else "Compte rendu"
        return f'<a class="principal" href="{address}">{name}{icon("aller")}</a>'
    target = parse_qs(urlsplit(step.link).query)
    name = "Carte"
    if "flotte" in target:
        name = "Flotte " + target["flotte"][0]
    elif "monde" in target:
        name = "Monde " + target["monde"][0]
    return f'<a class="lien vers-fiche" href="{address}">{escape(name)}{icon("aller")}</a>'


def confirmation(state):
    return f"continuer/{state.revision}/{state.sent}"


def _play(forms, state, warning):
    if warning:
        text = ("Les modifications du brouillon ne seront pas jouées. Seul le dernier envoi compte."
                if state.sent else "Vos ordres ne sont pas envoyés. Si vous continuez, aucun ordre ne sera joué.")
        return (f'<p role="alert" class="condition">{text} Vous pouvez encore les envoyer ci-dessous.</p>',
                forms.button("continuer", "Jouer quand même", "danger", confirmation(state)))
    label = "principal" if state.current else "action"
    return "", forms.button("jouer", "Jouer le tour", label)


@dataclass(frozen=True)
class Guide:
    forms: Forms
    turns: int
    home: str
    retry: bool

    def render(self, step: Step, state: Progress, warning=False) -> str:
        base = self.forms.base
        done = state.number > self.turns
        if done:
            stage = "Fin"
            actions = ""
            body = f'<p>{escape(step.why)}</p>'
            help_links = self._finish(step)
        else:
            stage = f"Tour {state.number}/{self.turns}"
            notice, actions = _play(self.forms, state, warning)
            body = notice or f'<p>{escape(step.why)}</p>'
            link = "" if warning else _next(base, step)
            help_links = (link + _fold("Indice", f'<p>{escape(step.hint)}</p>')
                          + _fold("Solution", f'<p>{escape(step.solution)}</p>')
                          + _fold("Clôture", "<p>Les dates de cet exercice sont fictives. Vous décidez quand jouer. "
                                  "Dans une vraie partie, le tour se clôt à la date affichée. "
                                  "Envoyez vos ordres avant cette échéance.</p>"))
        title = "Brouillon non envoyé" if warning else escape(step.title)
        options = _options(self.forms, self.home, self.retry)
        return (f'<details id="tutoriel" open><summary>{BADGE}<span class="numero">{stage}</span>'
                f'<span aria-live="polite">{title}</span>'
                f'{icon("chevron", "chevron")}'
                f'</summary><div class="lecon"><div class="consigne">{body}<div class="aides">'
                f'{help_links}{options}</div></div><div class="commandes">{actions}</div></div></details>')

    def _finish(self, step):
        base = escape(self.forms.base)
        games = f'<a class="principal" href="{escape(self.home)}/">Voir les parties ouvertes{icon("aller")}</a>'
        replay = f'<a class="principal" href="{base}/revoir">Revoir la partie{icon("aller")}</a>'
        links = games if step.link == "/revoir" else replay
        return (f'{links}<a href="{base}/classement">Classement</a><a href="{base}/bilan">Dernier compte rendu</a>'
                + ("" if step.link == "/revoir" else f'<a href="{escape(self.home)}/">Voir les parties ouvertes</a>'))


def unavailable(forms, home):
    return page("Tutoriel indisponible",
                '<body class="page"><main><h1>Impossible de reprendre ce tutoriel</h1>'
                '<p>Réessayez dans un instant ou recommencez. Seule cette partie d’entraînement sera effacée.</p>'
                f'{forms.button("recommencer", "Recommencer", "danger")}'
                f'<p><a href="{escape(home)}/">Mes parties</a></p></main></body>')


def insert(body, headers, guide):
    # La navigation sur la carte ne renouvelle que certaines zones, dont l’en-tête.
    html = body.decode().replace("</header>", guide + "</header>", 1)
    return styled(html, headers, _STYLE)


def styled(html, headers, style):
    body = html.replace("</head>", f"<style>{style}</style></head>", 1).encode()
    policy = f"style-src 'sha256-{_digest(style)}'"
    modified = []
    for name, value in headers:
        if name == "Content-Security-Policy":
            value = value.replace("style-src", policy, 1)
        if name == "Content-Length":
            value = str(len(body))
        modified.append((name, value))
    return body, modified
