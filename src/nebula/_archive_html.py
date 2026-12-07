"""Vue de fin privée. Ne consomme jamais l'état arbitrage complet."""

from html import escape

from ._report_html import shell
from .publication import OwnArchive


def render_archive(view: OwnArchive, report_route: str) -> str:
    report_route = escape(report_route)
    history = "".join(f'<li><a href="{report_route}?tour={turn}">Tour {turn:02d}</a></li>'
                      for turn in view.report_turns if turn != view.turn)
    ranking = f"{view.position} ex æquo" if view.tied else f"Place {view.position}"
    return shell("Partie terminée", (
        '<body><header><strong>Nebula</strong><nav aria-label="Archive joueur">'
        f'<a href="{report_route}?tour={view.turn}">Ouvrir mon rapport final</a></nav></header><main>'
        f'<div class="intro"><h1>Partie terminée</h1><p>Rapport final publié · tour {view.turn:02d}</p></div>'
        '<div class="draft-columns"><section aria-labelledby="resultat">'
        '<h2 id="resultat">Mon résultat final</h2><dl>'
        f'<dt>Mon pseudonyme</dt><dd>{escape(view.player)}</dd>'
        f'<dt>Classement</dt><dd>{ranking}</dd><dt>Points</dt><dd>{view.total}</dd></dl>'
        '<p>L’archive n’affiche que votre résultat propre.</p></section>'
        '<section aria-labelledby="rapports"><h2 id="rapports">Mes rapports</h2>'
        f'<p><a href="{report_route}?tour={view.turn}">Dernier rapport · tour {view.turn:02d} · officiel</a></p>'
        f'<ul>{history}</ul><p>Les anciens rapports ne sont pas réactualisés.</p></section></div>'
        '<p class="condition">Archive en lecture seule · Aucun nouveau dépôt</p></main></body>'
    ))
