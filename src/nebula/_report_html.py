"""Vue HTML du rapport, de la carte et de la fiche latérale."""

from html import escape
from typing import Callable, Optional
from urllib.parse import urlencode

from ._player_map import connections, render_map, world_status
from .coloniser import Action, Order
from .drafts import treasure_entry_anchor
from .espionage import CATEGORIES, LABELS
from .knowledge import (
    ActiveIndustryMineDetails, CONVERTED_DETAILS, DetailedFleet, ROBOT_DETAILS, MevaWorldDetails, NamedWorldIntel, OwnBlackHoleOutcome, OwnMpLoadOutcome, OwnUnforeseenOutcome, OwnPosturedFleet,
    ActiveMevaMineDetails, BombedWorldIntel, PlunderedWorldIntel, carried_converts, carried_population, carried_robots, carries_bomb, Knowledge, OwnFleet, TotalFleet, WorldIntel, treasure_destinations, treasure_order_available,
)
from .publication import PublishedReport, PublishedTreasureReport
from .report_mentions import FleetTrail
from .treasure_inventory import TreasureLocation


STYLE = """
:root { color-scheme: dark; font: 16px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", Ubuntu, "Helvetica Neue", Arial, sans-serif; color: #edf5fb;
  background: #091220; --panel: #101e30; --border: #2f4861; --tile: #16263c; --field: #070e19; --active: #14403f;
  --muted: #a9bcd0; --accent: #6de8dc; }
* { box-sizing: border-box; }
body { margin: 0 auto; max-width: 100rem; padding: 1rem clamp(1rem, 3vw, 2.5rem); }
a { color: var(--accent); text-underline-offset: .18em; }
a:focus-visible, .map:focus-visible { outline: 3px solid #ffc478; outline-offset: 3px; }
h1, h2, h3, p { margin: 0 0 .65rem; }
h1 { font-size: clamp(1.5rem, 3vw, 2.2rem); }
h2 { font-size: 1.3rem; font-weight: 650; }
h3 { font-size: 1rem; }
ul { margin: 0 0 .9rem; padding-left: 1.2rem; }
li + li { margin-top: .25rem; }
header, nav { display: flex; flex-wrap: wrap; align-items: center; gap: .75rem 1.3rem; }
header, section, aside { background: var(--panel); border: 1px solid var(--border);
  border-radius: .75rem; padding: 1rem; }
header { margin-bottom: 1.4rem; justify-content: space-between; }
header strong { color: var(--accent); }
.marque { display: inline-flex; align-items: center; gap: .8rem; font-size: 1.5rem; font-weight: 750; color: #edf5fb; text-decoration: none; }
.logo { width: 2.9rem; height: 2.35rem; fill: var(--accent); flex: none; }
.logo ellipse { fill: none; stroke: var(--accent); stroke-width: 1.6; } .logo .ombre { stroke: #091220; stroke-width: 4; } .logo path { fill: #f1f5ff; }
/* Avant la connexion (NBL-D502) : accueil en deux moitiés, puis les écrans de compte. */
body.acces { max-width: none; min-height: 100vh; padding: 0; }
.surtitre { margin: 0; color: var(--accent); font: 600 .84rem/1.5 ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, "DejaVu Sans Mono", monospace; letter-spacing: .1em; text-transform: uppercase; }
.surtitre.muted { color: var(--muted); }
.acces form { display: grid; gap: 1.6rem; margin: 0; }
.acces form p { margin: 0; }
.acces label { display: grid; gap: .5rem; font-weight: 600; min-width: 0; }
.acces input { width: 100%; min-width: 0; min-height: 3.1rem; padding: .5rem .9rem; font: inherit; font-weight: 400; color: inherit; background: #060d19; border: 1px solid #46607a; border-radius: .6rem; }
.acces input[readonly] { color: var(--muted); }
.acces .court { width: min(100%, 19rem); }
.acces label small { font-weight: 400; font-size: .95rem; color: var(--muted); }
.acces :is(button, .bouton) { display: flex; width: 100%; min-height: 3.25rem; padding: .5rem 1rem; align-items: center; justify-content: center; gap: .6rem; font: inherit; font-weight: 650; text-decoration: none;
  color: #091220; background: var(--accent); border: 1px solid var(--accent); border-radius: .6rem; cursor: pointer; }
.acces .bouton { color: #edf5fb; background: var(--tile); border-color: #46607a; }
.acces :is(button, .bouton):hover { filter: brightness(1.1); }
.acces :is(input, button):focus-visible { outline: 3px solid #ffc478; outline-offset: 2px; }
.lien { display: inline-flex; align-items: center; gap: .5rem; font-weight: 600; text-decoration: none; }
.lien:hover { text-decoration: underline; }
.acces .icone { width: 1.5rem; height: 1.5rem; flex: none; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.acces .marque { font-size: 1.5rem; }
.accueil { display: grid; grid-template-columns: minmax(0, 7fr) minmax(0, 6fr); min-height: 100vh; }
.ciel { position: relative; display: flex; flex-direction: column; padding: clamp(1.5rem, 2.6vw, 2.75rem) clamp(1.5rem, 4vw, 4rem) clamp(1.5rem, 3vw, 3.25rem); overflow: hidden; background: #060d19; border: 0; border-radius: 0; }
.ciel > * { position: relative; }
.ciel svg:not(.logo) { fill: none; stroke-linecap: round; }
.ciel .etoiles { position: absolute; inset: 0; width: 100%; height: 100%; }
.ciel .planete { flex: 1 1 24rem; width: 100%; min-height: 18rem; margin: -1rem 0 .5rem; }
.ciel h2 { margin: .5rem 0 .6rem; font-size: clamp(2rem, 3.1vw, 2.8rem); line-height: 1.15; }
.ciel p:last-child { max-width: 40rem; margin: 0; font-size: 1.12rem; color: var(--muted); }
.entrer { display: flex; flex-direction: column; justify-content: center; width: 100%; max-width: 37rem; margin: 0 auto; padding: 2rem clamp(1.25rem, 4vw, 3.5rem); }
.entrer > .marque { display: none; }
.entrer h1 { margin-bottom: 1.8rem; font-size: clamp(1.9rem, 2.7vw, 2.4rem); }
.entrer .bouton { margin-top: .9rem; }
.ouvertes { margin-top: 2rem; padding: 1.7rem 0 0; background: none; border: 0; border-top: 1px solid var(--border); border-radius: 0; }
.ouvertes h2 { margin-bottom: .8rem; }
.ouvertes ul { margin: 0; padding: 0; list-style: none; }
.ouvertes li { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 1rem; margin: 0; padding: .4rem 0; }
.ouvertes li strong { font-weight: 600; }
.ouvertes p { margin: .7rem 0 0; }
.entrer .aider { margin: 1.4rem 0 0; }
header.entree { flex-wrap: nowrap; margin: 0; padding: clamp(1rem, 2.4vw, 2rem) clamp(1rem, 3.7vw, 3.3rem); background: none; border: 0; }
.compte { max-width: 80rem; margin: 0 auto; padding: clamp(1rem, 4vw, 4rem) clamp(1rem, 3vw, 2.5rem) 3rem; }
.compte h1 { margin-bottom: .3rem; font-size: clamp(1.8rem, 2.7vw, 2.4rem); }
.compte .chapeau { margin-bottom: clamp(1.4rem, 3.4vw, 3rem); font-size: 1.12rem; }
.compte .volets { display: grid; grid-template-columns: minmax(0, 4fr) minmax(0, 3fr); align-items: stretch; gap: clamp(1rem, 2.4vw, 2rem); }
.compte .volets.seul { grid-template-columns: minmax(0, 45rem); }
.compte .volets > * { padding: clamp(1.25rem, 3.2vw, 3rem) clamp(1.1rem, 2.8vw, 2.4rem); }
.compte .volets > section > * + * { margin-top: 1.6rem; }
.etapes ol { display: grid; gap: 1.6rem; margin: 1.6rem 0 0; padding: 0; list-style: none; }
.etapes li { margin: 0; }
.etapes li strong { display: block; margin-bottom: .2rem; font-size: 1.15rem; font-weight: 600; }
@media (max-width: 60rem) {
  .accueil { display: block; min-height: 0; } .ciel { display: none; } .entrer { justify-content: flex-start; padding-top: 1.2rem; } .entrer > .marque { display: inline-flex; margin-bottom: 1.8rem; }
  .compte .volets { grid-template-columns: minmax(0, 1fr); } .acces form { gap: 1.2rem; }
}
@media (max-width: 30rem) { header.entree .lien { font-size: .92rem; } }
.intro { margin-bottom: 1rem; }
.muted, dt, .legend { color: var(--muted); }
.columns { display: grid; align-items: start; grid-template-columns:
  minmax(13rem, 1fr) minmax(18rem, 2fr) minmax(14rem, 1fr); gap: .8rem; }
.columns > * { min-width: 0; overflow-wrap: anywhere; }
.milestones { display: grid; padding: 0; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr));
  gap: .75rem; list-style: none; }
.milestones li { border: 1px solid var(--border); border-radius: .55rem; margin: 0; padding: .65rem; }
.referee-table { overflow-x: auto; }
.referee-table table { width: 100%; border-collapse: collapse; }
.referee-table th, .referee-table td { text-align: left; padding: .3rem; border-bottom: 1px solid var(--border); }
#resolution { overflow-wrap: anywhere; }
#resolution textarea { display: block; margin: .4rem 0; width: 100%; font: inherit;
  background: #070e19; border: 1px solid var(--border); border-radius: .35rem; }
#resolution form { margin-bottom: .65rem; }
.diplomacy-contacts { display: flex; flex-wrap: wrap; gap: .35rem 1rem; }
.diplomacy textarea { display: block; min-width: 100%; max-width: 100%;
  background: #070e19; margin: .4rem 0; border: 1px solid var(--border);
  border-radius: .35rem; font: inherit; }
.diplomacy-messages { padding: 0; list-style: none; }
.diplomacy-messages header { padding: .35rem .55rem; margin: 0 0 .4rem; }
.diplomacy-message { white-space: pre-wrap; overflow-wrap: anywhere; }
.diplomacy [aria-current="page"] { font-weight: 800; }
.map { display: flex; min-height: min(55vw, 22rem);
  background: #070e19; border: 1px solid var(--border); border-radius: .55rem;
  margin-bottom: .6rem; overflow: auto; max-height: 36rem; }
.map svg { display: block; flex: none; margin: auto; }
.map line { stroke: #91b1c8; stroke-width: 2.5; }
.map rect { stroke: #a9bcd0; stroke-width: 2; fill: #294457; }
.map rect.signale { fill: #070e19; }
.map rect.ancien { fill: #223446; stroke-dasharray: 5 3; }
.map a { text-decoration: none; }
.map text { fill: #edf5fb; font-weight: 750; dominant-baseline: central; text-anchor: middle; }
.map a[aria-current="true"] rect { stroke: #fff; stroke-width: 3; fill: var(--accent); }
.map a[aria-current="true"] text { fill: #091220; }
.map a:hover rect, .map a:focus-visible rect { stroke: #ffc478; stroke-width: 3; }
.legend { display: flex; flex-wrap: wrap; gap: .55rem 1rem; padding: 0;
  list-style: none; font-size: .87rem; }
.legend li { display: flex; align-items: center; gap: .4rem; margin: 0; }
.mark { display: inline-block; width: .8rem; height: .8rem; border-radius: .12rem;
  background: #294457; border: 1px solid #a9bcd0; }
.mark.ancien { border-style: dashed; background: #223446; }
.mark.signale { background: #070e19; }
dl { display: grid; grid-template-columns: 1fr auto; gap: .35rem .8rem; margin: .9rem 0; }
dd { margin: 0; text-align: right; font-weight: 650; }
#fiche { scroll-margin-top: .75rem; }
.draft-columns { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr);
  gap: .8rem; margin: 1rem 0; }
.order-group, .order-form fieldset { border: 1px solid var(--border); border-radius: .55rem;
  padding: .65rem; margin-bottom: .65rem; overflow-wrap: anywhere; }
.order-row { padding-top: .45rem; border-top: 1px solid var(--border); }
.order-row + .order-row { margin-top: .7rem; }
.order-row-actions, .order-form fieldset { display: flex; align-items: center;
  flex-wrap: wrap; gap: .55rem; }
.order-form label { display: inline-flex; flex-wrap: wrap; gap: .4rem; align-items: center; }
.order-form input[type=number] { width: 6.8rem; }
button, select, input { font: inherit; max-width: 100%; }
button, select, input[type=number] { min-height: 2.5rem; padding: .35rem .7rem; border: 1px solid #3f5a76;
  border-radius: .5rem; background: var(--field); }
button { background: var(--tile); font-weight: 600; }
button { color: var(--accent); cursor: pointer; }
input[type=checkbox], input[type=radio] { accent-color: var(--accent); width: 1.15rem; height: 1.15rem; vertical-align: -.2rem; }
button:focus-visible, select:focus-visible, input:focus-visible { outline: 3px solid #ffc478; }
.order-form { margin-top: .8rem; }
.enrollment { max-width: 43rem; margin: 0 auto; overflow-wrap: anywhere; }
.enrollment aside { margin-top: .8rem; }
.enrollment .order-form fieldset { flex-wrap: wrap; gap: .55rem 1rem; min-width: 0; }
.enrollment .order-form label { display: grid; gap: .15rem; min-width: 0; margin-bottom: .65rem; }
.enrollment form.order-form { margin-bottom: 1rem; }
.enrollment :is(input[type=text], input[type=email], input[type=password]) { color: inherit; min-width: 0; padding: .3rem .5rem; border: 1px solid var(--border);
  border-radius: .5rem; background: var(--field); min-height: 2.75rem; }
.enrollment button { min-height: 2.75rem; padding: .4rem 1.1rem; background: var(--accent); color: #091220; font-weight: 700; }
#saisie ~ nav a[aria-current="true"] { font-weight: 800; color: #fff; }
.send-orders { display: flex; justify-content: flex-end; margin-top: .65rem; }
.send-orders button, .send-actions button { color: #091220; background: var(--accent); font-weight: 700; }
.send-overlay { position: fixed; z-index: 2; inset: 0; background: rgb(0 0 0 / 72%);
  display: grid; place-items: center; padding: 1rem; }
.send-dialog[open] { position: relative; width: min(100%, 36rem); max-height: calc(100vh - 2rem);
  margin: 0; overflow: auto; color: #edf5fb; background: var(--panel); border: 1px solid var(--border);
  border-radius: .8rem; padding: 1.2rem; overflow-wrap: anywhere; }
.send-dialog form { display: inline-block; margin-right: .5rem; margin-top: .55rem; }
.blocking { color: #ff9495; }
.condition { color: #ffc478; }
.aide { margin-bottom: 1rem; }
.aide ol, .aide ul { padding-left: 1.4rem; }
.aide dl { grid-template-columns: max-content minmax(0, 1fr); gap: .3rem 1rem; }
.aide dd { text-align: left; font-weight: 400; }
.aide dt { font-weight: 650; }
.aide th { text-align: left; }
.aide th, .aide td { padding: .2rem .5rem .2rem 0; overflow-wrap: normal; vertical-align: top; }
.aide .tableau { overflow-x: auto; }
.classe { border-top: 1px solid var(--border); padding: .5rem 0; }
.classe[open] summary { margin-bottom: .5rem; }
@media (max-width: 65rem) {
  .columns { grid-template-columns: minmax(15rem, 1.4fr) minmax(14rem, 1fr); }
  .report { grid-column: 1 / -1; }
}
@media (max-width: 39rem) {
  .columns, .draft-columns { grid-template-columns: minmax(0, 1fr); }
  .map { min-height: 12rem; }
  .aide dl { grid-template-columns: minmax(0, 1fr); gap: 0; }
  .aide dd { margin-bottom: .5rem; }
}
"""


def shell(title: str, body: str) -> str:
    return (
        '<!doctype html><html lang="fr"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>Nebula · {escape(title)}</title><style>{STYLE}</style></head>'
        f'{body}</html>'
    )


_MOTIVES = {
    "populations": "Populations",
    "industries": "Industries",
    "industries_actives": "Industries actives",
    "livraisons_mp": "Livraisons de matières premières",
    "dechargements_pc": "Déchargements de PC",
    "capacite_miniere": "Capacité minière",
    "pillages": "Pillages",
    "flottes_possedees": "Flottes possédées",
    "mondes_possedes": "Mondes possédés",
    "vaisseaux_detruits": "Vaisseaux détruits",
    "mondes_robotises": "Mondes robotisés",
    "populations_detruites": "Populations détruites",
    "bombes_larguees": "Bombes larguées",
    "industries_detruites": "Industries détruites",
    "mondes_convertis": "Mondes convertis",
    "convertis": "Convertis",
    "destructions_en_combat": "Destructions en combat",
    "destructions_en_jihad": "Destructions en Jihad",
    "martyrs": "Martyrs",
    "localisations": "Mondes localisés",
    "observations": "Mondes observés",
    "potentiel_exploration": "Potentiel d’exploration des mondes de départ",
    "mises_en_valeur": "Mises en valeur",
    "tresors_ordinaires": "Trésors ordinaires",
    "tresors_speciaux": "Trésors spéciaux",
    "la_chose": "La Chose",
    "tresors_musees": "Musées",
    "bonus_final_musees": "Bonus final des musées",
    "bonus_final_tomes": "Bonus final des tomes",
    "bonus_final_collections": "Bonus final des collections",
    "tresors_familles": "Familles de trésors",
    "bonus_final_familles": "Bonus final des familles",
}


def passage_text(passage) -> str:
    """Ce qu'une flotte a perdu dans un trou noir, et où elle en est sortie."""
    people = f", {passage.people_lost} populations ou robots à bord" if passage.people_lost else ""
    return (f"Passage par le trou noir {passage.entrance}, sortie sur le monde {passage.exit}. Pertes : {passage.vc_lost} VC, "
            f"{passage.vt_lost} VT et {passage.mp_lost} MP{people}.")


def military_levels(report: PublishedReport) -> str:
    rows = "".join(f'<li>{escape(t.player)} · Défense (DEF) {t.defence}{"" if t.attack is None else f" · Attaque (ATT) {t.attack}"}</li>'
                   for t in report.known_military)
    return f"<h3>Niveaux militaires connus</h3><ul>{rows}</ul>" if rows else ""


def _report(report: PublishedReport, world_href: Callable[[str], str], *, orders: Optional[str] = None) -> str:
    """`orders` : le compte rendu des ordres déjà rédigé, à la place de la liste brute."""
    known = {world.id for world in report.knowledge.worlds}
    captures = [
        f'<li>Capture observée · <a href="{world_href(world)}">monde {escape(world)}</a></li>'
        for world in report.captures if world in known
    ]
    contents = ['<section class="report" aria-labelledby="compte-rendu">',
                '<h2 id="compte-rendu">Compte rendu</h2>', "<h3>Événements</h3>"]
    if captures:
        contents.append(f'<ul>{"".join(captures)}</ul>')
    else:
        contents.append('<p class="muted">Aucune capture publiée dans ce rapport.</p>')

    if orders is not None:
        contents.append(orders)
    elif report.orders:
        rows = []
        for order in report.orders:
            text = (f'<li>{escape(order.id)} · phase {escape(order.phase)} · '
                    f'{"appliqué" if order.applied else "sans effet"}')
            if isinstance(order, OwnBlackHoleOutcome):
                passage = order.passage
                text += (f' · Passage par le trou noir <a href="{world_href(passage.entrance)}">'
                         f'{escape(passage.entrance)}</a> · Flotte {escape(passage.fleet)} · Sortie '
                         f'<a href="{world_href(passage.exit)}">{escape(passage.exit)}</a>'
                         f' · Pertes du passage {passage.vc_lost} VC, {passage.vt_lost} VT et {passage.mp_lost} MP')
                if passage.people_lost:
                    text += f', {passage.people_lost} populations ou robots à bord'
            elif isinstance(order, OwnMpLoadOutcome):
                text += f' · {order.amount} MP chargées'
            elif isinstance(order, OwnUnforeseenOutcome):
                text += ' · cas de jeu que les règles codées ne traitent pas encore, signalé à l’arbitre'
            rows.append(text + '</li>')
        items = "".join(rows)
        contents.append(f"<h3>Résultats de vos ordres</h3><ul>{items}</ul>")
    if report.knowledge.encounters:
        players = ", ".join(escape(player) for player in report.knowledge.encounters)
        contents.append(f"<h3>Rencontres publiées</h3><p>{players}</p>")
    contents.append(military_levels(report))
    if report.jihad is not None:
        jihad = report.jihad
        contents.append(f'<h3>Jihad</h3><p>Déclaré à {escape(jihad.target)} au tour {jihad.declared:02d} · '
                        f'changement possible à partir du tour {jihad.change_from:02d}</p>')
    if report.score is not None:
        score = report.score
        contents.append(f"<h3>Votre score</h3><p>{score.total} points · {score.delta:+d} ce tour</p>")
        if score.motives:
            items = "".join(f'<li>{escape(_MOTIVES.get(label, label))} · {delta:+d}</li>'
                            for label, delta in score.motives)
            contents.append(f"<ul>{items}</ul>")
    if report.statistics is not None:
        contents.append(statistics(report))
    contents.append("</section>")
    return "".join(contents)


def statistics(report: PublishedReport, title: str = "h3") -> str:
    """Statistiques du joueur et relevés de ses espions (R02 § IV.4 pp. 18–20)."""
    surveys = {CATEGORIES[survey.category]: survey for survey in report.surveys}
    rows = []
    for name, label in LABELS.items():
        value = str(getattr(report.statistics, name))
        survey = surveys.get(name)
        if survey is not None:
            ranking = " · ".join(f'{entry.rank}. {"Inconnu" if entry.player is None else entry.player} : {entry.value}'
                                 for entry in survey.entries)
            value += (f" · Espions : {ranking} · Moyenne : {survey.average} · "
                      f"Marge d’erreur : {survey.error} %")
        rows.append(f"<dt>{label}</dt><dd>{escape(value)}</dd>")
    return f'<{title}>Statistiques</{title}><dl>{"".join(rows)}</dl>'


def _trail(trail: FleetTrail) -> str:
    owner = f"{trail.fleet} · {trail.owner}"
    if trail.destination is None:
        return f'{owner} · Arrivée {"de " + trail.origin if trail.origin else "d’un monde inconnu"}'
    if trail.origin is None:
        return f"{owner} · Partie vers {trail.destination}"
    return f"{owner} · Passée ici, de {trail.origin} vers {trail.destination}"


def meva_indicator(world: WorldIntel, report_turn: int) -> Optional[str]:
    """NBL-D39 : valeur brute publiée, datée si l'observation est ancienne."""
    details = world.details
    if not isinstance(details, MevaWorldDetails):
        return None
    text = f"E = {details.meva_count}/8"
    return text if world.seen_turn == report_turn else f"{text} au tour {world.seen_turn:02d}"


def world_facts(view: Knowledge, world: WorldIntel) -> list[tuple[str, str]]:
    """Tout ce que le rapport dit d'un monde, dans l'ordre d'affichage."""
    coordinates = "Inconnues"
    if world.coordinates is not None:
        coordinates = f"({world.coordinates[0]}, {world.coordinates[1]})"
    facts = [("Coordonnées", coordinates)]
    if isinstance(world, NamedWorldIntel):
        facts.insert(0, ("Nom observé", world.name))
    details = world.details
    if details is not None:
        facts += [
            ("Propriétaire observé", "Neutre" if details.owner is None else details.owner),
            ("Population", str(details.population)), ("Plafond de population", str(details.cap)),
            ("Industries", str(details.industries)),
        ]
        if isinstance(details, ROBOT_DETAILS):
            # R02 § III.1.5 p. 8 : [P=25R(167)], des robots au-delà du plafond survivent (légende p. 52).
            facts[-3] = ("Population", f"{details.population}R · robots")
        if isinstance(details, CONVERTED_DETAILS):
            # R02 § III.1.5 p. 8 : [P=86(167)/12C:"Miria"].
            facts.insert(-2, ("Convertis", f"{details.converts} · Foi de {details.faith}"))
        if (isinstance(details, (ActiveIndustryMineDetails, ActiveMevaMineDetails))
                and details.owner == view.player
                and world.seen_turn == view.turn):
            facts.append(("Industries actives au prochain tour", str(details.active)))
        mine_blocked = (isinstance(world, PlunderedWorldIntel) and world.plunder_countdown > 0
                        and details.mining_capacity > 0)
        capacity_label = "Capacité minière acquise" if mine_blocked else "Capacité minière"
        facts += [
            ("Matières premières", str(details.mp)), (capacity_label, str(details.mining_capacity)),
            ("Protections VP", str(details.vp)), ("Vaisseaux VI", str(details.vi)),
        ]
        if isinstance(world, PlunderedWorldIntel):
            facts.append(("Pillages observés", str(world.plunder_count)))
            recovery = str(world.plunder_countdown) if world.plunder_countdown else "Monde rétabli"
            label = "Tours de récupération restants lors de l’observation"
            facts.append((label, recovery))
        if mine_blocked:
            facts.append(("Extraction lors de l’observation", "Suspendue par le pillage"))
    indicator = meva_indicator(world, view.turn)
    if indicator is not None:
        facts.append(("Mises en valeur", indicator))
    return facts


def world_marks(report: PublishedReport, world: WorldIntel) -> str:
    lines = []
    jihad = report.jihad
    if jihad is not None and world.id in jihad.corrupted:
        # R02 § VI.4.1 p. 29 : « indiqué clairement dans le CR du joueur juste en-dessous du nom du monde ».
        lines.append(f'<p><strong>Monde corrompu par {escape(jihad.target)}</strong> · Jihad</p>')
    return "".join(lines) + bombed_mark(world)


def bombed_mark(world: WorldIntel) -> str:
    """R02 § VII.1.4 p. 39 et notations p. 49 : `M#28`, « détruit par la BOMBE au moins une fois »."""
    return "<p><strong>Monde bombé</strong> · détruit par la bombe au moins une fois</p>" if isinstance(world, BombedWorldIntel) else ""


def own_fleet_text(fleet: OwnFleet) -> str:
    """Contenu et attitude de sa propre flotte."""
    posture = ""
    if isinstance(fleet, OwnPosturedFleet):
        posture = " · En paix" if fleet.peaceful else " · En guerre"
    bomb = " · Transporte la bombe" if carries_bomb(fleet) else ""
    # Lot C1 (NBL-D112) : `[2,7N]`, publié à son seul propriétaire.
    people = carried_population(fleet)
    people = f" + {people} non-convertis" if people else ""
    # Lot C5 (NBL-D130) : `[2,7N,3C]`, ses convertis à bord.
    converts = carried_converts(fleet)
    people += f" + {converts} convertis" if converts else ""
    # Lot R8 (NBL-D136) : `[2,7N,2R]`, ses robots à bord.
    robots = carried_robots(fleet)
    people += f" + {robots} robots" if robots else ""
    return f"{fleet.vc} VC + {fleet.vt} VT · {fleet.cargo_mp} MP{people} en cargaison{posture}{bomb}"


def foreign_fleet_text(fleet) -> Optional[str]:
    if isinstance(fleet, DetailedFleet):
        ships = f"{fleet.vc} VC + {fleet.vt} VT"
    elif isinstance(fleet, TotalFleet):
        ships = f"{fleet.total} vaisseaux au total"
    else:
        return None
    owner = "Neutre" if fleet.owner is None else fleet.owner
    return f"{owner} · {ships}{' · Transporte la bombe' if carries_bomb(fleet) else ''}"


def _world_details(
    report: PublishedReport, world: WorldIntel, edges: tuple[tuple[str, str], ...],
    world_href: Callable[[str], str],
) -> str:
    view = report.knowledge
    _, status = world_status(world, view.turn)
    facts = world_facts(view, world)
    lines = [f'<h2>Monde {escape(world.id)}</h2>', world_marks(report, world), f'<p class="muted">{status}</p>',
             "<dl>", *(f"<dt>{label}</dt><dd>{escape(value)}</dd>" for label, value in facts), "</dl>"]
    if meva_indicator(world, view.turn) is not None:
        lines.append('<p class="muted">Indicateur public, visible de tout joueur qui voit le monde.</p>')
    neighbours = sorted(right if left == world.id else left
                        for left, right in edges if world.id in (left, right))
    lines.append("<h3>Liaisons connues</h3>")
    if neighbours:
        links = ", ".join(f'<a href="{world_href(name)}">{escape(name)}</a>' for name in neighbours)
        lines.append(f"<p>{links}</p>")
    else:
        lines.append('<p class="muted">Aucune liaison publiée pour ce monde.</p>')

    lines.append("<h3>Flottes publiées dans ce rapport</h3>")
    fleets = [f"<li>{escape(fleet.id)} · {own_fleet_text(fleet)}</li>" for fleet in view.own_fleets
              if fleet.world == world.id]
    fleets += [f"<li>{escape(foreign.id)} · {escape(text)}</li>" for foreign in report.foreign_fleets
               if foreign.world == world.id and (text := foreign_fleet_text(foreign)) is not None]
    if fleets:
        lines.append(f'<ul>{"".join(fleets)}</ul>')
    else:
        lines.append('<p class="muted">Aucun renseignement de flotte publié ici.</p>')
    trails = "".join(f"<li>{escape(_trail(trail))}</li>" for trail in report.trails if trail.world == world.id)
    if trails:
        lines.append(f"<h3>Mouvements observés ce tour</h3><ul>{trails}</ul>")
    return "".join(lines)


def _treasure_details(report: PublishedTreasureReport, world: str, orders_route: Optional[str],
                      limited: bool = False) -> str:
    view = report.knowledge
    ground, fleets = [], {}
    for piece in sorted(report.own_treasures, key=lambda item: (item.label, item.id)):
        if piece.world != world:
            continue
        actions = []
        if orders_route is not None:
            query = urlencode({"rapport": view.turn, "monde": world, "tresor": piece.id})
            href = escape(f"{orders_route}?{query}")
            if treasure_destinations(view, report.foreign_fleets, piece, limited=limited):
                fragment = treasure_entry_anchor(Action.LOAD_TREASURE, piece)
                actions.append(f'<a href="{href}#{fragment}">Charger sur une flotte</a>')
            unload = Order("en-attente", view.player, Action.UNLOAD_TREASURE, piece.id)
            if treasure_order_available(report, unload):
                fragment = treasure_entry_anchor(Action.UNLOAD_TREASURE, piece)
                actions.append(f'<a href="{href}#{fragment}">Décharger sur le monde</a>')
        links = " · " + " · ".join(actions) if actions else ""
        row = f'<li>{escape(piece.label)}{links}</li>'
        if piece.location is TreasureLocation.WORLD:
            ground.append(row)
        else:
            fleets.setdefault(piece.holder, []).append(row)
    museum = "<p><strong>Musée</strong> · Actif dans ce rapport.</p>" if world in report.museum_worlds else ""
    ground_html = f"<ul>{''.join(ground)}</ul>" if ground else "<p>Aucun de vos trésors au sol.</p>"
    fleet_html = "".join(f"<h5>Flotte {escape(fleet)}</h5><ul>{''.join(items)}</ul>"
                         for fleet, items in sorted(fleets.items())) or "<p>Aucun de vos trésors à bord.</p>"
    return ('<section aria-labelledby="tresors-publies"><h3 id="tresors-publies">Mes trésors</h3>'
            f'<p class="muted">Inventaire privé · Rapport du tour {view.turn:02d}</p>{museum}'
            f'<h4>Au sol</h4>{ground_html}<h4>À bord</h4>{fleet_html}</section>')


def render_page(
    report: PublishedReport, selected: Optional[WorldIntel], *, previous: Optional[int], route: str,
    drafts_route: Optional[str] = None, diplomacy_route: Optional[str] = None,
    archive_route: Optional[str] = None, limited_treasures: bool = False,
) -> str:
    view = report.knowledge
    heading = f"Rapport du tour {view.turn:02d}"
    edges = connections(view.worlds)

    def world_href(world: str) -> str:
        query = urlencode({"tour": view.turn, "monde": world})
        return escape(f"{route}?{query}#fiche")

    prior_href = "" if previous is None else (
        f'<a href="{route}?tour={previous}">Rapport précédent · tour {previous:02d}</a>'
    )
    svg = render_map(view, edges, selected.id if selected else None, world_href)
    info = ("<h2>Fiche du monde</h2><p>Sélectionnez une case sur la carte "
            "ou un monde dans le compte rendu.</p>" if selected is None
            else _world_details(report, selected, edges, world_href))
    if selected is not None and type(report) is PublishedTreasureReport:
        info += _treasure_details(report, selected.id, drafts_route, limited_treasures)
    diplomacy_nav = "" if diplomacy_route is None else f'<a href="{diplomacy_route}">Diplomatie</a>'
    archive_nav = "" if archive_route is None else f'<a href="{escape(archive_route)}">Archive</a>'
    drafts_nav = ""
    if drafts_route is not None:
        drafts_nav = f'<a href="{drafts_route}">Ordres</a>'
        if selected is not None:
            draft_query = urlencode({"rapport": view.turn, "monde": selected.id})
            info += (f'<p><a href="{escape(f"{drafts_route}?{draft_query}")}">'
                     "Préparer un ordre ici</a></p>")
    content = (
        f'<body><header><strong>Nebula</strong><nav aria-label="Rapports publiés">'
        f'<a href="{route}">Rapport courant</a>{prior_href}{drafts_nav}{diplomacy_nav}{archive_nav}</nav></header>'
        f'<main><div class="intro"><h1>{heading}</h1>'
        f'<p class="muted">Officiel · joueur {escape(view.player)}</p></div>'
        f'<div class="columns">{_report(report, world_href)}'
        '<section aria-labelledby="carte"><h2 id="carte">Carte des renseignements</h2>'
        f'<div class="map" role="region" aria-label="Zone de carte" tabindex="0">{svg}</div>'
        f'<ul class="legend"><li><span class="mark" aria-hidden="true"></span>Vu au tour {view.turn:02d}</li>'
        '<li><span class="mark ancien" aria-hidden="true"></span>Observation ancienne</li>'
        '<li><span class="mark signale" aria-hidden="true"></span>Monde signalé</li></ul>'
        '<p class="muted">Le placement est schématique en l’absence de coordonnées publiées.</p>'
        f'</section><aside id="fiche" aria-label="Fiche latérale">{info}</aside></div></main></body>'
    )
    return shell(heading, content)
