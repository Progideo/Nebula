"""Enveloppe de l'écran de jeu : feuille de style et script de confort, tous deux autorisés par empreinte (NBL-D371).

Sans script, chaque écran reste complet : liens et formulaires ordinaires. Le script ne fait que garder la vue de la carte
pendant la navigation, zoomer, filtrer, choisir une destination d'un clic et afficher les heures locales.
"""

from base64 import b64encode
from hashlib import sha256
from html import escape

from ._report_html import STYLE

_RINGS = "".join(
    f'#carte:has(#couronnes option[value="{n}"]:checked) .monde:not([aria-current], '
    f'{", ".join(f".d{d}" for d in range(1, n + 1))}) {{ opacity: .28; }}\n' for n in range(1, 9))

BOARD_STYLE = STYLE + """
body.jeu, body.page { max-width: none; margin: 0; padding: 0; }
body.page main { max-width: 84rem; margin: 0 auto; padding: 1.4rem clamp(.8rem, 2.5vw, 2rem) 3rem; }
body.page section { margin-bottom: .8rem; }
[hidden] { display: none !important; }
.icone { width: 1.5rem; height: 1.5rem; flex: none; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.cache { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
.bascule { position: absolute; opacity: 0; pointer-events: none; }
/* En-tête (NBL-D492) : la marque, les écrans et l'envoi ; dessous, la partie, le joueur et l'échéance. */
#entete { display: block; margin: 0; padding: 0; border: 0; border-bottom: 1px solid var(--border); border-radius: 0; position: relative; z-index: 5; }
#entete p { margin: 0; }
.barre, .bandeau { display: flex; align-items: center; gap: .4rem 1.4rem; padding: 0 clamp(.7rem, 1.6vw, 1.6rem); }
.barre { min-height: 4rem; }
.bandeau { min-height: 2.7rem; border-top: 1px solid var(--border); font-size: .93rem; color: var(--muted); }
#entete nav { display: flex; flex: 1 1 auto; flex-wrap: nowrap; align-items: stretch; align-self: stretch; gap: 0 clamp(.7rem, 1.5vw, 1.6rem); }
#entete nav a, .menu-outils > summary { display: flex; align-items: center; gap: .5rem; color: #c5d3e1; text-decoration: none; border-bottom: 3px solid transparent;
  border-top: 3px solid transparent; white-space: nowrap; cursor: pointer; list-style: none; }
#entete nav .icone { width: 1.35rem; height: 1.35rem; }
.menu-outils > summary::-webkit-details-marker { display: none; }
#entete nav a:hover, .menu-outils > summary:hover { color: #fff; }
#entete nav > a[aria-current], .menu-outils.ici > summary { color: var(--accent); border-bottom-color: var(--accent); font-weight: 650; }
.menu-outils { display: flex; position: relative; }
.non-lus { display: inline-grid; place-items: center; position: relative; min-width: 1.35rem; height: 1.35rem; padding: 0 .3rem; border-radius: .7rem; background: #ffc478; color: #091220; font-size: .8rem; font-weight: 800; }
.ouvrir-menu { position: relative; } .ouvrir-menu .point { position: absolute; top: .35rem; right: .35rem; width: .65rem; height: .65rem; border-radius: 50%; background: #ffc478; }
.suite { display: flex; flex-wrap: wrap; align-items: center; gap: .3rem .8rem; margin: .5rem 0; } p.suite { color: #7ce6ac; font-size: .93rem; }
.menu-outils > summary { height: 100%; }
#entete nav .chevron { width: 1rem; height: 1rem; }
.menu-outils > div { position: absolute; top: 100%; left: -1rem; min-width: 14rem; padding: .4rem; background: var(--tile); border: 1px solid #3f5a76; border-radius: .6rem;
  box-shadow: 0 .8rem 2rem #0009; }
.menu-outils > div a { min-height: 2.75rem; padding: 0 .7rem; border: 0; border-radius: .4rem; }
.menu-outils > div a:hover, .menu-outils > div a[aria-current] { background: var(--active); color: var(--accent); }
.ouvrir-menu, .replie, #entete nav > .rentrer { display: none; }
.bandeau > * { white-space: nowrap; }
.bandeau .etat { white-space: normal; }
.bandeau .retour { display: inline-flex; align-items: center; gap: .4rem; color: #c5d3e1; text-decoration: none; }
.bandeau .icone { width: 1.15rem; height: 1.15rem; }
.partie { font-weight: 700; color: #edf5fb; }
.retour + .partie { border-left: 1px solid var(--border); padding-left: 1.4rem; }
.etat { display: flex; align-items: center; gap: .45rem; margin-left: auto !important; color: #edf5fb; }
.envoyer, .principal, .bouton { display: inline-flex; align-items: center; justify-content: center; gap: .5rem; min-height: 2.5rem; border-radius: .5rem; padding: .35rem 1rem;
  text-decoration: none; }
.principal, a.principal, button.principal { background: var(--accent); color: #091220; font-weight: 700; border-color: var(--accent); }
.envoyer { flex: none; font-weight: 700; line-height: 1.2; min-height: 2.75rem; color: #091220; }
.envoyer small { display: block; font-weight: 500; font-size: .82rem; }
.envoyer .icone { width: 1.3rem; height: 1.3rem; }
.envoyer.rouge { background: #b3261e; color: #fff; } .envoyer.orange { background: #ffab40; } .envoyer.vert { background: #6fdc8c; }
button.principal:disabled { opacity: .45; cursor: not-allowed; }
.bouton:not(.principal) { background: var(--tile); border: 1px solid #3f5a76; font-weight: 600; }
.referee-table { overflow-x: auto; }
.referee-table table { border-collapse: collapse; }
.referee-table th, .referee-table td { text-align: left; padding: .3rem .6rem; border-bottom: 1px solid var(--border); }
.referee-table .nombre { text-align: right; font-variant-numeric: tabular-nums; }
.referee-table tr.moi { font-weight: 700; }
.univers { overflow: auto; max-height: 80vh; border: 1px solid var(--border); border-radius: .4rem; background: #091220; }
.univers .liens line { stroke: #45617a; stroke-width: 2; } .univers .liens .bord { stroke-dasharray: 5 4; }
.univers .monde rect { stroke: #7d97ab; stroke-width: 1.5; } .univers .monde.trou rect { fill: #000; stroke-dasharray: 3 3; }
.univers text { text-anchor: middle; fill: #091220; font-weight: 700; } .univers .numero { font-size: 15px; } .univers .garnison { font-size: 10px; }
.univers .trajet line { stroke-width: 4; opacity: .75; } .univers .trajet polygon { stroke: #091220; stroke-width: 1; }
.univers .monde rect.combat { fill: none; stroke: #ff5c5c; stroke-width: 3; }
.univers .monde rect[fill="#1b2c3d"] ~ text, .univers .monde.trou text { fill: #edf5fb; }
.univers a { cursor: pointer; } .univers a:hover .monde > rect:not(.combat, .choix), .univers a:focus-visible .monde > rect:not(.combat, .choix) { stroke: #fff; stroke-width: 3; }
.univers .monde rect.choix { fill: none; stroke: #fff; stroke-width: 4; } .univers .monde rect.repere { fill: none; stroke: none; }
.relecture.ouverte { display: grid; grid-template-columns: minmax(0, 1fr) clamp(20rem, 32vw, 27rem); gap: .8rem; align-items: start; }
#fiche { max-height: 80vh; overflow: auto; overflow-wrap: anywhere; padding: .8rem 1rem; border: 1px solid var(--border); border-radius: .5rem; background: var(--tile); }
#fiche h3 { margin: .8rem 0 .3rem; font-size: 1rem; } #fiche h4 { margin: .4rem 0 .1rem; } #fiche .fermer { margin-left: auto; } body.page #fiche .ordres-joues { columns: auto; }
.flottes-vues { list-style: none; padding: 0; } .flottes-vues li { display: flex; gap: .6rem; align-items: start; padding: .35rem 0; border-top: 1px solid var(--border); margin: 0; }
.pastille { flex: none; } .bande-tours.noms > * { padding: 0 .7rem; }
.pastille text { text-anchor: middle; font-size: 13px; font-weight: 700; fill: #091220; }
.tours { display: flex; flex-wrap: wrap; gap: .5rem; align-items: center; margin: .5rem 0; }
.discret { border-color: transparent; background: none; color: var(--muted); font-size: .9rem; font-weight: 500; text-decoration: underline; }
.avis { border: 1px solid currentColor; border-radius: .4rem; padding: .45rem .7rem; }
.avis.ok { color: #7ce6ac; }
/* En bas du panneau : collé en haut, l’avis cachait le nom du monde quand la fiche était défilée. */
#panneau > .avis { position: sticky; bottom: 0; z-index: 1; margin: .6rem 0 0; background: var(--panel); }
body.jeu { display: flex; flex-direction: column; height: 100vh; height: 100dvh; min-height: 38rem; }
#entete { flex: none; }
.plateau { flex: 1 1 auto; min-height: 0; display: grid; grid-template-columns: minmax(0, 1fr) clamp(21rem, 30vw, 28rem); gap: .8rem; padding: .8rem clamp(.6rem, 1.4vw, 1.4rem); }
#carte { padding: 0; display: flex; flex-direction: column; min-height: 0; overflow: hidden; overflow: clip; background: var(--panel); }
#panneau { padding: .8rem 1rem; min-height: 0; overflow: auto; overflow-wrap: anywhere; }
#reglages { flex: none; display: flex; flex-wrap: wrap; gap: .5rem .8rem; align-items: center; padding: .6rem .8rem; font-size: .93rem; }
#reglages select { min-height: 2.3rem; padding: .15rem .3rem; }
.recherche { display: flex; }
.recherche input { border-radius: .5rem 0 0 .5rem; width: 13rem; }
.recherche button { border-radius: 0 .5rem .5rem 0; border-left: 0; padding: 0 .6rem; }
.recherche .icone { width: 1.2rem; height: 1.2rem; display: block; }
.petits-outils, .poignee { display: none; }
.cadre-carte { flex: 1 1 auto; min-height: 0; display: flex; position: relative; border-block: 1px solid var(--border); }
.zoom { position: absolute; right: 1.1rem; bottom: 1.1rem; display: grid; gap: .4rem; }
.zoom button { width: 2.75rem; height: 2.75rem; padding: 0; display: grid; place-items: center; color: #edf5fb; background: #16263ce8; }
.zoom .icone { width: 1.35rem; height: 1.35rem; }
input[type=search], input[type=text], input[type=email], input[type=file], textarea { font: inherit; min-height: 2.5rem; padding: .35rem .7rem;
  border: 1px solid #3f5a76; border-radius: .5rem; background: var(--field); }
.modes { display: flex; border: 1px solid #3f5a76; border-radius: .5rem; padding: 0; margin: 0; overflow: hidden; background: var(--tile); }
.modes legend { position: absolute; clip-path: inset(50%); width: 1px; height: 1px; overflow: hidden; }
.modes label { display: flex; align-items: center; min-height: 2.35rem; padding: 0 .75rem; cursor: pointer; }
.modes label + label { border-left: 1px solid #3f5a76; }
.modes input, .onglets > input, .filtres input { position: absolute; opacity: 0; pointer-events: none; }
.filtres label { display: flex; align-items: center; min-height: 2.35rem; border: 1px solid #3f5a76; border-radius: .5rem; padding: 0 .75rem; cursor: pointer; }
.modes label:has(:checked), .filtres label:has(:checked) { background: var(--active); color: var(--accent); font-weight: 700; }
.modes label:has(:focus-visible), .filtres label:has(:focus-visible), .onglets > input:focus-visible + label { outline: 3px solid #ffc478; outline-offset: -3px; }
#dessin { flex: 1 1 auto; min-height: 0; max-height: none; margin: 0; border: 0; border-radius: 0; }
#dessin.glisse { cursor: grabbing; user-select: none; }
#legende { padding: .55rem .8rem; }
#legende .legend { margin: 0; font-size: .87rem; gap: .25rem 1rem; }
#legende .mark { width: 1.15rem; height: 1.15rem; display: inline-grid; place-items: center; font-size: .8rem; color: #edf5fb; }
#legende .mark.vide { background: none; border: 0; }
#legende .mark.cadre { width: 1rem; height: 1rem; margin: 2px; background: #0f5a57; border: 1.5px solid var(--accent); outline: 1.5px solid var(--accent); outline-offset: 2px; }
#legende .mark.cadre.suppose { background: none; border-color: #a9bcd0; outline: 1.5px dashed #a9bcd0; }
.mode { display: none; }
#carte:has(#mode-general:checked) .m-general, #carte:has(#mode-eco:checked) .m-eco, #carte:has(#mode-mil:checked) .m-mil,
#carte:has(#mode-explo:checked) .m-explo, #carte:has(#mode-tresors:checked) .m-tresors { display: inline; }
#carte:has(#mode-general:checked) #legende .m-general, #carte:has(#mode-eco:checked) #legende .m-eco,
#carte:has(#mode-mil:checked) #legende .m-mil, #carte:has(#mode-explo:checked) #legende .m-explo,
#carte:has(#mode-tresors:checked) #legende .m-tresors { display: flex; }
.map .monde rect { fill: #1b2c3d; stroke: #7d97ab; stroke-width: 2; }
.map .monde.ancien rect { stroke-dasharray: 6 4; fill: #1b2c3d; }
.map .monde.recu rect { stroke: #ffc478; }
.map .monde.signale rect { stroke-dasharray: 2 4; fill: #070e19; }
.map .monde text { font-weight: 600; font-size: 12px; pointer-events: none; }
.map .monde .numero { font-size: 17px; font-weight: 800; }
.map .monde .info { font-size: 11.5px; }
.map .monde .lettre { font-size: 15px; }
/* Monde de départ (NBL-D493) : deux traits fins. Choisi, il les garde ; un trait blanc entoure le tout. */
#carte .monde rect.cadre { fill: #070e19 !important; stroke-width: 2.5; stroke-dasharray: none; }
.map .monde.depart rect { stroke: #dbe6f0; stroke-width: 2.5; }
.map .monde.depart.o-moi rect { stroke: #6de8dc; } .map .monde.depart.o-allie rect { stroke: #9fe08f; } .map .monde.depart.o-autre rect { stroke: #ff9495; }
/* De loin, les traits gardent leur épaisseur : le départ se repère encore sur une carte de 24 joueurs. */
#carte .monde rect.cadre, #carte .monde rect.choix, .map .monde.depart rect { vector-effect: non-scaling-stroke; }
#carte .monde rect.cadre.suppose { stroke-dasharray: 5 4; }
.map .liens line { stroke: #45617a; stroke-width: 2; }
.map .liens .defaut { stroke: #ff9f6b; stroke-width: 3; stroke-dasharray: 7 4; }
.map .liens .bord { stroke-dasharray: 3 3; }
.map .liens .renvoi { font-size: 11px; fill: var(--muted); font-weight: 500; }
.map .trajets polyline { fill: none; stroke-width: 3; }
.map .passe { stroke: #ccb5ff; stroke-dasharray: 2 5; }
.map .passe.mien { stroke: #8fb7ff; }
.map .prevu { stroke: #ffc478; stroke-dasharray: 9 5; }
.map .choisi { stroke: #ffc478; stroke-width: 6 !important; }
#carte:has(#voir-passes:not(:checked)) .passes { display: none; }
.map .pastille { fill: #ffc478; }
.map a.monde .compte, .map a.monde[aria-current="true"] .compte { fill: #091220; font-size: 12px; font-weight: 800; }
#carte:has(#mode-general:checked) .o-moi rect, .mark.o-moi { fill: #0f5a57; background: #0f5a57; }
#carte:has(#mode-general:checked) .o-allie rect, .mark.o-allie { fill: #2c5a26; background: #2c5a26; }
#carte:has(#mode-general:checked) .o-autre rect, .mark.o-autre { fill: #7a2f2f; background: #7a2f2f; }
#carte:has(#mode-general:checked) .o-neutre rect, .mark.o-neutre { fill: #3a4652; background: #3a4652; }
#carte:has(#mode-general:checked) .o-trou rect, .mark.o-trou { fill: #000; background: #000; }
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
.map a.monde[aria-current="true"] rect { stroke: #fff; stroke-width: 5; }
.map a.monde.depart[aria-current="true"] rect { stroke-width: 2.5; }
.map a.monde.depart.o-moi[aria-current="true"] rect { stroke: #6de8dc; }
#carte a.monde rect.choix { fill: #070e19 !important; stroke: #fff !important; stroke-width: 4 !important; stroke-dasharray: none; }
.map a.monde[aria-current="true"] text { fill: #edf5fb; }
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
#panneau h2 { margin-bottom: .2rem; }
#panneau h3 { margin: .2rem 0 .4rem; }
#panneau h4 { margin: .5rem 0 .25rem; font-size: .92rem; }
.tours { font-size: .9rem; }
.onglets { display: flex; flex-wrap: wrap; position: relative; }
.onglets > label { display: flex; align-items: center; min-height: 2.75rem; padding: 0 .75rem; color: #c5d3e1; font-weight: 600; cursor: pointer; border-bottom: 3px solid transparent; }
.onglets > label:hover { color: #fff; }
.onglets > input:checked + label { color: var(--accent); border-bottom-color: var(--accent); }
.volet { display: none; flex-basis: 100%; min-width: 0; padding-top: .8rem; border-top: 1px solid var(--border); margin-top: -1px; }
.generaux > input:nth-of-type(1):checked ~ .volet:nth-of-type(1), .generaux > input:nth-of-type(2):checked ~ .volet:nth-of-type(2), .generaux > input:nth-of-type(3):checked ~ .volet:nth-of-type(3), .generaux > input:nth-of-type(4):checked ~ .volet:nth-of-type(4), .generaux > input:nth-of-type(5):checked ~ .volet:nth-of-type(5), .generaux > input:nth-of-type(6):checked ~ .volet:nth-of-type(6) { display: block; }
#ong-monde:checked ~ #volet-monde, #ong-ordres:checked ~ #volet-ordres, #ong-flottes:checked ~ #volet-flottes,
#ong-rapport:checked ~ #volet-rapport { display: block; }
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
/* Fiche d'un monde (NBL-D414) : une icône est l'étiquette d'un bouton radio ; ce qui la suit s'ouvre quand elle est choisie. */
.fiche { display: grid; gap: .8rem; position: relative; }
.fiche > *, .tuiles > *, .gestes > * { min-width: 0; }
.fiche > p, .fiche h3, .fiche .bloc { margin: 0; }
.fiche h3 { font-size: .9rem; font-weight: 600; color: var(--muted); }
.monde-tete { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem .6rem; }
.monde-tete > div:first-of-type { flex: 1 1 11rem; min-width: 0; }
.monde-tete h2 { font-size: 1.5rem; }
.monde-tete p { margin: 0; font-size: .88rem; line-height: 1.3; }
.planete { width: 3.4rem; height: 3.4rem; flex: none; fill: none; }
.planete circle { fill: #4d5f70; } .p-moi circle { fill: #1f9d92; } .p-neutre circle { fill: #7f90a0; } .p-autre circle { fill: #c25555; }
.p-trou circle { fill: #000; stroke: #a9bcd0; }
.planete .bandes { stroke: #fff; stroke-opacity: .35; stroke-width: 2.5; stroke-linecap: round; }
.planete .ombre { fill: #091220; fill-opacity: .35; }
.planete ellipse { stroke: #a9bcd0; stroke-opacity: .6; stroke-width: 1.5; stroke-dasharray: 58 26; }
.outils { display: flex; gap: .25rem; position: relative; }
.outil, .fermer { display: grid; place-items: center; position: relative; width: 2.75rem; height: 2.75rem; border-radius: .45rem; cursor: pointer; color: #c3d3e0; }
.outil { border: 1px solid var(--border); }
.outil.garni::after { content: ""; position: absolute; top: .3rem; right: .3rem; width: .5rem; height: .5rem; border-radius: 50%; background: #ffc478; }
.bascule:checked + .outil { background: var(--accent); color: #091220; }
.bascule:focus-visible + label, #p-aucune:focus-visible ~ .monde-tete { outline: 3px solid #ffc478; outline-offset: 2px; }
.jauge { display: flex; align-items: center; gap: .6rem; font-size: .9rem; }
.jauge progress { flex: 1 1 auto; min-width: 3rem; height: .65rem; border: 0; border-radius: .35rem; overflow: hidden; background: #070e19; accent-color: #ffc478; }
.jauge progress::-webkit-progress-bar { background: #070e19; }
.jauge progress::-webkit-progress-value { background: #ffc478; }
.jauge progress::-moz-progress-bar { background: #ffc478; }
/* « dense » : le détail prend sa ligne sous l'icône, et les icônes suivantes remontent remplir la leur. */
.tuiles { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); grid-auto-flow: dense; gap: .5rem; position: relative; }
.flottes-tuiles { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.tuile { position: relative; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: .1rem; min-height: 5.4rem;
  padding: .5rem .25rem; text-align: center; line-height: 1.25; background: var(--tile); border: 1px solid #2f4a62; border-radius: .6rem; cursor: pointer; }
.tuile > .icone { width: 1.9rem; height: 1.9rem; }
.tuile strong { font-size: 1.1rem; font-weight: 800; }
.tuile > span:not(.badge) { font-size: .84rem; color: #c3d3e0; }
.tuile:hover, .geste:hover, .outil:hover { border-color: var(--accent); }
.bascule:checked + .tuile { background: #15424a; border-color: var(--accent); box-shadow: inset 0 0 0 1px var(--accent); }
.badge { position: absolute; top: .35rem; right: .35rem; min-width: 1.25rem; height: 1.25rem; padding: 0 .2rem; border-radius: .65rem; background: #ffc478;
  color: #091220; font-size: .76rem; font-weight: 800; line-height: 1.25rem; text-align: center; }
.t-population > .icone { color: #8fc7ff; } .t-industries > .icone { color: #6de8dc; } .t-mp > .icone { color: #ffc478; }
.t-mine > .icone { color: #e0b48a; } .t-defenses > .icone { color: #ccb5ff; } .t-recherche > .icone { color: #7ce6ac; }
.flottes-tuiles .tuile { display: grid; grid-template-columns: auto minmax(0, 1fr); align-content: center; justify-items: start; column-gap: .6rem;
  min-height: 4rem; padding: .45rem .6rem; text-align: left; }
.flottes-tuiles .tuile > .icone { grid-row: span 2; }
.flottes-tuiles .tuile strong { font-size: 1rem; }
.t-mienne > .icone { color: #6de8dc; fill: #0f5a57; } .t-vide > .icone { color: #7d97ab; } .t-tresors > .icone { color: #ffc478; }
.t-etrangere > .icone { color: #ff9495; fill: #7a2f2f; transform: rotate(180deg); }
.signe { width: .95rem; height: .95rem; margin-left: .3rem; vertical-align: -.15rem; color: #ffc478; stroke-width: 2.2; }
.detail { display: none; grid-column: 1 / -1; background: #13253a; border: 1px solid var(--accent); border-radius: .6rem; padding: .6rem .7rem; }
.bascule:checked + .tuile + .detail, .fiche:has(#p-rapport:checked) .d-rapport, .fiche:has(#p-historique:checked) .d-historique,
.fiche:has(#p-notes:checked) .d-notes, .fiche:has(#p-autres:checked) .d-autres,
.fiche:has(#p-envoyer:checked) .d-envoyer { display: block; }
.detail-tete { display: flex; align-items: center; justify-content: space-between; gap: .5rem; }
.fiche .detail-tete h3 { color: #edf5fb; font-size: 1.05rem; font-weight: 700; }
.fermer { margin: -.3rem -.4rem -.3rem 0; }
.detail p { margin: .35rem 0; }
.gestes { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); grid-auto-flow: dense; gap: .4rem; margin-top: .5rem; position: relative; }
.geste { position: relative; display: flex; flex-direction: column; align-items: center; gap: .25rem; min-height: 4.1rem; padding: .45rem .1rem; text-align: center;
  font-size: .82rem; line-height: 1.15; color: #edf5fb; text-decoration: none; background: #16263c; border: 1px solid #45617a; border-radius: .5rem; cursor: pointer; }
.geste > span:not(.cache) { max-width: 100%; overflow-wrap: anywhere; hyphens: auto; }
.bascule:checked + .geste { background: var(--accent); color: #091220; font-weight: 700; }
.saisie-ordre { display: none; grid-column: 1 / -1; background: #16263c; border-radius: .5rem; padding: .6rem .7rem; }
.bascule:checked + .geste + .saisie-ordre { display: block; }
#panneau .saisie-ordre h4 { margin: 0 0 .3rem; }
.saisie-ordre legend { display: none; }
.saisie-ordre fieldset, .saisie-ordre label, .saisie-ordre select, .saisie-ordre input[type=text] { max-width: 100%; min-width: 0; }
.pas { display: inline-flex; gap: .3rem; align-items: center; margin: 0 .3rem; }
.pas button { min-width: 2.5rem; min-height: 2.5rem; padding: .2rem .5rem; }
.vides { list-style: none; padding: 0; margin: 0; }
.vides li { display: flex; justify-content: space-between; align-items: center; gap: .5rem; padding: .3rem 0; border-top: 1px solid var(--border); margin: 0; }
.ordres-ici { border: 0; border-top: 1px solid var(--border); border-radius: 0; padding: .7rem 0 0; background: none; }
.order-row > .icone { color: #ffc478; }
.ordres-ici .order-row { display: flex; flex-wrap: wrap; align-items: center; gap: .1rem .6rem; border: 0; padding: .2rem 0; margin: 0; background: none; }
.ordres-ici .order-row p { flex: 1 1 8rem; margin: 0; }
.ordres-ici .order-row ul { flex: 1 0 100%; order: 1; margin: 0 0 .4rem; }
.ordres-ici .order-row-actions { display: flex; margin: 0; gap: 0; }
.ordres-ici .order-row-actions a, .ordres-ici .order-row-actions button { display: grid; place-items: center; position: relative; width: 2.5rem; height: 2.5rem; padding: 0;
  border: 0; background: none; color: var(--muted); }
.fait { color: #ffc478; font-weight: 500; }
.voisins a { margin-right: .35rem; }
.note { display: flex; flex-wrap: wrap; gap: .5rem .9rem; align-items: center; margin: .5rem 0; }
.note label:has(textarea) { flex-basis: 100%; }
.note input[type=number], .valider input[type=number] { width: 4.5rem; }
textarea { display: block; width: 100%; }
.diplomacy label:has(textarea) { display: block; margin: .5rem 0; }
.tableau { overflow-x: auto; }
.tableau table { border-collapse: collapse; font-size: .87rem; }
.tableau th, .tableau td { text-align: left; padding: .2rem .5rem; border-bottom: 1px solid var(--border); }
.rappels, .flottes, .tresors, .anonymes { list-style: none; padding: 0; }
.rappels li { display: flex; flex-wrap: wrap; gap: .3rem .7rem; align-items: center; border-top: 1px solid var(--border); padding: .35rem 0; margin: 0; }
.rappels li > :first-child { flex: 1 1 12rem; margin: 0; }
.flottes li, .tresors li, .anonymes li { border-top: 1px solid var(--border); padding: .4rem 0; margin: 0; }
.flottes .libre { box-shadow: -4px 0 0 #ffc478; padding-left: .5rem; }
.filtres { display: flex; flex-wrap: wrap; gap: .25rem; margin-bottom: .5rem; }
#panneau:has(#filtre-miennes:checked) .flottes .autre, #panneau:has(#filtre-libres:checked) .flottes li:not(.libre),
#panneau:has(#filtre-autres:checked) .flottes .mienne { display: none; }
.etapes { padding-left: 1.4rem; }
.risque { font-size: .88rem; color: #7ce6ac; }
.risque.r1 { color: #e6e08a; } .risque.r2 { color: #ffc478; } .risque.r3, .risque.r4 { color: #ff9495; }
.valider { margin: .5rem 0; }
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
.non-envoye { border: 1px solid #ffc478; border-radius: .4rem; padding: .45rem .7rem; color: #ffc478; }
.non-envoye.rouge { border-color: #ff9495; color: #ff9495; }
.non-envoye a { white-space: nowrap; }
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
.etiquette { display: inline-block; border-radius: .4rem; padding: .1rem .55rem; font-size: .87rem; font-weight: 600; background: #1b3557; color: #a9cdff; }
.etiquette.ok { background: #14392e; color: #7ce6ac; } .etiquette.attention { background: #3d2d1c; color: #ffc478; }
.etiquette.arret { background: #43212a; color: #ff9495; } .etiquette.cruel { background: #30264a; color: #ccb5ff; }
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
.volet > section, .deux > section .volet section { border: 0; padding: 0; background: none; }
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
.bande-tours > * { display: grid; place-items: center; min-width: 2.75rem; min-height: 2.4rem; border-radius: .45rem; background: var(--tile); color: #c5d3e1; text-decoration: none; }
.bande-tours [aria-current] { background: var(--accent); color: #091220; }
body.page :is(main, .volet) > .enrollment { margin-inline: 0; }
.enrollment .order-form label:has(input[type=checkbox]) { display: flex; align-items: center; gap: .5rem; }
.accords, .order-form fieldset.accords { border: 1px solid var(--border); border-radius: .5rem; }
.accords label { margin: .25rem 0; }
@media (max-width: 75rem) {
  #entete nav a .icone, .menu-outils > summary > .icone:not(.chevron) { display: none; }
  .menu-outils > div a .icone { display: block !important; }
  .envoyer { flex: 0 1 auto; min-width: 0; }  /* Avec une police large, son texte passe à la ligne au lieu d'élargir l'écran. */
  .barre { gap: .4rem .9rem; } #entete nav { gap: 0 .8rem; }
  .bandeau { gap: .2rem .9rem; font-size: .88rem; } .retour + .partie { padding-left: .9rem; }
  .onglets > label { padding: 0 .55rem; } .recherche input { width: 9rem; } .modes label { padding: 0 .55rem; }
}
@media (min-width: 60.01rem) { #menu, .plateau > .bascule { display: none; } }  /* Sans effet ici : le clavier ne s'y arrête pas. */
@media (max-width: 60rem) {
  /* Téléphone et petite tablette : le menu se replie ; la fiche devient une feuille sous la carte. */
  .barre { min-height: 3.6rem; gap: .6rem; } .marque { margin-right: auto; }
  .ouvrir-menu { display: grid; place-items: center; width: 2.75rem; height: 2.75rem; border: 1px solid #3f5a76; border-radius: .5rem; cursor: pointer; order: 3; }
  #entete nav { display: none; position: absolute; top: 100%; left: 0; right: 0; flex-direction: column; padding: .5rem .8rem 1rem; background: var(--panel); border-bottom: 1px solid var(--border);
    box-shadow: 0 1rem 2rem #000a; }
  #entete nav { max-height: calc(100vh - 3.6rem); max-height: calc(100dvh - 3.6rem); overflow-y: auto; } #entete nav > * { flex: none; }
  #menu:checked ~ nav { display: flex !important; } #menu:checked + .ouvrir-menu { background: var(--active); color: var(--accent); }
  #menu:focus-visible + .ouvrir-menu { outline: 3px solid #ffc478; }
  #entete nav a, .menu-outils > summary { min-height: 2.9rem; border: 0; } #entete nav a .icone, .menu-outils > summary > .icone { display: block !important; }
  .menu-outils { display: block; } .menu-outils > div { position: static; border: 0; box-shadow: none; background: none; padding: 0 0 0 1.4rem; }
  .bandeau { min-height: 2.4rem; font-size: .87rem; gap: .2rem .9rem; } .bandeau .qui, .ordres-du { display: none; } nav .qui.replie { display: block; order: -1; padding: .5rem 0; border-bottom: 1px solid var(--border); }
  .bandeau .partie { overflow: hidden; text-overflow: ellipsis; } .bandeau > .retour { flex: none; } .bandeau > .partie { flex: 0 20 auto; min-width: 2.5rem; } .bandeau > .etat { flex: 0 1 auto; min-width: 0; }
  .bandeau .sortir { display: none; } .sortir.replie { display: block; padding-top: .4rem; } #entete nav > .rentrer { display: flex; }
  .page .bandeau { flex-wrap: wrap; }
  body.jeu { min-height: 0; }
  .plateau { display: flex; flex-direction: column; gap: 0; padding: 0; }
  #carte { flex: 1 1 0; border: 0; border-radius: 0; position: relative; } #dessin { min-height: 0; }
  #panneau { flex: 0 0 auto; height: 46%; border-width: 1px 0 0; border-radius: 0; padding: .4rem .9rem 1rem; }
  #reglages { flex-wrap: nowrap; overflow-x: auto; padding: .45rem .6rem; padding-right: 6.6rem; gap: .5rem; }
  #reglages > *, .modes label { flex: none; } #reglages > .modes { order: -1; }
  .recherche input { width: 11rem; }
  .petits-outils { display: flex; gap: .3rem; position: absolute; z-index: 2; right: 0; top: 0; padding: .35rem .5rem; background: var(--panel); }
  .petits-outils .outil { width: 2.6rem; height: 2.6rem; }
  #carte:has(#voir-reglages:checked) #reglages { flex-wrap: wrap; overflow: visible; }
  #legende { display: none; } #carte:has(#voir-legende:checked) #legende { display: block; }
  .zoom { right: .5rem; bottom: .5rem; gap: .3rem; } .zoom button { width: 2.6rem; height: 2.6rem; }
  .poignee { display: flex; gap: .4rem; justify-content: center; background: var(--panel); border-top: 1px solid var(--border); padding: .3rem .6rem 0; }
  .poignee label { flex: 1 1 0; display: flex; align-items: center; justify-content: center; gap: .4rem; min-height: 2.6rem; border-radius: .5rem; background: var(--tile); font-size: .9rem; font-weight: 600; cursor: pointer; }
  .poignee .icone { width: 1.1rem; height: 1.1rem; }
  #feuille-basse:checked ~ .poignee .vers-basse, #feuille-mi:checked ~ .poignee .vers-mi, #feuille-haute:checked ~ .poignee .vers-haute { display: none; }
  .bascule:focus-visible ~ .poignee { outline: 3px solid #ffc478; outline-offset: -3px; }
  #feuille-basse:checked ~ #panneau { display: none; }
  #feuille-basse:checked ~ .poignee { padding-bottom: .3rem; }
  .plateau:has(#feuille-haute:checked) #carte { display: none; } #feuille-haute:checked ~ #panneau { flex: 1 1 0; min-height: 0; }
  .deux { grid-template-columns: minmax(0, 1fr); }
  /* La fiche d'un monde relu se colle au bas de l'écran : la carte reste visible au-dessus. */
  .relecture.ouverte { grid-template-columns: minmax(0, 1fr); } #fiche { position: sticky; bottom: 0; z-index: 2; max-height: 48vh; box-shadow: 0 -.6rem 1.5rem #000a; }
  /* Une liste d'utilisateurs se lit en fiches : les actions ne sortent jamais de l'écran. */
  .en-fiches thead { display: none; } .en-fiches :is(table, tbody, tr) { display: block; } .en-fiches tr { border-top: 1px solid var(--border); padding: .6rem 0; }
  .en-fiches td { display: inline-block; border: 0; padding: .15rem .7rem .15rem 0; } .en-fiches :is(td:first-child, td:last-child) { display: block; }
  .en-fiches td[data-titre]::before { content: attr(data-titre) " "; color: var(--muted); }
  .deux.choisi > .liste { display: none; } .vers-liste { display: inline-block; } .deux:not(.choisi) > .detail-joueur { display: none; }
  .ligne-partie { grid-template-columns: 1fr 1fr; }
  .lignes-parties > details > summary { grid-template-columns: 1fr auto auto; } .lignes-parties summary .facultatif { display: none; }
}
@media (max-width: 60rem) and (max-height: 30rem) and (orientation: landscape) {
  /* Téléphone couché : la carte et la fiche côte à côte. */
  .bandeau { display: none; } .plateau { display: grid; grid-template-columns: minmax(0, 1fr) minmax(17rem, 45%); }
  .poignee, .plateau > .bascule { display: none; } #panneau, .plateau #panneau { display: block !important; height: auto; border-width: 0 0 0 1px; } .plateau #carte { display: flex !important; }
}
@media (max-width: 30rem) {
  .marque span { display: none; } .retour span { position: absolute; clip-path: inset(50%); width: 1px; height: 1px; overflow: hidden; }
  .retour { min-width: 1.6rem; min-height: 2.4rem; } .bandeau { gap: .3rem; } .etat { gap: .3rem; } .bandeau > .partie { border: 0; padding: 0; } .envoyer { padding: .3rem .7rem; font-size: .95rem; } .envoyer .icone { display: none; }
  .bandeau { justify-content: space-between; } .jusque { display: none; }
  .monde-tete { gap: .4rem; } .monde-tete h2 { font-size: 1.2rem; } .planete { width: 2.6rem; height: 2.6rem; }
  .monde-tete .outil { width: 2.6rem; height: 2.6rem; }
  .flottes-tuiles .tuile { column-gap: .35rem; padding: .45rem; } .flottes-tuiles .tuile strong { font-size: .9rem; }
  .onglets > label { padding: 0 .6rem; }
}
@media (prefers-reduced-motion: no-preference) { .map .monde { transition: opacity .15s; } }
"""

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
    for (const menu of tous(".menu-outils[open]")) if (!menu.contains(e.target)) menu.open = false;
    const menu = $("#menu");
    if (menu?.checked && !e.target.closest("#entete")) menu.checked = false;
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") { tous(".menu-outils[open]").forEach(m => { m.open = false; }); if ($("#menu")) $("#menu").checked = false; }
  });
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
  const quantites = () => {
    for (const champ of tous(".saisie-ordre input[name=quantite]")) {
      const max = Number(champ.closest(".saisie-ordre").dataset.max || 0), pas = document.createElement("span");
      pas.className = "pas";
      for (const [texte, nom, agir] of [["−", "Un de moins", () => champ.stepDown()], ["+", "Un de plus", () => champ.stepUp()],
        ...(max ? [[`Max ${max}`, `Le maximum : ${max}`, () => { champ.value = max; }]] : [])]) {
        const b = document.createElement("button");
        b.type = "button"; b.textContent = texte; b.setAttribute("aria-label", nom);
        b.addEventListener("click", () => { champ.value ||= 0; agir(); });
        pas.append(b);
      }
      champ.closest("label").after(pas);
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
    for (const id of ["entete", "recherche", "dessin", "legende", "placement", "panneau"]) {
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
    const icone = e.target.closest(".tuile, .outil, .geste[for]"), choisie = icone && document.getElementById(icone.htmlFor);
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
  document.addEventListener("change", e => {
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
