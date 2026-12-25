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
body.jeu, body.page { max-width: none; margin: 0; padding: .6rem; }
body.page main { max-width: 84rem; margin: 0 auto; }
[hidden] { display: none !important; }
#entete { margin-bottom: .6rem; padding: .5rem .9rem; gap: .4rem 1.2rem; }
#entete p { margin: 0; line-height: 1.35; font-size: .9rem; }
#entete nav { flex: 1 1 auto; }
@media (min-width: 75rem) { #entete { flex-wrap: nowrap; } #entete form, .envoyer { flex: none; } }
#entete nav a { padding: .3rem .1rem; }
#entete nav a[aria-current] { color: #fff; font-weight: 700; text-decoration-thickness: 3px; }
.marque { font-weight: 800; letter-spacing: .09em; text-decoration: none; }
.envoyer, .principal, .bouton { display: inline-block; border-radius: .4rem; padding: .4rem .8rem; text-decoration: none; }
.envoyer, .principal, a.principal, button.principal { background: var(--accent); color: #07111d; font-weight: 700; }
.envoyer { text-align: center; line-height: 1.2; }
.envoyer small { display: block; font-weight: 500; }
.envoyer.modifie, .envoyer.jamais { background: #ffd287; }
button.principal:disabled { opacity: .45; cursor: not-allowed; }
.bouton:not(.principal) { border: 1px solid var(--accent); padding: .25rem .6rem; }
.discret { border-color: transparent; background: none; color: var(--muted); font-size: .85rem; text-decoration: underline; }
.avis { border: 1px solid currentColor; border-radius: .4rem; padding: .45rem .7rem; }
.avis.ok { color: #9df0b0; }
#panneau .avis { position: sticky; top: 0; z-index: 1; background: var(--panel); }
.plateau { display: grid; grid-template-columns: minmax(0, 1fr) minmax(21rem, 27rem); gap: .6rem; align-items: start; }
#carte { padding: .6rem; display: flex; flex-direction: column; height: calc(100vh - 6.4rem); min-height: 26rem; }
#panneau { padding: .7rem .8rem; height: calc(100vh - 6.4rem); min-height: 26rem; overflow: auto; overflow-wrap: anywhere; }
#reglages { display: flex; flex-wrap: wrap; gap: .4rem .9rem; align-items: center; margin-bottom: .5rem; font-size: .9rem; }
#reglages select { padding: .15rem .3rem; }
.recherche { display: flex; gap: .3rem; }
input[type=search], input[type=text], input[type=email], input[type=file], textarea { font: inherit; padding: .3rem .5rem;
  border: 1px solid var(--border); border-radius: .35rem; background: #0a1625; }
.modes { display: flex; flex-wrap: wrap; border: 0; padding: 0; margin: 0; gap: .15rem; }
.modes legend { position: absolute; clip-path: inset(50%); width: 1px; height: 1px; overflow: hidden; }
.modes label, .onglets > label, .filtres label { border: 1px solid var(--border); border-radius: .35rem; padding: .2rem .55rem; cursor: pointer; }
.modes input, .onglets > input, .filtres input { position: absolute; opacity: 0; pointer-events: none; }
.modes label:has(:checked), .filtres label:has(:checked), .onglets > input:checked + label { background: var(--accent); color: #07111d; font-weight: 700; }
.modes label:has(:focus-visible), .filtres label:has(:focus-visible), .onglets > input:focus-visible + label { outline: 3px solid #ffd287; }
#dessin { flex: 1 1 auto; min-height: 12rem; max-height: none; margin-bottom: .4rem; }
#dessin.glisse { cursor: grabbing; user-select: none; }
#legende .legend { margin: 0; font-size: .82rem; gap: .2rem .9rem; }
#legende .mark { width: 1.15rem; height: 1.15rem; display: inline-grid; place-items: center; font-size: .8rem; color: #edf5fb; }
#legende .mark.vide { background: none; border: 0; }
.mode { display: none; }
#carte:has(#mode-general:checked) .m-general, #carte:has(#mode-eco:checked) .m-eco, #carte:has(#mode-mil:checked) .m-mil,
#carte:has(#mode-explo:checked) .m-explo, #carte:has(#mode-tresors:checked) .m-tresors { display: inline; }
#carte:has(#mode-general:checked) #legende .m-general, #carte:has(#mode-eco:checked) #legende .m-eco,
#carte:has(#mode-mil:checked) #legende .m-mil, #carte:has(#mode-explo:checked) #legende .m-explo,
#carte:has(#mode-tresors:checked) #legende .m-tresors { display: flex; }
.map .monde rect { fill: #1b2c3d; stroke: #7d97ab; stroke-width: 2; }
.map .monde.ancien rect { stroke-dasharray: 6 4; fill: #1b2c3d; }
.map .monde.signale rect { stroke-dasharray: 2 4; fill: #0a1625; }
.map .monde text { font-weight: 600; font-size: 12px; pointer-events: none; }
.map .monde .numero { font-size: 17px; font-weight: 800; }
.map .monde .info { font-size: 11.5px; }
.map .monde .depart { font-size: 16px; }
.map .liens line { stroke: #45617a; stroke-width: 2; }
.map .liens .defaut { stroke: #ff9f6b; stroke-width: 3; stroke-dasharray: 7 4; }
.map .liens .bord { stroke-dasharray: 3 3; }
.map .liens .renvoi { font-size: 11px; fill: var(--muted); font-weight: 500; }
.map .trajets polyline { fill: none; stroke-width: 3; }
.map .passe { stroke: #c7a6ff; stroke-dasharray: 2 5; }
.map .passe.mien { stroke: #8fb7ff; }
.map .prevu { stroke: #ffd287; stroke-dasharray: 9 5; }
.map .choisi { stroke: #ffd287; stroke-width: 6 !important; }
#carte:has(#voir-passes:not(:checked)) .passes { display: none; }
.map .pastille { fill: #ffd287; }
.map a.monde .compte, .map a.monde[aria-current="true"] .compte { fill: #07111d; font-size: 12px; font-weight: 800; }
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
#carte:has(#mode-explo:checked) .x0 rect, .mark.x0 { fill: #0a1625; background: #0a1625; }
#carte:has(#mode-tresors:checked) .t1 rect, .mark.t1 { fill: #6a5210; background: #6a5210; }
.map a.monde[aria-current="true"] rect { stroke: #fff; stroke-width: 5; }
.map a.monde[aria-current="true"] text { fill: #edf5fb; }
.map .monde.etape rect { stroke: #ffd287; stroke-width: 5; }
.map .case rect { fill: #ffd28714; stroke: #ffd287; stroke-width: 1.5; stroke-dasharray: 4 4; }
#panneau[aria-busy] { opacity: .6; cursor: progress; transition: opacity .2s .3s; }
#carte:has(.place) .choix-passes { display: none; }
.map .place { font-size: 12px; font-weight: 600; text-anchor: middle; pointer-events: none; }
.map .case .place { fill: #ffd287; }
.map .case:hover rect, .map .case:focus rect { fill: #ffd28755; }
.map .mobile { cursor: grab; }
.map .mobile rect { stroke: #ffd287; }
.map .glissant { cursor: grabbing; opacity: .8; }
.map .monde.hors { opacity: .35; }
.map .monde.cible rect { stroke: #ffd287; stroke-width: 5; stroke-dasharray: none; }
""" + _RINGS + """
#panneau h2 { margin-bottom: .2rem; }
#panneau h3 { margin: .2rem 0 .4rem; }
#panneau h4 { margin: .5rem 0 .25rem; font-size: .92rem; }
.tours { font-size: .9rem; }
.onglets { display: flex; flex-wrap: wrap; gap: .3rem; position: relative; }
.volet { display: none; flex-basis: 100%; min-width: 0; padding-top: .5rem; }
#ong-monde:checked ~ #volet-monde, #ong-ordres:checked ~ #volet-ordres, #ong-flottes:checked ~ #volet-flottes,
#ong-rapport:checked ~ #volet-rapport { display: block; }
.volet .report { border: 0; padding: 0; }
#panneau dl { margin: .5rem 0; gap: .15rem .8rem; font-size: .93rem; }
.bloc { background: none; padding: .55rem .65rem; margin: .6rem 0; border: 1px solid var(--border); border-radius: .5rem; }
.bloc.saisie { border-color: #ffd287; }
summary { cursor: pointer; }
.famille { margin-bottom: .4rem; }
.famille h4 { color: var(--muted); }
.ordre { border-top: 1px solid var(--border); padding: .22rem 0; }
.ordre summary { color: var(--accent); }
.ordre[open] summary { font-weight: 700; color: #fff; }
.ordre .order-form { margin-top: .3rem; }
.ordre fieldset, .saisie fieldset { border: 0; padding: .2rem 0 .4rem; margin: 0; }
.ordre legend { display: none; }
.order-form label { min-width: 0; max-width: 100%; }
input[type=file] { width: 100%; min-width: 0; }
.order-form small { flex-basis: 100%; color: var(--muted); line-height: 1.35; }
.order-form button { font-weight: 700; }
.flotte { border-top: 1px solid var(--border); padding: .5rem 0; }
.flotte.vise { box-shadow: -4px 0 0 #ffd287; padding-left: .5rem; }
.flotte p { margin-bottom: .4rem; font-size: .93rem; }
.fait { color: #ffd287; font-weight: 500; }
.menu-flotte { margin-top: .4rem; }
.budget { font-size: .9rem; margin: 0; }
.chiffres { list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: .3rem; margin: .5rem 0; }
.chiffres li { background: #0a1625; border: 1px solid var(--border); border-radius: .35rem; padding: .15rem .5rem; margin: 0; }
.chiffres span { color: var(--muted); font-size: .82rem; }
.faits { margin-bottom: .5rem; font-size: .93rem; color: var(--muted); }
.faits dd { color: #edf5fb; }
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
.flottes .libre { box-shadow: -4px 0 0 #ffd287; padding-left: .5rem; }
.filtres { display: flex; flex-wrap: wrap; gap: .25rem; margin-bottom: .5rem; }
#panneau:has(#filtre-miennes:checked) .flottes .autre, #panneau:has(#filtre-libres:checked) .flottes li:not(.libre),
#panneau:has(#filtre-autres:checked) .flottes .mienne { display: none; }
.etapes { padding-left: 1.4rem; }
.risque { font-size: .88rem; color: #9df0b0; }
.risque.r1 { color: #e6e08a; } .risque.r2 { color: #ffcf83; } .risque.r3, .risque.r4 { color: #ffaaa1; }
.valider { margin: .5rem 0; }
.actions a { margin-right: 1rem; }
.joueurs { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 25rem), 1fr)); gap: .7rem; margin-top: .8rem; align-items: start; }
.joueur { min-width: 0; }
.joueur form, .joueur label { max-width: 100%; min-width: 0; }
.joueur .order-form { margin-top: .4rem; }
body.page section { margin-bottom: .8rem; }
.enrollment button.discret { background: none; color: var(--muted); font-weight: 500; }
.enrollment .order-form + p { margin-top: .8rem; }
.tableau .order-form, .ordre > .order-form { margin: 0; }
.order-form > label + button { margin-top: .4rem; }
.simulateur { display: flex; flex-wrap: wrap; gap: .8rem; align-items: end; margin-bottom: 1rem; }
.simulateur fieldset { display: grid; grid-template-columns: repeat(3, 1fr); gap: .5rem; border: 1px solid var(--border); border-radius: .5rem; }
.simulateur fieldset label { display: grid; gap: .15rem; }
.simulateur input { width: 6.5rem; }
.texte { white-space: pre-wrap; overflow-wrap: anywhere; background: var(--panel); padding: .8rem; border-radius: .5rem; }
.legend .mark { flex: none; }
.non-envoye { border: 1px solid #ffd287; border-radius: .4rem; padding: .45rem .7rem; color: #ffd287; }
.non-envoye a { white-space: nowrap; }
.reperes { list-style: none; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(9.5rem, 1fr)); gap: .6rem; }
.reperes li { background: var(--panel); border: 1px solid var(--border); border-radius: .55rem; padding: .5rem .8rem; margin: 0; }
.reperes span { display: block; color: var(--muted); font-size: .85rem; }
.reperes strong { font-size: 1.35rem; }
.reperes .ecart, .tableau .ecart { display: inline; font-size: .82rem; }
.ecart.plus { color: #9df0b0; } .ecart.moins { color: #ffaaa1; }
.tours-bilan { display: flex; flex-wrap: wrap; gap: .6rem 1rem; align-items: center; margin-bottom: 1rem; }
.ordres-joues { list-style: none; padding: 0; }
.ordres-joues li { border-top: 1px solid var(--border); padding: .35rem 0; margin: 0; }
.ordres-joues .rate { box-shadow: -4px 0 0 #ffaaa1; padding-left: .5rem; }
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
@media (max-width: 60rem) {
  .plateau { grid-template-columns: minmax(0, 1fr); }
  #carte { height: 62vh; }
  #panneau { height: auto; overflow: visible; }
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
      if (!isNaN(d)) t.textContent = d.toLocaleString("fr-FR", { weekday: "short", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
    }
    const fin = $(".echeance time");
    if (!fin) return;
    const reste = Math.floor((new Date(fin.dateTime) - Date.now()) / 60000);
    if (reste >= 0) fin.textContent += reste >= 1440 ? ` (dans ${Math.floor(reste / 1440)} j ${Math.floor(reste % 1440 / 60)} h)`
      : reste >= 60 ? ` (dans ${Math.floor(reste / 60)} h ${reste % 60} min)` : ` (dans ${reste} min)`;
  };
  const devoiler = () => tous(".avec-script").forEach(e => { e.hidden = false; });
  heures(); devoiler();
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
  const cible = () => $("details.vers-monde[open] select[name=cible]") || $(".saisie.vers-monde select[name=cible]");
  const montrer = () => {
    const s = cible(), choix = s ? new Set([...s.options].map(o => o.value)) : new Set();
    for (const m of tous(".monde", carte)) m.classList.toggle("cible", choix.has(m.dataset.monde));
  };

  let demande = 0, ecrit = false, depose = null;
  const poser = (texte, adresse, empiler) => {
    const page = new DOMParser().parseFromString(texte, "text/html");
    if (!$("#dessin", page) || !$("#panneau", page)) { location.assign(adresse); return; }
    const x = carte.scrollLeft, y = carte.scrollTop;
    // Après un ordre préparé sur le même monde, l'œil reste où il était : le contenu s'ajoute au-dessus.
    const monde = () => $('[aria-current="true"]', carte)?.dataset.monde, ici = monde();
    const volets = [$("#panneau"), document.scrollingElement], bas = volets.map(v => v.scrollHeight - v.scrollTop);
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
    volets.forEach((v, i) => { v.scrollTop = reste ? v.scrollHeight - bas[i] : i ? v.scrollTop : 0; });
    const vise = $("#panneau .flotte.vise");
    if (vise && !reste) vise.scrollIntoView({ block: "nearest" });
    heures(); devoiler(); montrer();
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
    if (monde && innerWidth < 960) $("#panneau").scrollIntoView();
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
  document.addEventListener("toggle", montrer, true);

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
  echelle = Math.min(1.2, Math.max(.75, ajuster())); appliquer(); recentrer();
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
