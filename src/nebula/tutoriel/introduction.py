"""Découvrir le jeu et ses commandes avant de créer la partie d’entraînement."""

from html import escape

from nebula.comptes.entry_sky import PLANET, STARS
from nebula.ecrans.board_icons import icon
from nebula.ecrans.page_frame import LOGO
from nebula.ecrans.page_shell import page
from .guide import BADGE, BADGE_STYLE

PAGES = ("introduction", "reperes", "conditions")
_TITLES = ("Bienvenue dans Nebula", "Les commandes du jeu", "Votre partie d’entraînement")

STYLE = BADGE_STYLE + """
body.presentation { max-width: none; padding: 0; background: #081321; overflow-wrap: anywhere; }
.presentation .ligne, .presentation main { width: min(100%, 72rem); margin: auto;
  padding-inline: clamp(1rem, 4vw, 3rem); }
.presentation .ligne { display: flex; align-items: center; justify-content: space-between; gap: .65rem; }
.presentation .ligne:first-child { min-height: 4.6rem; }
.presentation #tutoriel { background: #fff2d3; border-block: 3px solid #ffb749; color: #231c11; }
.presentation #tutoriel .ligne { min-height: 3.25rem; justify-content: flex-start; font-weight: 650; }
.presentation .position { margin-left: auto; color: #704213; font-size: .95rem; }
.presentation main { padding-block: clamp(1.8rem, 6vh, 4.5rem); }
.presentation h1 { font-size: clamp(1.9rem, 4.2vw, 3.2rem); letter-spacing: -.03em; line-height: 1.12; }
.presentation main p { color: #c0d0e1; max-width: 65ch; margin: .5rem 0 0; font-size: 1.06rem; }
.presentation main strong { color: #fff; }
.presentation .histoire { display: grid; grid-template-columns: minmax(0, 1.12fr) minmax(0, 1fr); align-items: center; }
.presentation .histoire p { margin-top: 1.4rem; }
.presentation .histoire .recit { font-size: clamp(1.14rem, 1.65vw, 1.35rem); color: #fff2d3; }
.presentation .astre { width: 100%; fill: none; stroke-linecap: round; }
.presentation .suite { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem 1.6rem;
  border-top: 1px solid var(--border); margin-top: 2rem; padding-top: 1.4rem; }
.presentation .suite form { margin: 0; }
.presentation .suite .principal { background: #ffca70; color: #231c11; border-color: #ffca70; }
.presentation .suite .precedent { margin-right: auto; }
.presentation .suite h2 { flex-basis: 100%; margin: 0; }
.presentation .reperes { margin-top: 1.4rem; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
  border-top: 1px solid var(--border); column-gap: 2.5rem; }
.presentation .repere { display: flex; gap: 1rem; padding: 1.15rem 0; border-bottom: 1px solid var(--border); }
.presentation .repere > .icone { color: var(--accent); margin-top: .12rem; }
.presentation .repere h2 { margin-bottom: .2rem; font-size: 1.15rem; }
.presentation .repere p { margin: 0; font-size: 1rem; }
.presentation .objectif { margin-top: 1.6rem; }
.presentation .mission { color: #ffcf81; margin-block: .8rem 1.7rem; font-weight: 650; }
@media (max-width: 45rem) {
  .presentation .reperes, .presentation .histoire { grid-template-columns: minmax(0, 1fr); }
  .presentation .astre { max-height: 11rem; grid-row: 1; margin-bottom: 1rem; }
  .presentation .histoire p { margin-top: .85rem; }
  .presentation #tutoriel .ligne { min-height: 2.85rem; }
  .presentation .ligne:first-child { min-height: 3.8rem; }
  .presentation .suite { gap: 1rem; }
  .presentation .suite .principal, .presentation .suite form { width: 100%; }
  .presentation .repere { gap: .7rem; }
}
"""


def _welcome(scenario):
    return (f'<div class="histoire"><div><h1>{_TITLES[0]}</h1>'
            f'<p class="recit">{escape(scenario.STORY)}</p>'
            '<p>Nebula est un <strong>jeu de stratégie au tour par tour</strong>. Vous dirigez des mondes '
            'et des flottes. D’autres joueurs explorent la même galaxie. Vous pourrez négocier ou les affronter.</p>'
            '<p>Chaque classe a sa façon de marquer des points. Un Explorateur en gagne en découvrant des mondes, '
            'un Empereur en développant son empire. <strong>Le meilleur total à la fin de la partie gagne.</strong>'
            '</p></div>'
            f'<svg class="astre" aria-hidden="true" viewBox="0 65 775 610">{STARS}{PLANET}</svg></div>')


def _landmark(picture, title, text):
    return (f'<div class="repere">{icon(picture)}<div><h2>{escape(title)}</h2>'
            f'<p>{escape(text)}</p></div></div>')


def _controls():
    return (f'<h1>{_TITLES[1]}</h1>'
            '<p>Chaque tour, vous préparez vos ordres en secret. À la clôture, le jeu exécute les ordres de '
            'tous les joueurs ensemble. Voici les repères à chercher sur votre écran.</p>'
            '<div class="reperes">'
            + _landmark("carte", "Carte", "Les traits relient les mondes voisins. Sélectionnez un monde pour "
                        "ouvrir sa fiche à droite de la carte, ou en dessous sur téléphone.")
            + _landmark("flotte", "Monde et Flottes", "Ouvrez Population ou Industries pour préparer un ordre. "
                        "L’onglet Flottes permet de choisir une flotte et de la déplacer.")
            + _landmark("envoyer", "Mes ordres", "« Ajouter au brouillon » prépare un ordre. En haut à droite, "
                        "ouvrez Mes ordres, relisez, choisissez Envoyer et vérifiez le reçu. "
                        "Seul le dernier envoi compte.")
            + _landmark("rapport", "Compte rendu", "Après le tour, lisez les événements et les points gagnés. "
                        "La carte reflète vos dernières observations.")
            + _landmark("messages", "Joueurs et Messages", "Retrouvez les joueurs rencontrés et écrivez-leur. "
                        "Sur téléphone, ouvrez le menu en haut à gauche pour changer d’écran.")
            + _landmark("outils", "Outils", "Consultez l’aide ou choisissez Simuler le tour "
                        "pour essayer vos ordres avec les informations dont vous disposez.") + '</div>')


def _conditions(scenario):
    return (f'<h1>{_TITLES[2]}</h1>'
            f'<p class="mission">En solo · {scenario.TURNS} tours · À votre rythme</p>'
            f'<p>{escape(scenario.MISSION)}</p>'
            '<div class="reperes">'
            + _landmark("population", "Votre adversaire", "Vous jouez seul face à un rival dont les ordres sont "
                        "écrits d’avance. Le résultat reste privé et ne compte pas dans les statistiques du site.")
            + _landmark("historique", "La fin du tour", "Après votre envoi, choisissez Jouer le tour. "
                        "La date affichée est fictive. Dans une partie du hall, elle fixe la clôture.")
            + _landmark("aide", "Votre guide", "Après une lecture, cliquez sur Étape suivante dans le bandeau "
                        "jaune. Quand vous ajoutez l’ordre demandé, la consigne change toute seule. "
                        "Ouvrez Indice ou Solution si besoin.")
            + _landmark("retour", "Vos essais", "Vous pouvez faire d’autres choix. Dans Reprise, vous pouvez "
                        "refaire le tour précédent ou quitter. Votre partie reste disponible 30 jours sans visite.")
            + '</div><h2 class="objectif">Au premier tour</h2><p>' + escape(scenario.FIRST_TURN) + '</p>')


def _navigation(index, forms, home, started):
    base = escape(forms.base)
    back = (f'<a class="lien precedent" href="{base}/{PAGES[index - 1]}">{icon("retour")}Retour</a>'
            if index else "")
    question = ""
    if index == 0:
        action = f'<a class="principal" href="{base}/reperes">Découvrir les commandes{icon("aller")}</a>'
    elif index == 1:
        if not started:
            question = '<h2>Prêt à jouer ?</h2>'
            back += f'<a href="{escape(home)}/">Pas maintenant</a>'
        label = "Voir les conditions" if started else "Oui, voir les conditions"
        action = f'<a class="principal" href="{base}/conditions">{label}{icon("aller")}</a>'
    elif started:
        action = f'<a class="principal" href="{base}">Revenir à ma partie{icon("aller")}</a>'
    else:
        action = forms.button("demarrer", "Démarrer ma partie", "principal")
    return f'<div class="suite">{question}{back}{action}</div>'


def present(stage, forms, scenario, home, started):
    index = PAGES.index(stage)
    position = ("L’univers", "Les commandes", "Votre partie")[index]
    body = (f'<body class="presentation"><header id="entete"><div class="ligne">'
            f'<a class="marque" href="{escape(home)}/">{LOGO}Nebula</a>'
            f'<a class="lien" href="{escape(home)}/">{icon("retour")}Mes parties</a></div>'
            f'<div id="tutoriel"><div class="ligne">{BADGE}{position}'
            f'<span class="position">{index + 1} / {len(PAGES)}</span></div></div></header>')
    content = _welcome(scenario) if index == 0 else _controls() if index == 1 else _conditions(scenario)
    links = _navigation(index, forms, home, started)
    return page(_TITLES[index], f'{body}<main>{content}{links}</main></body>')
