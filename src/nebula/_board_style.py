"""Enveloppe de l'écran de jeu : feuille de style et script de confort, tous deux autorisés par empreinte (NBL-D371).

Sans script, chaque écran reste complet : liens et formulaires ordinaires. Le script ne fait que garder la vue de la carte
pendant la navigation, zoomer, filtrer, choisir une destination d'un clic et afficher les heures locales.
"""

from base64 import b64encode
from hashlib import sha256
from html import escape

from ._report_html import STYLE
from ._screen_style import SCREEN_STYLE

_RINGS = "".join(
    f'#carte:has(#couronnes option[value="{n}"]:checked) .monde:not([aria-current], '
    f'{", ".join(f".d{d}" for d in range(1, n + 1))}) {{ opacity: .28; }}\n' for n in range(1, 9))

BOARD_STYLE = STYLE + """
body.jeu, body.page { max-width: none; margin: 0; padding: 0; }
body.page main { max-width: 85rem; margin: 0 auto; padding: clamp(1.2rem, 3vw, 2.6rem) clamp(.8rem, 2.4vw, 2rem) 4rem; }
body.page section h2 { margin-bottom: .8rem; }
body.page section { margin-bottom: 1.4rem; padding: clamp(1rem, 2vw, 1.75rem) clamp(.9rem, 2.1vw, 1.85rem); }
body.page section > :last-child { margin-bottom: 0; }
[hidden] { display: none !important; }
.icone { width: 1.5rem; height: 1.5rem; flex: none; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.cache { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
.bascule { position: absolute; opacity: 0; pointer-events: none; }
/* En-tête (NBL-D492, D502) : la marque, les écrans et l'envoi ; dessous, la partie, le joueur, le tour et l'échéance. */
#entete { display: block; margin: 0; padding: 0; border: 0; border-bottom: 1px solid var(--border); border-radius: 0; position: relative; z-index: 5; }
#entete p { margin: 0; }
.barre, .bandeau { display: flex; align-items: center; gap: .4rem 1.4rem; padding: 0 clamp(.7rem, 1.7vw, 1.6rem); }
.barre { min-height: 4.7rem; gap: .4rem clamp(1.4rem, 3.6vw, 3.6rem); }
.bandeau { flex-wrap: wrap; min-height: 3.4rem; border-top: 1px solid var(--border); background: #091220; font-size: 1rem; color: var(--muted); }
#entete nav { display: flex; flex: 1 1 auto; flex-wrap: nowrap; align-items: stretch; align-self: stretch; gap: 0 clamp(.9rem, 2.2vw, 2.15rem); }
#entete nav a, .menu-outils > summary { display: flex; align-items: center; gap: .55rem; color: #c5d3e1; font-weight: 500; text-decoration: none; border-bottom: 3px solid transparent;
  border-top: 3px solid transparent; white-space: nowrap; cursor: pointer; list-style: none; }
#entete nav .icone { width: 1.35rem; height: 1.35rem; }
summary::-webkit-details-marker { display: none; }
#entete nav a:hover, .menu-outils > summary:hover { color: #fff; }
#entete nav > a[aria-current], .menu-outils.ici > summary { color: var(--accent); border-bottom-color: var(--accent); font-weight: 650; }
.menu-outils { display: flex; position: relative; }
.non-lus { display: inline-grid; place-items: center; position: relative; min-width: 1.35rem; height: 1.35rem; padding: 0 .3rem; border-radius: .7rem; background: #ffc478; color: #091220; font-size: .8rem; font-weight: 800; }
.ouvrir-menu { position: relative; } .ouvrir-menu .point { position: absolute; top: .35rem; right: .35rem; width: .65rem; height: .65rem; border-radius: 50%; background: #ffc478; }
.menu-outils > summary { height: 100%; }
#entete nav .chevron { width: 1rem; height: 1rem; }
.menu-outils > div, .menu-carte > div { position: absolute; z-index: 4; top: 100%; min-width: 15rem; padding: .5rem; background: var(--tile); border: 1px solid #46607a; border-radius: .7rem; box-shadow: 0 .8rem 2rem #000a; }
.menu-outils > div { left: -1rem; }
.menu-outils > div a { min-height: 2.75rem; padding: 0 .7rem; border: 0; border-radius: .45rem; }
.menu-outils > div a:hover, .menu-outils > div a[aria-current] { background: var(--active); color: var(--accent); }
.menu-outils .sortir { margin-top: .4rem; padding: .5rem .3rem .2rem; border-top: 1px solid var(--border); } .menu-outils .sortir button { width: 100%; }
.ouvrir-menu, .replie, #entete nav > .rentrer { display: none; }
.sortir button { min-height: 2.8rem; padding: .3rem 1.4rem; color: #edf5fb; }
.bandeau > * { white-space: nowrap; }
.bandeau .retour, .tour-lu, .rapport-lu { display: inline-flex; align-items: center; gap: .5rem; }
.bandeau .retour { color: #c5d3e1; text-decoration: none; }
.bandeau .icone { width: 1.2rem; height: 1.2rem; }
.partie { font-weight: 700; color: #edf5fb; }
.retour + .partie { border-left: 1px solid var(--border); padding: .35rem 0 .35rem 1.4rem; }
.bandeau .qui span { margin: 0 .35rem; color: #6f879d; }
.tour-lu { margin: 0 auto !important; gap: .9rem; } .tour-lu strong { font-weight: 600; color: #edf5fb; }
.rapport-lu a { display: grid; place-items: center; width: 1.9rem; height: 1.9rem; border-radius: .4rem; color: #c5d3e1; } .rapport-lu a:hover { background: var(--tile); color: var(--accent); }
.avant { transform: rotate(180deg); }
.etat { display: flex; align-items: center; gap: .55rem; color: #edf5fb; font-weight: 500; }
/* Commandes : une principale par écran, les autres au trait, les liens d'action avec leur icône. */
.envoyer, .principal, .bouton { display: inline-flex; align-items: center; justify-content: center; gap: .6rem; min-height: 2.95rem; border-radius: .55rem; padding: .35rem 1.25rem; text-decoration: none; font-weight: 600; }
.principal, a.principal, button.principal { background: var(--accent); color: #091220; font-weight: 650; border-color: var(--accent); }
.principal:hover, .envoyer:hover { filter: brightness(1.08); }
.bouton:not(.principal), .sortir button, button.action { display: inline-flex; align-items: center; justify-content: center; gap: .6rem; background: var(--tile); border: 1px solid #46607a; color: #edf5fb; font-weight: 600; }
.bouton:not(.principal):hover, .sortir button:hover, button.action:hover { border-color: var(--accent); }
.bouton .icone, .principal .icone, .lien .icone, button .icone { width: 1.25rem; height: 1.25rem; }
.danger, button.danger, .bouton.danger:not(.principal) { background: #43212a; border: 1px solid #a65561; color: #ff9495; } .danger:hover { border-color: #ff9495; }
.envoyer { flex: none; justify-content: flex-start; gap: .75rem; font-weight: 700; line-height: 1.25; min-height: 3.3rem; min-width: 14.5rem; padding: .3rem .9rem; color: #091220; }
.envoyer small { display: block; font-weight: 500; font-size: .84rem; }
.envoyer .icone { width: 1.4rem; height: 1.4rem; } .envoyer .chevron { width: 1.1rem; height: 1.1rem; margin-left: auto; }
.envoyer.rouge { background: #b3261e; color: #fff; } .envoyer.orange { background: #ffab40; } .envoyer.vert { background: #6fdc8c; }
button.principal:disabled { opacity: .45; cursor: not-allowed; }
.gros-boutons { display: grid; gap: .75rem; margin-top: 1.4rem; } .gros-boutons > * { width: 100%; }
/* Haut d'un écran, bandeaux d'état et étiquettes. */
.titre-page { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .8rem 1.5rem; margin-bottom: 1.9rem; }
.titre-page > div:first-child { flex: 1 1 18rem; min-width: 0; overflow-wrap: anywhere; }
.titre-page h1 { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem 1.1rem; margin: 0; font-size: clamp(1.6rem, 3vw, 2.25rem); line-height: 1.2; }
.titre-page h1 .etiquette { font-size: .92rem; } .titre-page .etiquettes { display: flex; flex-wrap: wrap; gap: .5rem; margin-top: .6rem; }
.chapeau { margin: .35rem 0 0; color: var(--muted); font-size: 1.05rem; }
.actions-page { display: flex; flex-wrap: wrap; align-items: center; gap: .7rem; } .actions-page form { margin: 0; }
.revenir { margin: 0 0 .8rem; }
.avis { display: flex; align-items: flex-start; gap: .8rem; margin: 0 0 1.4rem; padding: .85rem 1.1rem; border: 1px solid #46607a; border-radius: .6rem; background: #1b3557; color: #dbe8f5; }
.avis > .icone { width: 1.35rem; height: 1.35rem; margin-top: .1rem; } .avis > div { min-width: 0; } .avis p { margin: .2rem 0 0; color: #edf5fb; } .avis ul { margin: .3rem 0 0; color: #edf5fb; }
.avis.ok { background: #14392e; border-color: #2f7a5c; color: #7ce6ac; } .avis.condition { background: #3d2d1c; border-color: #8a6534; color: #ffc478; }
.avis.blocking { background: #43212a; border-color: #a65561; color: #ff9495; } .avis:is(.projection, .archive) { background: #30264a; border-color: #67559a; color: #ccb5ff; } .avis.info { color: #a9cdff; border-color: #3a639b; }
.etiquette { display: inline-flex; align-items: center; gap: .4rem; border-radius: .4rem; padding: .2rem .65rem; font-size: .9rem; font-weight: 600; background: #1b3557; color: #a9cdff; white-space: nowrap; }
.etiquette .icone { width: 1.05rem; height: 1.05rem; stroke-width: 2; }
.etiquette.ok { background: #14392e; color: #7ce6ac; } .etiquette.attention { background: #3d2d1c; color: #ffc478; } .etiquette.actif { background: var(--active); color: var(--accent); }
.etiquette.arret { background: #43212a; color: #ff9495; } .etiquette.cruel { background: #30264a; color: #ccb5ff; }
.pli { border-top: 1px solid var(--border); } .pli > summary { display: flex; align-items: center; justify-content: space-between; min-height: 3rem; font-weight: 600; list-style: none; }
summary .chevron { width: 1.1rem; height: 1.1rem; flex: none; } details[open] > summary > .chevron { transform: rotate(180deg); } details[open] > summary > .chevron:has([d^="M9.5"]) { transform: rotate(90deg); }
.deplier > summary { display: inline-flex; align-items: center; gap: .6rem; min-height: 2.6rem; color: var(--accent); font-weight: 600; list-style: none; } .deplier > summary .icone { width: 1.1rem; height: 1.1rem; }
.deplier.rouge > summary { color: #ff9495; } .deplier.neutre > summary { color: #edf5fb; } .deplier[open] > summary { margin-bottom: .5rem; }
.suite { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .3rem .8rem; } p.suite { margin: 0; color: #7ce6ac; font-size: .93rem; }
.referee-table { overflow-x: auto; }
.referee-table table { border-collapse: collapse; }
.referee-table th, .referee-table td { text-align: left; padding: .3rem .6rem; border-bottom: 1px solid var(--border); }
.referee-table .nombre { text-align: right; font-variant-numeric: tabular-nums; }
.referee-table tr.moi { font-weight: 700; }
.univers { overflow: auto; max-height: 78vh; border: 0; border-radius: .4rem; background: #091220; }
.univers .liens line { stroke: #45617a; stroke-width: 2; } .univers .liens .bord { stroke-dasharray: 5 4; }
.univers .monde rect { stroke-width: 1.5; } .univers .monde.trou .case { fill: #000; stroke-dasharray: 3 3; }
.univers text { text-anchor: middle; font-weight: 700; } .pastille text { fill: #091220; } .univers .numero { fill: #edf5fb; } .univers .fond { fill: #0d1a2a; } .univers .case { fill-opacity: .26; } .univers .numero { font-size: 15px; } .univers .garnison { font-size: 10px; }
.univers .trajet line { stroke-width: 4; opacity: .75; } .univers .trajet polygon { stroke: #091220; stroke-width: 1; }
.univers .monde rect.combat { fill: none; stroke: #ff5c5c; stroke-width: 3; }
.univers .garnison:not([fill]) { fill: #9fb3c4; } .univers .alarme circle { fill: #ff9495; } .univers .alarme text { fill: #091220; font-size: 12px; }
.univers a { cursor: pointer; } .univers a:hover .monde > rect:not(.combat, .choix), .univers a:focus-visible .monde > rect:not(.combat, .choix) { stroke: #fff; stroke-width: 3; }
.univers .monde rect.choix { fill: none; stroke: #fff; stroke-width: 4; } .univers .monde rect.repere { fill: none; stroke: none; }
#fiche { max-height: 86vh; overflow: auto; overflow-wrap: anywhere; padding: 1.4rem 1.6rem; border: 1px solid var(--border); border-radius: .7rem; background: var(--panel); }
#fiche h3 { margin: .8rem 0 .3rem; font-size: 1rem; } #fiche h4 { margin: .4rem 0 .1rem; } #fiche .fermer { margin-left: auto; } body.page #fiche .ordres-joues { columns: auto; }
.flottes-vues { list-style: none; padding: 0; } .flottes-vues li { display: flex; gap: .6rem; align-items: start; padding: .35rem 0; border-top: 1px solid var(--border); margin: 0; }
.partie-etroite { display: none; } .pastille { flex: none; } .bande-tours.noms > * { padding: 0 .7rem; }
.pastille text { text-anchor: middle; font-size: 13px; font-weight: 700; fill: #091220; }
.tours { display: flex; flex-wrap: wrap; gap: .5rem; align-items: center; margin: .5rem 0; }
.discret { border-color: transparent; background: none; color: var(--muted); font-size: .92rem; font-weight: 500; text-decoration: underline; }
body.jeu { display: flex; flex-direction: column; height: 100vh; height: 100dvh; min-height: 38rem; }
#entete { flex: none; }
.plateau { flex: 1 1 auto; min-height: 0; display: grid; grid-template-columns: minmax(0, 1fr) clamp(21rem, 31.4vw, 28.5rem); gap: 1rem; padding: 1.1rem clamp(.6rem, 1.4vw, 1.25rem); }
#carte { padding: 0; display: flex; flex-direction: column; min-height: 0; overflow: hidden; overflow: clip; background: var(--panel); }
#panneau { display: flex; flex-direction: column; padding: .5rem 1.45rem 0; min-height: 0; overflow: auto; overflow-wrap: anywhere; }
#panneau > * { flex: none; } #panneau > .onglets { flex: 1 0 auto; align-content: flex-start; padding-bottom: 1rem; }
/* En bas du panneau : le résultat de la dernière action, l'état de l'envoi et le monde suivant. */
.pied-panneau { position: sticky; bottom: 0; z-index: 1; display: grid; gap: .7rem; margin: 0 -1.45rem; padding: .85rem 1.45rem 1rem; background: var(--panel); border-top: 1px solid var(--border); }
.pied-panneau .avis { margin: 0; padding: .6rem .9rem; }
#reglages { flex: none; display: flex; flex-wrap: wrap; gap: .6rem .7rem; align-items: center; padding: .7rem 1rem; }
.recherche { position: relative; flex: 1 1 15rem; display: flex; }
.recherche input[type=search] { width: 100%; min-width: 0; min-height: 2.75rem; padding: 0 2.6rem 0 2.8rem; }
.recherche button { position: absolute; inset: 1px auto 1px 1px; min-height: 0; padding: 0 .7rem; border: 0; background: none; color: #c5d3e1; }
.recherche .icone { width: 1.3rem; height: 1.3rem; display: block; }
.recherche kbd { position: absolute; right: .55rem; top: 50%; transform: translateY(-50%); padding: .05rem .5rem; border: 1px solid #46607a; border-radius: .3rem; background: var(--tile); color: var(--muted); font: 600 .85rem ui-monospace, Menlo, Consolas, "DejaVu Sans Mono", monospace; pointer-events: none; }
.recherche input:focus ~ kbd { display: none; }
.menu-carte { position: relative; } .menu-carte > summary, .tout-voir { display: flex; align-items: center; justify-content: center; gap: .55rem; min-height: 2.75rem; padding: 0 1.05rem; color: #edf5fb; font-weight: 600; background: var(--tile); border: 1px solid #46607a; border-radius: .55rem; cursor: pointer; list-style: none; white-space: nowrap; }
.menu-carte > summary:hover, .tout-voir:hover, .menu-carte[open] > summary { border-color: var(--accent); }
.menu-carte > summary .icone, .tout-voir .icone { width: 1.25rem; height: 1.25rem; } .menu-carte > summary .chevron { width: 1rem; height: 1rem; }
.menu-carte.modes > summary { min-width: 10.4rem; background: var(--active); border-color: #2f7f7a; color: var(--accent); }
.menu-carte > div { top: calc(100% + .4rem); left: 0; } .menu-carte:not(.modes) > div { padding: 1rem; } .menu-carte.options > div { left: auto; right: 0; display: grid; gap: .7rem; min-width: 19rem; }
.menu-carte .choix-passes { display: flex; align-items: center; gap: .6rem; } .menu-carte select { display: block; width: 100%; margin-top: .4rem; } #placement { display: grid; gap: .7rem; } .menu-carte.options:not(:has(.choix-passes)):has(#placement:empty) { display: none; }
.menu-carte fieldset { min-width: 17rem; margin: 0; padding: .3rem; border: 0; } .menu-carte legend { padding: .3rem .5rem .6rem; font-weight: 650; font-size: 1.1rem; }
.menu-carte fieldset label { display: flex; align-items: flex-start; gap: .8rem; padding: .5rem; border-radius: .45rem; cursor: pointer; } .menu-carte fieldset label:hover { background: #1f3350; }
.menu-carte fieldset input { flex: none; margin: .2rem 0 0; } .menu-carte fieldset strong { display: block; font-weight: 600; } .menu-carte fieldset small { color: var(--muted); font-size: .88rem; } .menu-carte label:has(:checked) strong { color: var(--accent); }
.petits-outils, .poignee { display: none; }
/* Le ciel de la carte : quelques étoiles qui se répètent, et quatre angles de cadrage. */
.cadre-carte { flex: 1 1 auto; min-height: 0; display: flex; position: relative; border-block: 1px solid var(--border); background-color: #060d19;
  background-image: radial-gradient(circle at 17px 41px, #86c6e0 0 .8px, transparent 1.3px), radial-gradient(circle at 121px 173px, #7882c5 0 1px, transparent 1.5px), radial-gradient(circle at 63px 97px, #58748f 0 .7px, transparent 1.2px), radial-gradient(circle at 151px 29px, #58748f 0 .8px, transparent 1.3px), radial-gradient(circle at 43px 203px, #a9bcd0 0 .7px, transparent 1.2px);
  background-size: 173px 211px, 239px 191px, 131px 157px, 191px 127px, 211px 229px; }
.reperes-bord { position: absolute; z-index: 1; inset: .75rem; pointer-events: none; --trait: linear-gradient(#58748f, #58748f);
  background: var(--trait) 0 0 / 14px 1px, var(--trait) 0 0 / 1px 14px, var(--trait) 100% 0 / 14px 1px, var(--trait) 100% 0 / 1px 14px, var(--trait) 0 100% / 14px 1px, var(--trait) 0 100% / 1px 14px, var(--trait) 100% 100% / 14px 1px, var(--trait) 100% 100% / 1px 14px; background-repeat: no-repeat; }
.zoom { position: absolute; z-index: 1; right: 1.4rem; bottom: 1.5rem; display: grid; gap: .3rem; }
.zoom button { width: 2.75rem; height: 2.75rem; padding: 0; display: grid; place-items: center; color: #edf5fb; background: #16263cee; border-color: #2f4861; }
.zoom .icone { width: 1.35rem; height: 1.35rem; }
input[type=search], input[type=text], input[type=email], input[type=file], textarea, select, input[type=number] { font: inherit; min-height: 2.95rem; padding: .4rem .9rem; color: inherit;
  border: 1px solid #46607a; border-radius: .55rem; background: #060d19; }
select { appearance: none; padding-right: 2.6rem; background-image: linear-gradient(45deg, transparent 50%, #c5d3e1 50%), linear-gradient(-45deg, transparent 50%, #c5d3e1 50%); background-position: calc(100% - 1.25rem) 55%, calc(100% - .95rem) 55%; background-size: .32rem .32rem; background-repeat: no-repeat; }
.onglets > input { position: absolute; opacity: 0; pointer-events: none; }
.onglets > input:focus-visible + label { outline: 3px solid #ffc478; outline-offset: -3px; }
#dessin { flex: 1 1 auto; min-height: 0; max-height: none; margin: 0; border: 0; border-radius: 0; background: none; }
#dessin.glisse { cursor: grabbing; user-select: none; }
#legende { position: relative; display: flex; align-items: center; gap: 1rem; padding: .7rem 1rem; min-height: 4.7rem; }
#legende .legend { flex: 1 1 auto; margin: 0; font-size: .92rem; gap: .35rem 1.5rem; }
#legende .mark { width: 1.1rem; height: 1.1rem; display: inline-grid; place-items: center; font-size: .85rem; color: #edf5fb; }
#legende .mark.vide, #legende .mark.signe { background: none; border: 0; }
#legende .mark.cadre { width: 1rem; height: 1rem; margin: 3px 4px 3px 3px; background: #14403f; border: 1.5px solid var(--accent); border-radius: .2rem; outline: 1.5px solid var(--accent); outline-offset: 2px; }
#legende .mark.cadre.choisi { border: 0; outline: 3px solid #fff; outline-offset: 0; }
#legende .mark.cadre.suppose { background: none; border-color: #a9bcd0; outline: 1.5px dashed #a9bcd0; }
.legende-guide { flex: none; margin-left: auto; } .legende-guide > div { top: auto !important; left: auto !important; right: 0; bottom: calc(100% + .5rem); width: min(38rem, 80vw); }
.exemples.map { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .6rem; min-height: 0; max-height: none; margin: .8rem 0; padding: 0; border: 0; background: none; list-style: none; text-align: center; overflow: visible; }
.exemples li { margin: 0; padding: .7rem .3rem; background: var(--panel); border: 1px solid var(--border); border-radius: .55rem; } .exemples svg { width: 6rem; height: 6rem; margin: 0 auto .3rem; } .exemples strong, .exemples small { display: block; font-size: .85rem; } .exemples small { color: var(--muted); }
.mode { display: none; }
#carte:has(#mode-general:checked) .m-general, #carte:has(#mode-eco:checked) .m-eco, #carte:has(#mode-mil:checked) .m-mil,
#carte:has(#mode-explo:checked) .m-explo, #carte:has(#mode-tresors:checked) .m-tresors { display: inline; }
#carte:has(#mode-general:checked) #legende .m-general, #carte:has(#mode-eco:checked) #legende .m-eco,
#carte:has(#mode-mil:checked) #legende .m-mil, #carte:has(#mode-explo:checked) #legende .m-explo,
#carte:has(#mode-tresors:checked) #legende .m-tresors { display: flex; }
.map .monde rect, .exemples rect { fill: #14243a; stroke: #58748f; stroke-width: 1.5; }
.map .monde.ancien rect { stroke-dasharray: 5 4; fill: #0d1a2c; }
.map .monde.recu rect { stroke: #ffc478; }
.map .monde.signale rect { stroke-dasharray: 4 4; fill: #0b1626; }
.map .monde text { font-weight: 600; font-size: 12px; pointer-events: none; }
.map .numero { font: 700 17.5px ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, "DejaVu Sans Mono", monospace !important; }
.map .info { font-size: 11.5px !important; fill: #c5d3e1; font-weight: 600; }
.map .monde .lettre { font-size: 14px; }
.map .signe { font-size: 11px !important; fill: #c5d3e1; }
/* À qui est ce monde : le signe, le nom et le trait disent la même chose. */
.o-moi, .exemples { --trait: #4fb3a9; --texte: #6de8dc; --fond: #12383f; } .o-allie { --trait: #5b8fe0; --texte: #8fb7ff; --fond: #1b3560; } .o-autre { --trait: #8f7fc4; --texte: #ccb5ff; --fond: #322b52; }
.o-neutre { --trait: #5f7d9a; --texte: #c5d3e1; --fond: #1b2c42; } .o-inconnu { --trait: #58748f; --texte: #a9bcd0; --fond: #0b1626; } .o-trou { --trait: #a9bcd0; --texte: #edf5fb; --fond: #000; }
.map :is(.o-moi, .o-allie, .o-autre, .o-neutre, .o-inconnu, .o-trou) :is(.signe, .m-general .nom), .exemples :is(.signe, .nom) { fill: var(--texte); } #legende .mark.signe { color: var(--texte); }
.map .monde:is(.o-moi, .o-allie, .o-autre, .o-neutre, .o-trou) rect, .exemples rect { stroke: var(--trait); }
/* Monde de départ (NBL-D493) : deux traits fins. Choisi, il les garde ; un trait blanc entoure le tout. */
#carte .monde rect.cadre, .exemples rect.cadre { fill: #060d19 !important; stroke: var(--texte) !important; stroke-width: 2; stroke-dasharray: none; }
.map .monde.depart rect, .exemples .depart rect { stroke: var(--texte); stroke-width: 2; }
/* De loin, les traits gardent leur épaisseur : le départ se repère encore sur une carte de 24 joueurs. */
#carte .monde rect.cadre, #carte .monde rect.choix, .map .monde.depart rect { vector-effect: non-scaling-stroke; }
#carte .monde rect.cadre.suppose { stroke-dasharray: 5 4; }
.map .liens line { stroke: #3f5f7f; stroke-width: 1.8; }
.map .liens .defaut { stroke: #ff9f6b; stroke-width: 3; stroke-dasharray: 7 4; }
.map .liens .bord { stroke-dasharray: 3 3; }
.map .liens .renvoi { font-size: 11px; fill: var(--muted); font-weight: 500; }
.map .trajets polyline { fill: none; stroke-width: 3; }
.map .passe { stroke: #ccb5ff; stroke-dasharray: 2 5; }
.map .passe.mien { stroke: #8fb7ff; }
.map .prevu { stroke: var(--accent); }
.map .choisi:not(li) { stroke: #ffc478; stroke-width: 5 !important; }
#carte:has(#voir-passes:not(:checked)) .passes { display: none; }
.map .pastille { fill: #ffc478; }
.map a.monde .compte, .map a.monde[aria-current="true"] .compte { fill: #091220; font-size: 12px; font-weight: 800; }
#carte:has(#mode-general:checked) .monde:not(.ancien, .signale) rect { fill: var(--fond); } .exemples rect { fill: var(--fond); }
#carte:has(#mode-eco:checked) .e0 rect, .mark.e0 { fill: #22303d; background: #22303d; }
#carte:has(#mode-eco:checked) .e1 rect, .mark.e1 { fill: #27506b; background: #27506b; }
#carte:has(#mode-eco:checked) .e2 rect, .mark.e2 { fill: #2a7391; background: #2a7391; }
#carte:has(#mode-eco:checked) .e3 rect, .mark.e3 { fill: #0b7f8f; background: #0b7f8f; }
#carte:has(#mode-mil:checked) .r0 rect, .mark.r0 { fill: #1f4d3a; background: #1f4d3a; }
#carte:has(#mode-mil:checked) .r1 rect, .mark.r1 { fill: #4b4a22; background: #4b4a22; }
#carte:has(#mode-mil:checked) .r2 rect, .mark.r2 { fill: #7a4a12; background: #7a4a12; }
#carte:has(#mode-mil:checked) .r3 rect, .mark.r3 { fill: #8a2626; background: #8a2626; }
#carte:has(#mode-mil:checked) .r4 rect { fill: #000; }
#carte:has(#mode-explo:checked) .x2 rect, .mark.x2 { fill: #0f5a57; background: #0f5a57; }
#carte:has(#mode-explo:checked) .x1 rect, .mark.x1 { fill: #3c4a72; background: #3c4a72; }
#carte:has(#mode-explo:checked) .x0 rect, .mark.x0 { fill: #070e19; background: #070e19; }
#carte:has(#mode-tresors:checked) .t1 rect, .mark.t1 { fill: #6a5210; background: #6a5210; }
.map a.monde[aria-current="true"] rect, .exemples .choisi rect { stroke: #fff; stroke-width: 5; stroke-dasharray: none; }
#carte:has(#mode-general:checked) .o-moi[aria-current="true"] rect, .exemples .choisi rect { fill: #1f5155; }
.map a.monde.depart[aria-current="true"] rect, .exemples .depart.choisi rect { stroke: var(--texte); stroke-width: 2; }
#carte a.monde rect.choix, .exemples rect.choix { fill: #060d19 !important; stroke: #fff !important; stroke-width: 4 !important; stroke-dasharray: none; }
.map a.monde[aria-current="true"] text { fill: #edf5fb; } .map a.monde[aria-current="true"] :is(.signe, .m-general .nom) { fill: var(--texte); }
.map .monde.etape rect { stroke: #ffc478; stroke-width: 5; }
.map .case rect { fill: #ffc47814; stroke: #ffc478; stroke-width: 1.5; stroke-dasharray: 4 4; }
#panneau[aria-busy] { opacity: .6; cursor: progress; transition: opacity .2s .3s; }
#carte:has(.place) .choix-passes { display: none; }
.map .place { font-size: 12px; font-weight: 600; text-anchor: middle; pointer-events: none; }
.map .case .place { fill: #ffc478; }
.map .case:hover rect, .map .case:focus rect { fill: #ffc47855; }
.map .mobile { cursor: grab; }
.map .mobile rect { stroke: #ffc478; }
.map .glissant { cursor: grabbing; opacity: .8; }
.map .monde.hors { opacity: .35; }
.map .monde.cible rect { stroke: #ffc478; stroke-width: 5; stroke-dasharray: none; }
""" + _RINGS + """
#panneau h2 { margin-bottom: .2rem; font-size: 1.5rem; font-weight: 700; }
#panneau h3 { margin: .2rem 0 .4rem; }
#panneau h4 { margin: .5rem 0 .25rem; font-size: 1rem; }
.onglets { display: flex; flex-wrap: wrap; position: relative; }
.onglets > label, .sous-onglets label { display: flex; align-items: center; min-height: 3.1rem; margin-right: 1.7rem; color: #c5d3e1; font-weight: 550; cursor: pointer; border-bottom: 3px solid transparent; white-space: nowrap; }
.onglets > label:hover, .sous-onglets label:hover { color: #fff; }
.onglets > input:checked + label { color: var(--accent); border-bottom-color: var(--accent); font-weight: 650; }
.volet { display: none; flex-basis: 100%; min-width: 0; padding-top: 1.3rem; }
#panneau > .onglets > .volet { flex-basis: calc(100% + 2.9rem); margin: -1px -1.45rem 0; padding: 1.2rem 1.45rem 0; border-top: 1px solid var(--border); }
.generaux > label { min-height: 2.6rem; margin-right: 2.2rem; }
.generaux > input:nth-of-type(1):checked ~ .volet:nth-of-type(1), .generaux > input:nth-of-type(2):checked ~ .volet:nth-of-type(2), .generaux > input:nth-of-type(3):checked ~ .volet:nth-of-type(3), .generaux > input:nth-of-type(4):checked ~ .volet:nth-of-type(4),
.generaux > input:nth-of-type(5):checked ~ .volet:nth-of-type(5), .generaux > input:nth-of-type(6):checked ~ .volet:nth-of-type(6), .generaux > input:nth-of-type(7):checked ~ .volet:nth-of-type(7), .generaux > input:nth-of-type(8):checked ~ .volet:nth-of-type(8),
.generaux > input:nth-of-type(9):checked ~ .volet:nth-of-type(9), .generaux > input:nth-of-type(10):checked ~ .volet:nth-of-type(10) { display: block; }
#ong-monde:checked ~ #volet-monde, #ong-ordres:checked ~ #volet-ordres, #ong-flottes:checked ~ #volet-flottes,
#ong-rapport:checked ~ #volet-rapport { display: block; }
/* Sommaire à gauche, contenu à droite. */
@media (min-width: 60.01rem) {
  .lateraux { display: grid; grid-template-columns: minmax(14rem, 19rem) minmax(0, 1fr); grid-auto-rows: min-content; column-gap: 1.6rem; }
  .lateraux { position: relative; } .lateraux::before { content: ""; position: absolute; inset: 0; grid-area: 1 / 1 / -1 / 2; background: var(--panel); border: 1px solid var(--border); border-radius: .75rem; }
  .lateraux > label { grid-column: 1; min-height: 3rem; margin: .1rem 1.1rem; padding: 0 1rem; border: 0; border-radius: .5rem; position: relative; } .lateraux > input:first-of-type + label { margin-top: 1.1rem; }
  .lateraux > input:checked + label { background: var(--active); } .lateraux > .volet { grid-area: 1 / 2 / span 14 / 3; padding: 0; }
  .lateraux { grid-template-rows: repeat(12, min-content) 1fr; }
}
.volet .report { border: 0; padding: 0; }
#panneau dl { margin: .5rem 0; gap: .15rem .8rem; font-size: .93rem; }
.bloc { background: none; padding: .55rem .65rem; margin: .6rem 0; border: 1px solid var(--border); border-radius: .5rem; }
.bloc.saisie { border-color: #ffc478; }
summary { cursor: pointer; }
.saisie-ordre fieldset, .saisie fieldset { border: 0; padding: .2rem 0 .4rem; margin: 0; }
.order-form label { min-width: 0; max-width: 100%; }
input[type=file] { width: 100%; min-width: 0; }
.order-form small { flex-basis: 100%; color: var(--muted); line-height: 1.35; }
.order-form button { font-weight: 700; }
/* Fiche d'un monde (NBL-D414) : une icône est l'étiquette d'un bouton radio ; choisie, son détail prend la place de la fiche. */
.fiche, .corps { display: grid; gap: 1.1rem; position: relative; }
.fiche > *, .tuiles > *, .gestes > *, .corps > * { min-width: 0; }
.fiche > p, .fiche h3, .fiche .bloc, .corps > p { margin: 0; }
.surtitre { font-size: .84rem !important; } .surtitre.ok { color: #7ce6ac; }
#panneau h3.surtitre { color: var(--muted); }
.monde-tete { display: flex; align-items: center; gap: .5rem .9rem; }
.monde-tete > div:first-of-type { flex: 1 1 11rem; min-width: 0; }
.monde-tete h2 { font-size: 1.65rem !important; line-height: 1.2; }
.monde-tete p { margin: 0; font-size: .95rem; line-height: 1.35; }
.planete { width: 4.2rem; height: 4.2rem; flex: none; fill: none; margin: -.4rem 0; }
.planete circle { fill: #1c4a55; } .planete .anneau { stroke-width: 1.3; } .planete .bandes { stroke-width: 1.5; stroke-linecap: round; }
.planete { stroke: #a9bcd0; } .planete circle { stroke: none; } .p-moi { stroke: #6de8dc; } .p-autre { stroke: #ccb5ff; } .p-autre circle { fill: #3f3363; } .p-neutre circle { fill: #33475c; } .p-inconnu circle { fill: #1b2c42; }
.p-ambre { stroke: #ffc478; } .p-ambre circle { fill: #5a3b36; } .p-trou circle { fill: #000; } .p-trou .bandes { display: none; }
.sous-onglets { display: flex; flex-wrap: wrap; position: relative; margin-top: -.5rem; } .sous-onglets label { min-height: 2.6rem; margin-right: 1.35rem; font-size: .97rem; position: relative; }
.sous-onglets .bascule:checked + label, .fiche:not(:has(:is(#p-historique, #p-notes, #p-envoyer):checked)) .vers-rapport { color: var(--accent); border-bottom-color: var(--accent); font-weight: 650; }
.sous-onglets .garni::after { content: ""; width: .5rem; height: .5rem; margin-left: .35rem; border-radius: 50%; background: #ffc478; }
/* Les boutons radio restent en place, invisibles : les flèches du clavier passent ainsi d'une tuile à l'autre. */
.fiche:has(:is(#p-historique, #p-notes, #p-envoyer, #p-autres):checked) > .corps > :not(.tuiles), .fiche:has(:is(#p-historique, #p-notes, #p-envoyer, #p-autres):checked) > .corps > .tuiles > :not(.bascule) { display: none; }
.fiche:has(:is(#p-historique, #p-notes, #p-envoyer, #p-autres):checked) > .corps { gap: 0; margin: 0; padding: 0; }
:is(.d-historique, .d-notes, .d-envoyer) > .detail-tete .fermer { display: none; }
.outils { display: flex; gap: .25rem; position: relative; }
.outil { display: grid; place-items: center; position: relative; width: 2.75rem; height: 2.75rem; border-radius: .45rem; cursor: pointer; color: #c3d3e0; }
.outil:hover { background: var(--tile); }
.bascule:checked + .outil { background: var(--accent); color: #091220; }
.bascule:focus-visible + label, #p-aucune:focus-visible ~ .monde-tete { outline: 3px solid #ffc478; outline-offset: 2px; }
.jauge { display: grid; grid-template-columns: 1fr auto; gap: .45rem .6rem; color: var(--muted); }
.jauge strong, .up { font: 700 1rem ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, "DejaVu Sans Mono", monospace; color: var(--accent); }
.jauge.blocking strong { color: #ff9495; }
.jauge progress { grid-column: 1 / -1; width: 100%; height: .5rem; border: 0; border-radius: .25rem; overflow: hidden; background: #2a405a; accent-color: var(--accent); appearance: none; -webkit-mask: linear-gradient(90deg, #000 calc(100% - 3px), transparent 0) 0 0 / calc(100% / 12) 100%; mask: linear-gradient(90deg, #000 calc(100% - 3px), transparent 0) 0 0 / calc(100% / 12) 100%; }
.jauge progress::-webkit-progress-bar { background: #2a405a; }
.jauge progress::-webkit-progress-value { background: var(--accent); }
.jauge progress::-moz-progress-bar { background: var(--accent); }
.tuiles { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .75rem; position: relative; }
.flottes-tuiles { grid-template-columns: minmax(0, 1fr); }
.tuile { position: relative; display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; align-content: center; column-gap: .75rem; min-height: 4.6rem; padding: .55rem .8rem; line-height: 1.35;
  background: var(--tile); border: 1px solid #2f4a62; border-radius: .6rem; cursor: pointer; }
.tuile > .icone:first-child { grid-row: 1 / 3; width: 1.6rem; height: 1.6rem; align-self: start; margin-top: .15rem; color: #c5d3e1; }
.tuile > span:not(.badge) { grid-area: 1 / 2; font-size: .97rem; color: #c5d3e1; } .tuile strong { grid-area: 2 / 2; font-size: 1.05rem; font-weight: 600; white-space: pre-wrap; } .tuile > .chevron { grid-area: 1 / 3 / 3 / 4; width: 1.15rem; height: 1.15rem; color: #c5d3e1; }
.flottes-tuiles .tuile strong { grid-row: 1; } .flottes-tuiles .tuile > span:not(.badge) { grid-row: 2; font-size: .93rem; color: var(--muted); } .flottes-tuiles .tuile > .icone:first-child { align-self: center; margin: 0; }
.tuile:hover, .geste:hover { border-color: var(--accent); }
.badge { position: absolute; top: -.45rem; right: -.35rem; min-width: 1.35rem; height: 1.35rem; padding: 0 .2rem; border-radius: .7rem; background: #ffc478;
  color: #091220; font-size: .8rem; font-weight: 800; line-height: 1.35rem; text-align: center; }
.t-industries { background: var(--active); border-color: #2f7f7a; } .t-industries > .icone:first-child, .t-mienne > .icone:first-child { color: var(--accent); }
.t-vide > .icone:first-child { color: #7d97ab; } .t-tresors > .icone:first-child { color: #ffc478; } .t-etrangere > .icone:first-child { color: #ccb5ff; }
.signe { width: .95rem; height: .95rem; margin-left: .3rem; vertical-align: -.15rem; color: #ffc478; stroke-width: 2.2; }
/* Une icône ouverte : les autres s'effacent, l'en-tête du détail y ramène. */
.tuiles:has(> .bascule:checked) > .tuile, .corps:has(> .tuiles > .bascule:checked) > :is(.surtitre, .ordres-ici, .pli), .corps:has(> .tuiles:not(.flottes-tuiles) > .bascule:checked) > .flottes-tuiles > :not(.bascule), .corps:has(> .flottes-tuiles > .bascule:checked) > .tuiles:not(.flottes-tuiles) > :not(.bascule), .corps:has(> .flottes-tuiles > .bascule:checked) > .jauge { display: none; }
.detail { display: none; grid-column: 1 / -1; }
.bascule:checked + .tuile + .detail, .fiche:has(#p-historique:checked) .d-historique,
.fiche:has(#p-notes:checked) .d-notes, .fiche:has(#p-autres:checked) .d-autres,
.fiche:has(#p-envoyer:checked) .d-envoyer { display: block; }
.detail-tete { display: flex; align-items: center; gap: .6rem; }
#panneau .detail-tete h3 { margin: 0; color: #edf5fb; font-size: 1.3rem; font-weight: 700; }
.fermer { display: grid; place-items: center; width: 2.75rem; height: 2.75rem; margin-left: -.7rem; border-radius: .45rem; color: var(--accent); cursor: pointer; } .fermer:hover { background: var(--tile); }
.detail p { margin: .45rem 0; }
.gestes { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); grid-auto-flow: dense; gap: .5rem; margin-top: .8rem; position: relative; }
.geste { position: relative; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: .3rem; min-height: 4.6rem; padding: .45rem .1rem; text-align: center;
  font-size: .86rem; line-height: 1.2; color: #edf5fb; text-decoration: none; background: var(--tile); border: 1px solid #2f4a62; border-radius: .55rem; cursor: pointer; }
.geste .icone { color: #c5d3e1; }
.geste > span:not(.cache) { max-width: 100%; overflow-wrap: anywhere; hyphens: auto; }
.bascule:checked + .geste { background: var(--active); border-color: var(--accent); color: var(--accent); font-weight: 650; } .bascule:checked + .geste .icone { color: var(--accent); }
.saisie-ordre { display: none; grid-column: 1 / -1; padding: .7rem 0 .3rem; }
.bascule:checked + .geste + .saisie-ordre { display: block; }
#panneau .saisie-ordre h4 { margin: 0 0 .5rem; font-size: 1.25rem; font-weight: 700; }
.saisie-ordre legend { display: none; }
.saisie-ordre fieldset, .saisie-ordre label, .saisie-ordre select, .saisie-ordre input[type=text] { max-width: 100%; min-width: 0; }
.saisie-ordre .order-form { margin: 0; } .saisie-ordre fieldset { display: grid; gap: .9rem; } .saisie-ordre label { display: grid; gap: .4rem; font-weight: 600; } .saisie-ordre label:has([type=checkbox]) { display: flex; }
.saisie-ordre :is(select, input[type=text]) { width: 100%; } .saisie-ordre .quantite { display: grid; grid-template-columns: 1fr auto; gap: .4rem .6rem; }
.saisie-ordre button:not(.pas button) { width: 100%; min-height: 3.1rem; margin-top: .3rem; background: var(--accent); color: #091220; border-color: var(--accent); }
.pas { display: grid; grid-template-columns: 3.1rem minmax(4rem, 1fr) 3.1rem auto; gap: .5rem; } .pas input[type=number] { width: 100%; min-height: 3.1rem; text-align: center; font-weight: 650; border-color: #2f7f7a; }
.pas button { min-height: 3.1rem; padding: .2rem .6rem; color: #edf5fb; border-color: #46607a; } .pas button.max { padding: 0 1.3rem; }
#panneau .saisie-ordre label:has(+ .pas) { display: flex; flex-flow: row nowrap; width: 100%; justify-content: space-between; align-items: baseline; margin-bottom: .35rem; } #panneau .saisie-ordre label small { flex: none; color: var(--muted); font-weight: 500; }
.fiche:has(> .corps > .tuiles > .bascule:checked) > .sous-onglets { display: none; }
.vides { list-style: none; padding: 0; margin: 0; }
.vides li { display: flex; justify-content: space-between; align-items: center; gap: .5rem; padding: .5rem 0; border-top: 1px solid var(--border); margin: 0; } .vides .bouton { min-height: 2.5rem; background: var(--tile); border: 1px solid #46607a; color: #edf5fb; }
.ordres-ici { border: 0; border-top: 1px solid var(--border); border-radius: 0; padding: 1rem 0 0; background: none; }
/* Un ordre préparé : son icône, ce qu'il fait, ce qu'il coûte, et de quoi le changer. */
.order-group { border: 0; padding: 0; margin: 0 0 1.3rem; } .order-group h3 { display: flex; align-items: center; justify-content: space-between; margin: 0 !important; padding: .4rem 0; font-size: 1.15rem; font-weight: 650; } .order-group h3 a { color: #edf5fb; text-decoration: none; }
.order-row, .order-row + .order-row { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: .1rem .9rem; margin: 0; padding: .75rem 0; border: 0; border-bottom: 1px solid var(--border); }
.order-row > .icone { color: var(--accent); } .order-row p { margin: 0; font-weight: 600; } .order-row small { display: block; color: var(--muted); font-size: .93rem; font-weight: 400; }
.order-row ul { grid-column: 2 / -1; order: 1; margin: .4rem 0 0; padding-left: 1rem; font-size: .93rem; }
.order-row-actions { flex-wrap: nowrap; gap: .2rem; } .order-row-actions form { margin: 0; }
.order-row-actions :is(a, button) { display: inline-flex; align-items: center; justify-content: center; gap: .4rem; position: relative; min-width: 2.75rem; min-height: 2.75rem; padding: 0 .5rem; border: 0; background: none; color: var(--accent); font-weight: 600; text-decoration: none; }
.order-row-actions button { color: #c5d3e1; font-weight: 500; } .order-row-actions :is(a, button):hover { background: var(--tile); border-radius: .45rem; } .order-row-actions .icone { width: 1.25rem; height: 1.25rem; }
#panneau .order-row-actions a { color: #c5d3e1; }
.fait { color: #ffc478; font-weight: 500; }
.voisins a { margin-right: .35rem; }
.note { display: flex; flex-wrap: wrap; gap: .5rem .9rem; align-items: center; margin: .5rem 0; }
.note label:has(textarea) { flex-basis: 100%; }
.note input[type=number], .valider input[type=number] { width: 4.5rem; }
textarea { display: block; width: 100%; }
.diplomacy label:has(textarea) { display: block; margin: .5rem 0; }
.tableau { overflow-x: auto; position: relative; }
.tableau table { border-collapse: collapse; font-size: .87rem; }
.tableau th, .tableau td { text-align: left; padding: .2rem .5rem; border-bottom: 1px solid var(--border); }
.rappels, .flottes, .tresors, .anonymes { list-style: none; padding: 0; }
.rappels li { display: flex; flex-wrap: wrap; gap: .3rem .7rem; align-items: center; border-top: 1px solid var(--border); padding: .35rem 0; margin: 0; }
.rappels li > :first-child { flex: 1 1 12rem; margin: 0; }
.tresors li, .anonymes li { border-top: 1px solid var(--border); padding: .6rem 0; margin: 0; }
/* Flottes : une ligne chacune ; ouverte, elle devient une fiche. */
.filtre input { width: 100%; } .filtres { margin: .5rem 0; } .filtres > label { min-height: 2.5rem; margin-right: 1.4rem; font-size: .97rem; }
.flottes li { margin: 0; border-bottom: 1px solid var(--border); } .flottes summary { display: grid; grid-template-columns: auto minmax(0, 1fr) auto auto; align-items: center; gap: .7rem; min-height: 3.2rem; list-style: none; }
.flottes summary .icone:first-child { color: var(--accent); width: 1.35rem; height: 1.35rem; } .flottes .autre summary .icone:first-child { color: #ccb5ff; } .flottes summary strong { font-weight: 600; } .flottes summary span { color: var(--muted); font-size: .95rem; }
.flottes details[open] { margin: .5rem 0; padding: .3rem 1.1rem 1rem; background: #132c3b; border: 1px solid #2f7f7a; border-radius: .6rem; } .flottes li:has([open]) { border: 0; } .flottes [open] summary strong { font-size: 1.2rem; font-weight: 700; } .flottes details .principal { width: 100%; }
.flottes details p { margin: .3rem 0 .7rem; }
#panneau:has(#filtre-miennes:checked) .flottes .autre, #panneau:has(#filtre-libres:checked) .flottes li:not(.libre),
#panneau:has(#filtre-autres:checked) .flottes .mienne { display: none; }
/* Trajet : une ligne de l'origine à la destination. */
.etapes { list-style: none; padding: 0; margin: 1.2rem 0; } .etapes li { position: relative; margin: 0; padding: 0 0 1.2rem 2rem; font-weight: 600; } .etapes li > span { display: block; font-weight: 400; }
.etapes li::before { content: ""; position: absolute; left: .25rem; top: .4rem; width: .8rem; height: .8rem; border-radius: 50%; border: 2px solid #ffc478; background: var(--panel); z-index: 1; } .etapes li:first-child::before { background: var(--accent); border-color: var(--accent); }
.etapes li:not(:last-child)::after { content: ""; position: absolute; left: .6rem; top: .8rem; bottom: -.4rem; border-left: 2px solid #5f8fa3; } .etapes li:last-child { padding-bottom: 0; }
.trajet-panneau .order-form { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: end; gap: .9rem .7rem; margin: 1.2rem 0; } .trajet-panneau .order-form label { display: grid; gap: .4rem; font-weight: 600; } .trajet-panneau .order-form label:first-of-type { grid-column: 1 / -1; } .trajet-panneau select { width: 100%; }
.trajet-panneau .valider button { width: 100%; } .trajet-panneau .actions { display: grid; gap: .7rem; } .actions a { font-weight: 600; text-decoration: none; }
.risque { font-size: .93rem; color: #7ce6ac; }
.risque.r1 { color: #e6e08a; } .risque.r2 { color: #ffc478; } .risque.r3, .risque.r4 { color: #ff9495; }
.valider { margin: .7rem 0; }
.actions a { margin-right: 1rem; }
.joueurs { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 25rem), 1fr)); gap: .7rem; margin-top: .8rem; align-items: start; }
.joueur { min-width: 0; }
.joueur form, .joueur label { max-width: 100%; min-width: 0; }
.joueur .order-form { margin-top: .4rem; }
.enrollment button.discret { background: none; color: var(--muted); font-weight: 500; }
.enrollment .order-form + p { margin-top: .8rem; }
.tableau .order-form { margin: 0; }
.order-form > label + button { margin-top: .4rem; }
.accords label { display: block; }
.fiches-recues { list-style: none; padding: 0; } .fiches-recues > li { border-top: 1px solid var(--border); padding: .5rem 0; }
.simulateur { display: flex; flex-wrap: wrap; gap: .8rem; align-items: end; margin-bottom: 1rem; }
.simulateur fieldset { display: grid; grid-template-columns: repeat(3, 1fr); gap: .5rem; border: 1px solid var(--border); border-radius: .5rem; }
.simulateur fieldset label { display: grid; gap: .15rem; }
.simulateur input { width: 6.5rem; }
.texte { white-space: pre-wrap; overflow-wrap: anywhere; background: var(--panel); padding: .8rem; border-radius: .5rem; }
.legend .mark { flex: none; }
.non-envoye { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 0 1rem; color: #ffc478; font-size: .95rem; }
.non-envoye p { margin: 0; } .non-envoye strong, .non-envoye small { display: block; font-size: .95rem; } .non-envoye strong { color: #edf5fb; font-weight: 650; font-size: 1rem; } .non-envoye span { grid-row: 2; } .non-envoye a { grid-area: 1 / 2 / 3 / 3; white-space: nowrap; font-weight: 600; text-decoration: none; }
.non-envoye.rouge { color: #ff9495; } .non-envoye.envoi-fait { color: #7ce6ac; }
.reperes { list-style: none; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(9.5rem, 1fr)); gap: .6rem; }
.reperes li { background: var(--panel); border: 1px solid var(--border); border-radius: .55rem; padding: .5rem .8rem; margin: 0; }
.reperes span { display: block; color: var(--muted); font-size: .85rem; }
.reperes strong { font-size: 1.35rem; }
.reperes .ecart, .tableau .ecart { display: inline; font-size: .82rem; }
.ecart.plus { color: #7ce6ac; } .ecart.moins { color: #ff9495; }
.tours-bilan { display: flex; flex-wrap: wrap; gap: .6rem 1rem; align-items: center; margin-bottom: 1rem; }
.ordres-joues { list-style: none; padding: 0; }
.ordres-joues li { border-top: 1px solid var(--border); padding: .35rem 0; margin: 0; }
.ordres-joues .rate { box-shadow: -4px 0 0 #ff9495; padding-left: .5rem; }
.ordres-joues small { color: var(--muted); }
body.page .ordres-joues { columns: 26rem; column-gap: 1.5rem; }
.ordres-joues li { break-inside: avoid; }
.evenements { margin-bottom: .6rem; display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 22rem), 1fr)); gap: .6rem; align-items: start; }
.evenement { border: 1px solid var(--border); border-radius: .5rem; padding: .55rem .7rem; font-size: .93rem; }
.evenement.mien { border-color: var(--accent); }
.evenement ul { margin: 0; }
body.page .tableau { margin-bottom: .6rem; }
body.page .tableau table { font-size: .93rem; }
.tableau .total > * { font-weight: 700; border-top: 2px solid var(--border); }
/* Tables et fiches des écrans autour de la carte. */
.tableau th, .tableau td, .referee-table th, .referee-table td { padding: .55rem .7rem; }
.tableau thead th, .referee-table thead th { background: var(--tile); color: #c5d3e1; font-weight: 600; }
.referee-table tr.moi > * { background: var(--active); color: var(--accent); }
.deux { display: grid; grid-template-columns: minmax(14rem, 19rem) minmax(0, 1fr); gap: .8rem; align-items: start; }
.liste-choix { list-style: none; padding: 0; margin: 0; }
.liste-choix a { display: block; padding: .6rem .8rem; border-radius: .5rem; color: #edf5fb; text-decoration: none; }
.liste-choix a:hover { background: var(--tile); } .liste-choix a[aria-current] { background: var(--active); }
.liste-choix a[aria-current] strong { color: var(--accent); }
.liste-choix small { display: block; color: var(--muted); font-size: .87rem; }
.send-orders { display: flex; flex-wrap: wrap; gap: .6rem 1rem; align-items: center; justify-content: flex-start; margin: .8rem 0; }
.titre-fiche { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .9rem; margin-bottom: .5rem; }
.titre-fiche h2 { margin: 0; font-size: 1.5rem; } .titre-fiche .bouton { margin-left: auto; }
.vers-liste { display: none; }
.deux > section .volet section { border: 0; padding: 0; background: none; }
.recu { border: 1px solid #2c6b52; background: #102b2b; border-radius: .6rem; padding: .7rem .9rem; margin: .5rem 0; }
.ligne-partie p { margin: 0; }
.recu strong { color: #7ce6ac; }
.lignes-parties { display: grid; }
.ligne-partie { display: grid; grid-template-columns: minmax(10rem, 1.3fr) 1fr 1.3fr auto; gap: .3rem 1rem; align-items: center; padding: .8rem 0; margin: 0; }
.ligne-partie + .ligne-partie, .lignes-parties > details + details { border-top: 1px solid var(--border); }
.ligne-partie small { display: block; color: var(--muted); }
.lignes-parties > details > summary { display: grid; grid-template-columns: minmax(9rem, 1.3fr) 7rem 1fr 1.3fr auto; gap: .3rem 1rem; align-items: center; min-height: 3.4rem; list-style: none; }
.lignes-parties > details > summary::-webkit-details-marker { display: none; }
.lignes-parties summary .icone { width: 1.2rem; height: 1.2rem; color: var(--accent); } .lignes-parties details[open] > summary .icone { transform: rotate(180deg); }
.lignes-parties > details[open] { padding-bottom: 1rem; }
.lignes-parties .enrollment { max-width: none; border: 0; padding: 0; background: none; }
.actions-compte { display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; }
.actions-compte .order-form { margin: 0; } .bouton:focus-visible { outline: 3px solid #ffc478; } .actions-compte :is(button, .bouton) { min-height: 2.3rem; font-size: .9rem; padding: .2rem .7rem; text-decoration: none; }
.bande-tours { display: flex; flex-wrap: wrap; gap: .4rem; margin: .7rem 0; }
.bande-tours > * { display: grid; place-items: center; flex: 0 1 4rem; min-width: 2.9rem; min-height: 2.8rem; font-family: var(--mono, ui-monospace, monospace); font-weight: 650; border-radius: .45rem; background: var(--tile); color: #c5d3e1; text-decoration: none; }
.bande-tours [aria-current] { background: var(--accent); color: #091220; }
body.page :is(main, .volet) > .enrollment { margin-inline: 0; }
.enrollment .order-form label:has(input[type=checkbox]) { display: flex; align-items: center; gap: .5rem; }
.accords, .order-form fieldset.accords { border: 1px solid var(--border); border-radius: .5rem; }
.accords label { margin: .25rem 0; }
@media (max-width: 85rem) {
  #entete nav a .icone, .menu-outils > summary > .icone:not(.chevron) { display: none; }
  .menu-outils > div a .icone { display: block !important; }
  .envoyer { flex: 0 1 auto; min-width: 0; }  /* Avec une police large, son texte passe à la ligne au lieu d'élargir l'écran. */
  .barre { gap: .4rem 1.2rem; } #entete nav { gap: 0 1.1rem; } .marque { font-size: 1.3rem; }
  .bandeau { gap: .2rem 1rem; font-size: .9rem; } .tour-lu { gap: .5rem; } .retour + .partie { padding-left: 1rem; }
  .onglets > label { margin-right: 1.1rem; }
}
@media (max-width: 68rem) { .bandeau .qui { display: none; } #entete nav { gap: 0 .85rem; } .barre { gap: .4rem .9rem; } .sortir button { padding: .3rem .8rem; } }
@media (min-width: 60.01rem) { #menu, .plateau > .bascule { display: none; } }  /* Sans effet ici : le clavier ne s'y arrête pas. */
@media (max-width: 60rem) {
  /* Téléphone et petite tablette : le menu se replie ; la fiche devient une feuille sous la carte. */
  .barre { min-height: 3.9rem; gap: .6rem; } .marque { margin-right: auto; min-width: 0; } .marque span { overflow: hidden; text-overflow: ellipsis; } .ouvrir-menu { flex: none; }
  .ouvrir-menu { display: grid; place-items: center; width: 2.75rem; height: 2.75rem; border: 1px solid #46607a; border-radius: .55rem; background: var(--tile); cursor: pointer; order: 3; }
  #entete nav { display: none; position: absolute; top: 100%; left: 0; right: 0; flex-direction: column; padding: .5rem 1rem 1rem; background: var(--panel); border-bottom: 1px solid var(--border);
    box-shadow: 0 1rem 2rem #000a; }
  #entete nav { max-height: calc(100vh - 3.9rem); max-height: calc(100dvh - 3.9rem); overflow-y: auto; } #entete nav > * { flex: none; }
  #menu:checked ~ nav { display: flex !important; } #menu:checked + .ouvrir-menu { background: var(--active); color: var(--accent); }
  #menu:focus-visible + .ouvrir-menu { outline: 3px solid #ffc478; }
  #entete nav a, .menu-outils > summary { min-height: 3rem; border: 0; } #entete nav a .icone, .menu-outils > summary > .icone { display: block !important; }
  .menu-outils { display: block; } .menu-outils > div { position: static; border: 0; box-shadow: none; background: none; padding: 0 0 0 1.4rem; }
  .bandeau { min-height: 2.6rem; font-size: .87rem; gap: .2rem .9rem; } .bandeau .qui, .ordres-du, .rapport-lu { display: none; } nav .qui.replie { display: block; order: -1; padding: .5rem 0; border-bottom: 1px solid var(--border); }
  .rapport-lu:last-of-type { display: inline-flex; } .tour-lu .icone.fleche { display: none; }
  .bandeau > .tour-lu { flex: none; gap: .4rem; margin: 0 !important; } .bandeau > .etat time { overflow: hidden; text-overflow: ellipsis; }
  .bandeau .partie { overflow: hidden; text-overflow: ellipsis; } .bandeau > .retour { flex: none; } .bandeau > .partie { flex: 0 20 auto; min-width: 2.5rem; } .bandeau > .etat { flex: 0 1 auto; min-width: 0; }
  .bandeau .sortir { display: none; } .sortir.replie { display: block; padding-top: .4rem; } #entete nav > .rentrer { display: flex; }
  /* En partie, le nom de la partie prend la place du logo ; l'échéance et le rapport restent dessous. */
  .partie-etroite { display: block; order: 1; flex: 0 20 auto; margin: 0 auto 0 0; min-width: 0; overflow: hidden; line-height: 1.25; } .partie-etroite strong { display: block; font-size: 1.15rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .partie-etroite small { color: var(--muted); }
  .barre:has(.partie-etroite) .ouvrir-menu { order: 0; border: 0; background: none; } .barre:has(.partie-etroite) :is(.marque), #entete:has(.partie-etroite) .bandeau > :is(.retour, .partie) { display: none; } .barre:has(.partie-etroite) .envoyer { order: 2; min-width: min-content; }
  #entete:has(.partie-etroite) .bandeau { justify-content: space-between; flex-wrap: nowrap; } #entete:has(.partie-etroite) .bandeau > .etat { order: -1; flex: 0 1 auto; } #entete:has(.partie-etroite) .tour-lu > :not(.rapport-lu) { display: none; }
  body.jeu { min-height: 0; }
  .plateau { display: flex; flex-direction: column; gap: 0; padding: 0; }
  #carte { flex: 1 1 0; border: 0; border-radius: 0; position: relative; } #dessin { min-height: 0; }
  #panneau { flex: 0 0 auto; height: 50%; border-width: 1px 0 0; border-radius: 0; padding: 0 1rem; }
  #panneau > .onglets > .volet, .pied-panneau { margin-inline: -1rem; padding-inline: 1rem; } #panneau > .onglets > .volet { flex-basis: calc(100% + 2rem); }
  #reglages { flex-wrap: nowrap; padding: .55rem .7rem; padding-right: 7rem; gap: .5rem; } #reglages > .menu-carte, #reglages > .tout-voir { display: none; }
  .recherche kbd { display: none; }
  .petits-outils { display: flex; gap: .4rem; position: absolute; z-index: 2; right: 0; top: 0; padding: .55rem .7rem .3rem 0; }
  .petits-outils .outil { width: 2.75rem; height: 2.75rem; background: var(--tile); border: 1px solid #46607a; border-radius: .55rem; } .petits-outils .bascule:checked + .outil { background: var(--active); color: var(--accent); border-color: var(--accent); }
  #carte:has(#voir-reglages:checked) #reglages { flex-wrap: wrap; } #carte:has(#voir-reglages:checked) .recherche { flex-basis: 100%; }
  #carte:has(#voir-reglages:checked) :is(#reglages > .menu-carte, #reglages > .tout-voir) { display: block; } #carte:has(#voir-reglages:checked) #reglages > .tout-voir { display: flex; } #carte:has(#voir-reglages:checked) #reglages { margin-right: 0; }
  #carte:has(.menu-carte[open]) { overflow: visible; z-index: 3; } .menu-carte { position: static; } .menu-carte > div { left: .7rem !important; right: .7rem !important; top: auto; max-height: 60vh; overflow: auto; }
  .legende-guide > div { bottom: .7rem; width: auto; }
  #legende { display: none; } #carte:has(#voir-legende:checked) #legende { display: block; }
  .reperes-bord { inset: .5rem; } .zoom { right: .8rem; bottom: .8rem; }
  .poignee { display: flex; gap: .4rem; justify-content: center; background: var(--panel); border-top: 1px solid var(--border); padding: .4rem .6rem 0; }
  .poignee label { flex: 1 1 0; display: flex; align-items: center; justify-content: center; gap: .4rem; min-height: 2.6rem; border-radius: .5rem; background: var(--tile); font-size: .9rem; font-weight: 600; cursor: pointer; }
  .poignee .icone { width: 1.1rem; height: 1.1rem; }
  #feuille-basse:checked ~ .poignee .vers-basse, #feuille-mi:checked ~ .poignee .vers-mi, #feuille-haute:checked ~ .poignee .vers-haute { display: none; }
  .bascule:focus-visible ~ .poignee { outline: 3px solid #ffc478; outline-offset: -3px; }
  #feuille-basse:checked ~ #panneau { display: none; }
  #feuille-basse:checked ~ .poignee { padding-bottom: .4rem; }
  .plateau:has(#feuille-haute:checked) #carte { display: none; } #feuille-haute:checked ~ #panneau { flex: 1 1 0; min-height: 0; }
  .deux { grid-template-columns: minmax(0, 1fr); }
  /* La fiche d'un monde relu se colle au bas de l'écran : la carte reste visible au-dessus. */
  .relecture.ouverte { grid-template-columns: minmax(0, 1fr); } #fiche { position: sticky; bottom: 0; z-index: 2; max-height: 48vh; box-shadow: 0 -.6rem 1.5rem #000a; }
  /* Une liste d'utilisateurs se lit en fiches : les actions ne sortent jamais de l'écran. */
  .en-fiches thead { display: none; } .en-fiches :is(table, tbody, tr) { display: block; } .en-fiches tr { border-top: 1px solid var(--border); padding: .6rem 0; }
  .en-fiches td { display: inline-block; border: 0; padding: .15rem .7rem .15rem 0; } .en-fiches :is(td:first-child, td:last-child) { display: block; }
  .en-fiches td[data-titre]::before { content: attr(data-titre) " "; color: var(--muted); }
  .deux.choisi > .liste { display: none; } .vers-liste { display: inline-block; } .deux:not(.choisi) > .detail-joueur { display: none; }
}
@media (max-width: 60rem) and (max-height: 30rem) and (orientation: landscape) {
  /* Téléphone couché : la carte et la fiche côte à côte. */
  .bandeau { display: none; } .plateau { display: grid; grid-template-columns: minmax(0, 1fr) minmax(17rem, 45%); }
  .poignee, .plateau > .bascule { display: none; } #panneau, .plateau #panneau { display: block !important; height: auto; border-width: 0 0 0 1px; } .plateau #carte { display: flex !important; }
}
@media (max-width: 30rem) {
  .marque { font-size: 1.15rem; gap: .5rem; } .logo { width: 2.3rem; } #entete:has(.envoyer) .marque span, .bandeau .retour span { position: absolute; clip-path: inset(50%); width: 1px; height: 1px; overflow: hidden; }
  .retour { min-width: 1.6rem; min-height: 2.4rem; } .bandeau { gap: .3rem; } .etat { gap: .3rem; } .bandeau > .partie { border: 0; padding: 0; } .envoyer { gap: .5rem; min-height: 2.9rem; padding: .25rem .7rem; font-size: .92rem; } .envoyer .chevron { display: none; } .envoyer small { font-size: .78rem; }
  .bandeau { justify-content: space-between; font-size: .82rem; } .bandeau > .etat, .bandeau > .etat * { white-space: normal; } .jusque { display: none; }
  .monde-tete { gap: .4rem; } .monde-tete h2 { font-size: 1.35rem !important; } .planete { width: 3.4rem; height: 3.4rem; }
  .sous-onglets label { margin-right: 1.1rem; } .onglets > label { margin-right: 1.2rem; }
  .tuile { min-height: 4rem; padding: .45rem .6rem; column-gap: .55rem; } .exemples.map { grid-template-columns: 1fr 1fr; }
}
@media (prefers-reduced-motion: no-preference) { .map .monde { transition: opacity .15s; } }
""" + SCREEN_STYLE

SCRIPT = r"""
(() => {
  "use strict";
  const $ = (choix, dans = document) => dans.querySelector(choix);
  const tous = (choix, dans = document) => [...dans.querySelectorAll(choix)];
  const carte = $("#dessin");
  let echelle = 1;

  const heures = () => {
    for (const t of tous("time[datetime]")) {
      const d = new Date(t.dateTime);
      if (isNaN(d)) continue;
      t.title = t.textContent;  // L'heure UTC reste lisible au survol.
      t.textContent = d.toLocaleString("fr-FR", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
    }
    for (const fin of tous(".echeance time")) {
      const reste = Math.floor((new Date(fin.dateTime) - Date.now()) / 60000);
      if (reste >= 0) fin.textContent += reste >= 1440 ? ` (dans ${Math.floor(reste / 1440)} j ${Math.floor(reste % 1440 / 60)} h)`
      : reste >= 60 ? ` (dans ${Math.floor(reste / 60)} h ${String(reste % 60).padStart(2, "0")})` : ` (dans ${reste} min)`;
    }
  };
  const devoiler = () => tous(".avec-script").forEach(e => { e.hidden = false; });
  heures(); devoiler();
  document.addEventListener("click", e => {
    for (const menu of tous(".menu-outils[open], .menu-carte[open], .plein-ecran[open]")) if (!menu.contains(e.target)) menu.open = false;
    const menu = $("#menu");
    if (menu?.checked && !e.target.closest("#entete")) menu.checked = false;
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") { tous(".menu-outils[open], .menu-carte[open], .plein-ecran[open]").forEach(m => { m.open = false; }); if ($("#menu")) $("#menu").checked = false; }
  });
  // Le sommaire d'un compte rendu montre la rubrique qu'on lit.
  const rubriques = tous(".sommaire a[href^='#']").map(a => [a, $(a.getAttribute("href"))]).filter(([, r]) => r);
  if (rubriques.length) {
    const lire = () => {
      const vue = rubriques.filter(([, r]) => r.getBoundingClientRect().top < innerHeight / 3).pop() || rubriques[0];
      for (const [a] of rubriques) if (a === vue[0]) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
    };
    lire(); addEventListener("scroll", lire, { passive: true });
  }
  $("#choix-tour")?.addEventListener("change", e => e.target.form.submit());
  if (!carte) return;

  const dessin = () => $("svg", carte);
  const taille = () => { const v = dessin()?.viewBox.baseVal; return v ? [v.width, v.height] : [1, 1]; };
  const appliquer = () => {
    const [l, h] = taille(), s = dessin();
    if (!s) return;
    s.setAttribute("width", l * echelle); s.setAttribute("height", h * echelle);
  };
  const zoomer = (facteur, x = carte.clientWidth / 2, y = carte.clientHeight / 2) => {
    const avant = echelle, s = dessin();
    if (!s) return;
    const r = s.getBoundingClientRect(), c = carte.getBoundingClientRect();
    const px = (x + c.left - r.left) / avant, py = (y + c.top - r.top) / avant;
    echelle = Math.min(3, Math.max(.15, echelle * facteur));
    appliquer();
    carte.scrollLeft = px * echelle - x; carte.scrollTop = py * echelle - y;
  };
  const recentrer = () => {
    const m = $('[aria-current="true"], .etape', carte);
    if (!m) return;
    const r = m.getBoundingClientRect(), c = carte.getBoundingClientRect();
    carte.scrollLeft += r.left + r.width / 2 - c.left - c.width / 2;
    carte.scrollTop += r.top + r.height / 2 - c.top - c.height / 2;
  };
  const visible = () => {
    const m = $('[aria-current="true"]', carte);
    if (!m) return true;
    const r = m.getBoundingClientRect(), c = carte.getBoundingClientRect();
    return r.left >= c.left && r.right <= c.right && r.top >= c.top && r.bottom <= c.bottom;
  };

  // Un ordre ouvert qui vise un monde : le clic sur la carte choisit la destination.
  const cible = () => {
    const ordre = tous(".choix.vers-monde:checked").find(c => c.offsetParent);  // Sans boîte affichée, son icône est repliée.
    return ordre ? $("select[name=cible]", ordre.nextElementSibling.nextElementSibling) : $(".saisie.vers-monde select[name=cible]");
  };
  const montrer = () => {
    const s = cible(), choix = s ? new Set([...s.options].map(o => o.value)) : new Set();
    for (const m of tous(".monde", carte)) m.classList.toggle("cible", choix.has(m.dataset.monde));
  };

  // Une quantité se règle aussi au doigt ; « Max » suit ce que le rapport publie.
  let rang = 0;
  const quantites = () => {
    for (const champ of tous(".saisie-ordre input[name=quantite]")) {
      const max = Number(champ.closest(".saisie-ordre").dataset.max || 0), pas = document.createElement("span");
      const nom = champ.closest("label");
      pas.className = "pas"; champ.id ||= `quantite-${++rang}`; nom.htmlFor = champ.id;
      if (max) { const borne = document.createElement("small"); borne.textContent = `${max} au maximum`; nom.append(borne); }
      for (const [texte, nom, agir] of [["−", "Un de moins", () => champ.stepDown()], ["+", "Un de plus", () => champ.stepUp()],
        ...(max ? [["Max", `Le maximum : ${max}`, () => { champ.value = max; }]] : [])]) {
        const b = document.createElement("button");
        b.type = "button"; b.textContent = texte; b.setAttribute("aria-label", nom);
        b.addEventListener("click", () => { champ.value ||= 0; agir(); });
        pas.append(b);
      }
      nom.after(pas); pas.firstChild.after(champ);
    }
  };

  let demande = 0, ecrit = false, depose = null;
  const poser = (texte, adresse, empiler) => {
    const page = new DOMParser().parseFromString(texte, "text/html");
    if (!$("#dessin", page) || !$("#panneau", page)) { location.assign(adresse); return; }
    const x = carte.scrollLeft, y = carte.scrollTop;
    // Après un ordre préparé sur le même monde, l'œil reste où il était, et l'icône ouverte le reste.
    const monde = () => $('[aria-current="true"]', carte)?.dataset.monde, ici = monde(), ouverte = $(".bascule[name=piece]:checked")?.id;
    const volets = [$("#panneau"), document.scrollingElement], hauts = volets.map(v => v.scrollTop);
    const repere = tous(".monde", carte).find(m => m.dataset.monde !== depose), avant = repere?.getBoundingClientRect();
    depose = null;
    for (const id of ["entete", "recherche", "dessin", "legende", "placement", "fin-placement", "panneau"]) {
      const neuf = $("#" + id, page), vieux = $("#" + id);
      if (neuf && vieux) vieux.replaceChildren(...neuf.childNodes);
    }
    document.title = page.title;
    if (empiler) history.pushState(null, "", adresse);
    appliquer(); carte.scrollLeft = x; carte.scrollTop = y;
    // Une rangée ajoutée au bord ne doit pas faire sauter la carte sous le doigt.
    const apres = repere && $(`.monde[data-monde="${CSS.escape(repere.dataset.monde)}"]`, carte)?.getBoundingClientRect();
    if (apres) { carte.scrollLeft += apres.left - avant.left; carte.scrollTop += apres.top - avant.top; }
    if (!visible()) recentrer();
    const reste = ecrit && ici && ici === monde();
    const rouvrir = reste && ouverte && document.getElementById(ouverte);
    if (rouvrir) rouvrir.checked = true;
    volets.forEach((v, i) => { v.scrollTop = reste ? hauts[i] : i ? v.scrollTop : 0; });
    const vise = $("#panneau .vise");
    if (vise && !reste) vise.scrollIntoView({ block: "nearest" });
    heures(); devoiler(); quantites(); montrer();
  };
  const aller = async (adresse, options, empiler = true) => {
    const numero = ++demande;
    $("#panneau").setAttribute("aria-busy", "true");
    try {
      const reponse = await fetch(adresse, options);
      const texte = await reponse.text();
      if (numero !== demande) return;
      if (!reponse.ok) { location.assign(options ? location.href : adresse); return; }
      poser(texte, reponse.url, empiler);
    } catch { location.assign(options ? location.href : adresse); }
    finally { if (numero === demande) $("#panneau").removeAttribute("aria-busy"); }
  };
  const interne = a => new URL(a, location.href).pathname === location.pathname;

  let glisse = null, bouge = false, porte = null;
  // Les traits attachés au monde porté : leurs bouts suivent, une amorce de bord suit en entier.
  const attaches = ident => tous("[data-a]", carte).filter(n => n.dataset.a === ident || n.dataset.b === ident).map(n => {
    const bout = n.dataset.a === ident ? "1" : "2", x = Number(n.getAttribute("x" + bout)), y = Number(n.getAttribute("y" + bout));
    return (dx, dy) => {
      if ("b" in n.dataset) { n.setAttribute("x" + bout, x + dx); n.setAttribute("y" + bout, y + dy); }
      else n.setAttribute("transform", `translate(${dx} ${dy})`);
    };
  });
  const porter = (dx, dy) => {
    porte.m.setAttribute("transform", `translate(${dx} ${dy})`);
    porte.traits ??= attaches(porte.m.dataset.monde);
    porte.traits.forEach(suivre => suivre(dx, dy));
  };
  // Mode « Déplacer les mondes » : le monde suit le pointeur et se pose sur la case libre qui est dessous.
  const poserMonde = e => {
    const { m } = porte, jeton = $("#placer")?.dataset.jeton;
    const libre = document.elementsFromPoint(e.clientX, e.clientY).map(n => n.closest(".case")).find(Boolean);
    m.classList.remove("glissant");
    const pose = bouge && libre && jeton && !ecrit;
    if (bouge && !pose) porter(0, 0);
    porte = null;
    if (!pose) return;
    depose = m.dataset.monde; ecrit = true;
    const champs = new URLSearchParams({ jeton, monde: m.dataset.monde, x: libre.dataset.x, y: libre.dataset.y });
    aller(location.pathname + "/placer", { method: "POST", body: champs }).finally(() => { ecrit = false; });
  };
  document.addEventListener("click", e => {
    if (bouge) { e.preventDefault(); bouge = false; return; }
    const outil = e.target.closest("[data-zoom], [data-recentrer], [data-tout]");
    if (outil) {
      if (outil.dataset.zoom) zoomer(Number(outil.dataset.zoom));
      else if ("tout" in outil.dataset) {
        echelle = Math.min(1.5, ajuster()); appliquer();
      } else recentrer();
      return;
    }
    const icone = e.target.closest(".tuile, .outil, .geste[for], .sous-onglets label:not(.fermer)"), choisie = icone && document.getElementById(icone.htmlFor);
    if (choisie?.checked) {  // Un second clic sur une icône ouverte la referme.
      e.preventDefault();
      if (choisie.name === "piece") $("#p-aucune").checked = true; else choisie.checked = false;
      montrer(); return;
    }
    const lien = e.target.closest("a");
    if (!lien || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    const adresse = lien.getAttribute("href"), monde = lien.dataset.monde, choix = cible();
    if (monde && choix && [...choix.options].some(o => o.value === monde)) {
      e.preventDefault(); choix.value = monde;
      const suite = $("input[name=quantite], button", choix.form);
      if (suite) suite.focus();
      return;
    }
    if (!adresse || adresse.startsWith("#") || !interne(adresse)) return;
    e.preventDefault(); aller(adresse);
    if (monde && $("#feuille-basse")?.checked) $("#feuille-mi").checked = true;  // Sur un téléphone, choisir un monde rouvre sa fiche.
  });
  document.addEventListener("submit", e => {
    const f = e.target, action = f.getAttribute("action");
    if (f.closest("#entete") || !new URL(action, location.href).pathname.startsWith(location.pathname)) return;
    e.preventDefault();
    if (ecrit) return;  // Un double clic ne prépare pas deux fois le même ordre.
    const champs = new URLSearchParams(new FormData(f));
    if (f.method === "get") aller(action + "?" + champs);
    else { ecrit = true; aller(action, { method: "POST", body: champs }).finally(() => { ecrit = false; }); }
  });
  addEventListener("popstate", () => aller(location.href, undefined, false));
  let clavier = false;  // Le dernier geste : ":focus-visible" ne le dit pas de la même façon dans Safari.
  addEventListener("keydown", () => { clavier = true; }, true);
  addEventListener("pointerdown", () => { clavier = false; }, true);
  document.addEventListener("change", e => {
    // Choisi à la souris ou au doigt, le mode se lit aussitôt sur la carte ; au clavier, les flèches passent par chacun.
    if (e.target.name === "mode" && !clavier) e.target.closest("details").open = false;
    if (!e.target.matches(".bascule")) return;
    if (e.target.name === "feuille") requestAnimationFrame(recentrer);  // La place laissée à la carte vient de changer.
    if (e.target.name === "piece") tous(".choix:checked").forEach(c => { c.checked = false; });
    montrer();
  });

  carte.addEventListener("pointerdown", e => {
    bouge = false;
    if (e.button || !e.isPrimary) return;
    const m = e.target.closest(".mobile");
    if (m) { porte = { m, x: e.clientX, y: e.clientY }; return; }
    if (e.pointerType === "touch") return;
    glisse = [e.clientX, e.clientY, carte.scrollLeft, carte.scrollTop];
  });
  addEventListener("pointermove", e => {
    if (porte && e.isPrimary) {
      const dx = e.clientX - porte.x, dy = e.clientY - porte.y;
      if (!bouge && Math.hypot(dx, dy) < 6) return;
      bouge = true; porte.m.classList.add("glissant");
      porter(dx / echelle, dy / echelle);
      return;
    }
    if (!glisse) return;
    const dx = e.clientX - glisse[0], dy = e.clientY - glisse[1];
    if (!bouge && Math.hypot(dx, dy) < 6) return;
    bouge = true; carte.classList.add("glisse");
    carte.scrollLeft = glisse[2] - dx; carte.scrollTop = glisse[3] - dy;
  });
  // Au doigt, la carte défile, sauf quand le geste part d'un monde à déplacer.
  let doigt = false;
  carte.addEventListener("touchstart", e => { doigt = e.touches.length === 1 && !!e.target.closest(".mobile"); }, { passive: true });
  carte.addEventListener("touchmove", e => { if (doigt) e.preventDefault(); }, { passive: false });
  addEventListener("pointercancel", () => {
    if (porte && bouge) { porter(0, 0); porte.m.classList.remove("glissant"); }
    porte = glisse = null; bouge = false;
  });
  addEventListener("pointerup", e => {
    if (!e.isPrimary) return;
    if (porte) poserMonde(e);
    glisse = null; carte.classList.remove("glisse");
    setTimeout(() => { bouge = false; });
  });
  carte.addEventListener("dragstart", e => e.preventDefault());
  carte.addEventListener("wheel", e => {
    if (e.shiftKey) return;
    e.preventDefault();
    const c = carte.getBoundingClientRect();
    zoomer(Math.exp(-Math.max(-60, Math.min(60, e.deltaY)) / 300), e.clientX - c.left, e.clientY - c.top);
  }, { passive: false });
  document.addEventListener("keydown", e => {
    // Dans un champ, Échap garde son sens : il ne ferme pas la fiche.
    const saisie = document.activeElement.matches("select, textarea, input:not([type=radio], [type=checkbox])");
    const ouverte = e.key === "Escape" && !saisie && $(".bascule[name=piece]:checked:not(#p-aucune)");
    if (ouverte) {
      $("#p-aucune").checked = true; tous(".choix:checked").forEach(c => { c.checked = false; });
      ouverte.focus(); montrer(); return;
    }
    // Safari arrête les flèches au premier formulaire rencontré : on passe donc soi-même à la tuile ou à l'ordre voisin.
    const pas = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key], bouton = e.target;
    if (pas && bouton.matches?.("#panneau .bascule[type=radio]") && !(e.ctrlKey || e.metaKey || e.altKey)) {
      const groupe = tous("#panneau .bascule[type=radio]").filter(r => r.name === bouton.name && r.getClientRects().length);
      const voisin = groupe[(groupe.indexOf(bouton) + pas + groupe.length) % groupe.length];
      e.preventDefault();
      if (voisin && voisin !== bouton) { voisin.checked = true; voisin.focus(); voisin.dispatchEvent(new Event("change", { bubbles: true })); }
      return;
    }
    if (e.key === "/" && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) {
      const c = $(".recherche input[type=search]");
      if (c) { e.preventDefault(); c.focus(); c.select(); }
    }
  });
  document.addEventListener("input", e => {
    if (e.target.id !== "filtre-texte") return;
    const mots = e.target.value.toLocaleLowerCase("fr").split(/\s+/).filter(Boolean);
    for (const li of tous(".flottes li")) {
      const t = li.textContent.toLocaleLowerCase("fr");
      li.hidden = !mots.every(m => t.includes(m));
    }
  });
  const ajuster = () => {
    const [l, h] = taille();
    return Math.min((carte.clientWidth - 6) / l, (carte.clientHeight - 6) / h);
  };
  echelle = Math.min(1.2, Math.max(.75, ajuster())); appliquer(); recentrer(); quantites(); montrer();
})();
"""


def _digest(text: str) -> str:
    return b64encode(sha256(text.encode("utf-8")).digest()).decode("ascii")


POLICY = (f"default-src 'none'; style-src 'sha256-{_digest(BOARD_STYLE)}'; script-src 'sha256-{_digest(SCRIPT)}'; "
          "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


def page(title: str, body: str) -> str:
    return ('<!doctype html><html lang="fr"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>Nebula · {escape(title)}</title><style>{BOARD_STYLE}</style></head>'
            f'{body}<script>{SCRIPT}</script></html>')
